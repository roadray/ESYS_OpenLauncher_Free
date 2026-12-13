[CmdletBinding()]
param(
    [string]$PythonPath = '',
    [switch]$Clean
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$Root = Split-Path -Parent $PSScriptRoot
$DistRoot = Join-Path $Root 'dist\exe'
$WorkRoot = Join-Path $Root 'build\pyinstaller'
$SpecRoot = Join-Path $Root 'build\spec'
$AppName = 'ESYS_OpenLauncher_Free'
$Log = Join-Path $env:TEMP 'ESYS_OpenLauncher_Free-Build-EXE.log'

function Write-Step([string]$Message) { Write-Host $Message -ForegroundColor Cyan }
function Find-Python {
    if ($PythonPath) {
        if (-not (Test-Path -LiteralPath $PythonPath)) { throw "Python executable not found: $PythonPath" }
        return (Resolve-Path -LiteralPath $PythonPath).Path
    }
    foreach ($name in @('python.exe', 'python')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            $candidate = $cmd.Source
            try {
                & $candidate -c "import sys, tkinter; assert sys.version_info >= (3,10)" 2>$null
                if ($LASTEXITCODE -eq 0) { return $candidate }
            } catch { }
        }
    }
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        foreach ($ver in @('3.15','3.14','3.13','3.12','3.11','3.10')) {
            try {
                & $py.Source "-$ver" -c "import sys, tkinter; assert sys.version_info >= (3,10)" 2>$null
                if ($LASTEXITCODE -eq 0) { return "py.exe -$ver" }
            } catch { }
        }
    }
    throw 'Python 3.10+ with tkinter is required. Install Python and rerun this script.'
}

try {
    Start-Transcript -Path $Log -Append -Force | Out-Null
    Write-Host '============================================================'
    Write-Host ' ESYS_OpenLauncher_Free - EXE Builder'
    Write-Host '============================================================'
    $Version = (Get-Content -LiteralPath (Join-Path $Root 'VERSION') -Raw).Trim()
    Write-Step "Version: $Version"
    $Python = Find-Python
    Write-Step "Python: $Python"

    if ($Clean) {
        Remove-Item -LiteralPath $DistRoot, $WorkRoot, $SpecRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
    New-Item -ItemType Directory -Path $DistRoot, $WorkRoot, $SpecRoot -Force | Out-Null

    Write-Step 'Checking PyInstaller...'
    if ($Python -eq 'py.exe') { throw 'Unexpected Python launcher resolution.' }
    if ($Python -like 'py.exe -*') {
        $parts = $Python.Split(' ', [StringSplitOptions]::RemoveEmptyEntries)
        & $parts[0] $parts[1] -m pip install --upgrade 'pyinstaller>=6.10,<7'
        if ($LASTEXITCODE -ne 0) { throw 'Could not install PyInstaller.' }
        $PyArgs = @($parts[1])
        $PyExe = $parts[0]
    } else {
        & $Python -m pip install --upgrade 'pyinstaller>=6.10,<7'
        if ($LASTEXITCODE -ne 0) { throw 'Could not install PyInstaller.' }
        $PyExe = $Python
        $PyArgs = @()
    }

    $PyInstallerArgs = @()
    $PyInstallerArgs += $PyArgs
    $PyInstallerArgs += @('-m','PyInstaller','--noconfirm','--clean','--windowed','--onedir',
        '--name',$AppName,'--paths',(Join-Path $Root 'ocm'),
        '--distpath',$DistRoot,'--workpath',$WorkRoot,'--specpath',$SpecRoot)
    $Icon = Join-Path $Root 'assets\openlauncher.ico'
    if (Test-Path -LiteralPath $Icon) { $PyInstallerArgs += @('--icon',$Icon) }

    foreach ($folder in @('assets','ocm','esys','data','definitions','names','docs')) {
        $source = Join-Path $Root $folder
        if (Test-Path -LiteralPath $source -PathType Container) {
            $PyInstallerArgs += @('--add-data',("$source;" + $folder))
        }
    }
    foreach ($file in @('VERSION','definitions.json','config.example.json','LICENSE')) {
        $source = Join-Path $Root $file
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            $PyInstallerArgs += @('--add-data',("$source;."))
        }
    }
    $PyInstallerArgs += @('--collect-submodules','ocm','--hidden-import','config','--hidden-import','esys',
        '--hidden-import','esys_targets','--hidden-import','pipeline','--hidden-import','updater',
        '--hidden-import','appicon','--hidden-import','ui_theme','--hidden-import','i18n',
        (Join-Path $Root 'launcher_start.py'))

    Write-Step 'Building the standalone Windows application...'
    & $PyExe @Args
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }

    $Exe = Join-Path $DistRoot "$AppName\$AppName.exe"
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { throw "Build finished but EXE was not found: $Exe" }
    $Info = @(
        "Application=$AppName"
        "Version=$Version"
        "Built=$(Get-Date -Format o)"
        "EntryPoint=launcher_start.py"
        "Mode=onedir"
    )
    $Info | Set-Content -LiteralPath (Join-Path (Split-Path $Exe) 'BUILD_INFO.txt') -Encoding UTF8
    Write-Host ''
    Write-Host 'BUILD SUCCESS' -ForegroundColor Green
    Write-Host "EXE: $Exe" -ForegroundColor Green
    Write-Host 'Copy the complete ESYS_OpenLauncher_Free folder; do not copy the EXE alone.'
    Write-Host "Build log: $Log"
    Stop-Transcript | Out-Null
    exit 0
}
catch {
    Write-Host ''
    Write-Host ("BUILD FAILED: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Log: $Log" -ForegroundColor Yellow
    try { Stop-Transcript | Out-Null } catch { }
    exit 1
}
