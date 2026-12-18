$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Installer script revision: v0.5.1
# Shows a setup window (folder, shortcuts, progress, log). Without a desktop (CI) or with OCM_SETUP_NOGUI=1 it runs in
# the console as before. Environment: OCM_SETUP_DIR, OCM_SETUP_QUIET (update: no questions), OCM_SETUP_ZIP,
# OCM_SETUP_TAG, OCM_SETUP_COMMIT + OCM_SETUP_BRANCH, OCM_SETUP_NO_SHORTCUTS, OCM_SETUP_NO_LAUNCH, OCM_SETUP_NOGUI.
# For tests only: OCM_SETUP_PYTHON (a Python with tkinter to use instead of 3.15), OCM_SETUP_SNAPSHOT (PNG prefix).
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
    exit 1
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
try {
    [Console]::InputEncoding = $utf8
    [Console]::OutputEncoding = $utf8
} catch { }
$OutputEncoding = $utf8
$Repo = 'roadray/ESYS_OpenLauncher_Free'
$RepoUrl = 'https://github.com/roadray/ESYS_OpenLauncher_Free'
$ApiUrl = 'https://api.github.com/repos/roadray/ESYS_OpenLauncher_Free'
$Quiet = $env:OCM_SETUP_QUIET -eq '1'
$Keep = @('workspace', 'config.json', '.installed_at')
$default = if ($env:OCM_SETUP_DIR) { $env:OCM_SETUP_DIR } else { Join-Path $env:LOCALAPPDATA 'ESYS_OpenLauncher_Free' }

# ------------------------------------------------------------------ window or console
$Gui = $false
if ($env:OCM_SETUP_NOGUI -ne '1' -and $env:GITHUB_ACTIONS -ne 'true' -and $env:CI -ne 'true' -and
    [Environment]::UserInteractive) {
    try {
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        $Gui = $true
    } catch { $Gui = $false }
}
$script:Form = $null
$script:CancelRequested = $false
$script:NoCancel = $false
$script:Installing = $false

# The window's own texts follow the launcher's UI language (config.json of an existing install) or Windows.
$Lang = 'en'
try {
    $cfgFile = Join-Path $default 'config.json'
    if (Test-Path -LiteralPath $cfgFile) {
        $uiLang = (Get-Content -LiteralPath $cfgFile -Raw -Encoding UTF8 | ConvertFrom-Json).ui_language
        if ($uiLang) { $Lang = if ($uiLang -eq 'ko') { 'ko' } else { 'en' } }
        else { $Lang = 'ko' }      # the launcher's default language
    } elseif ((Get-UICulture).Name -like 'ko*') { $Lang = 'ko' }
} catch { if ((Get-UICulture).Name -like 'ko*') { $Lang = 'ko' } }
$Texts = @{
    ko = @{
        TitleInstall = 'ESYS_OpenLauncher_Free 설치'
        TitleUpdate  = 'ESYS_OpenLauncher_Free 업데이트'
        Intro        = 'BMW E-Sys용 무료 오픈 소스 런처입니다. GitHub에서 최신 버전을 받아 설치합니다.'
        IntroUpdate  = '새 버전을 받아 설치하고 있습니다. 작업 폴더와 설정은 그대로 유지됩니다.'
        Folder       = '설치 폴더'
        Browse       = '찾아보기...'
        PickFolder   = 'ESYS_OpenLauncher_Free를 설치할 폴더를 선택하세요'
        Shortcuts    = '바탕 화면과 시작 메뉴에 바로가기 만들기'
        Launch       = '설치가 끝나면 런처 실행'
        Install      = '설치'
        Cancel       = '취소'
        Close        = '닫기'
        OpenLog      = '로그 열기'
        Ready        = '설치 폴더를 확인한 뒤 [설치]를 누르세요.'
        Done         = '설치가 완료되었습니다.'
        DoneUpdate   = '업데이트가 완료되었습니다.'
        Starting     = '런처를 실행합니다...'
        Failed       = '설치하지 못했습니다'
        CancelAsk    = '설치를 취소할까요?'
        CannotCancel = '지금은 파일을 교체하는 중이라 취소할 수 없습니다. 잠시만 기다려 주세요.'
        Cancelled    = '설치를 취소했습니다.'
        Downloaded   = '다운로드 중... {0:N1} MB'
        NeedFolder   = '설치 폴더를 입력하세요.'
    }
    en = @{
        TitleInstall = 'ESYS_OpenLauncher_Free Setup'
        TitleUpdate  = 'ESYS_OpenLauncher_Free Update'
        Intro        = 'Free, open-source launcher for BMW E-Sys. Setup downloads the latest version from GitHub.'
        IntroUpdate  = 'Installing the new version. Your workspace and settings are kept.'
        Folder       = 'Install folder'
        Browse       = 'Browse...'
        PickFolder   = 'Choose the folder to install ESYS_OpenLauncher_Free in'
        Shortcuts    = 'Create Desktop and Start menu shortcuts'
        Launch       = 'Start the launcher when setup is done'
        Install      = 'Install'
        Cancel       = 'Cancel'
        Close        = 'Close'
        OpenLog      = 'Open log'
        Ready        = 'Check the install folder, then press Install.'
        Done         = 'Setup is complete.'
        DoneUpdate   = 'The update is complete.'
        Starting     = 'Starting the launcher...'
        Failed       = 'Setup failed'
        CancelAsk    = 'Cancel setup?'
        CannotCancel = 'Files are being replaced right now, so setup can''t be cancelled. Please wait a moment.'
        Cancelled    = 'Setup was cancelled.'
        Downloaded   = 'Downloading... {0:N1} MB'
        NeedFolder   = 'Enter an install folder.'
    }
}
function L($key) { return $Texts[$Lang][$key] }

# Keep the window responsive between (and during) the long steps, and stop at the next step after Cancel.
function Pump {
    if (-not $script:Form) { return }
    [System.Windows.Forms.Application]::DoEvents()
    if ($script:CancelRequested -and -not $script:NoCancel) { throw (L 'Cancelled') }
}
function Set-Progress([int]$pct) {
    if (-not $script:Form) { return }
    $script:Bar.Style = 'Continuous'
    $script:Bar.Value = [Math]::Max(0, [Math]::Min(100, $pct))
    Pump
}

function Say($t, $c = 'Gray') {
    Write-Host $t -ForegroundColor $c
    if ($script:Form) {
        $line = ([string]$t).Trim()
        if ($line) {
            $script:LogBox.AppendText($line + "`r`n")
            $script:Status.Text = ($line -split "`n")[0]
            $script:Status.ForeColor = if ($c -in @('Red')) { [System.Drawing.Color]::Firebrick }
                                       elseif ($c -in @('Green')) { [System.Drawing.Color]::ForestGreen }
                                       else { [System.Drawing.SystemColors]::ControlText }
        }
        Pump
    }
}
function Ask($q, $default) {
    if ($Quiet -or $Gui) { return $default }
    $a = Read-Host "$q [$default]"
    if ([string]::IsNullOrWhiteSpace($a)) { return $default }
    return $a.Trim()
}
function Fail($t) { Say "`n[오류] $t" 'Red'; throw $t }

# Download a file. In the window it runs in the background so the window keeps drawing and shows the size so far.
function Save-Url([string]$Url, [string]$OutFile, $Headers) {
    if (-not $script:Form) {
        if ($Headers) { Invoke-WebRequest -Uri $Url -Headers $Headers -OutFile $OutFile -UseBasicParsing }
        else { Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing }
        return
    }
    $wc = New-Object System.Net.WebClient
    if ($Headers) { foreach ($k in $Headers.Keys) { $wc.Headers[$k] = $Headers[$k] } }
    $task = $wc.DownloadFileTaskAsync([Uri]$Url, $OutFile)
    $script:Bar.Style = 'Marquee'
    try {
        while (-not $task.IsCompleted) {
            try {
                if (Test-Path -LiteralPath $OutFile) {
                    $mb = (Get-Item -LiteralPath $OutFile).Length / 1MB
                    $script:Status.Text = (L 'Downloaded') -f $mb
                }
            } catch { }
            if ($script:CancelRequested) { $wc.CancelAsync() }
            Pump
            Start-Sleep -Milliseconds 80
        }
        if ($task.IsFaulted) { throw $task.Exception.GetBaseException() }
        if ($task.IsCanceled) { throw (L 'Cancelled') }
    } finally {
        $wc.Dispose()
        $script:Bar.Style = 'Continuous'
    }
}

# Wait for a process without freezing the window.
function Wait-ProcessUI($Process) {
    while (-not $Process.HasExited) {
        Pump
        Start-Sleep -Milliseconds 100
    }
    $Process.WaitForExit()
}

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
        if ($env:OCM_SETUP_PYTHON -and $Exe -eq $env:OCM_SETUP_PYTHON) { return ([int]$output[0] -eq 3) }
        return ([int]$output[0] -eq 3 -and [int]$output[1] -eq 15)
    } catch { return $false }
}

function Find-Python315 {
    if ($env:OCM_SETUP_PYTHON -and (Test-Python315 -Exe $env:OCM_SETUP_PYTHON)) { return $env:OCM_SETUP_PYTHON }
    $candidates = New-Object System.Collections.Generic.List[string]

    # Read registered runtimes, then validate each executable directly.
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $pyLauncher) { $pyLauncher = Get-Command py -ErrorAction SilentlyContinue }
    if ($pyLauncher) {
        try {
            $listed = @(& $pyLauncher.Source -0p 2>$null)
            foreach ($line in $listed) {
                if ($line -match '(?i)([A-Z]:\\.*?python\.exe)\s*$') {
                    $candidatePath = $Matches[1].Trim()
                    if ((Test-Path -LiteralPath $candidatePath) -and -not $candidates.Contains($candidatePath)) {
                        $candidates.Add($candidatePath)
                    }
                }
            }
        } catch { }
    }

    # Standard per-user installation path and matching versioned directories.
    $pythonRoot = Join-Path $env:LOCALAPPDATA 'Programs\Python'
    $standard = Join-Path $pythonRoot 'Python315\python.exe'
    if (-not $candidates.Contains($standard)) { $candidates.Add($standard) }
    if (Test-Path -LiteralPath $pythonRoot) {
        Get-ChildItem -LiteralPath $pythonRoot -Directory -Filter 'Python315*' -ErrorAction SilentlyContinue | ForEach-Object {
            $candidate = Join-Path $_.FullName 'python.exe'
            if (-not $candidates.Contains($candidate)) { $candidates.Add($candidate) }
        }
    }

    foreach ($candidate in $candidates) {
        Pump
        if (Test-Python315 -Exe $candidate) { return $candidate }
    }
    return $null
}

function Refresh-PythonEnvironment {
    # winget may update PATH/registrations; refresh this PowerShell process.
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath) -join ';'
}

function Install-Python315 {
    Say 'Python 3.15 is not available. Installing Python 3.15 automatically...' 'Yellow'
    $installManager = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $installManager) { $installManager = Get-Command py -ErrorAction SilentlyContinue }

    if ($installManager) {
        Say 'Using Python install manager: py install 3.15'
        if ($script:Form) {
            $p = Start-Process -FilePath $installManager.Source -ArgumentList @('install', '3.15') -WindowStyle Hidden -PassThru
            Wait-ProcessUI $p
            $managerExit = $p.ExitCode
        } else {
            & $installManager.Source install 3.15
            $managerExit = $LASTEXITCODE
        }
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
        Save-Url $installerUrl $installer $null
        if (-not (Test-Path -LiteralPath $installer) -or (Get-Item -LiteralPath $installer).Length -lt 10MB) {
            Fail 'The official Python 3.15.3 installer download is incomplete.'
        }
        Say 'Installing Python 3.15.3...'
        $process = Start-Process -FilePath $installer -ArgumentList @('/quiet','InstallAllUsers=0','PrependPath=1','Include_launcher=1','Include_tcltk=1','Include_test=0') -PassThru
        Wait-ProcessUI $process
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

# ------------------------------------------------------------------ the installation itself
# Returns @{ Dir; Version; Pyw }. Throws on any error (the window shows it, the console trap logs it).
function Invoke-Setup([string]$dir, [bool]$MakeShortcuts) {
    Say 'ESYS_OpenLauncher_Free 설치 프로그램' 'Cyan'
    Say 'Installer build: v0.5.1' 'DarkGray'
    Say '버전: GitHub 최신 커밋'
    Say "저장소: $RepoUrl"
    Say "설치 폴더: $dir"
    Set-Progress 3
    if (Test-Path (Join-Path $dir '.git')) { Fail 'Git으로 복제한 폴더입니다. 해당 폴더에서는 git pull로 업데이트하세요.' }

    # Recognize an existing launcher installation even if one of its main files
    # was removed or damaged. This allows repair/upgrade without rejecting it.
    $upgradeMarkers = @('openlauncher.py', 'launcher_start.py', '.installed_at', '.source_commit')
    $upgrade = $false
    foreach ($marker in $upgradeMarkers) {
        if (Test-Path -LiteralPath (Join-Path $dir $marker)) { $upgrade = $true; break }
    }

    # Never overwrite an unrelated non-empty directory. If the default path is
    # occupied by unrelated files, automatically choose a clean sibling folder.
    if ((Test-Path -LiteralPath $dir -PathType Container) -and -not $upgrade -and
        (Get-ChildItem -LiteralPath $dir -Force | Select-Object -First 1)) {
        $baseDir = $dir
        $suffix = 2
        do {
            $dir = "$baseDir-$suffix"
            $suffix++
        } while (Test-Path -LiteralPath $dir)
        Say '기존 폴더에 다른 파일이 있어 안전하게 새 설치 폴더를 선택했습니다.' 'Yellow'
        Say "새 설치 위치: $dir" 'Yellow'
    }

    # Python 3.12/winget fallback removed. This installer requires Python 3.15 only.
    Say 'Python 3.15 확인 중...'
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
    Set-Progress 15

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
        Set-Progress 20

        if ($env:OCM_SETUP_ZIP) {
            Say '지정한 ZIP 파일을 사용합니다.'
            Copy-Item $env:OCM_SETUP_ZIP $zip
        } elseif ($sourceCommit) {
            if ($env:OCM_SETUP_BRANCH -notin @('main', 'v0-testing')) { Fail '허용되지 않은 업데이트 브랜치입니다.' }
            if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail 'GitHub 커밋 SHA 형식이 올바르지 않습니다.' }
            Say "GitHub 커밋 $($sourceCommit.Substring(0,8)) 다운로드 중..."
            Save-Url "$ApiUrl/zipball/$sourceCommit" $zip $GitHubHeaders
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
            Save-Url "$ApiUrl/zipball/$tag" $zip $GitHubHeaders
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
            Save-Url "$ApiUrl/zipball/$sourceCommit" $zip $GitHubHeaders
            if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail 'GitHub에서 받은 소스 ZIP 파일이 너무 작습니다.' }
        }
        Say ('다운로드 완료 ({0:N1} MB)' -f ((Get-Item -LiteralPath $zip).Length / 1MB))
        Set-Progress 60

        Say '압축을 푸는 중...'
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
        $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.5.1' }
        Set-Progress 70

        # From here on files are replaced: a cancel now would leave a half-updated folder.
        if ($upgrade) {
            Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
            $script:NoCancel = $true
            Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
        } else {
            Say "$version 설치 중..." 'Yellow'
            $script:NoCancel = $true
            New-Item -ItemType Directory $dir -Force | Out-Null
        }
        Set-Progress 75
        Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | ForEach-Object {
            Copy-Item -LiteralPath $_.FullName -Destination $dir -Recurse -Force
            Pump
        }
        Set-Progress 88
        # Also place the current installer scripts in the launcher install root for easy access.
        $installerSource = Join-Path $new 'installer'
        foreach ($installerName in @('ESYS_OpenLauncher_Free-Setup.ps1', 'ESYS_OpenLauncher_Free-Setup.bat')) {
            $installerFile = Join-Path $installerSource $installerName
            if (Test-Path -LiteralPath $installerFile -PathType Leaf) {
                Copy-Item -LiteralPath $installerFile -Destination (Join-Path $dir $installerName) -Force
                Say ("설치 폴더의 설치 파일 업데이트: " + $installerName)
            } else {
                Say ("설치 파일을 찾을 수 없어 건너뜁니다: " + $installerName) 'Yellow'
            }
        }
        # Refresh the installation timestamp on every successful install or launcher update.
        # This is displayed on the launcher's Home > Updates card.
        $installStamp = Join-Path $dir '.installed_at'
        $installDateUtc = [DateTime]::UtcNow
        $installDateUtc.ToString('o', [Globalization.CultureInfo]::InvariantCulture) |
            Set-Content -LiteralPath $installStamp -Encoding ASCII
        Say ("설치/업데이트 날짜 갱신: " + $installDateUtc.ToLocalTime().ToString('yyyy-MM-dd'))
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
        Set-Progress 94
    } finally {
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }

    if ($MakeShortcuts) {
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
    Set-Progress 100
    Say "설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
    Say "설치 위치: $dir"
    return @{ Dir = $dir; Version = $version; Pyw = $pyw }
}

function Start-Launcher($result) {
    Start-Process -FilePath $result.Pyw -ArgumentList ('"' + (Join-Path $result.Dir 'launcher_start.py') + '"') -WorkingDirectory $result.Dir
}

# ------------------------------------------------------------------ the setup window
function Save-Snapshot([string]$suffix) {
    if (-not $env:OCM_SETUP_SNAPSHOT -or -not $script:Form) { return }
    try {
        $bmp = New-Object System.Drawing.Bitmap($script:Form.Width, $script:Form.Height)
        $script:Form.DrawToBitmap($bmp, (New-Object System.Drawing.Rectangle(0, 0, $script:Form.Width, $script:Form.Height)))
        $bmp.Save($env:OCM_SETUP_SNAPSHOT + $suffix + '.png', [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
    } catch { }
}

function P($x, $y) { return New-Object System.Drawing.Point([int]($x * $script:Scale), [int]($y * $script:Scale)) }
function Z($w, $h) { return New-Object System.Drawing.Size([int]($w * $script:Scale), [int]($h * $script:Scale)) }

function Show-SetupWindow {
    try {
        Add-Type -Namespace OcmSetup -Name Dpi -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
        [OcmSetup.Dpi]::SetProcessDPIAware() | Out-Null
    } catch { }
    [System.Windows.Forms.Application]::EnableVisualStyles()
    # Positions below are for 100 % (96 DPI); scale them for this screen. Fonts in points scale by themselves.
    $script:Scale = 1.0
    try {
        $g = [System.Drawing.Graphics]::FromHwnd([IntPtr]::Zero)
        $script:Scale = [Math]::Max(1.0, $g.DpiX / 96.0)
        $g.Dispose()
    } catch { }
    $update = $Quiet
    $font = New-Object System.Drawing.Font('Malgun Gothic', 9)
    $form = New-Object System.Windows.Forms.Form
    $form.Text = if ($update) { L 'TitleUpdate' } else { L 'TitleInstall' }
    $form.AutoScaleMode = 'None'
    $form.Font = $font
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.StartPosition = 'CenterScreen'
    $H = if ($update) { 380 } else { 480 }
    $form.ClientSize = (Z (640) ($H))
    $form.BackColor = [System.Drawing.Color]::White
    try {
        $iconPath = Join-Path $default 'assets\openlauncher.ico'
        if (Test-Path -LiteralPath $iconPath) { $form.Icon = New-Object System.Drawing.Icon($iconPath) }
    } catch { }

    $title = New-Object System.Windows.Forms.Label
    $title.Text = $form.Text
    $title.Font = New-Object System.Drawing.Font('Malgun Gothic', 15, [System.Drawing.FontStyle]::Bold)
    $title.Location = (P (24) (18))
    $title.Size = (Z (592) (34))
    $form.Controls.Add($title)
    $intro = New-Object System.Windows.Forms.Label
    $intro.Text = if ($update) { L 'IntroUpdate' } else { L 'Intro' }
    $intro.ForeColor = [System.Drawing.Color]::DimGray
    $intro.Location = (P (26) (56))
    $intro.Size = (Z (590) (40))
    $form.Controls.Add($intro)

    $y = 100
    $folderBox = $null; $shortcutBox = $null; $launchBox = $null; $browse = $null
    if (-not $update) {
        $folderLabel = New-Object System.Windows.Forms.Label
        $folderLabel.Text = L 'Folder'
        $folderLabel.Font = New-Object System.Drawing.Font('Malgun Gothic', 9, [System.Drawing.FontStyle]::Bold)
        $folderLabel.Location = (P (24) ($y))
        $folderLabel.AutoSize = $true
        $form.Controls.Add($folderLabel)
        $folderBox = New-Object System.Windows.Forms.TextBox
        $folderBox.Text = $default
        $folderBox.Location = (P (24) (($y + 24)))
        $folderBox.Size = (Z (478) (26))
        $form.Controls.Add($folderBox)
        $browse = New-Object System.Windows.Forms.Button
        $browse.Text = L 'Browse'
        $browse.Location = (P (510) (($y + 22)))
        $browse.Size = (Z (106) (29))
        $browse.Add_Click({
            $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
            $dlg.Description = L 'PickFolder'
            $dlg.ShowNewFolderButton = $true
            $parent = Split-Path -Parent $folderBox.Text
            if ($parent -and (Test-Path -LiteralPath $parent)) { $dlg.SelectedPath = $parent }
            if ($dlg.ShowDialog($form) -eq 'OK') {
                # a chosen parent folder gets its own ESYS_OpenLauncher_Free subfolder, like the default
                $picked = $dlg.SelectedPath
                if ((Split-Path -Leaf $picked) -ne 'ESYS_OpenLauncher_Free') { $picked = Join-Path $picked 'ESYS_OpenLauncher_Free' }
                $folderBox.Text = $picked
            }
        })
        $form.Controls.Add($browse)
        $shortcutBox = New-Object System.Windows.Forms.CheckBox
        $shortcutBox.Text = L 'Shortcuts'
        $shortcutBox.Checked = $env:OCM_SETUP_NO_SHORTCUTS -ne '1'
        $shortcutBox.Location = (P (26) (($y + 62)))
        $shortcutBox.AutoSize = $true
        $form.Controls.Add($shortcutBox)
        $launchBox = New-Object System.Windows.Forms.CheckBox
        $launchBox.Text = L 'Launch'
        $launchBox.Checked = $env:OCM_SETUP_NO_LAUNCH -ne '1'
        $launchBox.Location = (P (26) (($y + 88)))
        $launchBox.AutoSize = $true
        $form.Controls.Add($launchBox)
        $y += 124
    }

    $bar = New-Object System.Windows.Forms.ProgressBar
    $bar.Location = (P (24) ($y))
    $bar.Size = (Z (592) (20))
    $bar.Minimum = 0; $bar.Maximum = 100; $bar.MarqueeAnimationSpeed = 30
    $form.Controls.Add($bar)
    $status = New-Object System.Windows.Forms.Label
    $status.Text = if ($update) { '' } else { L 'Ready' }
    $status.Location = (P (24) (($y + 26)))
    $status.Size = (Z (592) (22))
    $status.AutoEllipsis = $true
    $form.Controls.Add($status)
    $logBox = New-Object System.Windows.Forms.TextBox
    $logBox.Multiline = $true
    $logBox.ReadOnly = $true
    $logBox.ScrollBars = 'Vertical'
    $logBox.BackColor = [System.Drawing.Color]::FromArgb(248, 248, 248)
    $logBox.Font = New-Object System.Drawing.Font('Consolas', 8.5)
    $logBox.Location = (P (24) (($y + 52)))
    $logBox.Size = (Z (592) (($H - $y - 52 - 58)))
    $form.Controls.Add($logBox)

    $btnY = $H - 44
    $openLog = New-Object System.Windows.Forms.Button
    $openLog.Text = L 'OpenLog'
    $openLog.Location = (P (24) ($btnY))
    $openLog.Size = (Z (110) (30))
    $openLog.Visible = $false
    $openLog.Add_Click({ if (Test-Path -LiteralPath $SetupLog) { Start-Process notepad.exe -ArgumentList ('"' + $SetupLog + '"') } })
    $form.Controls.Add($openLog)
    $install = New-Object System.Windows.Forms.Button
    $install.Text = L 'Install'
    $install.Location = (P (394) ($btnY))
    $install.Size = (Z (106) (30))
    $install.Visible = -not $update
    $form.Controls.Add($install)
    $close = New-Object System.Windows.Forms.Button
    $close.Text = L 'Cancel'
    $close.Location = (P (510) ($btnY))
    $close.Size = (Z (106) (30))
    $close.Add_Click({ $form.Close() })
    $form.Controls.Add($close)
    $form.AcceptButton = $install

    $script:Form = $form; $script:Bar = $bar; $script:Status = $status; $script:LogBox = $logBox
    $script:Failed = $false; $script:Result = $null

    $form.Add_FormClosing({
        param($sender, $e)
        if (-not $script:Installing) { return }
        $e.Cancel = $true
        if ($script:NoCancel) {
            [System.Windows.Forms.MessageBox]::Show($form, (L 'CannotCancel'), $form.Text, 'OK', 'Information') | Out-Null
        } elseif ([System.Windows.Forms.MessageBox]::Show($form, (L 'CancelAsk'), $form.Text, 'YesNo', 'Question') -eq 'Yes') {
            $script:CancelRequested = $true
        }
    })

    $run = {
        if ($folderBox -and -not $folderBox.Text.Trim()) {
            [System.Windows.Forms.MessageBox]::Show($form, (L 'NeedFolder'), $form.Text, 'OK', 'Warning') | Out-Null
            return
        }
        $script:Installing = $true
        $script:CancelRequested = $false
        $script:NoCancel = $false
        foreach ($c in @($folderBox, $browse, $shortcutBox, $launchBox, $install)) { if ($c) { $c.Enabled = $false } }
        $openLog.Visible = $false
        $logBox.Clear()
        $status.ForeColor = [System.Drawing.SystemColors]::ControlText
        $makeShortcuts = if ($shortcutBox) { $shortcutBox.Checked } else { $env:OCM_SETUP_NO_SHORTCUTS -ne '1' }
        $launch = if ($launchBox) { $launchBox.Checked } else { $env:OCM_SETUP_NO_LAUNCH -ne '1' }
        $target = if ($folderBox) { $folderBox.Text.Trim() } else { $default }
        try {
            $script:Result = Invoke-Setup ([IO.Path]::GetFullPath($target)) $makeShortcuts
            $script:Failed = $false
            $status.Text = if ($update) { L 'DoneUpdate' } else { L 'Done' }
            $status.ForeColor = [System.Drawing.Color]::ForestGreen
            Save-Snapshot '-2'
            if ($launch) {
                $status.Text = $status.Text + ' ' + (L 'Starting')
                Pump
                Start-Launcher $script:Result
                $script:Installing = $false
                $script:CloseTimer = New-Object System.Windows.Forms.Timer
                $script:CloseTimer.Interval = 1500
                $script:CloseTimer.Add_Tick({ $this.Stop(); $script:Form.Close() })
                $script:CloseTimer.Start()
            } elseif ($env:OCM_SETUP_SNAPSHOT) {
                $script:Installing = $false
                $form.Close()                   # test hook
            }
        } catch {
            $script:Failed = $true
            $msg = $_.Exception.Message
            Write-Host "[설치 오류] $msg" -ForegroundColor Red
            $logBox.AppendText("[" + (L 'Failed') + "] " + $msg + "`r`n")
            $status.Text = (L 'Failed') + ': ' + $msg
            $status.ForeColor = [System.Drawing.Color]::Firebrick
            $bar.Style = 'Continuous'
            $openLog.Visible = $true
            Save-Snapshot '-2'
            if ($env:OCM_SETUP_SNAPSHOT) { $script:Installing = $false; $form.Close() }
            # nothing was replaced yet: the user can fix the folder and try again
            if (-not $script:NoCancel) {
                foreach ($c in @($folderBox, $browse, $shortcutBox, $launchBox, $install)) { if ($c) { $c.Enabled = $true } }
            }
        } finally {
            $script:Installing = $false
            $close.Text = L 'Close'
            $close.Enabled = $true
        }
    }
    $install.Add_Click($run)
    $form.Add_Shown({
        $form.Activate()
        Save-Snapshot '-1'
        if ($update) {
            # an update starts by itself; a short delay lets the window draw first
            $script:StartTimer = New-Object System.Windows.Forms.Timer
            $script:StartTimer.Interval = 200
            $script:StartTimer.Add_Tick({ $this.Stop(); & $run })
            $script:StartTimer.Start()
        } elseif ($env:OCM_SETUP_SNAPSHOT) {
            $form.Close()                       # test hook: picture of the start page only
        }
    })
    [void]$form.ShowDialog()
    $script:Form = $null
    return (-not $script:Failed)
}

# ------------------------------------------------------------------ run
if ($Gui) {
    $ok = Show-SetupWindow
    if ($TranscriptStarted) {
        Stop-Transcript | Out-Null
        $TranscriptStarted = $false
    }
    if (-not $ok) { exit 1 }
    exit 0
}

$dir = [IO.Path]::GetFullPath((Ask '설치 폴더' $default))
$result = Invoke-Setup $dir ($env:OCM_SETUP_NO_SHORTCUTS -ne '1')
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Launcher $result
}
if ($TranscriptStarted) {
    Stop-Transcript | Out-Null
    $TranscriptStarted = $false
}
