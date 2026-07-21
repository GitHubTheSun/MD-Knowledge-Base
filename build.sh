#!/usr/bin/env bash
# ===================================================================
#  MD-Knowledge Base 一键打包脚本（Linux / macOS）
#  产物：dist/MD_Manager（单文件）
# ===================================================================
set -e
cd "$(dirname "$0")"

echo "[1/3] 安装 / 校验依赖 ..."
python -m pip install -r requirements.txt

echo
echo "[2/3] 清理旧的构建产物 ..."
rm -rf build dist MD_Manager.spec

echo
echo "[3/3] 使用 PyInstaller 打包（--onefile）..."
python -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --windowed \
  --name MD_Manager \
  --collect-submodules markdown \
  --collect-submodules pygments \
  app.py

echo
echo "============================================================"
echo " 打包完成！可执行文件： dist/MD_Manager"
echo "============================================================"
