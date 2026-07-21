"""数据层与渲染的冒烟测试（无需 GUI）。

运行：
    python tests/test_core.py
"""

import os
import shutil
import sys

# 允许从项目根目录导入 mdkb 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_DATA = os.path.join(os.environ.get("TEMP", "/tmp"), "mdkb_test_core")
os.environ["MDKB_DATA_DIR"] = _DATA
shutil.rmtree(_DATA, ignore_errors=True)

from mdkb.config import get_data_dir, get_db_path  # noqa: E402
from mdkb.database import Database  # noqa: E402
from mdkb.file_manager import FileManager  # noqa: E402
from mdkb.markdown_render import render_html  # noqa: E402


def main() -> None:
    fm = FileManager(get_data_dir())
    db = Database(get_db_path(), fm)

    cat = db.add_category("技术笔记")
    assert cat["id"] and cat["name"] == "技术笔记"

    f = db.add_file(cat["id"], "Python 入门", "# hello\n")
    content = "# 标题\n\n```python\nprint(1)\n```\n\n| A | B |\n|---|---|\n| 1 | 2 |\n"
    db.update_file_content(f["id"], content)
    assert db.get_file_content(f["id"]) == content

    f2 = db.rename_file(f["id"], "Python 进阶")
    assert f2["title"] == "Python 进阶"
    assert (get_data_dir() / cat["folder"] / f2["filename"]).exists()

    assert db.get_categories()[0]["file_count"] == 1
    assert len(db.get_files(cat["id"], search="Python")) == 1
    assert len(db.get_files(cat["id"], search="zzz")) == 0

    db.set_setting("theme", "dark")
    assert db.get_setting("theme") == "dark"

    html = render_html(content, dark=False)
    assert "<table>" in html and "codehilite" in html
    assert "background-color: #1e1e1e" in render_html(content, dark=True)

    path = db.get_file_path(f["id"])
    db.delete_file(f["id"])
    assert not path.exists()

    folder = get_data_dir() / cat["folder"]
    db.add_file(cat["id"], "temp")
    db.delete_category(cat["id"], delete_files=True)
    assert not folder.exists()
    assert db.get_categories() == []

    db.close()
    shutil.rmtree(_DATA, ignore_errors=True)
    print("ALL CORE TESTS PASSED")


if __name__ == "__main__":
    main()
