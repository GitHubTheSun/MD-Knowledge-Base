# MD-Knowledge Base（Markdown 知识库管理工具）

一个基于 **Python 3.10+** 与 **PySide6** 的 Windows 桌面应用，用于管理与可视化展示 Markdown 文档。
支持大分类卡片视图、文件资源管理、分屏实时编辑预览、代码高亮、明暗主题切换，以及导出为 HTML / PDF / ZIP。

---

## ✨ 功能特性

- **分类卡片视图**：启动即见大卡片网格，每张卡片显示分类名称与文件数量角标；支持新建、重命名、删除分类（删除时可选择是否一并删除磁盘文件）。
- **资源管理（左侧栏）**：文件列表支持新建、重命名、删除、搜索筛选，并可按名称 / 修改时间 / 创建时间排序。
- **可视化预览（右侧区）**：默认渲染 Markdown 为 HTML，支持标题、列表、任务列表、代码高亮、表格、引用、图片等语法。
- **分屏编辑模式**：一键切换「编辑 / 预览」，左侧源码编辑器（带 Markdown 语法高亮）、右侧实时预览，编辑时 **300ms 防抖**刷新并自动保存。
- **导出功能**：单篇导出为 HTML / PDF；整个分类导出为 ZIP 备份包。
- **多种外观**：内置亮色 / 暗色主题，并支持「自定义背景色」——用调色板选择任意背景色，界面会据其明暗自动搭配文字与卡片配色；选择会被记住。
- **便捷返回导航**：分类详情页左上角提供醒目的「← 返回上一层」按钮，也可按 `Esc` 快捷键随时回到分类界面。
- **顶部语录**：标题栏显示一句可自定义的格言，默认「好记性不如烂笔头」，点击即可修改并自动保存。
- **数据持久化**：分类与文件映射存于 SQLite，Markdown 正文以 `.md` 文件按分类分文件夹存储。

---

## 🖼 界面预览

> 以下截图由 `scripts/gen_screenshots.py` 自动生成，展示的是应用真实运行界面（简体中文）。

### 亮色主题

启动界面为大卡片网格，每个分类显示文件夹图标、名称与文件数量角标：

![分类卡片视图（亮色）](docs/images/01_categories_light.png)

进入分类后左右分栏：左侧为文件列表（支持搜索、排序、新建/重命名/删除），右侧为渲染后的可视化预览：

![分类详情·预览模式（亮色）](docs/images/02_detail_preview_light.png)

开启「编辑模式」后左右分屏：左为带 Markdown 语法高亮的源码编辑器，右为实时预览（300ms 防抖 + 自动保存）：

![编辑模式·分屏（亮色）](docs/images/03_editor_split_light.png)

### 暗色主题

右上角一键切换暗色主题，编辑分屏、预览与分类视图效果如下：

![编辑模式·分屏（暗色）](docs/images/04_editor_split_dark.png)

![分类详情·预览模式（暗色）](docs/images/05_detail_preview_dark.png)

![分类卡片视图（暗色）](docs/images/06_categories_dark.png)

### 自定义背景色

点击右上角「🎨 外观 → 自定义背景色…」，用调色板选择任意背景色，界面会据其明暗自动搭配文字、卡片与边框配色：

![自定义背景色·分类视图](docs/images/07_categories_custom.png)

![自定义背景色·详情预览](docs/images/08_detail_custom.png)

## 📁 项目结构

```
MD-Knowledge Base/
├── app.py                  # 程序入口
├── mdkb/                   # 应用主包
│   ├── config.py           # 路径与全局配置
│   ├── database.py         # Agent A：数据层（SQLite，统一接口）
│   ├── file_manager.py     # Agent A：数据层（.md 文件读写、ZIP 导出）
│   ├── markdown_render.py  # Agent D：Markdown 渲染（markdown + pygments）
│   ├── theme.py            # 明暗主题样式
│   ├── flow_layout.py      # 卡片流式布局
│   ├── category_widget.py  # Agent B：分类卡片视图
│   ├── main_window.py      # Agent B：主窗口与导航
│   ├── file_list_widget.py # Agent C：文件列表（增删改查、搜索）
│   ├── editor_widget.py    # Agent D：编辑器 + 预览 + 导出
│   └── seed.py             # 首次启动的示例数据
├── tests/                  # 冒烟测试
│   ├── test_core.py        # 数据层 / 渲染测试
│   └── test_gui.py         # GUI 集成测试（离屏）
├── scripts/
│   └── gen_screenshots.py  # 生成 README 界面截图
├── docs/images/            # README 界面配图
├── requirements.txt
├── build.bat               # Windows 一键打包
├── build.sh                # Linux / macOS 一键打包
└── README.md
```

### 多 Agent 分工对照

| Agent | 职责 | 对应文件 |
|-------|------|----------|
| A | 数据层（分类 / 文件增删改查、SQLite、文件读写） | `database.py`、`file_manager.py` |
| B | 主窗口与分类视图（卡片布局、导航） | `main_window.py`、`category_widget.py` |
| C | 资源管理与 Markdown 列表 | `file_list_widget.py` |
| D | Markdown 编辑与预览、导出 | `editor_widget.py`、`markdown_render.py` |

---

## 🚀 运行源码

要求 Python 3.10 及以上（开发环境为 3.13）。

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 运行
python app.py
```

首次启动会自动创建示例分类（技术笔记、个人日记、项目管理、学习资料）与示例 Markdown 文件。

---

## 📦 打包为 EXE

在项目根目录执行：

```bat
build.bat
```

脚本会自动安装依赖并使用 **PyInstaller `--onefile`** 打包，产物为：

```
dist\MD_Manager.exe
```

该 EXE 为单文件、无控制台窗口，已包含 PySide6、markdown、pygments 及 sqlite3 等依赖，
适用于 Windows 10 / 11，可直接双击运行。

> Linux / macOS 用户可运行 `bash build.sh` 生成对应平台的可执行文件。

---

## 💾 数据存放位置

- **源码运行**：项目根目录下的 `data/` 文件夹。
- **打包运行（EXE）**：用户主目录下的 `MD-KnowledgeBase/` 文件夹（例如 `C:\Users\<用户名>\MD-KnowledgeBase`）。
- 也可通过环境变量 `MDKB_DATA_DIR` 自定义数据目录。

目录结构示例：

```
data/
├── mdkb.db              # SQLite 数据库（分类与文件映射、设置）
├── 技术笔记/
│   ├── 欢迎使用.md
│   └── Markdown 语法示例.md
└── 个人日记/
    └── 第一篇日记.md
```

---

## ✅ 运行测试

```bash
python tests/test_core.py   # 数据层与渲染
python tests/test_gui.py    # GUI 集成（自动使用离屏模式）
```

---

## 📝 说明与限制

- 预览基于 Qt 富文本引擎（`QTextBrowser`），对常见 Markdown 语法与代码高亮支持良好；本地相对路径图片可正常显示，远程图片受 Qt 富文本能力限制。
- 导出的 HTML / PDF 统一采用亮色主题，便于阅读与打印。
- 单篇 Markdown 文件最大支持 **10MB**。
- 分类重命名仅更新显示名称，磁盘文件夹保持创建时的名称（避免移动文件带来的风险）。
