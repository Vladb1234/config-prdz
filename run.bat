@echo off
python "%~dp0src\translator.py"
exit /b %errorlevel%
