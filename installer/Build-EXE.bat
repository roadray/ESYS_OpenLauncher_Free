@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free EXE Builder
set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Build-EXE.log"
echo ============================================================
echo   ESYS_OpenLauncher_Free EXE Builder
echo ============================================================
echo Log: "%LOG%"
echo.
where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo PowerShell was not found.
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build-EXE.ps1" %* > "%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
type "%LOG%"
echo.
if not "%RC%"=="0" (
  echo EXE build failed. Exit code: %RC%
  echo Log: "%LOG%"
  pause
  exit /b %RC%
)
echo EXE build completed.
pause
exit /b 0
