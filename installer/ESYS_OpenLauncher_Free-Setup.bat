@echo off
setlocal EnableExtensions
chcp 65001 >nul
title ESYS_OpenLauncher_Free Installer
set "OCM_SETUP_SELF=%~f0"
set "OCM_SETUP_PS1=%TEMP%\ESYS_OpenLauncher_Free-Setup-%RANDOM%-%RANDOM%.ps1"
set "OCM_SETUP_LOG=%TEMP%\ESYS_OpenLauncher_Free-Setup.log"
echo ============================================================
echo   ESYS_OpenLauncher_Free 설치 프로그램
echo ============================================================
echo.
echo [1/3] 설치 스크립트 준비 중...
where powershell.exe >nul 2>&1
if errorlevel 1 goto :failed
powershell.exe -NoLogo -NoProfile -NoExit -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try { $raw=[IO.File]::ReadAllText($env:OCM_SETUP_SELF); $mark='#'+'PS-START'; $pos=$raw.IndexOf($mark); if($pos -lt 0){ throw 'Embedded PowerShell section not found' }; $body=$raw.Substring($pos+9); $pre=[string]::Join([Environment]::NewLine,@('$ErrorActionPreference = ''Stop''','Start-Transcript -LiteralPath $env:OCM_SETUP_LOG -Force | Out-Null')); $post=[Environment]::NewLine+'Stop-Transcript | Out-Null'; [IO.File]::WriteAllText($env:OCM_SETUP_PS1,$pre+[Environment]::NewLine+$body+$post,[Text.UTF8Encoding]::new($true)) } catch { Write-Host ('[BOOTSTRAP ERROR] '+$_.Exception.Message) -ForegroundColor Red; exit 1 }"
if errorlevel 1 goto :failed
if not exist "%OCM_SETUP_PS1%" goto :failed
echo [2/3] 설치 프로그램 실행 중...
echo 로그 파일: %OCM_SETUP_LOG%
echo.
powershell.exe -NoLogo -NoProfile -NoExit -ExecutionPolicy Bypass -File "%OCM_SETUP_PS1%"
set "RC=%ERRORLEVEL%"
del "%OCM_SETUP_PS1%" >nul 2>&1
if not "%RC%"=="0" goto :failed
echo.
echo [3/3] 설치 프로그램이 정상 종료되었습니다.
echo 아무 키나 누르면 창이 닫힙니다.
pause >nul
exit /b 0
:failed
echo.
echo 설치가 중단되었습니다. 오류 내용을 확인하세요.
echo 로그: %OCM_SETUP_LOG%
echo 아무 키나 누르면 창이 닫힙니다.
pause >nul
exit /b 1

#PS-START
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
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
    $headers = @{
        'User-Agent' = 'ESYS_OpenLauncher_Free-Setup'
        'Accept' = 'application/vnd.github+json'
        'X-GitHub-Api-Version' = '2022-11-28'
    }
    $token = $env:GH_TOKEN
    if ([string]::IsNullOrWhiteSpace($token)) { $token = $env:GITHUB_TOKEN }

    # Prefer an explicitly supplied token, then GitHub CLI.
    # Do not call "git credential fill": its stdin protocol is not reliable
    # through Windows PowerShell pipelines and can terminate the installer.
    if ([string]::IsNullOrWhiteSpace($token) -and (Get-Command gh -ErrorAction SilentlyContinue)) {
        try {
            $ghOutput = & gh auth token 2>$null
            if ($LASTEXITCODE -eq 0 -and $ghOutput) {
                $token = [string]($ghOutput | Select-Object -First 1)
            }
        } catch { }
    }

    if (-not [string]::IsNullOrWhiteSpace($token)) {
        $headers.Authorization = "Bearer $($token.Trim())"
    }
    return $headers
}

function Find-Python {
    $cands = @()
    if (Get-Command py -ErrorAction SilentlyContinue) { $cands += ,@('py', '-3') }
    if (Get-Command python -ErrorAction SilentlyContinue) { $cands += ,@('python') }
    foreach ($d in (Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*", "$env:ProgramFiles\Python3*" -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending)) {
        $exe = Join-Path $d.FullName 'python.exe'
        if (Test-Path $exe) { $cands += ,@($exe) }
    }
    foreach ($c in $cands) {
        try {
            $a = @($c | Select-Object -Skip 1) + @('-c', 'import sys, tkinter; print(sys.executable); print(sys.version_info >= (3, 10))')
            $o = & $c[0] @a 2>$null
            if ($LASTEXITCODE -eq 0 -and $o.Count -ge 2 -and $o[1] -eq 'True') { return $o[0] }
        } catch { }
    }
    return $null
}

Say 'ESYS_OpenLauncher_Free 설치 프로그램' 'Cyan'
Say '버전: GitHub 최신 커밋'
Say "저장소: $RepoUrl`n"
$default = if ($env:OCM_SETUP_DIR) { $env:OCM_SETUP_DIR } else { Join-Path $env:LOCALAPPDATA 'ESYS_OpenLauncher_Free' }
$dir = [IO.Path]::GetFullPath((Ask '설치 폴더' $default))
$upgrade = Test-Path (Join-Path $dir 'openlauncher.py')
if (Test-Path (Join-Path $dir '.git')) { Fail 'Git으로 복제한 폴더입니다. 해당 폴더에서는 git pull로 업데이트하세요.' }
if ((Test-Path $dir) -and -not $upgrade -and (Get-ChildItem $dir -Force | Select-Object -First 1)) {
    Fail '선택한 폴더가 비어 있지 않고 기존 설치 폴더도 아닙니다. 새 폴더를 선택하세요.'
}

$py = Find-Python
if (-not $py) {
    Say 'Python 3.10 이상 및 tkinter가 필요합니다.' 'Yellow'
    if (-not $Quiet -and (Get-Command winget -ErrorAction SilentlyContinue) -and
        ((Ask 'winget으로 Python 3.12를 설치할까요? (y/n)' 'y') -match '^[yY]')) {
        winget install -e --id Python.Python.3.12 --scope user
        $py = Find-Python
    }
    if (-not $py) { Fail "Python을 설치한 뒤 다시 실행하세요: https://www.python.org/downloads/" }
}
$pyw = Join-Path (Split-Path $py) 'pythonw.exe'
if (-not (Test-Path $pyw)) { $pyw = $py }
Say "Python: $py"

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
                Fail "GitHub 인증 토큰이 유효하지 않습니다. 'gh auth login' 후 다시 실행하거나 GH_TOKEN을 새로 설정하세요."
            } elseif ($statusCode -eq 403) {
                Fail "GitHub 접근이 거부되었습니다. 토큰에 저장소 읽기 권한이 있는지 확인하고 'gh auth refresh -h github.com -s repo'를 실행하세요."
            } elseif ($statusCode -eq 404) {
                Fail "저장소가 없거나 비공개 저장소 인증 권한이 없습니다. 'gh auth login' 후 'gh auth refresh -h github.com -s repo'를 실행하세요. 또는 GH_TOKEN에 해당 저장소의 Contents 읽기 권한을 부여하세요."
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
    } elseif ($tag) {
        if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?$') {
            Fail "지원하지 않는 버전 태그입니다: $tag"
        }
        Say "$tag 버전을 다운로드합니다."
        try {
            $tagResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/$tag" -Headers $GitHubHeaders -UseBasicParsing
            $sourceCommit = $tagResponse.sha
        } catch {
            Fail ("GitHub 태그에 접근할 수 없습니다. 비공개 저장소라면 'gh auth login'을 실행하거나 GH_TOKEN을 설정하세요. " + $_.Exception.Message)
        }
        Invoke-WebRequest -Uri "$ApiUrl/zipball/$tag" -Headers $GitHubHeaders -OutFile $zip -UseBasicParsing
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
    }

    $extract = Join-Path $tmp 'extract'
    New-Item -ItemType Directory -Path $extract | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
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
        $lnk.Arguments = '"' + (Join-Path $dir 'openlauncher.py') + '"'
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
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
