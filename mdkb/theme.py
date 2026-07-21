"""应用主题管理（亮色 / 暗色 / 自定义背景色）。

提供整个 Qt 界面的 QSS 样式表，实现现代、简洁的外观，并支持一键切换；
自定义背景色模式会根据所选颜色的明暗自动搭配文字、卡片等配色以保证可读性。
"""

from __future__ import annotations

from PySide6.QtGui import QColor

LIGHT = "light"
DARK = "dark"
CUSTOM = "custom"

# 各主题的关键配色，供组件（如卡片、编辑器）复用
PALETTES = {
    LIGHT: {
        "is_dark": False,
        "window": "#f4f5f7",
        "surface": "#ffffff",
        "surface_alt": "#eef0f3",
        "border": "#d7dbe0",
        "text": "#1f2328",
        "text_muted": "#6a737d",
        "accent": "#2f6feb",
        "accent_hover": "#1f5fd6",
        "card": "#ffffff",
        "card_hover": "#eaf1ff",
        "badge_bg": "#2f6feb",
        "badge_fg": "#ffffff",
        "editor_bg": "#ffffff",
        "editor_fg": "#1f2328",
    },
    DARK: {
        "is_dark": True,
        "window": "#1b1d23",
        "surface": "#22252b",
        "surface_alt": "#2a2e36",
        "border": "#3a3f48",
        "text": "#e6e6e6",
        "text_muted": "#9aa1ab",
        "accent": "#4ea1ff",
        "accent_hover": "#6cb2ff",
        "card": "#272b32",
        "card_hover": "#30363f",
        "badge_bg": "#4ea1ff",
        "badge_fg": "#12151a",
        "editor_bg": "#1e1e1e",
        "editor_fg": "#d4d4d4",
    },
}


def _shift(color: QColor, dl: int) -> str:
    """按 HSL 明度偏移颜色并返回十六进制字符串。"""
    h, s, lightness, a = color.getHsl()
    lightness = max(0, min(255, lightness + dl))
    return QColor.fromHsl(h, s, lightness, a).name()


def build_custom_palette(bg_hex: str) -> dict:
    """根据自定义背景色推导出完整配色（文字 / 卡片 / 边框等自动适配明暗）。"""
    bg = QColor(bg_hex)
    if not bg.isValid():
        bg = QColor("#eef3fb")
    luminance = 0.299 * bg.red() + 0.587 * bg.green() + 0.114 * bg.blue()

    if luminance < 140:  # 深色背景
        return {
            "is_dark": True,
            "window": bg.name(),
            "surface": _shift(bg, 16),
            "surface_alt": _shift(bg, 28),
            "border": _shift(bg, 44),
            "text": "#f2f3f5",
            "text_muted": "#b6bcc6",
            "accent": "#4ea1ff",
            "accent_hover": "#6cb2ff",
            "card": _shift(bg, 20),
            "card_hover": _shift(bg, 34),
            "badge_bg": "#4ea1ff",
            "badge_fg": "#12151a",
            "editor_bg": _shift(bg, 8),
            "editor_fg": "#e6e6e6",
        }
    # 浅色背景
    return {
        "is_dark": False,
        "window": bg.name(),
        "surface": _shift(bg, 34),
        "surface_alt": _shift(bg, 20),
        "border": _shift(bg, -28),
        "text": "#1f2328",
        "text_muted": "#5b6570",
        "accent": "#2f6feb",
        "accent_hover": "#1f5fd6",
        "card": _shift(bg, 40),
        "card_hover": _shift(bg, 14),
        "badge_bg": "#2f6feb",
        "badge_fg": "#ffffff",
        "editor_bg": _shift(bg, 44),
        "editor_fg": "#1f2328",
    }


def get_palette(theme: str, custom_bg: str | None = None) -> dict:
    """按主题名返回配色；custom 主题依据 custom_bg 动态生成。"""
    if theme == CUSTOM and custom_bg:
        return build_custom_palette(custom_bg)
    return PALETTES.get(theme, PALETTES[LIGHT])


def build_stylesheet(pal: dict) -> str:
    """返回整个应用的 QSS 样式表（接收配色字典）。"""
    p = pal
    return f"""
    QWidget {{
        background-color: {p['window']};
        color: {p['text']};
        font-family: 'Microsoft YaHei', 'Segoe UI', sans-serif;
        font-size: 14px;
    }}
    QMainWindow, QDialog {{ background-color: {p['window']}; }}

    QToolBar {{
        background-color: {p['surface']};
        border: none;
        border-bottom: 1px solid {p['border']};
        padding: 6px;
        spacing: 6px;
    }}

    QLabel#TitleLabel {{ font-size: 20px; font-weight: bold; }}
    QLabel#SubtitleLabel {{ color: {p['text_muted']}; }}

    QPushButton {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 6px;
        padding: 6px 14px;
        color: {p['text']};
    }}
    QPushButton:hover {{ background-color: {p['surface_alt']}; }}
    QPushButton:pressed {{ background-color: {p['border']}; }}

    QPushButton#AccentButton {{
        background-color: {p['accent']};
        color: #ffffff;
        border: none;
        font-weight: bold;
    }}
    QPushButton#AccentButton:hover {{ background-color: {p['accent_hover']}; }}

    QPushButton#BackButton {{
        background-color: {p['accent']};
        color: #ffffff;
        border: none;
        border-radius: 6px;
        padding: 6px 16px;
        font-weight: bold;
    }}
    QPushButton#BackButton:hover {{ background-color: {p['accent_hover']}; }}

    QPushButton#ToolButton {{
        border: none;
        border-radius: 6px;
        padding: 6px 10px;
        background-color: transparent;
    }}
    QPushButton#ToolButton:hover {{ background-color: {p['surface_alt']}; }}
    QPushButton#ToolButton:checked {{
        background-color: {p['accent']};
        color: #ffffff;
    }}

    QPushButton#MottoButton {{
        background-color: transparent;
        border: none;
        color: {p['text_muted']};
        font-style: italic;
        font-size: 15px;
        padding: 4px 10px;
    }}
    QPushButton#MottoButton:hover {{
        color: {p['accent']};
        background-color: {p['surface_alt']};
        border-radius: 6px;
    }}

    QLineEdit {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 6px;
        padding: 6px 10px;
        selection-background-color: {p['accent']};
    }}
    QLineEdit:focus {{ border: 1px solid {p['accent']}; }}

    QListWidget {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        padding: 4px;
        outline: none;
    }}
    QListWidget::item {{
        padding: 8px 10px;
        border-radius: 6px;
    }}
    QListWidget::item:hover {{ background-color: {p['surface_alt']}; }}
    QListWidget::item:selected {{
        background-color: {p['accent']};
        color: #ffffff;
    }}

    QPlainTextEdit, QTextBrowser {{
        background-color: {p['editor_bg']};
        color: {p['editor_fg']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        selection-background-color: {p['accent']};
    }}

    QScrollArea {{ border: none; background-color: transparent; }}

    QSplitter::handle {{ background-color: {p['border']}; }}
    QSplitter::handle:horizontal {{ width: 3px; }}
    QSplitter::handle:vertical {{ height: 3px; }}

    QMenu {{
        background-color: {p['surface']};
        border: 1px solid {p['border']};
        padding: 4px;
    }}
    QMenu::item {{ padding: 6px 24px; border-radius: 4px; }}
    QMenu::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}

    QScrollBar:vertical {{
        background: transparent; width: 10px; margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p['border']}; border-radius: 5px; min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {p['text_muted']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: transparent; height: 10px; margin: 2px;
    }}
    QScrollBar::handle:horizontal {{
        background: {p['border']}; border-radius: 5px; min-width: 24px;
    }}
    QScrollBar::handle:horizontal:hover {{ background: {p['text_muted']}; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    """
