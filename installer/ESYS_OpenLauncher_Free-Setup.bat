@echo off
setlocal
title ESYS_OpenLauncher_Free Installer
set "SCRIPT=%~dp0ESYS_OpenLauncher_Free-Setup.ps1"
set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"

echo ============================================================
echo ESYS_OpenLauncher_Free Installer
echo ============================================================
echo.
echo Script: "%SCRIPT%"
echo Log: "%LOG%"
echo.

if not exist "%SCRIPT%" (
  echo [ERROR] Installer PowerShell script was not found.
  echo Download the complete installer package, not this BAT file alone.
  echo Expected: "%SCRIPT%"
  echo.
  pause
  exit /b 2
)

where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Windows PowerShell was not found.
  echo.
  pause
  exit /b 3
)

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%"
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo Installer finished.
) else (
  echo [ERROR] Installer failed with exit code %RC%.
)
echo Log: "%LOG%"
echo.
pause
exit /b %RC%
