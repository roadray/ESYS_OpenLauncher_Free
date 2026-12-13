@echo off
rem ESYS_OpenLauncher_Free v0.1.0 - Windows installer / updater
rem UTF-8 without BOM. Existing workspace and config.json are preserved.
setlocal
chcp 65001 >nul
set "OCM_SETUP_SELF=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:OCM_SETUP_SELF,[Text.Encoding]::UTF8); Invoke-Expression $s.Substring($s.IndexOf('#'+'PS-START'))"
set "RC=%ERRORLEVEL%"
if not "%OCM_SETUP_QUIET%"=="1" pause
exit /b %RC%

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
function Fail($t) { Say "`n[오류] $t" 'Red'; exit 1 }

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
    if ($env:OCM_SETUP_ZIP) {
        Say '지정한 ZIP 파일을 사용합니다.'
        Copy-Item $env:OCM_SETUP_ZIP $zip
    } elseif ($sourceCommit) {
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    if ($sourceCommit -and $sourceCommit -match '^[0-9a-fA-F]{40}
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
        $lnk.Description = 'ESYS_OpenLauncher_Free - BMW Edition'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) { Fail 'GitHub 커밋 SHA 형식이 올바르지 않습니다.' }
        Say "GitHub 커밋 $($sourceCommit.Substring(0,8)) 다운로드 중..."
        Invoke-WebRequest "$RepoUrl/archive/$sourceCommit.zip" -OutFile $zip -UseBasicParsing
    } elseif ($tag) {
        if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) {
            Fail "지원하지 않는 버전 태그입니다: $tag"
        }
        Say "$tag 버전을 다운로드합니다."
        $sourceCommit = (Invoke-RestMethod "$ApiUrl/commits/$tag" -UseBasicParsing).sha
        Invoke-WebRequest "$RepoUrl/archive/refs/tags/$tag.zip" -OutFile $zip -UseBasicParsing
    } else {
        Say 'GitHub main 브랜치의 최신 소스를 확인하고 다운로드합니다.'
        $sourceCommit = (Invoke-RestMethod "$ApiUrl/commits/main" -UseBasicParsing).sha
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) { Fail 'GitHub 최신 커밋 정보를 확인하지 못했습니다.' }
        Invoke-WebRequest "$RepoUrl/archive/$sourceCommit.zip" -OutFile $zip -UseBasicParsing
    }

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) {
        Set-Content -LiteralPath (Join-Path $dir '.source_commit') -Value $sourceCommit.ToLowerInvariant() -Encoding ASCII
    }
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) { Fail 'GitHub 커밋 SHA 형식이 올바르지 않습니다.' }
        Say "GitHub 커밋 $($sourceCommit.Substring(0,8)) 다운로드 중..."
        Invoke-WebRequest "$RepoUrl/archive/$sourceCommit.zip" -OutFile $zip -UseBasicParsing
    } elseif ($tag) {
        if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) {
            Fail "지원하지 않는 버전 태그입니다: $tag"
        }
        Say "$tag 버전을 다운로드합니다."
        $sourceCommit = (Invoke-RestMethod "$ApiUrl/commits/$tag" -UseBasicParsing).sha
        Invoke-WebRequest "$RepoUrl/archive/refs/tags/$tag.zip" -OutFile $zip -UseBasicParsing
    } else {
        Say 'GitHub main 브랜치의 최신 소스를 확인하고 다운로드합니다.'
        $sourceCommit = (Invoke-RestMethod "$ApiUrl/commits/main" -UseBasicParsing).sha
        if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
) { Fail 'GitHub 최신 커밋 정보를 확인하지 못했습니다.' }
        Invoke-WebRequest "$RepoUrl/archive/$sourceCommit.zip" -OutFile $zip -UseBasicParsing
    }

    $extract = Join-Path $tmp 'extract'
    Expand-Archive -LiteralPath $zip -DestinationPath $extract -Force
    $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
    if (-not $entry) { Fail '다운로드한 ZIP에서 openlauncher.py를 찾지 못했습니다.' }
    $new = $entry.Directory.FullName
    $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { 'v0.1.0' }
    if ($upgrade) {
        Say "$version 업데이트 중... (workspace와 config.json은 보존됩니다.)" 'Yellow'
        Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
    } else {
        Say "$version 설치 중..." 'Yellow'
        New-Item -ItemType Directory $dir -Force | Out-Null
    }
    Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name } | Copy-Item -Destination $dir -Recurse -Force
    Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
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
        $lnk.Description = 'ESYS_OpenLauncher_Free v0.1.0'
        $lnk.Save()
    }
    Say '바탕 화면 및 시작 메뉴 바로가기를 만들었습니다.'
}
Say "`n설치 완료: ESYS_OpenLauncher_Free $version" 'Green'
Say "설치 위치: $dir"
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask '지금 런처를 실행할까요? (y/n)' 'y') -match '^[yY]')) {
    Start-Process $pyw -ArgumentList ('"' + (Join-Path $dir 'openlauncher.py') + '"') -WorkingDirectory $dir
}
exit 0
