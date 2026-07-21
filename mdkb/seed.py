"""首次启动时的示例数据。

当数据库中没有任何分类时，自动创建一个示例分类与若干示例 Markdown 文件，
用于演示应用功能与 Markdown 渲染效果。
"""

from __future__ import annotations

from .database import Database

_WELCOME = """# 欢迎使用 MD-Knowledge Base

这是一个用于**管理**与*可视化*展示 Markdown 文档的桌面工具。

## 快速上手

1. 在启动界面点击卡片进入分类；
2. 左侧新建 / 重命名 / 删除 Markdown 文件；
3. 右侧查看渲染效果，点击「✎ 编辑模式」进入分屏编辑；
4. 编辑时预览会实时刷新（300ms 防抖）并自动保存。

> 提示：右上角可切换 🌙 暗色 / ☀ 亮色主题。

祝使用愉快！
"""

_SYNTAX = """# Markdown 语法示例

## 一、文本样式

**加粗**、*斜体*、~~删除线~~、`行内代码`，以及[链接](https://www.example.com)。

## 二、列表

- 无序项 A
- 无序项 B
  - 嵌套项 B-1

1. 有序项一
2. 有序项二

任务列表：

- [x] 已完成的任务
- [ ] 待办的任务

## 三、代码高亮

```python
def fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


print([fib(i) for i in range(10)])
```

## 四、表格

| 功能        | 是否支持 | 说明             |
|-------------|:--------:|------------------|
| 标题        |    ✅    | 一到六级         |
| 代码高亮    |    ✅    | 基于 Pygments    |
| 表格        |    ✅    | 支持对齐         |
| 图片        |    ✅    | 支持本地相对路径 |

## 五、引用与分隔线

> 知识不是记住，而是随时能找到并理解。

---

以上就是本工具支持的常用 Markdown 语法示例。
"""

_DIARY = """# 今天的记录

- 学习了 PySide6 的信号与槽机制
- 整理了知识库的分类结构

明天计划：完成打包为 EXE 的流程。
"""


def seed_if_empty(db: Database) -> None:
    """若数据库为空则写入示例数据。"""
    if db.get_categories():
        return

    tech = db.add_category("技术笔记")
    db.add_file(tech["id"], "欢迎使用", _WELCOME)
    db.add_file(tech["id"], "Markdown 语法示例", _SYNTAX)

    diary = db.add_category("个人日记")
    db.add_file(diary["id"], "第一篇日记", _DIARY)

    db.add_category("项目管理")
    db.add_category("学习资料")
