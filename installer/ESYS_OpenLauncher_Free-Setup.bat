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
echo 로그 파일: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 (
  echo [오류] Windows PowerShell을 찾을 수 없습니다.
  goto :FAILED
)

del "%LOG%" "%SCRIPT%" >nul 2>&1

echo [1/2] 설치 스크립트 다운로드 중...
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; try { Invoke-WebRequest -UseBasicParsing -Uri '%SCRIPT_URL%' -OutFile '%SCRIPT%'; if (!(Test-Path -LiteralPath '%SCRIPT%') -or (Get-Item -LiteralPath '%SCRIPT%').Length -lt 1000) { throw '다운로드된 설치 스크립트가 없거나 파일 크기가 비정상입니다.' }; Write-Host '[OK] 다운로드 완료' -ForegroundColor Green; exit 0 } catch { Write-Host ('[다운로드 오류] ' + $_.Exception.Message) -ForegroundColor Red; exit 1 }"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto :FAILED
if not exist "%SCRIPT%" (
  set "RC=1"
  goto :FAILED
)

echo.
echo [2/2] 설치 스크립트를 별도 PowerShell 세션에서 실행합니다.
echo 설치가 끝나도 PowerShell 창을 바로 닫지 않습니다.
echo 오류가 있으면 해당 창의 메시지와 로그 파일을 확인해 주세요.
echo.

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -NoExit -Command "& { try { Start-Transcript -Path '%LOG%' -Force | Out-Null; & '%SCRIPT%'; Write-Host ''; Write-Host '[설치 스크립트 종료]' -ForegroundColor Green } catch { Write-Host ''; Write-Host ('[설치 오류] ' + $_.Exception.Message) -ForegroundColor Red; ($_ | Out-String) | Write-Host } finally { try { Stop-Transcript | Out-Null } catch {} }; Write-Host ''; Write-Host '이 창의 내용을 확인한 뒤 exit를 입력하면 닫힙니다.' -ForegroundColor Yellow }"
set "RC=%ERRORLEVEL%"

echo.
echo PowerShell 설치 세션이 종료되었습니다.
echo 로그: "%LOG%"
if not "%RC%"=="0" echo PowerShell 종료 코드: %RC%
echo.
pause
exit /b %RC%

:FAILED
echo.
echo [오류] 설치 준비 단계가 실패했습니다.
echo 종료 코드: %RC%
echo 로그: "%LOG%"
if exist "%LOG%" (
  echo.
  type "%LOG%"
)
echo.
echo 오류 내용을 확인한 뒤 아무 키나 누르세요.
pause
exit /b 1
