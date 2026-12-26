@echo off
cd /d "%~dp0"
call conda activate videogen || exit /b 1
python main.py --skip-upload %*
