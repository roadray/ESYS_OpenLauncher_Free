@echo off
chcp 65001 >nul
setlocal EnableExtensions
title ESYS_OpenLauncher_Free Installer

set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1"

echo ============================================================
echo ESYS_OpenLauncher_Free Installer
echo ============================================================
echo.
echo Downloading installer component from GitHub...
echo Log file: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Windows PowerShell was not found.
  goto :FAILED
)

del "%LOG%" "%SCRIPT%" >nul 2>&1

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri '%SCRIPT_URL%' -OutFile '%SCRIPT%'; if (!(Test-Path '%SCRIPT%')) { throw 'Installer script download failed.' }; & '%SCRIPT%' *>&1 | Tee-Object -FilePath '%LOG%'; if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { exit $LASTEXITCODE } } catch { $_ | Out-String | Tee-Object -FilePath '%LOG%' -Append; exit 1 }"
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo Installer finished.
  echo.
  echo Log: "%LOG%"
  echo.
  pause
  exit /b 0
)

echo [ERROR] Installer failed with exit code %RC%.
echo Log: "%LOG%"
if exist "%LOG%" (
  echo.
  type "%LOG%"
)
goto :FAILED

:FAILED
echo.
echo The installer stopped. This window will remain open.
echo Please take a screenshot of this message and the log above.
echo.
pause
exit /b 1
