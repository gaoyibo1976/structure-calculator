@echo off
setlocal EnableExtensions
rem 本文件为 UTF-8；先切换代码页，避免中文提示、标题和错误信息在 cmd 中乱码。
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title 檩条耐火验算 - 本地网页界面

rem 固定 UTF-8 输出，防止计算书中的 ℃、²、⁻¹ 等字符导致控制台编码异常。
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
set "PY="

rem 依次试候选解释器：能同时导入运行依赖的才算可用。
if defined PURLIN_PYTHON call :try "%PURLIN_PYTHON%"
if not defined PY call :try "D:\Python37\python.exe"
if not defined PY call :try "C:\Python37\python.exe"
if not defined PY call :try "C:\Python38\python.exe"
if not defined PY call :try "D:\Python38\python.exe"
if not defined PY call :try "%~dp0runtime\python.exe"
if not defined PY (for /f "delims=" %%i in ('where python 2^>nul') do if not defined PY call :try "%%i")
if not defined PY goto :nopy

if not exist "%~dp0gui.py" (
  echo [错误] 找不到界面入口 gui.py。
  pause
  exit /b 1
)

echo   使用解释器：%PY%
echo   正在启动，浏览器会自动打开；请保持本窗口打开，关闭窗口即停止服务。
echo.
"%PY%" "%~dp0gui.py" %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" (
  echo.
  echo   [错误] 界面异常退出，退出代码 %RC%。
  echo   可在此目录打开命令提示符运行：python gui.py
  pause
)
exit /b %RC%

:try
if defined PY goto :eof
if "%~1"=="" goto :eof
if not exist "%~1" goto :eof
"%~1" -c "import numpy,scipy,matplotlib,sectionproperties" >nul 2>&1
if not errorlevel 1 set "PY=%~1"
goto :eof

:nopy
echo.
echo   [错误] 未找到装齐 numpy / scipy / matplotlib / sectionproperties 的 Python。
echo   已检查 D:\Python37、C:\Python37、C:\Python38、D:\Python38、随包 runtime 及 PATH。
echo   可设置环境变量 PURLIN_PYTHON 指向可用的 python.exe，或直接运行： python gui.py
echo.
pause
exit /b 1
