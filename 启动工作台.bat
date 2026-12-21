@echo off
chcp 65001 >nul
title CineLoom · 影织 — V4 电影动画导演台
cd /d "%~dp0"

echo.
echo   ====================================================
echo     CineLoom · 影织 — V4 半程序化电影动画导演台
echo   ====================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] 首次运行，正在创建独立运行环境...
    python -m venv .venv
    if errorlevel 1 (
        echo [错误] 未检测到 Python，请先安装 Python 3.10+ 后重试！
        pause
        exit /b 1
    )
    echo [2/2] 正在安装基础依赖组件（约 1 分钟）...
    .venv\Scripts\pip.exe install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)

echo [启动] 正在打开本地可视化导演台（浏览器将自动弹出）...
.venv\Scripts\python.exe app.py
pause
