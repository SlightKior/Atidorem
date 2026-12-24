@echo off
setlocal
cd /d "%~dp0"
rem Prefer the locally installed, signed Python runtime. This avoids the
rem unsigned Atidorem.exe SmartScreen prompt on this machine.
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" -m atidorem
    exit /b 0
)
if exist "dist\Atidorem\Atidorem.exe" (
    start "" "dist\Atidorem\Atidorem.exe"
    exit /b 0
)
echo Cannot find a Atidorem launcher.
echo Run run.bat to create the Python environment or rebuild the package.
pause
exit /b 1
