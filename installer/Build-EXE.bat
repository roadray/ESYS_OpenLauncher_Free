@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free EXE Builder
set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Build-EXE.log"
set "SCRIPT=%~dp0Build-EXE.ps1"

echo ============================================================
echo   ESYS_OpenLauncher_Free EXE Builder
echo ============================================================
echo Version: v0.9.10
echo Log: "%LOG%"
echo Builder: Clean PowerShell script with parser fix v0.9.10
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo PowerShell was not found.
  pause
  exit /b 1
)

rem The BAT may be downloaded to Desktop separately. In that case,
rem ask for the extracted repository folder instead of assuming the PS1
rem is beside the BAT.
if not exist "%SCRIPT%" (
  if exist "%CD%\installer\Build-EXE.ps1" set "SCRIPT=%CD%\installer\Build-EXE.ps1"
)
if not exist "%SCRIPT%" (
  echo Build-EXE.ps1 was not found beside this BAT file.
  echo.
  echo Enter the FULL path to the extracted ESYS_OpenLauncher_Free
  echo repository folder. Example:
  echo C:\Users\YourName\Downloads\ESYS_OpenLauncher_Free-main
  echo.
  set /p "REPO_ROOT=Repository folder: "
  if not defined REPO_ROOT (
    echo No repository folder was entered.
    pause
    exit /b 2
  )
  set "REPO_ROOT=%REPO_ROOT:"=%"
  set "SCRIPT=%REPO_ROOT%\installer\Build-EXE.ps1"
)

if not exist "%SCRIPT%" (
  echo.
  echo Build script not found:
  echo "%SCRIPT%"
  echo.
  echo Download and extract the COMPLETE GitHub repository ZIP first.
  echo The BAT file alone is not sufficient; the source folders are required.
  pause
  exit /b 3
)

echo Using build script:
echo "%SCRIPT%"
echo.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" %* > "%LOG%" 2>&1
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
exit /b 0
