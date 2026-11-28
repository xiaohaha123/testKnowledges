@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
set PYTHONUTF8=1
title dailyGetPrice 策略运行平台

cd /d "%~dp0"

echo ============================================================
echo  dailyGetPrice 策略运行平台
echo ============================================================
echo  正在启动服务...
echo  浏览器将自动打开, 请勿关闭此窗口
echo  关闭此窗口 = 关闭服务
echo ============================================================
echo.

:: 启动 Flask 服务 (前台运行, 关闭窗口即退出; 服务启动后由 Python 自动打开浏览器)
python app.py

pause
