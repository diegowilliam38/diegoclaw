@echo off
cd /d "%~dp0"
echo ============================================================
echo   DiegoClaw Web Portal (Django) - INF0411 UFG
echo   Acesse no navegador: http://127.0.0.1:8888/
echo ============================================================
python web\manage.py migrate
python web\manage.py runserver 127.0.0.1:8888 --noreload
pause
