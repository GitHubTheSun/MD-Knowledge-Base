"""Agent D —— Markdown 编辑与预览（View - Editor）。

右侧内容区组件：
- 顶部“编辑 / 预览”切换开关，以及导出 HTML / PDF 按钮；
- 预览模式：只读渲染视图；
- 编辑模式：左右分屏（源码编辑器 + 实时预览），编辑时带防抖刷新与自动保存；
- 源码编辑器带基础 Markdown 语法高亮。
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRegularExpression, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeySequence,
    QShortcut,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from .config import PREVIEW_DEBOUNCE_MS
from .database import Database
from .markdown_render import render_html

try:
    from PySide6.QtPrintSupport import QPrinter

    _PDF_AVAILABLE = True
except Exception:  # pragma: no cover - 取决于运行环境
    _PDF_AVAILABLE = False


def _color(hex_str: str) -> QColor:
    return QColor(hex_str)


class MarkdownHighlighter(QSyntaxHighlighter):
    """Markdown 源码的基础语法高亮。"""

    def __init__(self, document: QTextDocument, dark: bool = False):
        super().__init__(document)
        self._rules: list[tuple[QRegularExpression, QTextCharFormat]] = []
        self.set_dark(dark)

    def set_dark(self, dark: bool) -> None:
        c_head = "#4ea1ff" if dark else "#0969da"
        c_bold = "#e6c07b" if dark else "#953800"
        c_italic = "#c586c0" if dark else "#8250df"
        c_code = "#4ec9b0" if dark else "#0a7d55"
        c_link = "#4ea1ff" if dark else "#0969da"
        c_list = "#d19a66" if dark else "#b35900"
        c_quote = "#9aa1ab" if dark else "#6a737d"

        def fmt(color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
            f = QTextCharFormat()
            f.setForeground(_color(color))
            if bold:
                f.setFontWeight(QFont.Weight.Bold)
            if italic:
                f.setFontItalic(True)
            return f

        self._rules = [
            (QRegularExpression(r"^#{1,6}\s.*$"), fmt(c_head, bold=True)),
            (QRegularExpression(r"\*\*[^*]+\*\*"), fmt(c_bold, bold=True)),
            (QRegularExpression(r"(?<!\*)\*[^*\n]+\*(?!\*)"), fmt(c_italic, italic=True)),
            (QRegularExpression(r"`[^`\n]+`"), fmt(c_code)),
            (QRegularExpression(r"\[[^\]]+\]\([^)]+\)"), fmt(c_link)),
            (QRegularExpression(r"^\s*([-*+]|\d+\.)\s"), fmt(c_list, bold=True)),
            (QRegularExpression(r"^\s*>.*$"), fmt(c_quote, italic=True)),
        ]
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:  # noqa: N802
        for pattern, char_format in self._rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                match = it.next()
                self.setFormat(
                    match.capturedStart(), match.capturedLength(), char_format
                )


class EditorWidget(QWidget):
    """Markdown 编辑 + 预览组件。"""

    content_saved = Signal(int)  # 保存成功后发出（文件 id），供列表刷新排序

    def __init__(self, db: Database, dark: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self._dark = dark
        self._file_id: int = -1
        self._dirty = False
        self._edit_mode = False
        self._search_paths: list[str] = []
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # 顶部工具栏
        toolbar = QHBoxLayout()
        self.file_title = QLabel("未选择文件")
        self.file_title.setStyleSheet("font-weight: bold; font-size: 15px;")
        toolbar.addWidget(self.file_title)
        toolbar.addStretch(1)

        self.status_label = QLabel("")
        self.status_label.setObjectName("SubtitleLabel")
        toolbar.addWidget(self.status_label)

        self.mode_btn = QPushButton("✎ 编辑模式")
        self.mode_btn.setObjectName("ToolButton")
        self.mode_btn.setCheckable(True)
        self.mode_btn.toggled.connect(self._on_mode_toggled)
        toolbar.addWidget(self.mode_btn)

        self.save_btn = QPushButton("保存")
        self.save_btn.setObjectName("ToolButton")
        self.save_btn.clicked.connect(self.flush)
        toolbar.addWidget(self.save_btn)

        self.export_html_btn = QPushButton("导出 HTML")
        self.export_html_btn.setObjectName("ToolButton")
        self.export_html_btn.clicked.connect(self.export_html)
        toolbar.addWidget(self.export_html_btn)

        self.export_pdf_btn = QPushButton("导出 PDF")
        self.export_pdf_btn.setObjectName("ToolButton")
        self.export_pdf_btn.clicked.connect(self.export_pdf)
        self.export_pdf_btn.setEnabled(_PDF_AVAILABLE)
        if not _PDF_AVAILABLE:
            self.export_pdf_btn.setToolTip("当前环境不支持 PDF 导出")
        toolbar.addWidget(self.export_pdf_btn)

        root.addLayout(toolbar)

        # 主体：预览页 / 编辑页 两种模式
        self.stack = QStackedWidget()

        # 页 0：纯预览
        self.viewer = QTextBrowser()
        self.viewer.setOpenExternalLinks(True)
        self.stack.addWidget(self.viewer)

        # 页 1：编辑 + 实时预览
        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText("在此输入 Markdown 源码…")
        mono = QFont("Cascadia Code")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSize(11)
        self.editor.setFont(mono)
        self.editor.setTabStopDistance(28)
        self.highlighter = MarkdownHighlighter(self.editor.document(), self._dark)
        self.editor.textChanged.connect(self._on_text_changed)

        self.live_preview = QTextBrowser()
        self.live_preview.setOpenExternalLinks(True)

        self.split.addWidget(self.editor)
        self.split.addWidget(self.live_preview)
        self.split.setSizes([500, 500])  # 编辑区与预览区各占一半
        self.stack.addWidget(self.split)

        root.addWidget(self.stack, 1)

        # 防抖定时器
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._on_debounce)

        # Ctrl+S 保存
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.activated.connect(self.flush)

        self._set_enabled(False)
        self._show_placeholder()

    # ------------------------------------------------------------------ #
    # 对外接口
    # ------------------------------------------------------------------ #
    def load_file(self, file_id: int) -> None:
        """加载指定文件的内容到编辑器与预览。"""
        # 先保存上一篇的改动
        self.flush()

        if file_id is None or file_id < 0:
            self._file_id = -1
            self._set_enabled(False)
            self.file_title.setText("未选择文件")
            self.status_label.setText("")
            self._show_placeholder()
            return

        file = self.db.get_file(file_id)
        if not file:
            return

        try:
            content = self.db.get_file_content(file_id)
        except ValueError as exc:
            QMessageBox.warning(self, "无法打开", str(exc))
            content = ""

        self._file_id = file_id
        self.file_title.setText(file["title"])

        # 设置图片相对路径搜索目录
        path = self.db.get_file_path(file_id)
        self._search_paths = [str(path.parent)] if path else []
        self.viewer.setSearchPaths(self._search_paths)
        self.live_preview.setSearchPaths(self._search_paths)

        self.editor.blockSignals(True)
        self.editor.setPlainText(content)
        self.editor.blockSignals(False)

        self._dirty = False
        self._set_enabled(True)
        self._render_active()
        self._update_status()

    def flush(self) -> None:
        """立即保存当前内容（若有改动）。"""
        if self._file_id < 0 or not self._dirty:
            return
        self._timer.stop()
        try:
            self.db.update_file_content(self._file_id, self.editor.toPlainText())
            self._dirty = False
            self._update_status()
            self.content_saved.emit(self._file_id)
        except ValueError as exc:
            QMessageBox.warning(self, "无法保存", str(exc))

    def apply_theme(self, dark: bool) -> None:
        self._dark = dark
        self.highlighter.set_dark(dark)
        self._render_active()

    # ------------------------------------------------------------------ #
    # 渲染
    # ------------------------------------------------------------------ #
    def _current_browser(self) -> QTextBrowser:
        return self.live_preview if self._edit_mode else self.viewer

    def _render_active(self) -> None:
        if self._file_id < 0:
            return
        html = render_html(self.editor.toPlainText(), dark=self._dark)
        browser = self._current_browser()
        browser.setSearchPaths(self._search_paths)
        browser.setHtml(html)

    def _show_placeholder(self) -> None:
        tip = (
            "<div style='color:#888;text-align:center;margin-top:80px;'>"
            "<h2>MD-Knowledge Base</h2>"
            "<p>请选择左侧文件，或点击“＋ 新建”创建一篇 Markdown 文档。</p>"
            "</div>"
        )
        self.viewer.setHtml(tip)
        self.live_preview.setHtml(tip)

    # ------------------------------------------------------------------ #
    # 事件
    # ------------------------------------------------------------------ #
    def _on_mode_toggled(self, checked: bool) -> None:
        self._edit_mode = checked
        self.mode_btn.setText("👁 预览模式" if checked else "✎ 编辑模式")
        if checked:
            self.stack.setCurrentIndex(1)
            self._render_active()
            self.editor.setFocus()
        else:
            self.flush()
            self.stack.setCurrentIndex(0)
            self._render_active()

    def _on_text_changed(self) -> None:
        if self._file_id < 0:
            return
        self._dirty = True
        self._update_status()
        self._timer.start(PREVIEW_DEBOUNCE_MS)

    def _on_debounce(self) -> None:
        # 实时刷新预览并自动保存
        if self._edit_mode:
            self._render_active()
        self.flush()

    # ------------------------------------------------------------------ #
    # 导出
    # ------------------------------------------------------------------ #
    def export_html(self) -> None:
        if self._file_id < 0:
            return
        self.flush()
        file = self.db.get_file(self._file_id)
        default_name = f"{file['title']}.html" if file else "export.html"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出为 HTML", default_name, "HTML 文件 (*.html)"
        )
        if not path:
            return
        # 导出统一使用亮色主题，便于阅读与打印
        html = render_html(self.editor.toPlainText(), dark=False)
        try:
            Path(path).write_text(html, encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "导出失败", str(exc))
            return
        QMessageBox.information(self, "导出成功", f"已导出到：\n{path}")

    def export_pdf(self) -> None:
        if self._file_id < 0 or not _PDF_AVAILABLE:
            return
        self.flush()
        file = self.db.get_file(self._file_id)
        default_name = f"{file['title']}.pdf" if file else "export.pdf"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出为 PDF", default_name, "PDF 文件 (*.pdf)"
        )
        if not path:
            return
        html = render_html(self.editor.toPlainText(), dark=False)
        doc = QTextDocument()
        doc.setHtml(html)
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(path)
        try:
            doc.print_(printer)
        except Exception as exc:  # pragma: no cover
            QMessageBox.warning(self, "导出失败", str(exc))
            return
        QMessageBox.information(self, "导出成功", f"已导出到：\n{path}")

    # ------------------------------------------------------------------ #
    # 辅助
    # ------------------------------------------------------------------ #
    def _set_enabled(self, enabled: bool) -> None:
        self.mode_btn.setEnabled(enabled)
        self.save_btn.setEnabled(enabled)
        self.export_html_btn.setEnabled(enabled)
        self.export_pdf_btn.setEnabled(enabled and _PDF_AVAILABLE)
        self.editor.setEnabled(enabled)

    def _update_status(self) -> None:
        if self._file_id < 0:
            self.status_label.setText("")
        elif self._dirty:
            self.status_label.setText("● 未保存")
        else:
            self.status_label.setText("已保存")
