@echo off
setlocal EnableExtensions
title ESYS Open Launcher Setup

set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1"
set "RC=1"

echo ESYS Open Launcher Setup
echo Log file: "%LOG%"
echo.

echo Setup started > "%LOG%"
echo Checking required Windows tools... >> "%LOG%"

where powershell.exe >nul 2>&1
if errorlevel 1 goto POWERSHELL_MISSING

where curl.exe >nul 2>&1
if errorlevel 1 goto CURL_MISSING

echo Downloading setup script...
echo Downloading setup script... >> "%LOG%"
del "%SCRIPT%" >nul 2>&1
curl.exe --fail --location --silent --show-error --retry 2 --connect-timeout 20 "%SCRIPT_URL%" --output "%SCRIPT%" >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto DOWNLOAD_FAILED
if not exist "%SCRIPT%" goto DOWNLOAD_FAILED

echo Running PowerShell setup...
echo Running PowerShell setup... >> "%LOG%"
set "OCM_SETUP_LOG_CAPTURE=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" >> "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "OCM_SETUP_LOG_CAPTURE="

echo Setup process finished with code %RC%. >> "%LOG%"
if not "%RC%"=="0" goto FAILED

echo.
echo Setup completed successfully.
echo Log file: "%LOG%"
echo.
pause
exit /b 0

:POWERSHELL_MISSING
echo ERROR: powershell.exe was not found.
echo ERROR: powershell.exe was not found. >> "%LOG%"
goto FAILED

:CURL_MISSING
echo ERROR: curl.exe was not found.
echo ERROR: curl.exe was not found. >> "%LOG%"
goto FAILED

:DOWNLOAD_FAILED
set "RC=1"
echo ERROR: Could not download the PowerShell setup script.
echo ERROR: Could not download the PowerShell setup script. >> "%LOG%"
goto FAILED

:FAILED
echo.
echo Setup failed. Exit code: %RC%
echo Log file: "%LOG%"
echo.
type "%LOG%"
echo.
pause
exit /b 1
