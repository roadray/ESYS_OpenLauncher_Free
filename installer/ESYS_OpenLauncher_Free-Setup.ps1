$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$SetupLog = Join-Path $env:TEMP 'ESYS_OpenLauncher_Free-Setup.log'
$TranscriptStarted = $false
# When launched by the BAT wrapper, stdout/stderr are redirected to the log
# from the very first step. Avoid opening the same file with Start-Transcript.
if ($env:OCM_SETUP_LOG_CAPTURE -ne '1') {
    try {
        Start-Transcript -Path $SetupLog -Append -Force | Out-Null
        $TranscriptStarted = $true
    } catch {
        Write-Warning "설치 로그를 시작하지 못했습니다: $($_.Exception.Message)"
    }
}
trap {
    Write-Host ""
    Write-Host "[설치 오류] $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "로그 파일: $SetupLog" -ForegroundColor Yellow
    if ($TranscriptStarted) {
        try { Stop-Transcript | Out-Null } catch { }
        $TranscriptStarted = $false
    }
    break
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
$Repo = 'roadray/ESYS_OpenLauncher_Free'
$RepoUrl = 'https://github.com/roadray/ESYS_OpenLauncher_Free'
$ApiUrl = 'https://api.github.com/repos/roadray/ESYS_OpenLauncher_Free'
$Quiet = $env:OCM_SETUP_QUIET -eq '1'
$Keep = @('workspace', 'config.json')

function Say($t, $c = 'Gray') { Write-Host $t -ForegroundColor $c }
function Ask($q, $default) {
    if ($Quiet) { return $default }
    $a = Read-Host "$q [$default]"
    if ([string]::IsNullOrWhiteSpace($a)) { return $default }
    return $a.Trim()
}
function Fail($t) { Say "`n[오류] $t" 'Red'; throw $t }

function Get-GitHubHeaders {
    # Repository is public: use anonymous GitHub API access.
    # This avoids expired local gh tokens or credential helpers breaking setup.
    return @{
        'User-Agent' = 'ESYS_OpenLauncher_Free-Setup'
        'Accept' = 'application/vnd.github+json'
        'X-GitHub-Api-Version' = '2022-11-28'
    }
}

function Test-Python315 {
    param([string]$Exe)
    if (-not $Exe -or -not (Test-Path -LiteralPath $Exe)) { return $false }
    try {
        $probe = 'import sys, tkinter; print(sys.version_info[0]); print(sys.version_info[1]); print(sys.executable)'
        $output = @(& $Exe -c $probe 2>&1)
        if ($LASTEXITCODE -ne 0 -or $output.Count -lt 3) { return $false }
        return ([int]$output[0] -eq 3 -and [int]$output[1] -eq 15)
    } catch { return $false }
}

function Find-Python315 {
    $candidates = New-Object System.Collections.Generic.List[string]

    # First inspect registered Python Launcher runtimes, but never trust a
    # registration until its executable and tkinter have both been tested.
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $pyLauncher) { $pyLauncher = Get-Command py -ErrorAction SilentlyContinue }
    if ($pyLauncher) {
        try {
            $listed = @(& $pyLauncher.Source -0p 2>$null)
            foreach ($line in $listed) {
                if ($line -match '3\.15.*?([A-Za-z]:\\.*python\.exe)\s*$') {
                    $candidatePath = $Matches[1].Trim()
                    if (Test-Path -LiteralPath $candidatePath) { $candidates.Add($candidatePath) }
                }
            }
            }
        } catch { }
    }

    $standard = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python315\python.exe'
    $candidates.Add($standard)
    foreach ($candidate in $candidates) {
        if (Test-Python315 -Exe $candidate) { return $candidate }
    }
    return $null
}

function Install-Python315 {
    Say 'Python 3.15 is not available. Installing Python 3.15 automatically...' 'Yellow'
    $installManager = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $installManager) { $installManager = Get-Command py -ErrorAction SilentlyContinue }

    if ($installManager) {
        Say 'Using Python install manager: py install 3.15'
        & $installManager.Source install 3.15
        $managerExit = $LASTEXITCODE
        if ($managerExit -eq 0) {
            Start-Sleep -Seconds 2
            $found = Find-Python315
            if ($found) { return $found }
        }
        Say "Python install manager did not provide a working Python 3.15 (exit code: $managerExit)." 'Yellow'
    }

    # Fallback to the official python.org 64-bit installer, not a third-party
    # package source. The installer is downloaded to TEMP and verified by exit.
    $installer = Join-Path $env:TEMP 'python-3.15.3-amd64.exe'
    $installerUrl = 'https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.exe'
    Say 'Downloading the official Python 3.15.3 installer from python.org...'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $installerUrl -OutFile $installer -UseBasicParsing
        if (-not (Test-Path -LiteralPath $installer) -or (Get-Item -LiteralPath $installer).Length -lt 10MB) {
            Fail 'The official Python 3.15.3 installer download is incomplete.'
        }
        $process = Start-Process -FilePath $installer -ArgumentList @('/quiet','InstallAllUsers=0','PrependPath=1','Include_launcher=1','Include_tcltk=1','Include_test=0') -Wait -PassThru
        if ($process.ExitCode -ne 0) { Fail "Python 3.15.3 installer returned exit code $($process.ExitCode)." }
        Refresh-PythonEnvironment
        Start-Sleep -Seconds 3
        $found = Find-Python315
        if ($found) { return $found }
    } catch {
        Fail ("Python 3.15 automatic installation failed: " + $_.Exception.Message)
    } finally {
        Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
    }
    Fail 'Python 3.15 installation finished, but a working Python 3.15 with tkinter could not be detected.'
}

Say 'ESYS_OpenLauncher_Free 설치 프로그램' 'Cyan'
Say 'Installer build: Python315-only-r2' 'DarkGray'
Say '버전: GitHub 최신 커밋'
Say "저장소: $RepoUrl`n"
$default = if ($env:OCM_SETUP_DIR) { $env:OCM_SETUP_DIR } else { Join-Path $env:LOCALAPPDATA 'ESYS_OpenLauncher_Free' }
$dir = [IO.Path]::GetFullPath((Ask '설치 폴더' $default))
$upgrade = Test-Path (Join-Path $dir 'openlauncher.py')
if (Test-Path (Join-Path $dir '.git')) { Fail 'Git으로 복제한 폴더입니다. 해당 폴더에서는 git pull로 업데이트하세요.' }
if ((Test-Path $dir) -and -not $upgrade -and (Get-ChildItem $dir -Force | Select-Object -First 1)) {
    Fail '선택한 폴더가 비어 있지 않고 기존 설치 폴더도 아닙니다. 새 폴더를 선택하세요.'
}

function Refresh-PythonEnvironment {
    # winget may update PATH/registrations; refresh this PowerShell process.
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath) -join ';'
}

# Python 3.12/winget fallback removed. This installer requires Python 3.15 only.

$py = Find-Python315
if (-not $py) {
    $py = Install-Python315
}
if (-not $py -or -not (Test-Python315 -Exe $py)) {
    Fail 'A working Python 3.15 installation with tkinter is required.'
}

$pyw = Join-Path (Split-Path $py) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pyw)) { $pyw = $py }
Say "Python 3.15: $py"

$tmp = Join-Path $env:TEMP ("esys-openlauncher-setup-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'source.zip'
    $tag = $env:OCM_SETUP_TAG
    $sourceCommit = $env:OCM_SETUP_COMMIT
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $GitHubHeaders = Get-GitHubHeaders

    if (-not $env:OCM_SETUP_ZIP) {
        Say 'GitHub 저장소 인증 및 접근 권한 확인 중...'
        try {
            $null = Invoke-RestMethod -Uri $ApiUrl -Headers $GitHubHeaders -UseBasicParsing
        } catch {
            $statusCode = 0
            try { $statusCode = [int]$_.Exception.Response.StatusCode } catch { }
            if ($statusCode -eq 401) {
                Fail "GitHub API 요청이 인증 오류로 거부되었습니다. 잠시 후 다시 시도하세요."
            } elseif ($statusCode -eq 403) {
                Fail "GitHub API 접근이 제한되었습니다. 잠시 후 다시 시도하거나 네트워크 연결을 확인하세요."
            } elseif ($statusCode -eq 404) {
                Fail "저장소가 없거나 공개 저장소를 찾을 수 없습니다. 저장소 주소와 공개 설정을 확인하세요."
            } else {
                Fail ("GitHub 저장소 확인에 실패했습니다. 네트워크와 인증 상태를 확인하세요. " + $_.Exception.Message)
            }
        }
    }

    if ($env:OCM_SETUP_ZIP) {
        Say '지정한 ZIP 파일을 사용합니다.'
        Copy-Item $env:OCM_SETUP_ZIP $zip
    } elseif ($sourceCommit) {
        if ($env:OCM_SETUP_BRANCH -notin @('main', 'v0-testing')) { Fail '허용되지 않은 업데이트 브랜치입니다.' }
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail 'GitHub 커밋 SHA 형식이 올바르지 않습니다.' }
        Say "GitHub 커밋 $($sourceCommit.Substring(0,8)) 다운로드 중..."
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$sourceCommit" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    } elseif ($tag) {
        if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?$') {
            Fail "지원하지 않는 버전 태그입니다: $tag"
        }
        Say "$tag 버전을 다운로드합니다."
        try {
            $tagResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/$tag" -Headers $GitHubHeaders -UseBasicParsing
            $sourceCommit = $tagResponse.sha
        } catch {
            Fail ("GitHub 태그에 접근할 수 없습니다. 공개 저장소 접근이 실패했습니다. 인터넷 연결 또는 GitHub API 제한 여부를 확인하세요. " + $_.Exception.Message)
        }
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$tag" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    } else {
        Say 'GitHub main 브랜치의 최신 소스를 확인하고 다운로드합니다.'
        try {
            $commitResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/main" -Headers $GitHubHeaders -UseBasicParsing
            $sourceCommit = $commitResponse.sha
        } catch {
            Fail ("GitHub main 브랜치에 접근할 수 없습니다. 비공개 저장소라면 'gh auth login'을 실행하거나 GH_TOKEN을 설정하세요. " + $_.Exception.Message)
        }
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail 'GitHub 최신 커밋 정보를 확인하지 못했습니다.' }
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$sourceCommit" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    }

    $extract = Join-Path $tmp 'extract'
    New-Item -ItemType Directory -Path $extract | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    if (-not (Test-Path (Join-Path $entry.Directory.FullName 'launcher_start.py'))) {
        Fail '다운로드한 소스에 launcher_start.py가 없습니다. GitHub 소스 패키지를 확인하세요.'
    }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.3' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    if ($sourceCommit -and $sourceCommit -match '^[0-9a-fA-F]{40}$') {
        Set-Content -LiteralPath (Join-Path $dir '.source_commit') -Value $sourceCommit.ToLowerInvariant() -Encoding ASCII
    }
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
    $iconScript = Join-Path $dir 'assets\make_icon.py'
    if (Test-Path $iconScript) {
        Say 'ESYS 아이콘 생성 중...'
        & $py $iconScript
        if ($LASTEXITCODE -ne 0) { Say '아이콘 생성에 실패했습니다. 런처 실행 시 다시 생성합니다.' 'Yellow' }
    }
} finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

if ($env:OCM_SETUP_NO_SHORTCUTS -ne '1') {
    $shell = New-Object -ComObject WScript.Shell
    $places = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))
    foreach ($place in $places) {
        if (-not (Test-Path $place)) { New-Item -ItemType Directory $place -Force | Out-Null }
        $lnk = $shell.CreateShortcut((Join-Path $place 'ESYS_OpenLauncher_Free.lnk'))
        $lnk.TargetPath = $pyw
        $lnk.Arguments = '"' + (Join-Path $dir 'launcher_start.py') + '"'
        $lnk.WorkingDirectory = $dir
        $ico = Join-Path $dir 'assets\openlauncher.ico'
        if (Test-Path $ico) { $lnk.IconLocation = $ico }
        $lnk.Description = 'ESYS_OpenLauncher_Free - ESYS Edition'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process -FilePath $pyw -ArgumentList ('"' + (Join-Path $dir 'launcher_start.py') + '"') -WorkingDirectory $dir
}
if ($TranscriptStarted) {
    Stop-Transcript | Out-Null
    $TranscriptStarted = $false
}
) {
                    $candidates.Add($Matches.path)
                }
            }
        } catch { }
    }

    $standard = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python315\python.exe'
    $candidates.Add($standard)
    foreach ($candidate in $candidates) {
        if (Test-Python315 -Exe $candidate) { return $candidate }
    }
    return $null
}

function Install-Python315 {
    Say 'Python 3.15 is not available. Installing Python 3.15 automatically...' 'Yellow'
    $installManager = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $installManager) { $installManager = Get-Command py -ErrorAction SilentlyContinue }

    if ($installManager) {
        Say 'Using Python install manager: py install 3.15'
        & $installManager.Source install 3.15
        $managerExit = $LASTEXITCODE
        if ($managerExit -eq 0) {
            Start-Sleep -Seconds 2
            $found = Find-Python315
            if ($found) { return $found }
        }
        Say "Python install manager did not provide a working Python 3.15 (exit code: $managerExit)." 'Yellow'
    }

    # Fallback to the official python.org 64-bit installer, not a third-party
    # package source. The installer is downloaded to TEMP and verified by exit.
    $installer = Join-Path $env:TEMP 'python-3.15.3-amd64.exe'
    $installerUrl = 'https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.exe'
    Say 'Downloading the official Python 3.15.3 installer from python.org...'
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Invoke-WebRequest -Uri $installerUrl -OutFile $installer -UseBasicParsing
        if (-not (Test-Path -LiteralPath $installer) -or (Get-Item -LiteralPath $installer).Length -lt 10MB) {
            Fail 'The official Python 3.15.3 installer download is incomplete.'
        }
        $process = Start-Process -FilePath $installer -ArgumentList @('/quiet','InstallAllUsers=0','PrependPath=1','Include_launcher=1','Include_tcltk=1','Include_test=0') -Wait -PassThru
        if ($process.ExitCode -ne 0) { Fail "Python 3.15.3 installer returned exit code $($process.ExitCode)." }
        Refresh-PythonEnvironment
        Start-Sleep -Seconds 3
        $found = Find-Python315
        if ($found) { return $found }
    } catch {
        Fail ("Python 3.15 automatic installation failed: " + $_.Exception.Message)
    } finally {
        Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
    }
    Fail 'Python 3.15 installation finished, but a working Python 3.15 with tkinter could not be detected.'
}

Say 'ESYS_OpenLauncher_Free 설치 프로그램' 'Cyan'
Say 'Installer build: Python315-only-r2' 'DarkGray'
Say '버전: GitHub 최신 커밋'
Say "저장소: $RepoUrl`n"
$default = if ($env:OCM_SETUP_DIR) { $env:OCM_SETUP_DIR } else { Join-Path $env:LOCALAPPDATA 'ESYS_OpenLauncher_Free' }
$dir = [IO.Path]::GetFullPath((Ask '설치 폴더' $default))
$upgrade = Test-Path (Join-Path $dir 'openlauncher.py')
if (Test-Path (Join-Path $dir '.git')) { Fail 'Git으로 복제한 폴더입니다. 해당 폴더에서는 git pull로 업데이트하세요.' }
if ((Test-Path $dir) -and -not $upgrade -and (Get-ChildItem $dir -Force | Select-Object -First 1)) {
    Fail '선택한 폴더가 비어 있지 않고 기존 설치 폴더도 아닙니다. 새 폴더를 선택하세요.'
}

function Refresh-PythonEnvironment {
    # winget may update PATH/registrations; refresh this PowerShell process.
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath) -join ';'
}

# Python 3.12/winget fallback removed. This installer requires Python 3.15 only.

$py = Find-Python315
if (-not $py) {
    $py = Install-Python315
}
if (-not $py -or -not (Test-Python315 -Exe $py)) {
    Fail 'A working Python 3.15 installation with tkinter is required.'
}

$pyw = Join-Path (Split-Path $py) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pyw)) { $pyw = $py }
Say "Python 3.15: $py"

$tmp = Join-Path $env:TEMP ("esys-openlauncher-setup-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory $tmp | Out-Null
try {
    $zip = Join-Path $tmp 'source.zip'
    $tag = $env:OCM_SETUP_TAG
    $sourceCommit = $env:OCM_SETUP_COMMIT
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $GitHubHeaders = Get-GitHubHeaders

    if (-not $env:OCM_SETUP_ZIP) {
        Say 'GitHub 저장소 인증 및 접근 권한 확인 중...'
        try {
            $null = Invoke-RestMethod -Uri $ApiUrl -Headers $GitHubHeaders -UseBasicParsing
        } catch {
            $statusCode = 0
            try { $statusCode = [int]$_.Exception.Response.StatusCode } catch { }
            if ($statusCode -eq 401) {
                Fail "GitHub API 요청이 인증 오류로 거부되었습니다. 잠시 후 다시 시도하세요."
            } elseif ($statusCode -eq 403) {
                Fail "GitHub API 접근이 제한되었습니다. 잠시 후 다시 시도하거나 네트워크 연결을 확인하세요."
            } elseif ($statusCode -eq 404) {
                Fail "저장소가 없거나 공개 저장소를 찾을 수 없습니다. 저장소 주소와 공개 설정을 확인하세요."
            } else {
                Fail ("GitHub 저장소 확인에 실패했습니다. 네트워크와 인증 상태를 확인하세요. " + $_.Exception.Message)
            }
        }
    }

    if ($env:OCM_SETUP_ZIP) {
        Say '지정한 ZIP 파일을 사용합니다.'
        Copy-Item $env:OCM_SETUP_ZIP $zip
    } elseif ($sourceCommit) {
        if ($env:OCM_SETUP_BRANCH -notin @('main', 'v0-testing')) { Fail '허용되지 않은 업데이트 브랜치입니다.' }
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail 'GitHub 커밋 SHA 형식이 올바르지 않습니다.' }
        Say "GitHub 커밋 $($sourceCommit.Substring(0,8)) 다운로드 중..."
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$sourceCommit" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    } elseif ($tag) {
        if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?$') {
            Fail "지원하지 않는 버전 태그입니다: $tag"
        }
        Say "$tag 버전을 다운로드합니다."
        try {
            $tagResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/$tag" -Headers $GitHubHeaders -UseBasicParsing
            $sourceCommit = $tagResponse.sha
        } catch {
            Fail ("GitHub 태그에 접근할 수 없습니다. 공개 저장소 접근이 실패했습니다. 인터넷 연결 또는 GitHub API 제한 여부를 확인하세요. " + $_.Exception.Message)
        }
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$tag" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    } else {
        Say 'GitHub main 브랜치의 최신 소스를 확인하고 다운로드합니다.'
        try {
            $commitResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/main" -Headers $GitHubHeaders -UseBasicParsing
            $sourceCommit = $commitResponse.sha
        } catch {
            Fail ("GitHub main 브랜치에 접근할 수 없습니다. 비공개 저장소라면 'gh auth login'을 실행하거나 GH_TOKEN을 설정하세요. " + $_.Exception.Message)
        }
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail 'GitHub 최신 커밋 정보를 확인하지 못했습니다.' }
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$sourceCommit" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
        if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
    }

    $extract = Join-Path $tmp 'extract'
    New-Item -ItemType Directory -Path $extract | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    if (-not (Test-Path (Join-Path $entry.Directory.FullName 'launcher_start.py'))) {
        Fail '다운로드한 소스에 launcher_start.py가 없습니다. GitHub 소스 패키지를 확인하세요.'
    }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.3' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    if ($sourceCommit -and $sourceCommit -match '^[0-9a-fA-F]{40}$') {
        Set-Content -LiteralPath (Join-Path $dir '.source_commit') -Value $sourceCommit.ToLowerInvariant() -Encoding ASCII
    }
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
    $iconScript = Join-Path $dir 'assets\make_icon.py'
    if (Test-Path $iconScript) {
        Say 'ESYS 아이콘 생성 중...'
        & $py $iconScript
        if ($LASTEXITCODE -ne 0) { Say '아이콘 생성에 실패했습니다. 런처 실행 시 다시 생성합니다.' 'Yellow' }
    }
} finally {
    Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
}

if ($env:OCM_SETUP_NO_SHORTCUTS -ne '1') {
    $shell = New-Object -ComObject WScript.Shell
    $places = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))
    foreach ($place in $places) {
        if (-not (Test-Path $place)) { New-Item -ItemType Directory $place -Force | Out-Null }
        $lnk = $shell.CreateShortcut((Join-Path $place 'ESYS_OpenLauncher_Free.lnk'))
        $lnk.TargetPath = $pyw
        $lnk.Arguments = '"' + (Join-Path $dir 'launcher_start.py') + '"'
        $lnk.WorkingDirectory = $dir
        $ico = Join-Path $dir 'assets\openlauncher.ico'
        if (Test-Path $ico) { $lnk.IconLocation = $ico }
        $lnk.Description = 'ESYS_OpenLauncher_Free - ESYS Edition'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process -FilePath $pyw -ArgumentList ('"' + (Join-Path $dir 'launcher_start.py') + '"') -WorkingDirectory $dir
}
if ($TranscriptStarted) {
    Stop-Transcript | Out-Null
    $TranscriptStarted = $false
}
