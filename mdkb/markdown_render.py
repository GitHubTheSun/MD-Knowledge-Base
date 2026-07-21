"""Agent D —— Markdown 渲染。

使用 ``markdown`` + ``pygments`` 将 Markdown 源码渲染为带样式的 HTML，
支持标题、列表、代码高亮、表格、图片、任务列表等基础语法。

渲染结果内联了配色（``noclasses=True``）与 CSS，
既适配轻量的 ``QTextBrowser`` 预览，也可直接导出为独立 HTML 文件。
"""

from __future__ import annotations

import markdown

# 亮色 / 暗色主题下的正文与代码块配色
_LIGHT = {
    "bg": "#ffffff",
    "fg": "#24292e",
    "muted": "#6a737d",
    "border": "#d0d7de",
    "code_bg": "#f6f8fa",
    "block_bg": "#f6f8fa",
    "link": "#0969da",
    "table_header": "#f6f8fa",
    "table_stripe": "#f6f8fa",
    "pygments": "default",
}

_DARK = {
    "bg": "#1e1e1e",
    "fg": "#d4d4d4",
    "muted": "#9da5b4",
    "border": "#3c3c3c",
    "code_bg": "#2d2d2d",
    "block_bg": "#252526",
    "link": "#4ea1ff",
    "table_header": "#2d2d2d",
    "table_stripe": "#262626",
    "pygments": "monokai",
}


def _css(theme: dict) -> str:
    """生成适配 Qt 富文本引擎的 CSS（尽量使用其支持的子集）。"""
    return f"""
    body {{
        background-color: {theme['bg']};
        color: {theme['fg']};
        font-family: 'Microsoft YaHei', 'Segoe UI', 'PingFang SC', sans-serif;
        font-size: 15px;
        line-height: 160%;
        margin: 16px 20px;
    }}
    h1, h2, h3, h4, h5, h6 {{
        color: {theme['fg']};
        margin-top: 20px;
        margin-bottom: 10px;
        font-weight: bold;
    }}
    h1 {{ font-size: 26px; border-bottom: 1px solid {theme['border']}; padding-bottom: 6px; }}
    h2 {{ font-size: 22px; border-bottom: 1px solid {theme['border']}; padding-bottom: 4px; }}
    h3 {{ font-size: 19px; }}
    h4 {{ font-size: 16px; }}
    a {{ color: {theme['link']}; text-decoration: none; }}
    p {{ margin: 8px 0; }}
    ul, ol {{ margin: 8px 0; }}
    li {{ margin: 4px 0; }}
    code {{
        background-color: {theme['code_bg']};
        color: {theme['fg']};
        font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
        font-size: 13px;
        padding: 2px 4px;
    }}
    pre {{
        background-color: {theme['block_bg']};
        border: 1px solid {theme['border']};
        padding: 10px;
        margin: 10px 0;
        font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
        font-size: 13px;
        white-space: pre-wrap;
    }}
    .codehilite {{
        background-color: {theme['block_bg']};
        border: 1px solid {theme['border']};
        margin: 10px 0;
    }}
    .codehilite pre {{ border: none; margin: 0; }}
    blockquote {{
        color: {theme['muted']};
        border-left: 4px solid {theme['border']};
        margin: 10px 0;
        padding: 4px 12px;
        background-color: {theme['block_bg']};
    }}
    table {{
        border-collapse: collapse;
        margin: 12px 0;
    }}
    th, td {{
        border: 1px solid {theme['border']};
        padding: 6px 12px;
    }}
    th {{
        background-color: {theme['table_header']};
        font-weight: bold;
    }}
    tr:nth-child(even) {{ background-color: {theme['table_stripe']}; }}
    img {{ max-width: 100%; }}
    hr {{ border: none; border-top: 1px solid {theme['border']}; margin: 16px 0; }}
    """


def _build_md(dark: bool) -> markdown.Markdown:
    theme = _DARK if dark else _LIGHT
    return markdown.Markdown(
        extensions=[
            "extra",          # 表格、围栏代码块、属性列表等
            "codehilite",     # 代码高亮（pygments）
            "sane_lists",     # 更符合直觉的列表解析
            "admonition",     # 提示块
            "toc",            # 目录锚点
        ],
        extension_configs={
            "codehilite": {
                "noclasses": True,           # 内联配色，便于 QTextBrowser 显示与导出
                "pygments_style": theme["pygments"],
            }
        },
        output_format="html5",
    )


def render_html(text: str, dark: bool = False, full_document: bool = True) -> str:
    """将 Markdown 文本渲染为 HTML。

    参数
    ----
    text: Markdown 源码。
    dark: 是否使用暗色主题配色。
    full_document: True 返回含 <html>/<style> 的完整文档（用于预览与导出）；
                   False 只返回正文 HTML 片段。
    """
    md = _build_md(dark)
    body = md.convert(text or "")

    if not full_document:
        return body

    theme = _DARK if dark else _LIGHT
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<style>{_css(theme)}</style></head><body>{body}</body></html>"
    )
