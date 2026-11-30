@echo off
setlocal
cd /d "%~dp0"

if not exist ".env" (
    echo ERROR: .env was not found in the project folder.
    echo Create it with a line like: OPENAI_API_KEY=your-openai-api-key
    pause
    exit /b 1
)

docker info >nul 2>&1
if errorlevel 1 (
    echo ERROR: Docker is not running. Start Docker Desktop and try again.
    pause
    exit /b 1
)

echo Building Finance Manager image...
docker build -t finance-app .
if errorlevel 1 (
    echo ERROR: Docker image build failed.
    pause
    exit /b 1
)

set "PORT_CONTAINER="
for /f "delims=" %%C in ('docker ps --filter "publish=6080" --format "{{.Names}}"') do set "PORT_CONTAINER=%%C"

if defined PORT_CONTAINER (
    echo.
    echo Port 6080 is currently used by:
    docker ps --filter "publish=6080"
    choice /c YN /m "Stop %PORT_CONTAINER% and continue?"
    if errorlevel 2 (
        echo Startup cancelled. The existing container was left running.
        exit /b 1
    )
    docker stop "%PORT_CONTAINER%"
    if errorlevel 1 goto run_failed
)

echo Starting Finance Manager.
echo Open http://localhost:6080/vnc.html?autoconnect=true&resize=scale in your browser.
echo Press Ctrl+C here to stop the container.
docker run --rm --env-file ".env" -p 127.0.0.1:6080:6080 -v finance-data:/app/database finance-app
if not errorlevel 1 exit /b 0

:run_failed
echo.
echo ERROR: Finance Manager failed to start. Check the Docker output above.
pause
exit /b 1