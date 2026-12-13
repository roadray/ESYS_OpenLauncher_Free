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
        $explicitPython = (Resolve-Path -LiteralPath $PythonPath).Path
        & $explicitPython -c "import sys, tkinter; assert (3,10) <= sys.version_info[:2] <= (3,14)"
        if ($LASTEXITCODE -ne 0) { throw 'PythonPath must point to Python 3.10-3.14 with tkinter; Python 3.15 is not supported by the pinned PyInstaller 6.x build tool.' }
        return $explicitPython
    }
    foreach ($name in @('python.exe', 'python')) {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        if ($cmd) {
            $candidate = $cmd.Source
            try {
                & $candidate -c "import sys, tkinter; assert (3,10) <= sys.version_info[:2] <= (3,14)" 2>$null
                if ($LASTEXITCODE -eq 0) { return $candidate }
            } catch { }
        }
    }
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        foreach ($ver in @('3.12','3.13','3.14','3.11','3.10')) {
            try {
                & $py.Source "-$ver" -c "import sys, tkinter; assert (3,10) <= sys.version_info[:2] <= (3,14)" 2>$null
                if ($LASTEXITCODE -eq 0) { return "py.exe -$ver" }
            } catch { }
        }
    }
    throw 'Python 3.10-3.14 with tkinter is required. Python 3.15 is not yet supported by the pinned PyInstaller 6.x build tool. Use GitHub Actions (Build Windows EXE) or install Python 3.12.'
}

try {
    Start-Transcript -Path $Log -Append -Force | Out-Null
    Write-Host '============================================================'
    Write-Host ' ESYS_OpenLauncher_Free - EXE Builder'
    Write-Host '============================================================'
    $Version = (Get-Content -LiteralPath (Join-Path $Root 'VERSION') -Raw).Trim()
    Write-Step "Version: $Version"
    $EntryPoint = Join-Path $Root 'launcher_start.py'
    if (-not (Test-Path -LiteralPath $EntryPoint -PathType Leaf)) { throw "Launcher entry point is missing: $EntryPoint" }
    $EntryText = Get-Content -LiteralPath $EntryPoint -Raw
    if ($EntryText -match 'runpy\.run_path\s*\(') { throw 'Obsolete launcher_start.py detected (runpy.run_path). Download the latest GitHub source ZIP and extract it to a NEW folder before building.' }
    $EntryHash = (Get-FileHash -LiteralPath $EntryPoint -Algorithm SHA256).Hash
    Write-Step "Entry point SHA256: $EntryHash"
    $Python = Find-Python
    Write-Step "Python: $Python"

    if ($Clean) {
        Remove-Item -LiteralPath $DistRoot, $WorkRoot, $SpecRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
    New-Item -ItemType Directory -Path $DistRoot, $WorkRoot, $SpecRoot -Force | Out-Null

    # Resolve the selected Python command before any Python subprocess is started.
    if ($Python -like 'py.exe -*') {
        $parts = $Python.Split(' ', [StringSplitOptions]::RemoveEmptyEntries)
        $LauncherCommand = Get-Command $parts[0] -ErrorAction Stop
        $PyExe = $LauncherCommand.Source
        if ([string]::IsNullOrWhiteSpace($PyExe)) { $PyExe = $LauncherCommand.Definition }
        $PyArgs = @($parts[1])
    } else {
        $PythonCommand = Get-Command $Python -ErrorAction SilentlyContinue
        if ($PythonCommand -and -not [string]::IsNullOrWhiteSpace($PythonCommand.Source)) {
            $PyExe = $PythonCommand.Source
        } elseif (Test-Path -LiteralPath $Python -PathType Leaf) {
            $PyExe = (Resolve-Path -LiteralPath $Python).Path
        } else {
            throw "Selected Python executable could not be resolved to a command: $Python"
        }
        $PyArgs = @()
    }
    if ([string]::IsNullOrWhiteSpace($PyExe) -or -not (Test-Path -LiteralPath $PyExe -PathType Leaf)) {
        throw "Python command path is invalid: $PyExe"
    }
    Write-Step "Resolved Python executable: $PyExe"
    Write-Step "Python launcher arguments: $($PyArgs -join ' ')"

    # Generate the branded ESYS ICO/PNG before PyInstaller reads the icon.
    # appicon.py normally writes to workspace/branding in a Git checkout;
    # force the build assets directory so the executable icon path is stable.
    Write-Step 'Generating ESYS application icon...'
    $IconGenerator = @'
import os, sys
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, "ocm"))
import appicon
appicon.ASSETS = os.path.join(root, "assets")
if not appicon.ensure_esys_assets():
    raise SystemExit("Could not generate ESYS icon assets")
print("Generated:", appicon.ICO)
'@
    try {
        & "$PyExe" @PyArgs -c $IconGenerator $Root
    } catch {
        throw "Could not start Python for ESYS icon generation. Executable='$PyExe'; arguments='$($PyArgs -join ' ')'; details=$($_.Exception.Message)"
    }
    if ($LASTEXITCODE -ne 0) { throw 'ESYS icon generation failed.' }
    $Icon = Join-Path $Root 'assets\openlauncher.ico'
    if (-not (Test-Path -LiteralPath $Icon -PathType Leaf)) { throw "ESYS icon file was not generated: $Icon" }
    Write-Step "Using ESYS EXE icon: $Icon"

    Write-Step 'Checking PyInstaller...'
    & $PyExe @PyArgs -m pip install --upgrade 'pyinstaller>=6.10,<7'
    if ($LASTEXITCODE -ne 0) { throw 'Could not install PyInstaller. Check Python/pip compatibility and internet access.' }
    & $PyExe @PyArgs -c "import PyInstaller; print('PyInstaller', PyInstaller.__version__)"
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller installation could not be verified.' }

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
    Write-Step 'Source: checked-out GitHub repository contents (same script is used by GitHub Actions).'
    & $PyExe @PyInstallerArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }

    $Exe = Join-Path $DistRoot "$AppName\$AppName.exe"
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { throw "Build finished but EXE was not found: $Exe" }
    Write-Step 'Running packaged EXE startup self-test...'
    & $Exe --self-test
    $SelfTestExit = $LASTEXITCODE
    if ($SelfTestExit -ne 0) { throw "Packaged EXE startup self-test failed with exit code $SelfTestExit. See the build log and launcher startup log." }
    Write-Host 'Packaged EXE startup self-test passed.' -ForegroundColor Green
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
    Write-Host 'GitHub build: Actions > Build Windows EXE > Run workflow > download artifact.'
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
