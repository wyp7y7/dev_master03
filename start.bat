@echo off
REM TP Couture backend one-click launcher (Windows)
REM Requires Python 3.11+ on PATH. Double-click to run.
REM Auto-detects free port from 8000, waits until backend is ready.
cd /d "%~dp0api"

REM Stop any previously running instance to avoid port conflicts.
echo Stopping any previously running instance of this app...
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*app.main:app*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1
timeout /t 2 /nobreak >nul

REM Ensure virtual environment exists and install dependencies.
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)
call .venv\Scripts\activate.bat
echo Installing dependencies (first run may take a while)...
python -m pip install -q -r requirements.txt

REM Find a free port from 8000 up to 8030.
set PORT=8000
for /f "delims=" %%P in ('powershell -NoProfile -Command "$p=8000; $max=8030; while($p -le $max){ $l=Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue; if(-not $l){ break }; $p++ }; $p"') do set PORT=%%P

REM Start uvicorn without --reload; log output to server.log.
echo Starting backend on http://localhost:%PORT% ...
start /B "" uvicorn app.main:app --port %PORT% > ..\server.log 2>&1

REM Wait until the port is actually listening (max 25 seconds).
set /a WAIT=0
:waitloop
powershell -NoProfile -Command "$p=%PORT%; $l=Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue; if($l){exit 0}else{exit 1}" >nul 2>&1
if %errorlevel%==0 goto ready
timeout /t 1 /nobreak >nul
set /a WAIT+=1
if %WAIT% LSS 25 goto waitloop

echo.
echo ERROR: Backend did not start within 25 seconds. See ..\server.log
type ..\server.log
echo.
pause
exit /b 1

:ready
timeout /t 1 /nobreak >nul
echo Backend is up. Opening admin page...
start "" http://localhost:%PORT%/static/admin.html?t=%RANDOM%
echo.
echo =========================================
echo Backend running on http://localhost:%PORT%
echo API docs: http://localhost:%PORT%/docs
echo Close this window to stop the server
echo =========================================
pause
