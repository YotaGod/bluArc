@echo off
REM bluarc CLI entrypoint wrapper for Windows CMD
set SCRIPT_DIR=%~dp0
python "%SCRIPT_DIR%bluarc.py" %*
exit /b %ERRORLEVEL%
