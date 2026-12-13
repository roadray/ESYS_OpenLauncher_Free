@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free Installer

set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1"

echo ============================================================
echo   ESYS_OpenLauncher_Free Installer
echo ============================================================
echo.
echo GitHub에서 최신 설치 스크립트를 다운로드합니다.
echo Log: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Windows PowerShell을 찾을 수 없습니다.
  goto :FAILED
)

del "%LOG%" "%SCRIPT%" >nul 2>&1

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command ^
 "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; try { Invoke-WebRequest -UseBasicParsing -Uri '%SCRIPT_URL%' -OutFile '%SCRIPT%'; if (!(Test-Path '%SCRIPT%') -or (Get-Item '%SCRIPT%').Length -lt 1000) { throw '설치 스크립트 다운로드가 올바르지 않습니다.' }; $env:OCM_SETUP_LOG='%LOG%'; & '%SCRIPT%' *>&1 | Tee-Object -FilePath '%LOG%'; if ($Error.Count -gt 0) { throw ($Error[0] | Out-String) }; if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { exit $LASTEXITCODE } } catch { $_ | Out-String | Tee-Object -FilePath '%LOG%' -Append; exit 1 }"
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
  echo [완료] 설치 프로그램이 정상 종료되었습니다.
  echo 로그: "%LOG%"
  echo.
  pause
  exit /b 0
)

:FAILED
echo [오류] 설치 프로그램이 실패했습니다. 종료 코드: %RC%
echo 로그: "%LOG%"
if exist "%LOG%" (
  echo.
  type "%LOG%"
)
echo.
echo 오류 화면을 닫지 말고 로그와 함께 확인해 주세요.
pause
exit /b 1
