"""Agent B —— 主界面之分类视图（View - Category）。

启动界面的大卡片网格布局：
- 每个卡片代表一个大分类，显示名称、文件夹图标与文件数量角标；
- 支持新建分类（顶部按钮或末尾的“+”卡片）；
- 支持右键菜单重命名 / 删除分类（删除时可选是否同时删除磁盘文件）。
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .database import Database
from .flow_layout import FlowLayout

CARD_WIDTH = 190
CARD_HEIGHT = 150


class CategoryCard(QFrame):
    """单个分类卡片。"""

    clicked = Signal(int)
    rename_requested = Signal(int)
    delete_requested = Signal(int)

    def __init__(self, category: dict, pal: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self.category_id = int(category["id"])
        self._pal = pal
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("CategoryCard")
        self._build(category)
        self._apply_style()

    def _build(self, category: dict) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 16, 14, 14)
        layout.setSpacing(6)

        top = QHBoxLayout()
        icon = QLabel("\U0001F4C1")  # 📁
        icon.setStyleSheet("font-size: 40px; background: transparent;")
        top.addWidget(icon, 0, Qt.AlignmentFlag.AlignLeft)
        top.addStretch(1)

        count = category.get("file_count", 0)
        badge = QLabel(str(count))
        badge.setObjectName("CountBadge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setFixedHeight(22)
        badge.setMinimumWidth(22)
        top.addWidget(badge, 0, Qt.AlignmentFlag.AlignTop)
        layout.addLayout(top)

        layout.addStretch(1)

        name = QLabel(category["name"])
        name.setWordWrap(True)
        name.setStyleSheet("font-size: 15px; font-weight: bold; background: transparent;")
        layout.addWidget(name)

        sub = QLabel(f"{count} 篇文档")
        sub.setStyleSheet(
            f"color: {self._pal['text_muted']}; font-size: 12px; background: transparent;"
        )
        layout.addWidget(sub)

    def _apply_style(self) -> None:
        p = self._pal
        self.setStyleSheet(
            f"""
            QFrame#CategoryCard {{
                background-color: {p['card']};
                border: 1px solid {p['border']};
                border-radius: 12px;
            }}
            QFrame#CategoryCard:hover {{
                background-color: {p['card_hover']};
                border: 1px solid {p['accent']};
            }}
            QLabel#CountBadge {{
                background-color: {p['badge_bg']};
                color: {p['badge_fg']};
                border-radius: 11px;
                padding: 0 6px;
                font-size: 12px;
                font-weight: bold;
            }}
            """
        )

    # -- 交互 ----------------------------------------------------------- #
    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.clicked.emit(self.category_id)
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event) -> None:  # noqa: N802
        menu = QMenu(self)
        act_open = menu.addAction("打开")
        act_rename = menu.addAction("重命名")
        menu.addSeparator()
        act_delete = menu.addAction("删除")
        chosen = menu.exec(event.globalPos())
        if chosen == act_open:
            self.clicked.emit(self.category_id)
        elif chosen == act_rename:
            self.rename_requested.emit(self.category_id)
        elif chosen == act_delete:
            self.delete_requested.emit(self.category_id)


class AddCard(QFrame):
    """末尾的“新建分类”虚线卡片。"""

    clicked = Signal()

    def __init__(self, pal: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self._pal = pal
        self.setFixedSize(CARD_WIDTH, CARD_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("AddCard")

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        plus = QLabel("+")
        plus.setAlignment(Qt.AlignmentFlag.AlignCenter)
        plus.setStyleSheet(
            f"font-size: 40px; color: {pal['text_muted']}; background: transparent;"
        )
        text = QLabel("新建分类")
        text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        text.setStyleSheet(
            f"color: {pal['text_muted']}; background: transparent;"
        )
        layout.addWidget(plus)
        layout.addWidget(text)

        self.setStyleSheet(
            f"""
            QFrame#AddCard {{
                background-color: transparent;
                border: 2px dashed {pal['border']};
                border-radius: 12px;
            }}
            QFrame#AddCard:hover {{ border: 2px dashed {pal['accent']}; }}
            """
        )

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class CategoryView(QWidget):
    """分类网格视图（启动界面）。"""

    category_opened = Signal(int)

    def __init__(self, db: Database, pal: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self._pal = pal
        self._build()
        self.refresh()

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(16)

        # 顶部标题栏
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("我的知识库")
        title.setObjectName("TitleLabel")
        subtitle = QLabel("选择一个分类开始，或新建分类")
        subtitle.setObjectName("SubtitleLabel")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)

        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索分类…")
        self.search.setFixedWidth(200)
        self.search.textChanged.connect(self.refresh)
        header.addWidget(self.search)

        add_btn = QPushButton("＋ 新建分类")
        add_btn.setObjectName("AccentButton")
        add_btn.clicked.connect(self.add_category)
        header.addWidget(add_btn)
        root.addLayout(header)

        # 卡片滚动区
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.flow = FlowLayout(self.container, margin=4, spacing=14)
        self.container.setLayout(self.flow)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)

        self.empty_label = QLabel("还没有任何分类，点击右上角“新建分类”开始吧！")
        self.empty_label.setObjectName("SubtitleLabel")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.hide()
        root.addWidget(self.empty_label)

    # -- 主题 ----------------------------------------------------------- #
    def apply_theme(self, pal: dict) -> None:
        self._pal = pal
        self.refresh()

    # -- 刷新 ----------------------------------------------------------- #
    def refresh(self) -> None:
        # 清空现有卡片：立即从容器分离（setParent(None)），避免 deleteLater
        # 异步删除时旧卡片仍残留在容器中，与新卡片重叠（返回分类后错位的根因）
        while self.flow.count():
            item = self.flow.takeAt(0)
            w = item.widget() if item else None
            if w is not None:
                w.setParent(None)
                w.deleteLater()

        keyword = self.search.text().strip().lower() if hasattr(self, "search") else ""
        categories = self.db.get_categories()
        if keyword:
            categories = [c for c in categories if keyword in c["name"].lower()]

        for cat in categories:
            card = CategoryCard(cat, self._pal)
            card.clicked.connect(self.category_opened.emit)
            card.rename_requested.connect(self.rename_category)
            card.delete_requested.connect(self.delete_category)
            self.flow.addWidget(card)

        add_card = AddCard(self._pal)
        add_card.clicked.connect(self.add_category)
        self.flow.addWidget(add_card)

        self.empty_label.setVisible(not categories and not keyword)

    # -- 增删改 --------------------------------------------------------- #
    def add_category(self) -> None:
        name, ok = QInputDialog.getText(self, "新建分类", "请输入分类名称：")
        if not ok:
            return
        try:
            self.db.add_category(name.strip())
        except ValueError as exc:
            QMessageBox.warning(self, "无法创建", str(exc))
            return
        self.refresh()

    def rename_category(self, category_id: int) -> None:
        category = self.db.get_category(category_id)
        if not category:
            return
        name, ok = QInputDialog.getText(
            self, "重命名分类", "请输入新的分类名称：", text=category["name"]
        )
        if not ok:
            return
        try:
            self.db.rename_category(category_id, name.strip())
        except ValueError as exc:
            QMessageBox.warning(self, "无法重命名", str(exc))
            return
        self.refresh()

    def delete_category(self, category_id: int) -> None:
        category = self.db.get_category(category_id)
        if not category:
            return
        box = QMessageBox(self)
        box.setWindowTitle("删除分类")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText(f"确定要删除分类“{category['name']}”吗？")
        checkbox = QCheckBox("同时删除该分类下的所有 Markdown 文件")
        checkbox.setChecked(True)
        box.setCheckBox(checkbox)
        box.setStandardButtons(
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        box.setDefaultButton(QMessageBox.StandardButton.No)
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        self.db.delete_category(category_id, delete_files=checkbox.isChecked())
        self.refresh()
