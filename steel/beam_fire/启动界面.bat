@echo off
cd /d "%~dp0"
title 钢梁耐火验算 - 本地网页界面

rem 依次试候选解释器：能同时导入 numpy/scipy/matplotlib/sectionproperties 的才算可用。
set "PY="
call :try "D:\Python37\python.exe"
if not defined PY call :try "C:\Python37\python.exe"
if not defined PY call :try "C:\Python38\python.exe"
if not defined PY call :try "D:\Python38\python.exe"
if not defined PY (for /f "delims=" %%i in ('where python 2^>nul') do if not defined PY call :try "%%i")
if not defined PY goto :nopy

echo   使用解释器：%PY%
echo   正在启动，浏览器会自动打开；关闭本窗口即停止服务。
echo.
"%PY%" gui_beam.py %*
if errorlevel 1 (
  echo.
  echo   [错误] 服务异常退出，代码 %ERRORLEVEL%。可尝试 python gui_beam.py 查看详细报错。
  pause
)
exit /b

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
echo   请安装这些库，或直接运行： python gui_beam.py
echo.
pause
exit /b 1