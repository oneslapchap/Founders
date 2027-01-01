@echo off
setlocal
cd /d "%~dp0"
echo Founders - optional Windows prerequisites
echo If already installed, skip that item. Approved installs use Windows Package Manager.
where winget >nul 2>&1
if errorlevel 1 goto manual
choice /m "Install Python 3.12"
if errorlevel 2 goto ollama
winget install -e --id Python.Python.3.12 --source winget
:ollama
choice /m "Install Ollama for local AI"
if errorlevel 2 goto git
winget install -e --id Ollama.Ollama --source winget
:git
choice /m "Install Git for Windows for version control"
if errorlevel 2 goto done
winget install -e --id Git.Git --source winget
goto done
:manual
echo WinGet unavailable. Install prerequisites from the official links in WINDOWS.txt.
start "" notepad.exe "%~dp0WINDOWS.txt"
:done
echo If an install failed, see WINDOWS.txt for manual downloads.
echo Close this window and double-click Start-Windows.cmd. Enter the number of days to play.
pause
