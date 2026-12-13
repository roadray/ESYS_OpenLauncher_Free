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

where curl.exe >nul 2>&1
if errorlevel 1 (
  set "RC=1"
  >>"%LOG%" echo [ERROR] curl.exe를 찾을 수 없습니다. Windows 업데이트 또는 네트워크 환경을 확인하세요.
  goto :FAILED
)

del "%SCRIPT%" >nul 2>&1
echo [1/2] GitHub에서 최신 설치 스크립트 다운로드 중...
>>"%LOG%" echo [1/2] Downloading installer script...
curl.exe --fail --location --silent --show-error --retry 2 --connect-timeout 20 "%SCRIPT_URL%" --output "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :FAILED
if not exist "%SCRIPT%" (
  set "RC=1"
  >>"%LOG%" echo [ERROR] Downloaded PS1 file is missing.
  goto :FAILED
)
for %%F in ("%SCRIPT%") do if %%~zF LSS 1000 (
  set "RC=1"
  >>"%LOG%" echo [ERROR] Downloaded PS1 file is too small.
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
