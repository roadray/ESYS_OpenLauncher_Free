@echo off
setlocal EnableExtensions
title ESYS Open Launcher Installer
set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1"
set "RC=1"

> "%LOG%" echo ESYS Open Launcher setup
>>"%LOG%" echo Started %DATE% %TIME%
echo ESYS Open Launcher setup
echo Log: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 goto NO_POWERSHELL
where curl.exe >nul 2>&1
if errorlevel 1 goto NO_CURL

del "%SCRIPT%" >nul 2>&1
echo Downloading installer script...
>>"%LOG%" echo Downloading installer script
curl.exe --fail --location --silent --show-error --retry 2 --connect-timeout 20 "%SCRIPT_URL%" --output "%SCRIPT%" >>"%LOG%" 2>&1
if errorlevel 1 goto DOWNLOAD_FAILED
if not exist "%SCRIPT%" goto DOWNLOAD_FAILED
for %%F in ("%SCRIPT%") do set "FILESIZE=%%~zF"
if %FILESIZE% LSS 1000 goto DOWNLOAD_FAILED

echo Starting installer...
>>"%LOG%" echo Starting PowerShell installer
set "OCM_SETUP_LOG_CAPTURE=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "OCM_SETUP_LOG_CAPTURE="
>>"%LOG%" echo Installer exit code %RC%
goto FINISH

:NO_POWERSHELL
>>"%LOG%" echo ERROR: powershell.exe not found
echo ERROR: Windows PowerShell was not found.
goto FINISH

:NO_CURL
>>"%LOG%" echo ERROR: curl.exe not found
echo ERROR: curl.exe was not found.
goto FINISH

:DOWNLOAD_FAILED
set "RC=1"
>>"%LOG%" echo ERROR: Download failed or file is invalid
echo ERROR: Could not download the installer script.
goto FINISH

:FINISH
echo.
if "%RC%"=="0" goto SUCCESS
echo Setup failed. Exit code: %RC%
echo See log: "%LOG%"
type "%LOG%"
echo.
pause
exit /b 1

:SUCCESS
echo Setup completed.
echo See log: "%LOG%"
echo.
pause
exit /b 0
