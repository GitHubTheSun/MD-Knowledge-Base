"""Agent A —— 数据层（文件读写）。

``FileManager`` 负责所有与磁盘相关的操作：
- 分类文件夹的创建 / 删除；
- Markdown 文件的创建 / 读取 / 写入 / 重命名 / 删除；
- 分类整体导出为 ZIP 备份包。

数据库记录（分类、文件的映射关系）由 :mod:`mdkb.database` 负责，
本模块只处理纯文件系统操作，两者由 ``Database`` 统一协调。
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

from .config import MAX_FILE_SIZE

# Windows / 通用文件名非法字符
_INVALID_CHARS = re.compile(r'[\\/:*?"<>|\r\n\t]')


def sanitize_name(name: str, default: str = "untitled", max_len: int = 100) -> str:
    """将任意字符串转换为安全的文件/文件夹名（保留中文）。"""
    name = (name or "").strip()
    name = _INVALID_CHARS.sub("_", name)
    # Windows 不允许文件名以点或空格结尾
    name = name.rstrip(". ")
    if not name:
        name = default
    return name[:max_len]


class FileManager:
    """负责 Markdown 文件与分类文件夹的磁盘读写。"""

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    # 路径辅助
    # ------------------------------------------------------------------ #
    def category_path(self, folder: str) -> Path:
        return self.data_dir / folder

    def file_path(self, folder: str, filename: str) -> Path:
        return self.data_dir / folder / filename

    # ------------------------------------------------------------------ #
    # 分类文件夹
    # ------------------------------------------------------------------ #
    def create_category_folder(self, name: str) -> str:
        """创建分类文件夹，返回其（相对 data_dir 的）文件夹名，自动避免重名。"""
        base = sanitize_name(name, "category")
        folder = base
        i = 1
        while (self.data_dir / folder).exists():
            i += 1
            folder = f"{base}_{i}"
        (self.data_dir / folder).mkdir(parents=True, exist_ok=True)
        return folder

    def delete_category_folder(self, folder: str) -> None:
        """删除整个分类文件夹（含其中所有 Markdown 文件）。"""
        path = self.data_dir / folder
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)

    # ------------------------------------------------------------------ #
    # Markdown 文件
    # ------------------------------------------------------------------ #
    def create_md_file(self, folder: str, title: str, content: str = "") -> str:
        """在分类文件夹下创建 Markdown 文件，返回文件名，自动避免重名。"""
        folder_path = self.data_dir / folder
        folder_path.mkdir(parents=True, exist_ok=True)

        base = sanitize_name(title, "untitled")
        filename = f"{base}.md"
        i = 1
        while (folder_path / filename).exists():
            i += 1
            filename = f"{base}_{i}.md"

        (folder_path / filename).write_text(content, encoding="utf-8")
        return filename

    def read_md_file(self, folder: str, filename: str) -> str:
        """读取 Markdown 文件内容；超过大小上限则抛出 ValueError。"""
        path = self.data_dir / folder / filename
        if not path.exists():
            return ""
        if path.stat().st_size > MAX_FILE_SIZE:
            raise ValueError("文件超过 10MB 上限，无法打开。")
        return path.read_text(encoding="utf-8")

    def write_md_file(self, folder: str, filename: str, content: str) -> None:
        """写入 Markdown 文件内容；超过大小上限则抛出 ValueError。"""
        if len(content.encode("utf-8")) > MAX_FILE_SIZE:
            raise ValueError("内容超过 10MB 上限，无法保存。")
        path = self.data_dir / folder / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def rename_md_file(self, folder: str, old_filename: str, new_title: str) -> str:
        """按新标题重命名 Markdown 文件，返回新文件名，自动避免重名。"""
        folder_path = self.data_dir / folder
        base = sanitize_name(new_title, "untitled")
        new_filename = f"{base}.md"
        if new_filename == old_filename:
            return old_filename

        i = 1
        while (folder_path / new_filename).exists():
            i += 1
            new_filename = f"{base}_{i}.md"

        old_path = folder_path / old_filename
        new_path = folder_path / new_filename
        if old_path.exists():
            old_path.rename(new_path)
        return new_filename

    def delete_md_file(self, folder: str, filename: str) -> None:
        path = self.data_dir / folder / filename
        if path.exists():
            path.unlink()

    # ------------------------------------------------------------------ #
    # 导出
    # ------------------------------------------------------------------ #
    def export_category_zip(self, folder: str, dest_zip: str) -> str:
        """将某个分类文件夹打包为 ZIP，返回生成的 zip 文件路径。"""
        dest = Path(dest_zip)
        if dest.suffix.lower() == ".zip":
            base_name = str(dest.with_suffix(""))
        else:
            base_name = str(dest)
        src = self.data_dir / folder
        src.mkdir(parents=True, exist_ok=True)
        archive = shutil.make_archive(base_name, "zip", root_dir=str(src))
        return archive

    @staticmethod
    def export_text(dest_path: str, text: str) -> None:
        """将文本内容写入指定文件（用于导出 HTML）。"""
        Path(dest_path).write_text(text, encoding="utf-8")
