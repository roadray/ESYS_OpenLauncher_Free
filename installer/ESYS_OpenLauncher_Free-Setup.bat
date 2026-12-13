@echo off
setlocal EnableExtensions
title ESYS Open Launcher Setup

set "LOG=%USERPROFILE%\Desktop\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1?v=20261213-1639-fix2"
set "RC=1"

> "%LOG%" echo ESYS Open Launcher setup started
>>"%LOG%" echo Date: %DATE% %TIME%
>>"%LOG%" echo Checking Windows tools

echo ESYS Open Launcher Setup
echo Log: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 goto POWERSHELL_MISSING

where curl.exe >nul 2>&1
if errorlevel 1 goto CURL_MISSING

echo Downloading installer script...
>>"%LOG%" echo Downloading installer script
del "%SCRIPT%" >nul 2>&1
curl.exe --fail --location --silent --show-error --retry 2 --connect-timeout 20 "%SCRIPT_URL%" --output "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto DOWNLOAD_FAILED
if not exist "%SCRIPT%" goto DOWNLOAD_FAILED
for %%F in ("%SCRIPT%") do if %%~zF LSS 1000 goto DOWNLOAD_FAILED

echo Starting PowerShell installer...
>>"%LOG%" echo Starting PowerShell installer
set "OCM_SETUP_LOG_CAPTURE=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "OCM_SETUP_LOG_CAPTURE="

>>"%LOG%" echo PowerShell exit code: %RC%
if not "%RC%"=="0" goto FAILED

echo.
echo Setup completed successfully.
echo See log: "%LOG%"
echo.
pause
exit /b 0

:POWERSHELL_MISSING
set "RC=1"
>>"%LOG%" echo ERROR: powershell.exe was not found
goto FAILED

:CURL_MISSING
set "RC=1"
>>"%LOG%" echo ERROR: curl.exe was not found
goto FAILED

:DOWNLOAD_FAILED
set "RC=1"
>>"%LOG%" echo ERROR: PowerShell installer download failed or file is invalid
goto FAILED

:FAILED
echo.
echo Setup failed. Exit code: %RC%
echo Log: "%LOG%"
echo.
if exist "%LOG%" type "%LOG%"
echo.
pause
exit /b 1
