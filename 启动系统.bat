@echo off
chcp 65001 >nul
rem 在 WSL(Ubuntu-24.04) 中启动智能图书馆系统
wsl.exe -d Ubuntu-24.04 --cd "%~dp0." bash scripts/start.sh
pause
