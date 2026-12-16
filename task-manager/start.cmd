@echo off
cd /d "%~dp0"
python -c "import mistune" 2>nul || python -m pip install -r requirements.txt
if errorlevel 1 goto failed
python app.py
if not errorlevel 1 exit /b 0
:failed
pause
exit /b 1
