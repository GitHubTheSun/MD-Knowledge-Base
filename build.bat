@echo off
REM ===================================================================
REM  MD-Knowledge Base 一键打包脚本（Windows）
REM  产物：dist\MD_Manager.exe（单文件、无控制台窗口）
REM ===================================================================
setlocal
chcp 65001 >nul
cd /d "%~dp0"

echo [1/3] 安装 / 校验依赖 ...
python -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo.
echo [2/3] 清理旧的构建产物 ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist MD_Manager.spec del /q MD_Manager.spec

echo.
echo [3/3] 使用 PyInstaller 打包（--onefile）...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name MD_Manager ^
  --collect-submodules markdown ^
  --collect-submodules pygments ^
  app.py
if errorlevel 1 goto :error

echo.
echo ============================================================
echo  打包完成！可执行文件： dist\MD_Manager.exe
echo ============================================================
goto :end

:error
echo.
echo [错误] 打包过程失败，请检查上面的输出信息。
exit /b 1

:end
endlocal
