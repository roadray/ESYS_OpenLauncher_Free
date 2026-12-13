@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free Installer
rem Legacy filename kept for compatibility. Delegate to the canonical installer.
set "INSTALLER=%~dp0ESYS_OpenLauncher_Free-Setup.bat"
if not exist "%INSTALLER%" (
  echo [ERROR] "%INSTALLER%" 파일을 찾을 수 없습니다.
  pause
  exit /b 1
)
call "%INSTALLER%" %*
exit /b %ERRORLEVEL%
