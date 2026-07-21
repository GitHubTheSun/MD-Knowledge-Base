"""Agent A —— 数据层（SQLite）。

``Database`` 提供整个应用统一的数据访问接口，内部协调：
- SQLite 中的分类 / 文件映射关系（元数据）；
- 磁盘上的实际 Markdown 文件（通过 :class:`~mdkb.file_manager.FileManager`）。

对外主要接口：
    分类：get_categories / get_category / add_category / rename_category / delete_category
    文件：get_files / get_file / add_file / rename_file / delete_file
    内容：get_file_content / update_file_content
    设置：get_setting / set_setting
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .file_manager import FileManager


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Database:
    """应用统一数据访问层（SQLite + 文件系统协调）。"""

    def __init__(self, db_path: Path | str, file_manager: FileManager):
        self.db_path = str(db_path)
        self.fm = file_manager
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._create_tables()

    # ------------------------------------------------------------------ #
    # 初始化
    # ------------------------------------------------------------------ #
    def _create_tables(self) -> None:
        """自动创建数据表（若不存在）。"""
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS categories (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT NOT NULL UNIQUE,
                folder     TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS files (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL,
                title       TEXT NOT NULL,
                filename    TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                updated_at  TEXT NOT NULL,
                FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
                UNIQUE (category_id, filename)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        try:
            self.conn.close()
        except Exception:
            pass

    # ------------------------------------------------------------------ #
    # 分类
    # ------------------------------------------------------------------ #
    def get_categories(self) -> list[dict[str, Any]]:
        """返回所有分类，附带文件数量（用于卡片角标）。"""
        rows = self.conn.execute(
            """
            SELECT c.id, c.name, c.folder, c.created_at,
                   (SELECT COUNT(*) FROM files f WHERE f.category_id = c.id) AS file_count
            FROM categories c
            ORDER BY c.name COLLATE NOCASE ASC
            """
        ).fetchall()
        return [dict(r) for r in rows]

    def get_category(self, category_id: int) -> Optional[dict[str, Any]]:
        row = self.conn.execute(
            "SELECT * FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        return dict(row) if row else None

    def add_category(self, name: str) -> dict[str, Any]:
        """新建分类（同时创建磁盘文件夹）。名称重复时抛出 ValueError。"""
        name = (name or "").strip()
        if not name:
            raise ValueError("分类名称不能为空。")

        exists = self.conn.execute(
            "SELECT 1 FROM categories WHERE name = ?", (name,)
        ).fetchone()
        if exists:
            raise ValueError(f"分类“{name}”已存在。")

        folder = self.fm.create_category_folder(name)
        try:
            cur = self.conn.execute(
                "INSERT INTO categories (name, folder, created_at) VALUES (?, ?, ?)",
                (name, folder, _now()),
            )
            self.conn.commit()
        except Exception:
            # 回滚磁盘操作，保持一致性
            self.fm.delete_category_folder(folder)
            raise
        return self.get_category(cur.lastrowid)  # type: ignore[arg-type]

    def rename_category(self, category_id: int, new_name: str) -> None:
        """重命名分类（仅更新显示名称，磁盘文件夹保持不变）。"""
        new_name = (new_name or "").strip()
        if not new_name:
            raise ValueError("分类名称不能为空。")
        dup = self.conn.execute(
            "SELECT 1 FROM categories WHERE name = ? AND id != ?",
            (new_name, category_id),
        ).fetchone()
        if dup:
            raise ValueError(f"分类“{new_name}”已存在。")
        self.conn.execute(
            "UPDATE categories SET name = ? WHERE id = ?", (new_name, category_id)
        )
        self.conn.commit()

    def delete_category(self, category_id: int, delete_files: bool = True) -> None:
        """删除分类。

        delete_files=True 时同时删除该分类文件夹下所有 Markdown 文件；
        False 时仅移除数据库记录，磁盘文件保留。
        """
        category = self.get_category(category_id)
        if not category:
            return
        # 数据库记录（含 files 通过外键级联删除）
        self.conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))
        self.conn.commit()
        if delete_files:
            self.fm.delete_category_folder(category["folder"])

    # ------------------------------------------------------------------ #
    # 文件
    # ------------------------------------------------------------------ #
    def get_files(
        self, category_id: int, search: str = "", sort_by: str = "title"
    ) -> list[dict[str, Any]]:
        """返回某分类下的文件列表，支持标题搜索与排序。

        sort_by ∈ {"title", "updated", "created"}。
        """
        order = {
            "title": "title COLLATE NOCASE ASC",
            "updated": "updated_at DESC",
            "created": "created_at DESC",
        }.get(sort_by, "title COLLATE NOCASE ASC")

        params: list[Any] = [category_id]
        sql = "SELECT * FROM files WHERE category_id = ?"
        if search:
            sql += " AND title LIKE ?"
            params.append(f"%{search}%")
        sql += f" ORDER BY {order}"

        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_file(self, file_id: int) -> Optional[dict[str, Any]]:
        row = self.conn.execute(
            "SELECT * FROM files WHERE id = ?", (file_id,)
        ).fetchone()
        return dict(row) if row else None

    def add_file(self, category_id: int, title: str, content: str = "") -> dict[str, Any]:
        """新建 Markdown 文件（数据库记录 + 磁盘空文件）。"""
        title = (title or "").strip()
        if not title:
            raise ValueError("文件标题不能为空。")
        category = self.get_category(category_id)
        if not category:
            raise ValueError("分类不存在。")

        filename = self.fm.create_md_file(category["folder"], title, content)
        now = _now()
        try:
            cur = self.conn.execute(
                """INSERT INTO files (category_id, title, filename, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (category_id, title, filename, now, now),
            )
            self.conn.commit()
        except Exception:
            self.fm.delete_md_file(category["folder"], filename)
            raise
        return self.get_file(cur.lastrowid)  # type: ignore[arg-type]

    def rename_file(self, file_id: int, new_title: str) -> dict[str, Any]:
        """重命名 Markdown 文件（同步更新磁盘文件名与标题）。"""
        new_title = (new_title or "").strip()
        if not new_title:
            raise ValueError("文件标题不能为空。")
        file = self.get_file(file_id)
        if not file:
            raise ValueError("文件不存在。")
        category = self.get_category(file["category_id"])
        assert category is not None

        new_filename = self.fm.rename_md_file(
            category["folder"], file["filename"], new_title
        )
        self.conn.execute(
            "UPDATE files SET title = ?, filename = ?, updated_at = ? WHERE id = ?",
            (new_title, new_filename, _now(), file_id),
        )
        self.conn.commit()
        return self.get_file(file_id)  # type: ignore[return-value]

    def delete_file(self, file_id: int) -> None:
        file = self.get_file(file_id)
        if not file:
            return
        category = self.get_category(file["category_id"])
        self.conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
        self.conn.commit()
        if category:
            self.fm.delete_md_file(category["folder"], file["filename"])

    # ------------------------------------------------------------------ #
    # 文件内容
    # ------------------------------------------------------------------ #
    def get_file_content(self, file_id: int) -> str:
        file = self.get_file(file_id)
        if not file:
            return ""
        category = self.get_category(file["category_id"])
        if not category:
            return ""
        return self.fm.read_md_file(category["folder"], file["filename"])

    def update_file_content(self, file_id: int, content: str) -> None:
        """保存 Markdown 内容并刷新更新时间（供编辑器回调）。"""
        file = self.get_file(file_id)
        if not file:
            raise ValueError("文件不存在。")
        category = self.get_category(file["category_id"])
        assert category is not None
        self.fm.write_md_file(category["folder"], file["filename"], content)
        self.conn.execute(
            "UPDATE files SET updated_at = ? WHERE id = ?", (_now(), file_id)
        )
        self.conn.commit()

    def get_file_path(self, file_id: int) -> Optional[Path]:
        file = self.get_file(file_id)
        if not file:
            return None
        category = self.get_category(file["category_id"])
        if not category:
            return None
        return self.fm.file_path(category["folder"], file["filename"])

    # ------------------------------------------------------------------ #
    # 设置（如主题）
    # ------------------------------------------------------------------ #
    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        row = self.conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self.conn.commit()
