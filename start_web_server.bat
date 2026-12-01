@echo off
cd /d "%~dp0"
echo ============================================================
echo   DiegoClaw Web Portal (Django) - INF0411 UFG
echo ============================================================
python web\manage.py migrate
python web\manage.py runserver 8000
pause
