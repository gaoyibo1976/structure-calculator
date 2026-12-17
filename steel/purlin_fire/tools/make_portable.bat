@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title Build Portable Runtime

echo.
echo   Run this ONCE on the original PC. It packs Python and all required
echo   libraries into runtime\ so the whole folder can be copied elsewhere.
echo.
echo   NOTE: This rebuilds runtime\. Your original Python is NOT modified.
echo.
pause

set "PY="
if exist "D:\python37\python.exe" set "PY=D:\python37\python.exe"
if not defined PY (
  for /f "delims=" %%i in ('where python 2^>nul') do (
    if not defined PY set "PY=%%i"
  )
)
if not defined PY (
  echo   [ERROR] Python not found. Specify the source manually:
  echo           D:\python37\python.exe make_portable.py D:\python37
  echo.
  pause
  exit /b 1
)

echo.
echo   Source Python: %PY%
echo.
"%PY%" "%~dp0make_portable.py"
set "RC=%ERRORLEVEL%"
echo.
if "%RC%"=="0" (
  echo   [DONE] Run check_env.py to verify, or just double-click start_ui.bat.
) else (
  echo   [FAILED] Exit code %RC%. The source Python must have numpy, scipy,
  echo            matplotlib and sectionproperties installed.
)
echo.
pause
exit /b %RC%
