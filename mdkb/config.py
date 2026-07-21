"""应用配置与路径管理。

集中管理数据目录、数据库路径以及全局常量。
兼容源码运行与 PyInstaller 打包（--onefile）两种模式。
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "MD-Knowledge Base"
APP_ID = "MD-KnowledgeBase"

# 单篇 Markdown 文件最大支持 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# 实时预览防抖延迟（毫秒）
PREVIEW_DEBOUNCE_MS = 300

# 主窗口初始尺寸
DEFAULT_WINDOW_SIZE = (1000, 700)

# 顶部工具栏默认语录（可在界面中点击修改）
DEFAULT_MOTTO = "好记性不如烂笔头"


def is_frozen() -> bool:
    """是否运行在 PyInstaller 打包环境中。"""
    return bool(getattr(sys, "frozen", False))


def get_base_dir() -> Path:
    """返回程序运行的基础目录。"""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_data_dir() -> Path:
    """返回数据目录（Markdown 文件与数据库所在位置）。

    优先级：
    1. 环境变量 ``MDKB_DATA_DIR``（便于自定义或测试）；
    2. 打包运行时：用户主目录下的 ``MD-KnowledgeBase`` 文件夹（可写、稳定）；
    3. 源码运行时：项目根目录下的 ``data`` 文件夹（便于开发）。
    """
    env = os.environ.get("MDKB_DATA_DIR")
    if env:
        data_dir = Path(env).expanduser()
    elif is_frozen():
        data_dir = Path.home() / APP_ID
    else:
        data_dir = get_base_dir() / "data"

    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def get_db_path() -> Path:
    """返回 SQLite 数据库文件路径。"""
    return get_data_dir() / "mdkb.db"
