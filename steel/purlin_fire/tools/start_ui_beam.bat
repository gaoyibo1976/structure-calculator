@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title Beam Fire Resistance Check - Local UI

echo.
echo   钢梁耐火验算 - 正在检测运行环境...
echo.

set "PY="
set "SCRIPT=%~dp0..\check_env.py"

rem -E 忽略 PYTHONPATH/PYTHONHOME，-s 跳过用户 site-packages，只用随包 runtime。
call :try "%~dp0..\runtime\python.exe"
if defined PY goto :found
if defined BEAM_PYTHON call :try "%BEAM_PYTHON%"
if defined PY goto :found
for /f "delims=" %%i in ('where python 2^>nul') do call :try "%%i"
if defined PY goto :found
goto :nopy

:found
echo   [OK] Python: %PY%
echo.
echo   正在启动，浏览器将自动打开。关闭本窗口即停止服务。
echo.
"%PY%" -E -s "%~dp0gui_beam.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo   [ERROR] 服务退出，代码 %RC%。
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
echo   [ERROR] 未找到可用的 Python 运行环境。
echo   请确认已完整复制 runtime\ 目录（含 check_env.py）。
echo.
pause
exit /b 1
