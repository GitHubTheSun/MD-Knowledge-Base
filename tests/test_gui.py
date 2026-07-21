"""GUI 集成冒烟测试（离屏运行，无需真实显示器）。

运行：
    python tests/test_gui.py
"""

import os
import shutil
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_DATA = os.path.join(os.environ.get("TEMP", "/tmp"), "mdkb_test_gui")
_OUT = os.path.join(os.environ.get("TEMP", "/tmp"), "mdkb_test_out")
os.environ["MDKB_DATA_DIR"] = _DATA
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
shutil.rmtree(_DATA, ignore_errors=True)
shutil.rmtree(_OUT, ignore_errors=True)
os.makedirs(_OUT, exist_ok=True)

from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QColorDialog,
    QFileDialog,
    QInputDialog,
    QMessageBox,
)

from mdkb.config import get_data_dir, get_db_path  # noqa: E402
from mdkb.database import Database  # noqa: E402
from mdkb.file_manager import FileManager  # noqa: E402
from mdkb.main_window import MainWindow  # noqa: E402
from mdkb.seed import seed_if_empty  # noqa: E402

# 离屏环境下自动关闭信息类模态弹窗
mock.patch.object(QMessageBox, "information", return_value=QMessageBox.StandardButton.Ok).start()
mock.patch.object(QMessageBox, "warning", return_value=QMessageBox.StandardButton.Ok).start()
mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes).start()


def main() -> None:
    app = QApplication([])
    fm = FileManager(get_data_dir())
    db = Database(get_db_path(), fm)
    seed_if_empty(db)

    win = MainWindow(db)
    win.show()
    app.processEvents()

    # 顶部语录：默认“好记性不如烂笔头”，可修改并持久化
    assert "好记性不如烂笔头" in win.motto_btn.text()
    with mock.patch.object(QInputDialog, "getText", return_value=("温故而知新", True)):
        win.edit_motto()
    assert "温故而知新" in win.motto_btn.text()
    assert db.get_setting("motto") == "温故而知新"

    cats = db.get_categories()
    assert cats, "示例数据应创建分类"
    first = next(c for c in cats if c["file_count"] > 0)
    win.open_category(first["id"])
    app.processEvents()
    assert win.stack.currentIndex() == 1
    assert win.editor._file_id > 0
    fid = win.editor._file_id

    win.editor.mode_btn.setChecked(True)
    app.processEvents()
    assert win.editor._edit_mode is True
    win.editor.editor.setPlainText("# 集成测试\n\n```python\nprint('ok')\n```\n")
    app.processEvents()
    win.editor.flush()
    assert "集成测试" in db.get_file_content(fid)

    before = win.theme
    win.toggle_theme()
    app.processEvents()
    assert win.theme != before
    assert win.editor._dark == (win.theme == "dark")

    # 自定义背景色：深色背景 -> 暗色渲染，浅色背景 -> 亮色渲染，且持久化
    with mock.patch.object(QColorDialog, "getColor", return_value=QColor("#102040")):
        win.choose_custom_bg()
    assert win.theme == "custom"
    assert db.get_setting("custom_bg") == "#102040"
    assert win.editor._dark is True
    with mock.patch.object(QColorDialog, "getColor", return_value=QColor("#eaf5ff")):
        win.choose_custom_bg()
    assert win.editor._dark is False

    html_path = os.path.join(_OUT, "note.html")
    with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(html_path, "")):
        win.editor.export_html()
    assert os.path.exists(html_path) and os.path.getsize(html_path) > 0

    pdf_path = os.path.join(_OUT, "note.pdf")
    with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(pdf_path, "")):
        win.editor.export_pdf()

    zip_path = os.path.join(_OUT, "cat.zip")
    with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(zip_path, "")):
        win.export_category_zip()
    assert os.path.exists(zip_path)

    with mock.patch.object(QInputDialog, "getText", return_value=("新建测试文件", True)):
        win.file_list.new_file()
    app.processEvents()
    assert "新建测试文件" in [f["title"] for f in db.get_files(first["id"])]

    # 通过“返回上一层”按钮回到分类界面
    assert win.stack.currentIndex() == 1
    win.back_btn.click()
    app.processEvents()
    assert win.stack.currentIndex() == 0

    # Esc 快捷键：进入详情后按 Esc 返回
    win.open_category(first["id"])
    app.processEvents()
    assert win.stack.currentIndex() == 1
    win._on_escape()
    app.processEvents()
    assert win.stack.currentIndex() == 0

    win.close()
    db.close()
    shutil.rmtree(_DATA, ignore_errors=True)
    shutil.rmtree(_OUT, ignore_errors=True)
    print("ALL GUI INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    main()
