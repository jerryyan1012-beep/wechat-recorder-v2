@echo off
chcp 65001 >nul
title 微信通话录音 - 打包脚本

echo ========================================
echo    微信通话录音工具 - EXE打包
echo ========================================
echo.

:: 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到Python!
    echo 请先安装Python 3.10+ 并添加到PATH
    pause
    exit /b 1
)

:: 安装依赖
echo [1/4] 安装打包工具...
pip install -q pyinstaller

echo.
echo [2/4] 清理旧文件...
if exist "build" rd /s /q "build"
if exist "dist" rd /s /q "dist"
if exist "发布包" rd /s /q "发布包"

echo.
echo [3/4] 打包应用程序...
pyinstaller --onefile --windowed ^
    --name "微信通话录音" ^
    --add-data "recorder_core.py;." ^
    --hidden-import "sounddevice" ^
    --hidden-import "soundfile" ^
    --hidden-import "numpy" ^
    main_gui.py

echo.
echo [4/4] 创建发布包...
mkdir "发布包\微信通话录音"
copy "dist\微信通话录音.exe" "发布包\微信通话录音\" >nul

:: 创建使用说明
echo 微信通话录音工具 > "发布包\微信通话录音\使用说明.txt"
echo ==================== >> "发布包\微信通话录音\使用说明.txt"
echo. >> "发布包\微信通话录音\使用说明.txt"
echo 【使用方法】 >> "发布包\微信通话录音\使用说明.txt"
echo 1. 双击运行"微信通话录音.exe" >> "发布包\微信通话录音\使用说明.txt"
echo 2. 设置保存路径（可选，默认在用户文档夹） >> "发布包\微信通话录音\使用说明.txt"
echo 3. 点击"Test Audio Devices"检查音频设备 >> "发布包\微信通话录音\使用说明.txt"
echo 4. 微信通话开始后，点击"START RECORDING" >> "发布包\微信通话录音\使用说明.txt"
echo 5. 通话结束后点击"STOP"保存 >> "发布包\微信通话录音\使用说明.txt"
echo. >> "发布包\微信通话录音\使用说明.txt"
echo 【注意事项】 >> "发布包\微信通话录音\使用说明.txt"
echo - 需要Windows 10/11系统 >> "发布包\微信通话录音\使用说明.txt"
echo - 首次使用需要允许麦克风权限 >> "发布包\微信通话录音\使用说明.txt"
echo - 保存格式为WAV，可用其他软件转换为MP3 >> "发布包\微信通话录音\使用说明.txt"
echo - 1分钟通话约占10MB空间 >> "发布包\微信通话录音\使用说明.txt"
echo. >> "发布包\微信通话录音\使用说明.txt"
echo 【快捷键】 >> "发布包\微信通话录音\使用说明.txt"
echo - 录音中按 Ctrl+C 强制停止 >> "发布包\微信通话录音\使用说明.txt"
echo - 文件自动保存在设置的目录 >> "发布包\微信通话录音\使用说明.txt"

echo.
echo ========================================
echo    打包完成！
echo ========================================
echo.
echo 发布包位置: 发布包\微信通话录音\
echo.
dir /b "发布包\微信通话录音\"
echo.
pause
