<#
.SYNOPSIS
  Cập nhật bản cài VanPhongAI từ gói phát hành .zip, tự quay về bản cũ khi lỗi (docs/22).

.DESCRIPTION
  Code chỉ vào bản cài qua gói zip do scripts/package_release.py tạo. Các bước:
    1. Kiểm file .sha256 đi kèm gói, đọc số phiên bản. Không cài bản cũ hơn bản đang chạy,
       trừ khi có -ChoPhepHaBan.
    2. Tạm tắt các task AI-Office-*, dừng :8080/:3100, bot Telegram, tunnel và máy quảng cáo.
    3. Cất thư mục cài hiện tại vào <thư mục cài>-cap-nhat\ban-cu\, đặt bản mới vào đúng chỗ cũ
       (đường dẫn không đổi nên task, lối tắt và venv vẫn dùng được).
    4. Dùng lại thư viện chạy của Pixel Office nếu không đổi, ngược lại cài lại (--omit=dev).
       Cài lại thư viện Python khi pyproject.toml đổi (ngoài số phiên bản).
    5. Bật lại dịch vụ (nếu trước đó đang chạy) và các task. Lỗi ở bước 3–5: tự quay về bản cũ.
    6. Chạy upgrade-company --apply cho từng công ty. Lệnh này tự sao lưu vào
       luu-tru/truoc-nang-cap-<ngày>/ và không ghi đè file chủ đã sửa.
    7. Máy chưa có công cụ dựng video (FFmpeg, giọng đọc edge-tts) thì cài bổ sung bằng
       cai-dat.ps1 -Phan video-co-ban của bản mới (docs/26). Bỏ bằng -KhongVideo. Lỗi chỉ cảnh báo.
     Máy chưa có Git thì cài Git Bash cho Claude cùng lúc (-Phan git-bash). Lỗi chỉ cảnh báo.
  Script tự chép mình ra <thư mục cài>-cap-nhat\chay\ trước khi làm, vì thư mục cài sẽ bị dời đi.
  Không đụng bí mật, không đụng thư mục có .git (thư mục code của người phát triển).

  Mã thoát: 0 = xong; 1 = từ chối, chưa đổi gì; 2 = lỗi và đã quay về bản cũ;
  3 = lỗi và quay về cũng lỗi (đọc hướng dẫn in ra).

  Chủ máy không gõ lệnh này: nhấp đúp CAP-NHAT.cmd (cap-nhat-nhanh.ps1), tệp đó tìm gói, hỏi một câu rồi gọi script này.
  -CaiLai: thư mục cài đã bị xoá hoặc mất tệp, dữ liệu công ty vẫn còn (cap-nhat-nhanh.ps1 tự nhận ra). Đặt bản mới vào
  đúng đường dẫn cũ để hook, việc hẹn giờ và đoạn chat lại chạy; phần còn sót được cất, không xoá. Thư viện được tải xong
  rồi mới dừng web đang chạy, nên mất mạng thì chưa đổi gì.
  -ThuMucGoi: dùng thư mục gói đã giải nén thay cho tệp .zip (không có .sha256 để so; Windows đã kiểm khi giải nén).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\cap-nhat.ps1 -Goi D:\VanPhongAI-v5.1.0.zip
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\cap-nhat.ps1 -Goi D:\VanPhongAI-v5.1.0.zip -DryRun
#>
[CmdletBinding()]
param(
    [string]$Goi = '',
    [string]$ThuMucGoi = '',
    [string]$ThuMucCai = '',
    [switch]$ChoPhepHaBan,
    [switch]$DryRun,
    [switch]$BoQuaDichVu,
    [int]$GiuBanCu = 2,
    [switch]$DaChuyenCho,
    [switch]$ThuLoiSauKhiDoi,
    [switch]$KhongVideo,
    [switch]$CaiLai
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole
Add-Type -AssemblyName System.IO.Compression.FileSystem

$AiOfficeHome = Get-AiOfficeHome
$script:LogPath = Join-Path (Join-Path $AiOfficeHome 'logs') 'cap-nhat.log'
$script:GhiLog = -not $DryRun
# Nhật ký cũ có thể còn địa chỉ kèm mã đăng nhập: xoá mã trước khi AI có thể đọc.
if ($script:GhiLog) { Hide-TokenInLogs -Folder (Split-Path -Parent $script:LogPath) }

function Write-CapNhat([string]$Text) {
    $line = '[cap-nhat] ' + $Text
    Write-Host $line
    if (-not $script:GhiLog) { return }
    try {
        $dir = Split-Path -Parent $script:LogPath
        if (-not (Test-Path -LiteralPath $dir -PathType Container)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
        $stamped = '{0} {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $line
        [System.IO.File]::AppendAllText($script:LogPath, $stamped + "`n", (New-Object System.Text.UTF8Encoding($false)))
    } catch {}
}

function Test-CoGit([string]$Dir) {
    return (Test-Path -LiteralPath (Join-Path $Dir '.git'))
}

function Get-PhienBan([string]$PyprojectText) {
    $m = [regex]::Match($PyprojectText, '(?m)^\s*version\s*=\s*"([^"]+)"')
    if ($m.Success) { return $m.Groups[1].Value.Trim() }
    return ''
}

function ConvertTo-SoPhienBan([string]$Text) {
    $m = [regex]::Match($Text, '^\d+(\.\d+){1,3}')
    if (-not $m.Success) { return $null }
    try { return [version]$m.Value } catch { return $null }
}

function Get-PyprojectKhongPhienBan([string]$Text) {
    $noVer = [regex]::Replace($Text, '(?m)^\s*version\s*=\s*"[^"]*"\s*$', '')
    return ($noVer -replace "`r", '').Trim()
}

function Get-ThuVienNode([string]$PackageJson) {
    if (-not (Test-Path -LiteralPath $PackageJson -PathType Leaf)) { return '' }
    $j = Get-Content -LiteralPath $PackageJson -Raw -Encoding UTF8 | ConvertFrom-Json
    $deps = Get-SafeProp -Obj $j -Name 'dependencies' -Default $null
    if ($null -eq $deps) { return '' }
    $ra = (($deps.PSObject.Properties | Sort-Object Name | ForEach-Object { '{0}={1}' -f $_.Name, $_.Value }) -join ';')
    # `overrides` ép số bản đã vá lỗ hổng: chỉ mục này đổi thì máy cũng phải cài lại, không thì giữ mãi thư viện cũ.
    $ep = Get-SafeProp -Obj $j -Name 'overrides' -Default $null
    if ($null -ne $ep) { $ra += '|' + (ConvertTo-Json -InputObject $ep -Compress -Depth 8) }
    return $ra
}

# Công cụ dựng video (docs/26): FFmpeg + ffprobe trong tools\ffmpeg\bin hoặc trên PATH, edge-tts trong venv.
function Get-ThieuCongCuVideo([string]$HomeDir) {
    $thieu = @()
    $bin = Join-Path (Join-Path (Join-Path $HomeDir 'tools') 'ffmpeg') 'bin'
    foreach ($ten in @('ffmpeg', 'ffprobe')) {
        $co = (Test-Path -LiteralPath (Join-Path $bin "$ten.exe") -PathType Leaf) -or
            [bool](Get-Command $ten -ErrorAction SilentlyContinue)
        if (-not $co -and -not ($thieu -contains 'ffmpeg')) { $thieu += 'ffmpeg' }
    }
    $venvPy = Join-Path (Join-Path (Join-Path $HomeDir 'venv') 'Scripts') 'python.exe'
    $coTts = $false
    if (Test-Path -LiteralPath $venvPy -PathType Leaf) {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try { $null = & $venvPy -c 'import edge_tts' 2>$null; $coTts = ($LASTEXITCODE -eq 0) } catch {}
        $ErrorActionPreference = $prev
    }
    if (-not $coTts) { $thieu += 'giong-doc' }
    return , $thieu
}

function Get-HashFile([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return '' }
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

function Move-ThuMuc([string]$From, [string]$To) {
    for ($i = 1; $i -le 5; $i++) {
        try {
            Move-Item -LiteralPath $From -Destination $To -ErrorAction Stop
            return
        } catch {
            if ($i -eq 5) { throw ("Không dời được '{0}' sang '{1}': {2}" -f $From, $To, $_.Exception.Message) }
            Start-Sleep -Seconds 2
        }
    }
}

function Invoke-EngineScript([string]$Engine, [string]$Name) {
    $path = Join-Path (Join-Path (Join-Path $Engine 'deploy') 'windows-vps') $Name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        Write-CapNhat ("Bỏ qua {0}: không có trong {1}." -f $Name, $Engine)
        return 0
    }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $path 2>&1 | ForEach-Object { Write-CapNhat ('  ' + "$_") }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
}

# ---------------------------------------------------------------------------
# 0. Xác định thư mục cài. Chạy từ thư mục code (có .git) thì lấy engine_root trong workspaces.json.
# ---------------------------------------------------------------------------
if ([string]::IsNullOrWhiteSpace($ThuMucCai)) {
    $scriptEngine = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
    if (-not (Test-CoGit $scriptEngine)) {
        $ThuMucCai = $scriptEngine
    } else {
        $regForRoot = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
        $ThuMucCai = [string](Get-SafeProp -Obj $regForRoot -Name 'engine_root' -Default '')
    }
}
if ([string]::IsNullOrWhiteSpace($ThuMucCai)) {
    Write-CapNhat 'LỖI: Không xác định được thư mục cài. Chạy lại với -ThuMucCai <đường dẫn>.'
    exit 1
}
$ThuMucCai = [System.IO.Path]::GetFullPath($ThuMucCai.Trim()).TrimEnd('\')

$conThuMuc = Test-Path -LiteralPath $ThuMucCai -PathType Container
if (-not $conThuMuc -and -not $CaiLai) {
    Write-CapNhat ("LỖI: Chưa có bản cài tại {0}. Máy mới thì giải nén gói rồi chạy CAI-DAT-NHANH.cmd." -f $ThuMucCai)
    exit 1
}
if (Test-CoGit $ThuMucCai) {
    Write-CapNhat ("LỖI: {0} có .git, đây là thư mục code chứ không phải bản cài. Không cập nhật đè lên thư mục code." -f $ThuMucCai)
    exit 1
}
$oldPyproject = Join-Path $ThuMucCai 'pyproject.toml'
$coPyproject = Test-Path -LiteralPath $oldPyproject -PathType Leaf
if (-not $coPyproject -and -not $CaiLai) {
    Write-CapNhat ("LỖI: {0} không giống bản cài VanPhongAI (thiếu pyproject.toml)." -f $ThuMucCai)
    exit 1
}
if ($CaiLai) {
    if (-not (Test-Path -LiteralPath ([System.IO.Path]::GetPathRoot($ThuMucCai)))) {
        Write-CapNhat ("LỖI: Máy không còn ổ đĩa của thư mục cài cũ {0}. Chạy CAI-DAT-NHANH.cmd trong thư mục gói để cài chỗ mới." -f $ThuMucCai)
        exit 1
    }
    # Chỉ nhận phần còn sót của chính bản cài: thư mục đang chứa thứ khác thì không dời đi.
    $con = @(Get-ChildItem -LiteralPath $ThuMucCai -Force -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
    if ($conThuMuc -and $con.Count -gt 0 -and -not $coPyproject -and -not ($con | Where-Object { @('deploy', 'src', 'templates', 'pixel-office', '.claude-plugin', 'mcp') -contains $_ })) {
        Write-CapNhat ("LỖI: {0} đang chứa thứ khác, không phải bản cài VanPhongAI. Dời các tệp đó đi rồi chạy lại." -f $ThuMucCai)
        exit 1
    }
}
$oldPyText = if ($coPyproject) { Get-Content -LiteralPath $oldPyproject -Raw -Encoding UTF8 } else { '' }
$oldVer = Get-PhienBan $oldPyText
if (-not $oldVer) { $oldVer = $(if ($CaiLai) { 'mat-thu-muc' } else { 'khong-ro' }) }

# ---------------------------------------------------------------------------
# 1. Kiểm gói: .sha256, một thư mục gốc VanPhongAI-v<phiên bản>, đủ file cần thiết, không có đường dẫn lạ.
# ---------------------------------------------------------------------------
if ([string]::IsNullOrWhiteSpace($Goi) -and [string]::IsNullOrWhiteSpace($ThuMucGoi)) {
    Write-CapNhat 'LỖI: Cần -Goi <tệp .zip> hoặc -ThuMucGoi <thư mục gói đã giải nén>.'
    exit 1
}
$required = @(
    'pyproject.toml',
    'src/ai_office/cli.py',
    'deploy/windows-vps/cap-nhat.ps1',
    'deploy/windows-vps/_common.ps1',
    'deploy/windows-vps/start-office.ps1',
    'deploy/windows-vps/stop-office.ps1',
    'pixel-office/package.json',
    'pixel-office/dist/cli.js',
    'pixel-office/dist/webview/index.html'
)
if (-not [string]::IsNullOrWhiteSpace($ThuMucGoi)) {
$ThuMucGoi = [System.IO.Path]::GetFullPath($ThuMucGoi.Trim()).TrimEnd('\')
if ($ThuMucGoi -ieq $ThuMucCai) {
    Write-CapNhat 'LỖI: Thư mục gói chính là thư mục đang cài.'
    exit 1
}
if (Test-CoGit $ThuMucGoi) {
    Write-CapNhat ("LỖI: {0} có .git, đây là thư mục code chứ không phải gói phát hành." -f $ThuMucGoi)
    exit 1
}
$missing = @($required | Where-Object { -not (Test-Path -LiteralPath (Join-Path $ThuMucGoi $_) -PathType Leaf) })
if ($missing.Count -gt 0) {
    Write-CapNhat ("LỖI: Gói thiếu file: {0}. Giải nén lại cả gói." -f ($missing -join ', '))
    exit 1
}
$newPyText = Get-Content -LiteralPath (Join-Path $ThuMucGoi 'pyproject.toml') -Raw -Encoding UTF8
$newVer = Get-PhienBan $newPyText
if (-not $newVer) {
    Write-CapNhat 'LỖI: Không đọc được số phiên bản của gói.'
    exit 1
}
$topDir = "VanPhongAI-v$newVer"
} else {
$Goi = [System.IO.Path]::GetFullPath($Goi.Trim())
if (-not (Test-Path -LiteralPath $Goi -PathType Leaf)) {
    Write-CapNhat ("LỖI: Không thấy gói {0}." -f $Goi)
    exit 1
}
$shaPath = "$Goi.sha256"
if (-not (Test-Path -LiteralPath $shaPath -PathType Leaf)) {
    Write-CapNhat ("LỖI: Thiếu file kiểm tra {0}. Chép cả file .sha256 đi kèm gói." -f $shaPath)
    exit 1
}
$expectedSha = (((Get-Content -LiteralPath $shaPath -Raw).Trim()) -split '\s+')[0].ToLowerInvariant()
$actualSha = (Get-FileHash -LiteralPath $Goi -Algorithm SHA256).Hash.ToLowerInvariant()
if ($expectedSha -ne $actualSha) {
    Write-CapNhat 'LỖI: Mã kiểm tra sha256 của gói không khớp. Gói bị hỏng hoặc bị sửa; tải hoặc chép lại gói.'
    exit 1
}

$zip = [System.IO.Compression.ZipFile]::OpenRead($Goi)
try {
    $names = @($zip.Entries | ForEach-Object { $_.FullName.Replace('\', '/') })
    foreach ($n in $names) {
        if ($n.StartsWith('/') -or $n -match '^[A-Za-z]:' -or $n -match '(^|/)\.\.(/|$)') {
            Write-CapNhat ("LỖI: Gói có đường dẫn không an toàn: {0}" -f $n)
            exit 1
        }
    }
    $tops = @($names | ForEach-Object { ($_ -split '/')[0] } | Sort-Object -Unique)
    $topMatch = if ($tops.Count -eq 1) { [regex]::Match($tops[0], '^VanPhongAI-v(.+)$') } else { $null }
    if ($null -eq $topMatch -or -not $topMatch.Success) {
        Write-CapNhat 'LỖI: Gói phải có đúng một thư mục gốc VanPhongAI-v<phiên bản>. Đây không phải gói do package_release.py tạo.'
        exit 1
    }
    $topDir = $tops[0]
    $missing = @($required | Where-Object { $names -notcontains ("{0}/{1}" -f $topDir, $_) })
    if ($missing.Count -gt 0) {
        Write-CapNhat ("LỖI: Gói thiếu file: {0}" -f ($missing -join ', '))
        exit 1
    }
    $entry = $zip.GetEntry("$topDir/pyproject.toml")
    $reader = New-Object System.IO.StreamReader($entry.Open(), [System.Text.Encoding]::UTF8)
    try { $newPyText = $reader.ReadToEnd() } finally { $reader.Dispose() }
} finally {
    $zip.Dispose()
}
$newVer = Get-PhienBan $newPyText
if ($newVer -ne $topMatch.Groups[1].Value) {
    Write-CapNhat ("LỖI: Tên gói ghi bản {0} nhưng pyproject.toml trong gói ghi {1}." -f $topMatch.Groups[1].Value, $newVer)
    exit 1
}
}
$oldNum = ConvertTo-SoPhienBan $oldVer
$newNum = ConvertTo-SoPhienBan $newVer
if ($null -ne $oldNum -and $null -ne $newNum -and $newNum -lt $oldNum -and -not $ChoPhepHaBan) {
    Write-CapNhat ("LỖI: Gói là bản {0}, cũ hơn bản đang chạy {1}. Muốn hạ bản thì thêm -ChoPhepHaBan." -f $newVer, $oldVer)
    exit 1
}

$workRoot = $ThuMucCai + '-cap-nhat'
$backupRoot = Join-Path $workRoot 'ban-cu'
$pyDepsChanged = (Get-PyprojectKhongPhienBan $oldPyText) -ne (Get-PyprojectKhongPhienBan $newPyText)
$registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
$companyList = @()
$companiesObj = Get-SafeProp -Obj $registry -Name 'companies' -Default $null
if ($null -ne $companiesObj) {
    foreach ($p in $companiesObj.PSObject.Properties) {
        $wsPath = [string](Get-SafeProp -Obj $p.Value -Name 'workspace_path' -Default '')
        if ($wsPath -and (Test-Path -LiteralPath $wsPath -PathType Container)) {
            $companyList += [pscustomobject]@{ Slug = $p.Name; Path = $wsPath }
        }
    }
}

if ($DryRun) {
    Write-CapNhat 'Chạy thử, không thay đổi gì.'
    Write-CapNhat ("  Thư mục cài     : {0}" -f $ThuMucCai)
    Write-CapNhat ("  Bản đang chạy   : {0}" -f $oldVer)
    Write-CapNhat ("  Bản mới         : {0} ({1})" -f $newVer, $(if ($ThuMucGoi) { 'thư mục đã giải nén' } else { 'sha256 khớp' }))
    Write-CapNhat ("  Bản cũ sẽ cất ở : {0}\{1}-<giờ>" -f $backupRoot, $oldVer)
    Write-CapNhat ("  Thư viện Python : {0}" -f $(if ($pyDepsChanged) { 'pyproject.toml đổi, sẽ cài lại' } else { 'không đổi' }))
    $thieuVideo = Get-ThieuCongCuVideo $AiOfficeHome
    Write-CapNhat ("  Công cụ video   : {0}" -f $(if ($KhongVideo) { 'bỏ qua (-KhongVideo)' } elseif ($thieuVideo.Count) { 'sẽ cài bổ sung (thiếu ' + ($thieuVideo -join ', ') + ')' } else { 'đã có' }))
    $taskNames = @(Get-ScheduledTask -TaskName 'AI-Office-*' -ErrorAction SilentlyContinue | ForEach-Object { $_.TaskName })
    Write-CapNhat ("  Task tạm tắt    : {0}" -f $(if ($BoQuaDichVu) { 'bỏ qua (-BoQuaDichVu)' } elseif ($taskNames.Count) { $taskNames -join ', ' } else { 'không có' }))
    Write-CapNhat ("  Công ty nâng cấp: {0}" -f $(if ($companyList.Count) { ($companyList | ForEach-Object { $_.Slug }) -join ', ' } else { 'không có' }))
    exit 0
}

# ---------------------------------------------------------------------------
# 2. Tự chép ra ngoài thư mục cài rồi chạy bản chép, vì thư mục cài sắp bị dời đi.
# ---------------------------------------------------------------------------
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
if (-not $DaChuyenCho) {
    $runDir = Join-Path (Join-Path $workRoot 'chay') $stamp
    New-Item -ItemType Directory -Path $runDir -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'cap-nhat.ps1') -Destination $runDir
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '_common.ps1') -Destination $runDir
    $fwd = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $runDir 'cap-nhat.ps1'),
        '-ThuMucCai', $ThuMucCai, '-GiuBanCu', [string]$GiuBanCu, '-DaChuyenCho')
    if ($ThuMucGoi) { $fwd += @('-ThuMucGoi', $ThuMucGoi) } else { $fwd += @('-Goi', $Goi) }
    if ($ChoPhepHaBan) { $fwd += '-ChoPhepHaBan' }
    if ($BoQuaDichVu) { $fwd += '-BoQuaDichVu' }
    if ($ThuLoiSauKhiDoi) { $fwd += '-ThuLoiSauKhiDoi' }
    if ($KhongVideo) { $fwd += '-KhongVideo' }
    if ($CaiLai) { $fwd += '-CaiLai' }
    Set-Location -LiteralPath $runDir
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & powershell.exe @fwd
    $rcChild = $LASTEXITCODE
    $ErrorActionPreference = $prevEap
    Set-Location -LiteralPath $workRoot
    try { Remove-Item -LiteralPath $runDir -Recurse -Force -ErrorAction Stop } catch {}
    exit $rcChild
}

Set-Location -LiteralPath $PSScriptRoot
$staging = Join-Path (Join-Path $workRoot 'giai-nen') $stamp
$oldDest = Join-Path $backupRoot ("{0}-{1}" -f $oldVer, $stamp)
$failedDest = Join-Path $backupRoot ("hong-{0}-{1}" -f $newVer, $stamp)
$statePath = Join-Path (Join-Path $AiOfficeHome 'state') 'cap-nhat.json'

function Save-TrangThai([string]$KetQua, [string]$GhiChu) {
    $data = [ordered]@{
        ket_qua     = $KetQua
        ban_cu      = $oldVer
        ban_moi     = $newVer
        luc         = (Get-Date).ToString('o')
        thu_muc_cai = $ThuMucCai
        ban_luu     = $oldDest
        ghi_chu     = $GhiChu
    }
    try { Write-JsonAtomicUtf8 -Path $statePath -Data $data } catch {}
}

if ($CaiLai) {
    Write-CapNhat ("Thư mục cài {0} đã mất hoặc thiếu tệp: cài lại bản {1} vào đúng chỗ đó, giữ nguyên dữ liệu công ty." -f $ThuMucCai, $newVer)
} else {
    Write-CapNhat ("Bắt đầu cập nhật {0} -> {1} tại {2}." -f $oldVer, $newVer, $ThuMucCai)
}

# 2a. Giải nén vào thư mục tạm cùng ổ đĩa (để dời vào chỗ cũ chỉ là đổi tên).
try {
    New-Item -ItemType Directory -Path $staging -Force | Out-Null
    if ($ThuMucGoi) {
        # Chép chứ không dời: chủ vẫn giữ nguyên thư mục vừa giải nén. robocopy trả dưới 8 là xong.
        $null = & robocopy.exe $ThuMucGoi (Join-Path $staging $topDir) /E /XD node_modules .git /R:2 /W:1 /NFL /NDL /NJH /NJS /NP
        if ($LASTEXITCODE -ge 8) { throw "robocopy trả mã $LASTEXITCODE." }
        $global:LASTEXITCODE = 0
    } else {
        [System.IO.Compression.ZipFile]::ExtractToDirectory($Goi, $staging)
    }
} catch {
    Write-CapNhat ("LỖI: Giải nén gói thất bại: {0}" -f $_.Exception.Message)
    try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}
    Save-TrangThai 'tu_choi' 'Giải nén thất bại, chưa đổi gì.'
    exit 1
}
$newEngine = Join-Path $staging $topDir

function Invoke-CaiPhan([string]$Engine, [string]$Phan, [string]$EngineRoot, [switch]$SuaBien) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $ts = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $Engine 'deploy\windows-vps\cai-dat.ps1'), '-Phan', $Phan, '-ThuMuc', $AiOfficeHome, '-EngineRoot', $EngineRoot)
        if (-not $SuaBien) { $ts += '-KhongSuaPath' }
        & powershell.exe @ts 2>&1 |
            ForEach-Object { Write-CapNhat ('  ' + "$_") }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prev
    }
}

# 2b. Cài lại: không có bản cũ để quay về, nên phần cần mạng làm xong trước khi đụng tới web đang chạy.
if ($CaiLai) {
    Write-CapNhat 'Tải thư viện chạy web cho bản mới (cần mạng, khoảng một phút)...'
    $rcThuVien = Invoke-CaiPhan $newEngine 'pixel-office' $newEngine
    if ($rcThuVien -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $newEngine 'pixel-office\node_modules\fastify') -PathType Container)) {
        Write-CapNhat 'LỖI: Chưa tải được thư viện. Kiểm mạng rồi chạy lại. Chưa đổi gì, web đang chạy vẫn chạy.'
        try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}
        Save-TrangThai 'tu_choi' 'Cài lại: chưa tải được thư viện, chưa đổi gì.'
        exit 1
    }
}

# ---------------------------------------------------------------------------
# 3. Dừng dịch vụ và tạm tắt task.
# ---------------------------------------------------------------------------
$taskState = @()
$servicesWereUp = $false

function Stop-TienTrinhPhu {
    $procs = @(Get-CimInstance -ClassName Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.CommandLine -and (
                (($_.Name -ieq 'python.exe' -or $_.Name -ieq 'pythonw.exe') -and $_.CommandLine -match 'ai_office\.cli' -and $_.CommandLine -match '\b(telegram|tunnel|desktop-watch)\b') -or
                # Máy quảng cáo (task AI-Office-Ads: `python -m ai_office.quang_cao chay`) chạy mãi: phải dừng trước khi thay bản.
                (($_.Name -ieq 'python.exe' -or $_.Name -ieq 'pythonw.exe') -and $_.CommandLine -match 'ai_office\.quang_cao') -or
                ($_.Name -ieq 'cloudflared.exe' -and $_.ExecutablePath -and $_.ExecutablePath.StartsWith($AiOfficeHome, [System.StringComparison]::OrdinalIgnoreCase))
            )
        })
    foreach ($p in $procs) {
        if ([int]$p.ProcessId -eq $PID) { continue }
        try {
            Stop-Process -Id ([int]$p.ProcessId) -Force -ErrorAction Stop
            Write-CapNhat ("Đã dừng {0} (PID {1})." -f $p.Name, $p.ProcessId)
        } catch {}
    }
}

function Restore-Task {
    foreach ($s in $taskState) {
        try {
            if ($s.WasEnabled) { Enable-ScheduledTask -TaskName $s.Name -TaskPath $s.Path -ErrorAction Stop | Out-Null }
            if ($s.WasRunning) { Start-ScheduledTask -TaskName $s.Name -TaskPath $s.Path -ErrorAction Stop }
        } catch {
            Write-CapNhat ("Cảnh báo: không bật lại được task {0}: {1}" -f $s.Name, $_.Exception.Message)
        }
    }
}

function Start-DichVu([string]$Engine) {
    if ($BoQuaDichVu -or -not $servicesWereUp) { return 0 }
    # Đang chạy bằng quyền quản trị: bật qua việc hẹn giờ để dịch vụ chạy bằng quyền thường như mọi ngày (như khoi-dong-nhanh.ps1).
    $laQuanTri = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    $khoiDong = @($taskState | Where-Object { $_.Name -eq 'AI-Office-Startup' -and $_.WasEnabled })
    if ($laQuanTri -and $khoiDong.Count -eq 1) {
        try {
            $k = $khoiDong[0]
            $viec = Get-ScheduledTask -TaskName $k.Name -TaskPath $k.Path -ErrorAction Stop
            if (([string]@($viec.Actions)[0].Arguments).IndexOf($Engine + '\', [StringComparison]::OrdinalIgnoreCase) -ge 0) {
                Set-UuTienDichVu | Out-Null
                Enable-ScheduledTask -TaskName $k.Name -TaskPath $k.Path -ErrorAction Stop | Out-Null
                Start-ScheduledTask -TaskName $k.Name -TaskPath $k.Path -ErrorAction Stop
                # Máy bận thì bật lâu hơn 90 giây: việc hẹn giờ còn chạy thì chờ tiếp, bật chồng thêm một lượt nữa chỉ chậm hơn.
                $batDau = Get-Date
                while (((Get-Date) - $batDau).TotalSeconds -lt 420) {
                    if (((Get-Date) - $batDau).TotalSeconds -ge 90 -and
                        [string](Get-ScheduledTask -TaskName $k.Name -TaskPath $k.Path -ErrorAction SilentlyContinue).State -ne 'Running') { break }
                    Start-Sleep -Seconds 2
                    $cong = @(Get-NetTCPConnection -State Listen -LocalPort 8080, 3100 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty LocalPort -Unique)
                    if ($cong.Count -eq 2 -and $null -ne (Test-LoopbackOverview -TimeoutSec 3)) {
                        Write-CapNhat 'Văn phòng đã chạy lại (:8080, :3100).'
                        return 0
                    }
                }
            }
        } catch {
            Write-CapNhat ("Cảnh báo: chưa bật được qua việc hẹn giờ ({0}); bật trực tiếp." -f $_.Exception.Message)
        }
    }
    return (Invoke-EngineScript $Engine 'start-office.ps1')
}

if (-not $BoQuaDichVu) {
    $servicesWereUp = $CaiLai -or $null -ne (Test-LoopbackOverview -TimeoutSec 3)
    foreach ($t in @(Get-ScheduledTask -TaskName 'AI-Office-*' -ErrorAction SilentlyContinue)) {
        $taskState += [pscustomobject]@{
            Name       = $t.TaskName
            Path       = $t.TaskPath
            WasEnabled = ([string]$t.State -ne 'Disabled')
            WasRunning = ([string]$t.State -eq 'Running')
        }
        try {
            if ([string]$t.State -eq 'Running') { Stop-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop }
            if ([string]$t.State -ne 'Disabled') { Disable-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop | Out-Null }
        } catch {
            Write-CapNhat ("Cảnh báo: không tạm tắt được task {0}: {1}" -f $t.TaskName, $_.Exception.Message)
        }
    }
    Write-CapNhat ("Đã tạm tắt {0} task AI-Office-*." -f $taskState.Count)
    # Thư mục cài đã mất thì kịch bản dừng của nó cũng mất: dùng kịch bản của bản mới (dừng theo pids.json và số cổng).
    [void](Invoke-EngineScript $(if ($CaiLai) { $newEngine } else { $ThuMucCai }) 'stop-office.ps1')
    Stop-TienTrinhPhu
}

# ---------------------------------------------------------------------------
# 4. Đổi bản: cất bản cũ, đặt bản mới vào đúng chỗ.
# ---------------------------------------------------------------------------
$chepDe = $false
try {
    New-Item -ItemType Directory -Path $backupRoot -Force | Out-Null
    if ($conThuMuc) {
        try { Move-ThuMuc $ThuMucCai $oldDest } catch {
            if (-not $CaiLai) { throw }
            # Thường là cửa sổ thư mục hay chương trình đang mở ở đó. Phần sót không dùng được nữa nên chép bản mới đè lên.
            $chepDe = $true
        }
    }
} catch {
    Write-CapNhat ("LỖI: {0}" -f $_.Exception.Message)
    Write-CapNhat 'Chưa đổi gì. Có thể một chương trình đang mở file trong thư mục cài; đóng nó rồi chạy lại.'
    try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}
    [void](Start-DichVu $ThuMucCai)
    Restore-Task
    Save-TrangThai 'tu_choi' 'Không dời được thư mục cài, chưa đổi gì.'
    exit 1
}
if ($conThuMuc -and -not $chepDe) { Write-CapNhat ("Đã cất {0} vào {1}." -f $(if ($CaiLai) { 'phần còn sót' } else { "bản $oldVer" }), $oldDest) }

$movedNodeModules = $false
$newPixel = Join-Path $ThuMucCai 'pixel-office'
$oldNodeModules = Join-Path (Join-Path $oldDest 'pixel-office') 'node_modules'

try {
    if ($chepDe) {
        $null = & robocopy.exe $newEngine $ThuMucCai /E /R:2 /W:1 /NFL /NDL /NJH /NJS /NP
        if ($LASTEXITCODE -ge 8) { throw "robocopy trả mã $LASTEXITCODE." }
        $global:LASTEXITCODE = 0
    } else {
        Move-ThuMuc $newEngine $ThuMucCai
    }
    Write-CapNhat ("Đã đặt bản {0} vào {1}." -f $newVer, $ThuMucCai)

    # 4a. Thư viện chạy của Pixel Office.
    $oldDeps = Get-ThuVienNode (Join-Path (Join-Path $oldDest 'pixel-office') 'package.json')
    $newDeps = Get-ThuVienNode (Join-Path $newPixel 'package.json')
    if ($CaiLai) {
        Write-CapNhat 'Thư viện Pixel Office đã tải sẵn.'
    } elseif ((Test-Path -LiteralPath $oldNodeModules -PathType Container) -and $oldDeps -eq $newDeps) {
        Move-ThuMuc $oldNodeModules (Join-Path $newPixel 'node_modules')
        $movedNodeModules = $true
        Write-CapNhat 'Thư viện Pixel Office không đổi: dùng lại node_modules của bản cũ.'
    } else {
        $npm = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
        if (-not $npm) { throw 'Thư viện Pixel Office đổi nhưng không tìm thấy npm.cmd để cài.' }
        Write-CapNhat 'Thư viện Pixel Office đổi: cài lại (--omit=dev), cần mạng.'
        Push-Location -LiteralPath $newPixel
        try {
            $prev = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            & $npm.Source install --omit=dev --ignore-scripts --workspaces=false --no-save --no-audit --no-fund 2>&1 | ForEach-Object { Write-CapNhat ('  ' + "$_") }
            $rcNpm = $LASTEXITCODE
            $ErrorActionPreference = $prev
        } finally {
            Pop-Location
        }
        if ($rcNpm -ne 0) { throw "npm install trả mã $rcNpm." }
    }

    # 4b. Thư viện Python (chỉ khi pyproject.toml đổi ngoài số phiên bản).
    $venvPy = Join-Path (Join-Path (Join-Path $AiOfficeHome 'venv') 'Scripts') 'python.exe'
    if ($CaiLai) {
        # Bộ cài tự kiểm: đủ thư viện thì bỏ qua, thiếu môi trường Python thì dựng lại.
        $rcLoi = Invoke-CaiPhan $ThuMucCai 'vanphong-core' $ThuMucCai
        if ($rcLoi -ne 0) { throw "Cài thư viện Python trả mã $rcLoi." }
    } elseif ($pyDepsChanged) {
        if (-not (Test-Path -LiteralPath $venvPy -PathType Leaf)) { throw "pyproject.toml đổi nhưng không thấy venv tại $venvPy." }
        $uv = Join-Path (Join-Path (Join-Path $AiOfficeHome 'tools') 'uv') 'uv.exe'
        $spec = "${ThuMucCai}[neural,web,creative]"
        Write-CapNhat 'pyproject.toml đổi: cài lại thư viện Python, cần mạng.'
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        if (Test-Path -LiteralPath $uv -PathType Leaf) {
            & $uv pip install --python $venvPy -e $spec 2>&1 | ForEach-Object { Write-CapNhat ('  ' + "$_") }
        } else {
            & $venvPy -m pip install -e $spec 2>&1 | ForEach-Object { Write-CapNhat ('  ' + "$_") }
        }
        $rcPip = $LASTEXITCODE
        $ErrorActionPreference = $prev
        if ($rcPip -ne 0) { throw "Cài thư viện Python trả mã $rcPip." }
    } else {
        Write-CapNhat 'Thư viện Python không đổi.'
    }

    if ($ThuLoiSauKhiDoi) { throw 'Thử lỗi sau khi đổi bản (-ThuLoiSauKhiDoi).' }

    # 4c. Bật lại dịch vụ; start-office.ps1 tự kiểm sức khoẻ :8080 và :3100.
    $rcStart = Start-DichVu $ThuMucCai
    if ($rcStart -ne 0) { throw "start-office.ps1 trả mã $rcStart (dịch vụ không lên)." }
} catch {
    $why = $_.Exception.Message
    Write-CapNhat ("LỖI sau khi đổi bản: {0}" -f $why)
    if (-not $CaiLai) { Write-CapNhat ("Đang quay về bản {0}..." -f $oldVer) }
    try {
        if (-not $BoQuaDichVu -and (Test-Path -LiteralPath $ThuMucCai -PathType Container)) {
            [void](Invoke-EngineScript $ThuMucCai 'stop-office.ps1')
        }
        if ($movedNodeModules) {
            Move-ThuMuc (Join-Path $newPixel 'node_modules') $oldNodeModules
        }
        if ((Test-Path -LiteralPath $ThuMucCai) -and -not $chepDe) {
            Move-ThuMuc $ThuMucCai $failedDest
        }
        if ($CaiLai) {
            if (Test-Path -LiteralPath $oldDest -PathType Container) { Move-ThuMuc $oldDest $ThuMucCai }
            Restore-Task
            try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}
            Write-CapNhat 'Chưa cài lại được. Dữ liệu công ty còn nguyên; sửa lỗi ở trên rồi chạy lại CAP-NHAT.'
            Save-TrangThai 'quay_lai' ("Cài lại lỗi: {0}" -f $why)
            exit 2
        }
        Move-ThuMuc $oldDest $ThuMucCai
        [void](Start-DichVu $ThuMucCai)
        Restore-Task
        try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}
        Write-CapNhat ("Đã quay về bản {0}. Bản lỗi để ở {1} để xem lại." -f $oldVer, $failedDest)
        Save-TrangThai 'quay_lai' $why
        exit 2
    } catch {
        Write-CapNhat ("LỖI NẶNG: quay về bản cũ cũng lỗi: {0}" -f $_.Exception.Message)
        Write-CapNhat ("Bản cũ nằm ở {0}. Dời thư mục đó về {1} bằng tay, rồi chạy start-office.ps1." -f $oldDest, $ThuMucCai)
        Save-TrangThai 'loi_nang' ("{0} | quay lại lỗi: {1}" -f $why, $_.Exception.Message)
        exit 3
    }
}

Restore-Task
try { Remove-Item -LiteralPath $staging -Recurse -Force -ErrorAction Stop } catch {}

# ---------------------------------------------------------------------------
# 5. Nâng cấp file của từng công ty (skill, hồ sơ vai, luật) theo bản mới.
# ---------------------------------------------------------------------------
$companyNotes = @()
if ($companyList.Count -gt 0) {
    $pyInfo = Resolve-AiOfficePython -EngineRoot $ThuMucCai
    $prevPyPath = $env:PYTHONPATH
    $env:PYTHONPATH = Join-Path $ThuMucCai 'src'
    try {
        foreach ($c in $companyList) {
            $upArgs = @()
            if ($pyInfo.Prefix.Count -gt 0) { $upArgs += $pyInfo.Prefix }
            $upArgs += @('-m', 'ai_office.cli', '--workspace', $c.Path, 'upgrade-company', '--apply', '--engine-root', $ThuMucCai)
            $prev = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            $out = @(& $pyInfo.Exe @upArgs 2>&1 | ForEach-Object { "$_" })
            $rcUp = $LASTEXITCODE
            $ErrorActionPreference = $prev
            if ($rcUp -eq 0) {
                Write-CapNhat ("Đã nâng cấp file công ty {0} (sao lưu trong luu-tru\truoc-nang-cap-*)." -f $c.Slug)
            } else {
                $note = ("Công ty {0}: upgrade-company trả mã {1}. Bản mới vẫn chạy; xem {2}." -f $c.Slug, $rcUp, $script:LogPath)
                $companyNotes += $note
                Write-CapNhat ('Cảnh báo: ' + $note)
            }
            foreach ($line in ($out | Select-Object -First 40)) { Write-CapNhat ('  ' + $line) }
        }
    } finally {
        $env:PYTHONPATH = $prevPyPath
    }
}

# ---------------------------------------------------------------------------
# 5b. Công cụ dựng video (docs/26). Máy cài trước khi bộ cài có video-co-ban (như all1) thì thiếu FFmpeg,
#     edge-tts: cài bổ sung bằng bộ cài của bản mới, cùng lần cập nhật chủ đã đồng ý. Lỗi chỉ cảnh báo.
# ---------------------------------------------------------------------------
if (-not $KhongVideo) {
    $thieuVideo = Get-ThieuCongCuVideo $AiOfficeHome
    $caiDatMoi = Join-Path (Join-Path (Join-Path $ThuMucCai 'deploy') 'windows-vps') 'cai-dat.ps1'
    if ($thieuVideo.Count -eq 0) {
        Write-CapNhat 'Công cụ dựng video: đã có.'
    } elseif (-not (Test-Path -LiteralPath $caiDatMoi -PathType Leaf) -or
        -not (Select-String -LiteralPath $caiDatMoi -Pattern 'video-co-ban' -SimpleMatch -Quiet)) {
        Write-CapNhat ('Công cụ dựng video: thiếu ' + ($thieuVideo -join ', ') + '; bản mới không có bộ cài phần video, bỏ qua.')
    } else {
        Write-CapNhat ('Công cụ dựng video: thiếu ' + ($thieuVideo -join ', ') + ', cài bổ sung (cần mạng, vài phút).')
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $caiDatMoi -Phan 'video-co-ban' -ThuMuc $AiOfficeHome -EngineRoot $ThuMucCai 2>&1 |
            ForEach-Object { Write-CapNhat ('  ' + "$_") }
        $rcVideo = $LASTEXITCODE
        $ErrorActionPreference = $prev
        if ($rcVideo -ne 0) {
            $note = ("Công cụ dựng video chưa cài xong (mã {0}). Bản mới vẫn chạy; xem {1}." -f $rcVideo, $script:LogPath)
            $companyNotes += $note
            Write-CapNhat ('Cảnh báo: ' + $note)
        }
    }
}

# ---------------------------------------------------------------------------
# 5b2. Git Bash cho Claude (5.3.80). Hook của văn phòng không cần Git, nhưng AI làm việc với lệnh máy đều tay hơn khi có.
# ---------------------------------------------------------------------------
function Test-CoGitBash {
    $cho = @($env:CLAUDE_CODE_GIT_BASH_PATH, [Environment]::GetEnvironmentVariable('CLAUDE_CODE_GIT_BASH_PATH', 'User'), (Join-Path $AiOfficeHome 'tools\git\bin\bash.exe'))
    foreach ($g in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:USERPROFILE 'AppData\Local\Programs'))) { if ($g) { $cho += (Join-Path $g 'Git\bin\bash.exe') } }
    return [bool]@($cho | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) }).Count
}
$caiGit = Join-Path (Join-Path (Join-Path $ThuMucCai 'deploy') 'windows-vps') 'cai-dat.ps1'
if (-not (Test-CoGitBash) -and (Test-Path -LiteralPath $caiGit -PathType Leaf) -and (Select-String -LiteralPath $caiGit -Pattern "'git-bash'" -SimpleMatch -Quiet)) {
    $rcGit = Invoke-CaiPhan $ThuMucCai 'git-bash' $ThuMucCai -SuaBien
    if ($rcGit -ne 0) { Write-CapNhat ("Cảnh báo: chưa kiểm được Git (mã {0}); văn phòng vẫn chạy." -f $rcGit) }
}

# ---------------------------------------------------------------------------
# 5c. Tác vụ hẹn giờ mới (11/12/2026): bản mới thêm bước vòng tuần (TinKhach, SoLieuKenh, PheuTuKhoa…) thì máy cài từ
#     trước chưa có lịch. Chỉ thêm tác vụ còn thiếu, không đụng tác vụ đang có. Lỗi chỉ cảnh báo.
# ---------------------------------------------------------------------------
if (-not $BoQuaDichVu -and -not $DryRun) {
    $regMoi = Join-Path (Join-Path (Join-Path $ThuMucCai 'deploy') 'windows-vps') 'register-tasks.ps1'
    if ((Test-Path -LiteralPath $regMoi -PathType Leaf) -and
        (Select-String -LiteralPath $regMoi -Pattern '$ChiThieu' -SimpleMatch -Quiet)) {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $regMoi -ChiThieu 2>&1 | ForEach-Object { Write-CapNhat ('  ' + "$_") }
        $rcLich = $LASTEXITCODE
        $ErrorActionPreference = $prev
        if ($rcLich -ne 0) {
            $note = ("Chưa thêm được tác vụ hẹn giờ mới (mã {0}). Chạy tay bằng PowerShell quản trị: deploy\windows-vps\register-tasks.ps1 -ChiThieu" -f $rcLich)
            $companyNotes += $note
            Write-CapNhat ('Cảnh báo: ' + $note)
        }
    }
}

# ---------------------------------------------------------------------------
# 6. Dọn bản cũ (giữ $GiuBanCu bản gần nhất mỗi loại) và báo kết quả.
# ---------------------------------------------------------------------------
foreach ($kind in @('ban', 'hong')) {
    $dirs = @(Get-ChildItem -LiteralPath $backupRoot -Directory -ErrorAction SilentlyContinue | Where-Object {
            if ($kind -eq 'hong') { $_.Name -like 'hong-*' } else { $_.Name -notlike 'hong-*' }
        } | Sort-Object { ([regex]::Match($_.Name, '(\d{8}-\d{6})$')).Value } -Descending)
    foreach ($d in ($dirs | Select-Object -Skip ([Math]::Max(1, $GiuBanCu)))) {
        try {
            Remove-Item -LiteralPath $d.FullName -Recurse -Force -ErrorAction Stop
            Write-CapNhat ("Đã xoá bản lưu cũ {0}." -f $d.Name)
        } catch {
            Write-CapNhat ("Cảnh báo: chưa xoá được bản lưu cũ {0}: {1}" -f $d.Name, $_.Exception.Message)
        }
    }
}

$pluginOld = Get-HashFile (Join-Path $oldDest 'vanphong-ai-plugin.zip')
$pluginNew = Get-HashFile (Join-Path $ThuMucCai 'vanphong-ai-plugin.zip')
if ($pluginNew -and $pluginOld -ne $pluginNew) {
    Write-CapNhat ("Plugin đã đổi: trong Claude Desktop vào Plugins, gỡ VanPhongAI cũ rồi tải lên {0}." -f (Join-Path $ThuMucCai 'vanphong-ai-plugin.zip'))
}

$summary = if ($companyNotes.Count) { $companyNotes -join ' | ' } else { '' }
Save-TrangThai 'xong' $summary
if ($CaiLai) {
    Write-CapNhat ("Xong: đã cài lại bản {0} vào {1}." -f $newVer, $ThuMucCai)
} else {
    Write-CapNhat ("Xong: đã lên bản {0}. Bản {1} cất ở {2}." -f $newVer, $oldVer, $oldDest)
}
exit 0
