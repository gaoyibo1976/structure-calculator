@echo off
setlocal
cd /d "%~dp0"

set "APP=%~dp0hbeam_fire_gui.py"
set "PYW=D:\Program Files\Python\pythonw.exe"
set "PY=D:\Program Files\Python\python.exe"

if not exist "%APP%" goto noapp
if exist "%PYW%" goto runw
if exist "%PY%" goto run
for %%I in (pythonw.exe) do if not "%%~$PATH:I"=="" goto runpath
goto nopython

:runw
start "" "%PYW%" "%APP%"
goto :eof

:run
start "" /min "%PY%" "%APP%"
goto :eof

:runpath
start "" "%%~$PATH:I" "%APP%"
goto :eof

:noapp
echo [错误] 同目录下未找到 hbeam_fire_gui.py
echo 请把本 bat 与 hbeam_fire_gui.py 放在同一个文件夹。
echo.
pause
goto :eof

:nopython
echo [错误] 未找到可用的 Python 解释器。
echo 请确认 D:\Program Files\Python\pythonw.exe 存在，
echo 或把 Python 安装目录加入系统 PATH。
echo.
pause
goto :eof