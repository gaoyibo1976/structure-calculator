@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title Purlin Fire Resistance Check - Local UI

echo.
echo   Purlin Fire Resistance Check - detecting runtime...
echo.

set "PY="
set "SCRIPT=%~dp0check_env.py"

rem Try each candidate with check_env.py --quiet; only a real pass counts.
rem -E ignores PYTHONPATH/PYTHONHOME, -s skips user site-packages,
rem so ONLY the libraries inside this folder are used.
call :try "%~dp0runtime\python.exe"
if defined PY goto :found
if defined PURLIN_PYTHON call :try "%PURLIN_PYTHON%"
if defined PY goto :found
call :try "%~dp0python.exe"
if defined PY goto :found
for /f "delims=" %%i in ('where python 2^>nul') do call :try "%%i"
if defined PY goto :found
call :try "C:\Python37\python.exe"
if defined PY goto :found
call :try "C:\Python38\python.exe"
if defined PY goto :found
call :try "D:\python37\python.exe"
if defined PY goto :found
goto :nopy

:found
echo   [OK] Python: %PY%
echo.
echo   Starting... the browser will open automatically.
echo   Close this window to stop the service.
echo.
"%PY%" -E -s "%~dp0gui.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo   [ERROR] Service exited with code %RC%.
  echo   Run check_env.py for a detailed diagnostic report.
  echo.
  pause
)
exit /b %RC%

:try
if defined PY goto :eof
if "%~1"=="" goto :eof
if not exist "%~1" goto :eof
"%~1" -E -s "%SCRIPT%" --quiet >nul 2>&1
if not errorlevel 1 set "PY=%~1"
goto :eof

:nopy
echo.
echo   [ERROR] No usable Python runtime found.
echo.
echo   This package should contain runtime\python.exe. Make sure you copied
echo   the WHOLE folder, especially the runtime\ directory.
echo.
echo   Run check_env.py for a detailed diagnostic report (in Chinese).
echo.
pause
exit /b 1
