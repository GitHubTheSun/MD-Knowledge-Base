"""Agent C —— 资源管理与 Markdown 列表（View - FileList）。

左侧栏组件：
- 顶部搜索框与排序方式；
- 中部 Markdown 文件列表；
- 底部（工具栏）新建 / 重命名 / 删除按钮。

选中文件时通过 ``file_selected`` 信号通知编辑器加载内容；
在执行新建 / 重命名 / 删除前，通过 ``save_requested`` 通知编辑器先保存当前内容。
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .database import Database

_SORT_OPTIONS = [
    ("按名称", "title"),
    ("按修改时间", "updated"),
    ("按创建时间", "created"),
]


class FileListWidget(QWidget):
    """分类下的 Markdown 文件列表。"""

    file_selected = Signal(int)   # 选中文件 id，-1 表示无选中
    save_requested = Signal()     # 请求编辑器先保存当前内容

    def __init__(self, db: Database, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self.category_id: int | None = None
        self._current_id: int = -1
        self._build()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        header = QHBoxLayout()
        self.title_label = QLabel("文件")
        self.title_label.setStyleSheet("font-weight: bold;")
        header.addWidget(self.title_label)
        header.addStretch(1)
        root.addLayout(header)

        # 搜索框
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索文件…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(lambda: self.reload())
        root.addWidget(self.search)

        # 排序
        sort_row = QHBoxLayout()
        sort_row.addWidget(QLabel("排序"))
        self.sort_combo = QComboBox()
        for label, _ in _SORT_OPTIONS:
            self.sort_combo.addItem(label)
        self.sort_combo.currentIndexChanged.connect(lambda: self.reload())
        sort_row.addWidget(self.sort_combo, 1)
        root.addLayout(sort_row)

        # 列表
        self.list = QListWidget()
        self.list.currentItemChanged.connect(self._on_current_changed)
        self.list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._on_context_menu)
        self.list.itemDoubleClicked.connect(lambda _: self.rename_file())
        root.addWidget(self.list, 1)

        # 工具栏
        toolbar = QHBoxLayout()
        self.new_btn = QPushButton("＋ 新建")
        self.new_btn.setObjectName("AccentButton")
        self.new_btn.clicked.connect(self.new_file)
        self.rename_btn = QPushButton("重命名")
        self.rename_btn.clicked.connect(self.rename_file)
        self.delete_btn = QPushButton("删除")
        self.delete_btn.clicked.connect(self.delete_file)
        toolbar.addWidget(self.new_btn)
        toolbar.addWidget(self.rename_btn)
        toolbar.addWidget(self.delete_btn)
        root.addLayout(toolbar)

    # ------------------------------------------------------------------ #
    # 对外接口
    # ------------------------------------------------------------------ #
    def set_category(self, category_id: int) -> None:
        """切换到指定分类并加载其文件列表，自动选中第一个文件。"""
        self.category_id = category_id
        category = self.db.get_category(category_id)
        self.title_label.setText(category["name"] if category else "文件")
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self.reload(select_first=True)

    def current_file_id(self) -> int:
        return self._current_id

    def _sort_key(self) -> str:
        return _SORT_OPTIONS[self.sort_combo.currentIndex()][1]

    def reload(self, select_first: bool = False) -> None:
        """重新加载列表，尽量保持当前选中项。"""
        if self.category_id is None:
            return
        keep_id = self._current_id
        files = self.db.get_files(
            self.category_id, search=self.search.text().strip(), sort_by=self._sort_key()
        )

        self.list.blockSignals(True)
        self.list.clear()
        target_row = -1
        for row, f in enumerate(files):
            item = QListWidgetItem(f["title"])
            item.setData(Qt.ItemDataRole.UserRole, f["id"])
            item.setToolTip(f"更新于 {f['updated_at']}")
            self.list.addItem(item)
            if f["id"] == keep_id:
                target_row = row

        if select_first and files:
            target_row = 0
        if target_row >= 0:
            self.list.setCurrentRow(target_row)
        self.list.blockSignals(False)

        # 同步当前选中态
        if target_row >= 0:
            new_id = self.list.item(target_row).data(Qt.ItemDataRole.UserRole)
            if new_id != self._current_id or select_first:
                self._current_id = new_id
                self.file_selected.emit(new_id)
        elif not files:
            self._current_id = -1
            self.file_selected.emit(-1)

        self._update_buttons()

    def select_file(self, file_id: int) -> None:
        for row in range(self.list.count()):
            if self.list.item(row).data(Qt.ItemDataRole.UserRole) == file_id:
                self.list.setCurrentRow(row)
                return

    # ------------------------------------------------------------------ #
    # 事件
    # ------------------------------------------------------------------ #
    def _on_current_changed(self, current, _previous) -> None:
        if current is None:
            return
        file_id = current.data(Qt.ItemDataRole.UserRole)
        if file_id != self._current_id:
            self._current_id = file_id
            self.file_selected.emit(file_id)
        self._update_buttons()

    def _on_context_menu(self, pos) -> None:
        item = self.list.itemAt(pos)
        menu = QMenu(self)
        act_new = menu.addAction("新建文件")
        act_rename = menu.addAction("重命名")
        act_delete = menu.addAction("删除")
        act_rename.setEnabled(item is not None)
        act_delete.setEnabled(item is not None)
        chosen = menu.exec(self.list.mapToGlobal(pos))
        if chosen == act_new:
            self.new_file()
        elif chosen == act_rename:
            self.rename_file()
        elif chosen == act_delete:
            self.delete_file()

    def _update_buttons(self) -> None:
        has_sel = self.list.currentItem() is not None
        self.rename_btn.setEnabled(has_sel)
        self.delete_btn.setEnabled(has_sel)

    # ------------------------------------------------------------------ #
    # 增删改
    # ------------------------------------------------------------------ #
    def new_file(self) -> None:
        if self.category_id is None:
            return
        self.save_requested.emit()
        title, ok = QInputDialog.getText(self, "新建 Markdown 文件", "请输入文件标题：")
        if not ok or not title.strip():
            return
        try:
            created = self.db.add_file(self.category_id, title.strip())
        except ValueError as exc:
            QMessageBox.warning(self, "无法创建", str(exc))
            return
        self.reload()
        self.select_file(created["id"])

    def rename_file(self) -> None:
        item = self.list.currentItem()
        if item is None:
            return
        file_id = item.data(Qt.ItemDataRole.UserRole)
        file = self.db.get_file(file_id)
        if not file:
            return
        self.save_requested.emit()
        title, ok = QInputDialog.getText(
            self, "重命名文件", "请输入新的标题：", text=file["title"]
        )
        if not ok or not title.strip():
            return
        try:
            self.db.rename_file(file_id, title.strip())
        except ValueError as exc:
            QMessageBox.warning(self, "无法重命名", str(exc))
            return
        self.reload()

    def delete_file(self) -> None:
        item = self.list.currentItem()
        if item is None:
            return
        file_id = item.data(Qt.ItemDataRole.UserRole)
        file = self.db.get_file(file_id)
        if not file:
            return
        confirm = QMessageBox.question(
            self,
            "删除文件",
            f"确定要删除文件“{file['title']}”吗？此操作不可恢复。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return
        self.save_requested.emit()
        # 若删除的是当前文件，先把当前 id 置空，确保后续能正确发信号
        if file_id == self._current_id:
            self._current_id = -1
        self.db.delete_file(file_id)
        self.reload()
