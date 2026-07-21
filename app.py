"""MD-Knowledge Base 应用入口。

运行方式：
    python app.py

初始化数据层、加载/创建示例数据，随后启动主窗口。
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from mdkb.config import APP_NAME, get_data_dir, get_db_path
from mdkb.database import Database
from mdkb.file_manager import FileManager
from mdkb.main_window import MainWindow
from mdkb.seed import seed_if_empty


def selftest() -> int:
    """无界面自检：验证 Markdown + 代码高亮渲染可用（尤其用于校验打包产物）。

    通过 ``MD_Manager.exe --selftest`` 运行，成功返回 0，失败返回 1。
    """
    from mdkb.markdown_render import render_html

    sample = "# 标题\n\n```python\nprint('hi')\n```\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
    light = render_html(sample, dark=False)
    dark = render_html(sample, dark=True)
    ok = "<table>" in light and "codehilite" in light and "codehilite" in dark
    return 0 if ok else 1


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("MD-KnowledgeBase")

    # 初始化数据层
    file_manager = FileManager(get_data_dir())
    db = Database(get_db_path(), file_manager)
    seed_if_empty(db)

    window = MainWindow(db)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
