@echo off
setlocal EnableExtensions

rem Use UTF-8 for Korean console output and input.
chcp 65001 >nul
title ESYS Open Launcher Setup

rem Setup shows its own window, so hide this console window right away.
rem CI, OCM_SETUP_NOGUI=1 (console setup) and the launcher's update (OCM_SETUP_MIN=1, no console) skip this.
if /i "%OCM_SETUP_NOGUI%"=="1" goto CONSOLE_READY
if /i "%GITHUB_ACTIONS%"=="true" goto CONSOLE_READY
if /i "%CI%"=="true" goto CONSOLE_READY
if "%OCM_SETUP_MIN%"=="1" goto CONSOLE_READY
set "OCM_SETUP_MIN=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "try { Add-Type -Namespace OcmSetup -Name Con -MemberDefinition '[DllImport(\"kernel32.dll\")] public static extern IntPtr GetConsoleWindow(); [DllImport(\"user32.dll\")] public static extern bool ShowWindow(IntPtr h, int n);'; [void][OcmSetup.Con]::ShowWindow([OcmSetup.Con]::GetConsoleWindow(), 0) } catch { }"
:CONSOLE_READY

set "LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
set "SCRIPT=%TEMP%\ESYS_OpenLauncher_Free-Setup.ps1"
set "RC=1"
set "REPO_API=https://api.github.com/repos/roadray/ESYS_OpenLauncher_Free/contents/installer/ESYS_OpenLauncher_Free-Setup.ps1?ref=main"

> "%LOG%" echo ESYS Open Launcher setup started
>>"%LOG%" echo Date: %DATE% %TIME%
>>"%LOG%" echo Checking Windows tools

echo ESYS Open Launcher Setup
echo Version: v0.9.10
echo Log: "%LOG%"
echo.

where powershell.exe >nul 2>&1
if errorlevel 1 goto POWERSHELL_MISSING

echo Checking latest installer script on GitHub...
>>"%LOG%" echo Installer version: v0.9.10
>>"%LOG%" echo Checking GitHub main branch for the latest PS1

del "%SCRIPT%" >nul 2>&1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ua=@{ 'User-Agent'='ESYS_OpenLauncher_Free-Setup' }; try { $api='%REPO_API%'; $r=Invoke-RestMethod -Uri $api -Headers @{ 'User-Agent'='ESYS_OpenLauncher_Free-Setup'; 'Accept'='application/vnd.github+json' } -TimeoutSec 30; if (-not $r.content -or -not $r.sha) { throw 'GitHub API did not return PS1 content and blob SHA.' }; $bytes=[Convert]::FromBase64String(($r.content -replace '\s','')); $header=[Text.Encoding]::ASCII.GetBytes(('blob ' + $bytes.Length + [char]0)); $all=New-Object byte[] ($header.Length + $bytes.Length); [Array]::Copy($header,0,$all,0,$header.Length); [Array]::Copy($bytes,0,$all,$header.Length,$bytes.Length); $sha=[BitConverter]::ToString(([Security.Cryptography.SHA1]::Create()).ComputeHash($all)).Replace('-','').ToLowerInvariant(); if ($sha -ne $r.sha) { throw ('Git blob SHA-1 mismatch. Expected ' + $r.sha + ', got ' + $sha) }; [IO.File]::WriteAllBytes('%SCRIPT%', $bytes); Write-Output ('GitHub PS1 verified. Blob SHA: ' + $sha); Write-Output ('GitHub file URL: ' + $r.html_url); exit 0 } catch { if ($_.Exception.Message -like '*mismatch*') { Write-Error $_; exit 1 }; Write-Output ('GitHub API not usable now (' + $_.Exception.Message + '): downloading the PS1 of the main commit without the API.') }; try { $w=Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/roadray/ESYS_OpenLauncher_Free.git/info/refs?service=git-upload-pack' -Headers $ua -TimeoutSec 30; $c=$w.Content; if ($c -is [byte[]]) { $c=[Text.Encoding]::ASCII.GetString($c) }; $m=[regex]::Match([string]$c,'([0-9a-f]{40}) refs/heads/main'); if (-not $m.Success) { throw 'main branch not found on GitHub' }; $commit=$m.Groups[1].Value; Invoke-WebRequest -UseBasicParsing -Uri ('https://raw.githubusercontent.com/roadray/ESYS_OpenLauncher_Free/' + $commit + '/installer/ESYS_OpenLauncher_Free-Setup.ps1') -Headers $ua -TimeoutSec 60 -OutFile '%SCRIPT%'; Write-Output ('GitHub PS1 downloaded from main commit ' + $commit + ' (no API).'); exit 0 } catch { Write-Error $_; exit 1 }" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" goto DOWNLOAD_FAILED
if not exist "%SCRIPT%" goto DOWNLOAD_FAILED
for %%F in ("%SCRIPT%") do if %%~zF LSS 1000 goto DOWNLOAD_FAILED

echo Latest GitHub PS1 downloaded.
echo Installer version: v0.9.10
>>"%LOG%" echo Latest GitHub PS1 downloaded ^(Git blob SHA-1 verified when the GitHub API was used^).
echo Starting PowerShell installer...
>>"%LOG%" echo Starting PowerShell installer
set "OCM_SETUP_LOG_CAPTURE=1"
set "PS1_STARTED=1"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT%" >>"%LOG%" 2>&1
set "RC=%ERRORLEVEL%"
set "OCM_SETUP_LOG_CAPTURE="

>>"%LOG%" echo PowerShell exit code: %RC%
if not "%RC%"=="0" goto FAILED

echo.
echo Setup completed successfully.
echo See log: "%LOG%"
exit /b 0

:POWERSHELL_MISSING
set "RC=1"
>>"%LOG%" echo ERROR: powershell.exe was not found
goto FAILED

:DOWNLOAD_FAILED
set "RC=1"
>>"%LOG%" echo ERROR: Could not retrieve or verify the latest PS1 from GitHub main.
goto FAILED

:FAILED
rem Without a visible console, say so in a message box. Errors inside the setup window were already shown there.
if not "%OCM_SETUP_MIN%"=="1" goto FAILED_CONSOLE
if "%PS1_STARTED%"=="1" exit /b 1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "Add-Type -AssemblyName System.Windows.Forms; [void][System.Windows.Forms.MessageBox]::Show('Setup could not download the installer from GitHub. Check the internet connection and try again.' + [char]10 + [char]10 + 'Log: ' + $env:LOG, 'ESYS_OpenLauncher_Free Setup', 'OK', 'Error')"
if exist "%LOG%" start "" notepad.exe "%LOG%"
exit /b 1

:FAILED_CONSOLE
echo.
echo Setup failed. Exit code: %RC%
echo Log: "%LOG%"
echo.
if exist "%LOG%" type "%LOG%"
echo.
pause
exit /b 1
