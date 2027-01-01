@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
py -3 -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto usepy
python -c "import sys; sys.exit(sys.version_info < (3,9))" >nul 2>&1
if not errorlevel 1 goto usepython
echo Python 3.9 or later is needed. See WINDOWS.txt or double-click Setup-Windows.cmd.
pause
exit /b 1
:usepy
py -3 -B launcher.py %1
goto finish
:usepython
python -B launcher.py %1
:finish
if not errorlevel 1 exit /b 0
echo See the message above and WINDOWS.txt for troubleshooting.
pause
exit /b 1
