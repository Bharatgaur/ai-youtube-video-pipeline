@echo off
cd /d "%~dp0"
call conda create -n videogen python=3.12 ffmpeg -c conda-forge -y || goto :fail
call conda activate videogen || goto :fail
pip install -r requirements.txt || goto :fail
if not exist .env copy .env.example .env
if not exist credentials mkdir credentials
echo Done. Now fill .env and put your key files in credentials\
exit /b 0
:fail
echo Setup failed. Run this from Anaconda Prompt.
exit /b 1
