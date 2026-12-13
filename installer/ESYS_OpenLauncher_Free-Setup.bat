@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free Installer
set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "SCRIPT_URL=https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/main/installer/ESYS_OpenLauncher_Free-Setup.ps1"

> "%LOG%" echo ============================================================
>>"%LOG%" echo ESYS_OpenLauncher_Free Installer
>>"%LOG%" echo Started: %DATE% %TIME%
>>"%LOG%" echo ============================================================

echo ============================================================
echo   ESYS_OpenLauncher_Free Installer
echo ============================================================
echo.
echo 로그 파일: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 (
  set "RC=1"
  >>"%LOG%" echo [ERROR] Windows PowerShell을 찾을 수 없습니다.
  goto :FAILED
)

del "%SCRIPT%" >nul 2>&1
echo [1/2] GitHub에서 최신 설치 스크립트 다운로드 중...
>>"%LOG%" echo [1/2] Downloading installer script...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; try { Invoke-WebRequest -UseBasicParsing -Uri '%SCRIPT_URL%' -OutFile '%SCRIPT%'; if (!(Test-Path -LiteralPath '%SCRIPT%') -or (Get-Item -LiteralPath '%SCRIPT%').Length -lt 1000) { throw '다운로드된 설치 스크립트가 없거나 파일 크기가 비정상입니다.' }; Write-Output '[OK] 다운로드 완료'; exit 0 } catch { Write-Output ('[다운로드 오류] ' + $_.Exception.Message); exit 1 }" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :FAILED
if not exist "%SCRIPT%" (
  set "RC=1"
  >>"%LOG%" echo [ERROR] Downloaded PS1 file is missing.
  goto :FAILED
)

echo [2/2] 설치 스크립트 실행 중...
>>"%LOG%" echo [2/2] Running PowerShell installer...
set "OCM_SETUP_LOG_CAPTURE=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "OCM_SETUP_LOG_CAPTURE="
>>"%LOG%" echo.
>>"%LOG%" echo Installer exit code: %RC%
>>"%LOG%" echo Finished: %DATE% %TIME%

if "%RC%"=="0" (
  echo.
  echo [완료] 설치 프로그램이 정상 종료되었습니다.
  echo 로그: "%LOG%"
  echo.
  pause
  exit /b 0
)

:FAILED
echo.
echo [오류] 설치 프로그램이 실패했습니다. 종료 코드: %RC%
echo 로그 파일: "%LOG%"
echo.
if exist "%LOG%" type "%LOG%"
echo.
echo 오류 확인을 위해 이 창을 닫기 전에 로그 파일을 보관해 주세요.
pause
exit /b 1
