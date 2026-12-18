[CmdletBinding()]
param(
    [string]$PythonPath = '',
    [switch]$Clean
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Builder script revision: v0.5.6
$Root = Split-Path -Parent $PSScriptRoot
$DistRoot = Join-Path $Root 'dist\exe'
$WorkRoot = Join-Path $Root 'build\pyinstaller'
$SpecRoot = Join-Path $Root 'build\spec'
$AppName = 'ESYS_OpenLauncher_Free'
$Log = Join-Path $env:TEMP 'ESYS_OpenLauncher_Free-Build-EXE.log'

function Write-Step([string]$Message) {
    Write-Host $Message -ForegroundColor Cyan
}

function Test-PythonCandidate([string]$Candidate) {
    if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) { return $false }
    try {
        & $Candidate -c "import sys, tkinter; raise SystemExit(0 if (3,10) <= sys.version_info[:2] <= (3,14) else 2)" 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

function Find-Python {
    if ($PythonPath) {
        if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) {
            throw "Python executable not found: $PythonPath"
        }
        $explicit = (Resolve-Path -LiteralPath $PythonPath).Path
        if (-not (Test-PythonCandidate $explicit)) {
            throw 'PythonPath must point to Python 3.10-3.14 with tkinter. Python 3.15 is not supported by the pinned PyInstaller 6.x build.'
        }
        return $explicit
    }

    foreach ($name in @('python.exe', 'python')) {
        $command = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($command) {
            $candidate = $command.Source
            if ([string]::IsNullOrWhiteSpace($candidate)) { $candidate = $command.Path }
            if (Test-PythonCandidate $candidate) { return $candidate }
        }
    }

    $launcher = Get-Command 'py.exe' -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($launcher) {
        foreach ($version in @('3.14', '3.13', '3.12', '3.11', '3.10')) {
            try {
                $candidate = (& $launcher.Source "-$version" -c "import sys, tkinter; print(sys.executable if (3,10) <= sys.version_info[:2] <= (3,14) else '')" 2>$null | Select-Object -Last 1)
                if ($LASTEXITCODE -eq 0 -and $candidate -and (Test-PythonCandidate $candidate.Trim())) {
                    return $candidate.Trim()
                }
            } catch { }
        }
    }

    throw 'Python 3.10-3.14 with tkinter is required. Python 3.15 is not supported by the pinned PyInstaller 6.x build. Install Python 3.12 or use the GitHub Actions EXE build.'
}

try {
    Start-Transcript -Path $Log -Append -Force | Out-Null
    Write-Host '============================================================'
    Write-Host ' ESYS_OpenLauncher_Free - EXE Builder'
    Write-Host '============================================================'

    $Version = (Get-Content -LiteralPath (Join-Path $Root 'VERSION') -Raw).Trim()
    Write-Step "Version: $Version"

    $EntryPoint = Join-Path $Root 'launcher_start.py'
    if (-not (Test-Path -LiteralPath $EntryPoint -PathType Leaf)) {
        throw "Launcher entry point is missing: $EntryPoint"
    }
    $EntryText = Get-Content -LiteralPath $EntryPoint -Raw
    if ($EntryText -match 'runpy\.run_path\s*\(') {
        throw 'Obsolete launcher_start.py detected. Download the latest GitHub source ZIP and extract it to a NEW folder.'
    }
    $EntryHash = (Get-FileHash -LiteralPath $EntryPoint -Algorithm SHA256).Hash
    Write-Step "Entry point SHA256: $EntryHash"

    $PyExe = Find-Python
    Write-Step "Resolved Python executable: $PyExe"

    if ($Clean) {
        Remove-Item -LiteralPath $DistRoot, $WorkRoot, $SpecRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
    New-Item -ItemType Directory -Path $DistRoot, $WorkRoot, $SpecRoot -Force | Out-Null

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
    $IconGeneratorPath = Join-Path $WorkRoot 'generate_esys_icon.py'
    Set-Content -LiteralPath $IconGeneratorPath -Value $IconGenerator -Encoding UTF8
    & $PyExe $IconGeneratorPath $Root
    if ($LASTEXITCODE -ne 0) { throw "ESYS icon generation failed with exit code $LASTEXITCODE." }

    $Icon = Join-Path $Root 'assets\openlauncher.ico'
    if (-not (Test-Path -LiteralPath $Icon -PathType Leaf)) {
        throw "ESYS icon file was not generated: $Icon"
    }
    Write-Step "Using ESYS EXE icon: $Icon"

    Write-Step 'Checking PyInstaller...'
    & $PyExe -m pip install --upgrade 'pyinstaller>=6.10,<7'
    if ($LASTEXITCODE -ne 0) { throw "Could not install PyInstaller (exit code $LASTEXITCODE)." }

    & $PyExe -c "import PyInstaller; print('PyInstaller', PyInstaller.__version__)"
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller installation could not be verified.' }

    $PyInstallerArgs = @(
        '-m', 'PyInstaller',
        '--noconfirm', '--clean', '--windowed', '--onedir',
        '--name', $AppName,
        '--paths', (Join-Path $Root 'ocm'),
        '--distpath', $DistRoot,
        '--workpath', $WorkRoot,
        '--specpath', $SpecRoot,
        '--icon', $Icon
    )

    foreach ($folder in @('assets', 'ocm', 'esys', 'data', 'definitions', 'names', 'docs')) {
        $source = Join-Path $Root $folder
        if (Test-Path -LiteralPath $source -PathType Container) {
            $PyInstallerArgs += @('--add-data', ("$source;" + $folder))
        }
    }

    foreach ($file in @('VERSION', 'definitions.json', 'config.example.json', 'LICENSE')) {
        $source = Join-Path $Root $file
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            $PyInstallerArgs += @('--add-data', ("$source;."))
        }
    }

    $PyInstallerArgs += @(
        '--collect-submodules', 'ocm',
        '--hidden-import', 'config',
        '--hidden-import', 'esys',
        '--hidden-import', 'esys_targets',
        '--hidden-import', 'pipeline',
        '--hidden-import', 'updater',
        '--hidden-import', 'appicon',
        '--hidden-import', 'ui_theme',
        '--hidden-import', 'i18n',
        $EntryPoint
    )

    Write-Step 'Building the standalone Windows application...'
    & $PyExe @PyInstallerArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE." }

    $Exe = Join-Path $DistRoot "$AppName\$AppName.exe"
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) {
        throw "Build finished but EXE was not found: $Exe"
    }

    Write-Step 'Running packaged EXE startup self-test...'
    & $Exe --self-test
    $SelfTestExit = $LASTEXITCODE
    if ($SelfTestExit -ne 0) {
        throw "Packaged EXE startup self-test failed with exit code $SelfTestExit."
    }

    $Info = @(
        "Application=$AppName"
        "Version=$Version"
        "Built=$(Get-Date -Format o)"
        'EntryPoint=launcher_start.py'
        'Mode=onedir'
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
