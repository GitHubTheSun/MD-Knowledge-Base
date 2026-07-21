"""Agent B —— 主窗口（View - Main）。

负责整体导航与各视图的组装、事件串联：
- 页 0：分类网格视图（启动界面）；
- 页 1：分类详情（左侧文件列表 25% + 右侧编辑/预览 75%）。

协作流程：
    分类视图打开分类  -> 文件列表加载该分类文件 -> 选中文件通知编辑器加载
    编辑器保存内容    -> 回调数据层更新接口
    顶部工具栏        -> 外观（亮色/暗色/自定义背景色）；详情页顶部 -> 返回上一层（Esc）/ 分类导出为 ZIP
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QColorDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from .category_widget import CategoryView
from .config import APP_NAME, DEFAULT_MOTTO, DEFAULT_WINDOW_SIZE
from .database import Database
from .editor_widget import EditorWidget
from .file_list_widget import FileListWidget
from .theme import CUSTOM, DARK, LIGHT, build_stylesheet, get_palette


class MainWindow(QMainWindow):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.theme = db.get_setting("theme", LIGHT) or LIGHT
        self._custom_bg = db.get_setting("custom_bg", "#eef3fb") or "#eef3fb"
        self.current_category_id: int | None = None

        self.setWindowTitle(APP_NAME)
        self.resize(*DEFAULT_WINDOW_SIZE)
        self.setMinimumSize(760, 520)

        self._build_toolbar()
        self._build_pages()
        self.apply_theme(initial=True)

        # Esc 从分类详情返回分类界面
        self._esc_shortcut = QShortcut(QKeySequence("Esc"), self)
        self._esc_shortcut.activated.connect(self._on_escape)

    # ------------------------------------------------------------------ #
    # 构建
    # ------------------------------------------------------------------ #
    def _build_toolbar(self) -> None:
        toolbar = QToolBar()
        toolbar.setMovable(False)
        toolbar.setFloatable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, toolbar)

        # 顶部语录（点击可修改，默认“好记性不如烂笔头”）
        self.motto_btn = QPushButton()
        self.motto_btn.setObjectName("MottoButton")
        self.motto_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.motto_btn.setToolTip("点击修改这句话")
        self.motto_btn.clicked.connect(self.edit_motto)
        toolbar.addWidget(self.motto_btn)

        spacer = QWidget()
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        )
        toolbar.addWidget(spacer)

        self.theme_btn = QPushButton("🎨 外观")
        self.theme_btn.setObjectName("ToolButton")
        theme_menu = QMenu(self)
        self._act_light = theme_menu.addAction("☀ 亮色模式")
        self._act_dark = theme_menu.addAction("🌙 暗色模式")
        theme_menu.addSeparator()
        self._act_custom = theme_menu.addAction("🎨 自定义背景色…")
        for act in (self._act_light, self._act_dark, self._act_custom):
            act.setCheckable(True)
        self._act_light.triggered.connect(lambda: self.set_theme(LIGHT))
        self._act_dark.triggered.connect(lambda: self.set_theme(DARK))
        self._act_custom.triggered.connect(self.choose_custom_bg)
        self.theme_btn.setMenu(theme_menu)
        toolbar.addWidget(self.theme_btn)

        self._refresh_motto()

    def _build_pages(self) -> None:
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # 页 0：分类视图
        self.category_view = CategoryView(self.db, self._current_palette())
        self.category_view.category_opened.connect(self.open_category)
        self.stack.addWidget(self.category_view)

        # 页 1：分类详情
        self.stack.addWidget(self._build_detail_page())

    def _build_detail_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(10)

        subheader = QHBoxLayout()
        self.back_btn = QPushButton("← 返回上一层")
        self.back_btn.setObjectName("BackButton")
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_btn.setToolTip("返回分类界面（快捷键 Esc）")
        self.back_btn.clicked.connect(self.go_home)
        subheader.addWidget(self.back_btn)

        self.detail_title = QLabel("")
        self.detail_title.setObjectName("TitleLabel")
        subheader.addWidget(self.detail_title)
        subheader.addStretch(1)

        self.export_zip_btn = QPushButton("导出分类为 ZIP")
        self.export_zip_btn.setObjectName("ToolButton")
        self.export_zip_btn.clicked.connect(self.export_category_zip)
        subheader.addWidget(self.export_zip_btn)
        layout.addLayout(subheader)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        self.file_list = FileListWidget(self.db)
        self.editor = EditorWidget(self.db, dark=self._current_palette()["is_dark"])

        self.file_list.file_selected.connect(self.editor.load_file)
        self.file_list.save_requested.connect(self.editor.flush)

        splitter.addWidget(self.file_list)
        splitter.addWidget(self.editor)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([250, 750])  # 左 25% / 右 75%
        self._detail_splitter = splitter
        layout.addWidget(splitter, 1)
        return page

    # ------------------------------------------------------------------ #
    # 导航
    # ------------------------------------------------------------------ #
    def open_category(self, category_id: int) -> None:
        category = self.db.get_category(category_id)
        if not category:
            return
        self.current_category_id = category_id
        self.detail_title.setText(category["name"])
        self.file_list.set_category(category_id)
        self.stack.setCurrentIndex(1)

    def go_home(self) -> None:
        self.editor.flush()
        self.category_view.refresh()
        self.stack.setCurrentIndex(0)
        self.current_category_id = None

    def _on_escape(self) -> None:
        # 在分类详情页按 Esc 返回分类界面
        if self.stack.currentIndex() == 1:
            self.go_home()

    # ------------------------------------------------------------------ #
    # 主题
    # ------------------------------------------------------------------ #
    def _current_palette(self) -> dict:
        return get_palette(self.theme, self._custom_bg)

    def set_theme(self, theme: str) -> None:
        self.theme = theme
        self.db.set_setting("theme", theme)
        self.apply_theme()

    def toggle_theme(self) -> None:
        # 在亮色 / 暗色之间快速切换（自定义模式下切回亮色）
        self.set_theme(DARK if self.theme == LIGHT else LIGHT)

    def choose_custom_bg(self) -> None:
        color = QColorDialog.getColor(
            QColor(self._custom_bg), self, "选择背景颜色"
        )
        if not color.isValid():
            return
        self._custom_bg = color.name()
        self.db.set_setting("custom_bg", self._custom_bg)
        self.set_theme(CUSTOM)

    def apply_theme(self, initial: bool = False) -> None:
        pal = self._current_palette()
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(pal))
        self._act_light.setChecked(self.theme == LIGHT)
        self._act_dark.setChecked(self.theme == DARK)
        self._act_custom.setChecked(self.theme == CUSTOM)
        if not initial:
            self.category_view.apply_theme(pal)
            self.editor.apply_theme(pal["is_dark"])

    # ------------------------------------------------------------------ #
    # 语录
    # ------------------------------------------------------------------ #
    def _refresh_motto(self) -> None:
        motto = self.db.get_setting("motto", DEFAULT_MOTTO) or DEFAULT_MOTTO
        self.motto_btn.setText(f"“{motto}”")

    def edit_motto(self) -> None:
        current = self.db.get_setting("motto", DEFAULT_MOTTO) or DEFAULT_MOTTO
        text, ok = QInputDialog.getText(
            self, "修改语录", "请输入要显示的语录（留空恢复默认）：", text=current
        )
        if not ok:
            return
        self.db.set_setting("motto", text.strip() or DEFAULT_MOTTO)
        self._refresh_motto()

    # ------------------------------------------------------------------ #
    # 导出
    # ------------------------------------------------------------------ #
    def export_category_zip(self) -> None:
        if self.current_category_id is None:
            return
        category = self.db.get_category(self.current_category_id)
        if not category:
            return
        default_name = f"{category['name']}.zip"
        path, _ = QFileDialog.getSaveFileName(
            self, "导出分类为 ZIP", default_name, "ZIP 压缩包 (*.zip)"
        )
        if not path:
            return
        self.editor.flush()
        try:
            archive = self.db.fm.export_category_zip(category["folder"], path)
        except OSError as exc:
            QMessageBox.warning(self, "导出失败", str(exc))
            return
        QMessageBox.information(self, "导出成功", f"已导出到：\n{archive}")

    # ------------------------------------------------------------------ #
    # 关闭
    # ------------------------------------------------------------------ #
    def closeEvent(self, event) -> None:  # noqa: N802
        try:
            self.editor.flush()
        finally:
            self.db.close()
        super().closeEvent(event)
