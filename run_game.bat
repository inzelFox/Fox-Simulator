@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo Проверка Python 3.14 и pygame-ce...
py -3.14 -c "import pygame" 2>nul
if errorlevel 1 (
    echo Устанавливаю pygame-ce для Python 3.14...
    py -3.14 -m pip install --upgrade pygame-ce
)

echo Запуск Fox Simulator...
py -3.14 Fox_Vore_Main.py

if errorlevel 1 (
    echo.
    echo Произошла ошибка при запуске игры!
    pause
)
