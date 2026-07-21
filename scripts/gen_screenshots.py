"""生成 README 使用的界面截图。

为保证中文与 Markdown 渲染正确，使用真实平台渲染，并把窗口移到屏幕外、
设为透明以避免打扰；抓取各界面状态后保存为 PNG。

运行：
    python scripts/gen_screenshots.py
输出目录：docs/images/
"""

import os
import shutil
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

_DATA = os.path.join(os.environ.get("TEMP", "/tmp"), "mdkb_shots_data")
os.environ["MDKB_DATA_DIR"] = _DATA
# 使用真实平台以获得正确的中文字体渲染（避免 offscreen 缺字体）
os.environ.pop("QT_QPA_PLATFORM", None)
shutil.rmtree(_DATA, ignore_errors=True)

from PySide6.QtGui import QFont  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from mdkb.config import get_data_dir, get_db_path  # noqa: E402
from mdkb.database import Database  # noqa: E402
from mdkb.file_manager import FileManager  # noqa: E402
from mdkb.main_window import MainWindow  # noqa: E402
from mdkb.seed import seed_if_empty  # noqa: E402

IMAGES_DIR = os.path.join(_ROOT, "docs", "images")
os.makedirs(IMAGES_DIR, exist_ok=True)


def main() -> None:
    app = QApplication([])
    app.setFont(QFont("Microsoft YaHei", 10))

    fm = FileManager(get_data_dir())
    db = Database(get_db_path(), fm)
    seed_if_empty(db)

    win = MainWindow(db)
    win.resize(1000, 700)
    # 移到屏幕外并透明，尽量不打扰用户
    win.setWindowOpacity(0.0)
    win.move(-4000, -4000)
    win.show()
    for _ in range(10):
        app.processEvents()

    def snap(name: str) -> None:
        for _ in range(12):
            app.processEvents()
        path = os.path.join(IMAGES_DIR, name)
        win.grab().save(path)
        print("saved", path)

    # 1) 启动界面：分类卡片（亮色）
    snap("01_categories_light.png")

    # 打开“技术笔记”并选中语法示例文件
    tech = next(c for c in db.get_categories() if c["name"] == "技术笔记")
    win.open_category(tech["id"])
    target = next(f for f in db.get_files(tech["id"]) if "语法" in f["title"])
    win.file_list.select_file(target["id"])
    snap("02_detail_preview_light.png")

    # 编辑模式（分屏，亮色）
    win.editor.mode_btn.setChecked(True)
    snap("03_editor_split_light.png")

    # 切换暗色主题（保持编辑分屏）
    win.toggle_theme()
    snap("04_editor_split_dark.png")

    # 暗色下的纯预览
    win.editor.mode_btn.setChecked(False)
    snap("05_detail_preview_dark.png")

    # 暗色下返回分类视图
    win.go_home()
    snap("06_categories_dark.png")

    # 自定义背景色（柔和蓝）
    win._custom_bg = "#dbe8ff"
    win.set_theme("custom")
    snap("07_categories_custom.png")
    win.open_category(tech["id"])
    win.file_list.select_file(target["id"])
    snap("08_detail_custom.png")

    db.close()
    shutil.rmtree(_DATA, ignore_errors=True)
    print("DONE")


if __name__ == "__main__":
    main()
