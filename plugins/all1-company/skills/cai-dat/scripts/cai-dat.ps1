<#
.SYNOPSIS
  Cài phần mềm cho gói all1-company trên Windows, không cần winget, không cần quyền quản trị.

.DESCRIPTION
  Mọi thứ đặt trong một thư mục riêng của người dùng (mặc định %LOCALAPPDATA%\all1):
    tools\node    Node.js LTS bản zip từ nodejs.org (kiểm SHASUMS256.txt)
    tools\ffmpeg  FFmpeg bản GPL từ github.com/BtbN/FFmpeg-Builds (kiểm SHA256 của GitHub)
    tools\uv      uv từ github.com/astral-sh/uv (kiểm SHA256 của GitHub)
    tools\git     PortableGit từ github.com/git-for-windows/git (kiểm SHA256 của GitHub)
    tools\gh      GitHub CLI từ github.com/cli/cli (kiểm SHA256 của GitHub)
    python        Python 3.12 do uv cài (uv tự kiểm)
    venv          môi trường Python riêng của ALL1, chứa mọi thư viện
  Phần nào máy đã có sẵn thì dùng lại, không cài đè. Không đụng tới Python hay phần mềm đang có trên máy.

.PARAMETER Muc
  kiem  chỉ kiểm, không thay đổi gì (mặc định)
  1     văn phòng trực quan: node
  2     video cơ bản: ffmpeg, python
  3     video đầy đủ: ffmpeg, python, python-day-du, node
  4     đầy đủ: mức 3 cộng git (Git và GitHub CLI)

.PARAMETER Phan
  Chọn từng phần thay cho -Muc: node, ffmpeg, python, python-day-du, git, zerotts, videoflow.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -Muc kiem
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -Muc 3
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -Phan zerotts
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -Phan videoflow
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -CapNhatPlugin
  powershell -NoProfile -ExecutionPolicy Bypass -File cai-dat.ps1 -Go
#>
[CmdletBinding()]
param(
    [ValidateSet('kiem', '1', '2', '3', '4')]
    [string]$Muc = 'kiem',
    [ValidateSet('node', 'ffmpeg', 'python', 'python-day-du', 'git', 'zerotts', 'videoflow')]
    [string[]]$Phan,
    [string]$ThuMuc = (Join-Path $env:LOCALAPPDATA 'all1'),
    [switch]$KhongSuaPath,   # không ghi PATH và biến môi trường của người dùng (dùng khi thử)
    [switch]$TaiMoi,         # tải bản riêng của ALL1 kể cả khi máy đã có (dùng khi thử)
    [switch]$CapNhatPlugin,  # tải bản mới nhất của plugin từ GitHub, sao lưu bản cũ
    [switch]$Go,             # gỡ mọi thứ script này đã cài
    [string]$Json            # ghi kết quả kiểm ra file JSON
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Tools = Join-Path $ThuMuc 'tools'
$Venv = Join-Path $ThuMuc 'venv'
$VenvPy = Join-Path $Venv 'Scripts\python.exe'
$Arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'x64' }
$Repo = 'tathanhan-ai/all1-company'
$KetQua = New-Object System.Collections.ArrayList

$GoiPython = @('numpy', 'opencv-python-headless==4.10.0.84', 'faster-whisper', 'edge-tts')
# resemblyzer cài riêng với --no-deps: nó kéo webrtcvad cần trình biên dịch C; webrtcvad-wheels là bản dựng sẵn cùng tên mô-đun.
$GoiPythonDayDu = @('pillow', 'scipy', 'playwright', 'rembg', 'yt-dlp', 'librosa', 'webrtcvad-wheels')
$LinkChinhThuc = @{
    node = 'https://nodejs.org'; ffmpeg = 'https://ffmpeg.org/download.html'; python = 'https://www.python.org/downloads/windows/'
    'python-day-du' = 'https://pypi.org'; git = 'https://git-scm.com/download/win  và  https://cli.github.com'; zerotts = 'https://pypi.org/project/zerotts/'
    videoflow = 'https://github.com/T-Thanh-An-Group/TTA-VideoFlow/releases'
}

function Write-Buoc([string]$m) { Write-Host "==> $m" }
function Write-Ghi([string]$m) { Write-Host "    $m" }

function Update-PathPhien {
    # Nạp lại PATH của máy + người dùng vào tiến trình này, để thấy ngay phần mềm vừa cài.
    $m = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $u = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = (@($m, $u) | Where-Object { $_ }) -join ';'
}

function Add-DuongDan([string]$dir) {
    if (-not ($env:Path -split ';' | Where-Object { $_.TrimEnd('\') -ieq $dir.TrimEnd('\') })) { $env:Path = "$dir;$env:Path" }
    if ($KhongSuaPath) { return }
    $u = [Environment]::GetEnvironmentVariable('Path', 'User')
    $parts = @($u -split ';' | Where-Object { $_ })
    if ($parts | Where-Object { $_.TrimEnd('\') -ieq $dir.TrimEnd('\') }) { return }
    [Environment]::SetEnvironmentVariable('Path', ((@($dir) + $parts) -join ';'), 'User')
}

function Set-BienNguoiDung([string]$ten, [string]$giaTri) {
    Set-Item -Path "env:$ten" -Value $giaTri
    if (-not $KhongSuaPath) { [Environment]::SetEnvironmentVariable($ten, $giaTri, 'User') }
}

function Get-Lenh([string]$ten) {
    $c = Get-Command $ten -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
    if ($c) { $c.Source } else { $null }
}

function Get-PhienBan([string]$exe, [string[]]$thamSo) {
    $ErrorActionPreference = 'Continue'   # PowerShell 5.1: chữ ra stderr không được làm dừng script
    try { $o = & $exe @thamSo 2>&1 | Select-Object -First 1; "$o".Trim() } catch { '' }
}

function Test-NhapDuoc([string]$py, [string]$maPython) {
    $ErrorActionPreference = 'Continue'
    $null = & $py -c $maPython 2>$null
    $LASTEXITCODE -eq 0
}

function Get-TaiSanGitHub([string]$repo, [string]$mau, [switch]$MoiNhat) {
    # Trả về url và sha256 của một tệp phát hành chính thức trên GitHub. Không có mã kiểm thì dừng.
    $h = @{ 'User-Agent' = 'all1-cai-dat'; Accept = 'application/vnd.github+json' }
    $rel = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/latest" -Headers $h
    $ds = @($rel.assets | Where-Object { $_.name -match $mau })
    if ($MoiNhat) { $ds = @($ds | Sort-Object { [regex]::Match($_.name, '\d+(\.\d+)+').Value -as [version] } -Descending) }
    $a = $ds | Select-Object -First 1
    if (-not $a) { throw "Không tìm thấy tệp khớp '$mau' trong bản phát hành mới nhất của $repo" }
    if (-not $a.digest -or $a.digest -notmatch '^sha256:') { throw "GitHub không cung cấp mã SHA256 cho $($a.name); dừng để an toàn" }
    [pscustomobject]@{ Ten = $a.name; Url = $a.browser_download_url; Sha = $a.digest.Substring(7).ToUpper(); PhienBan = $rel.tag_name }
}

function Save-DaKiem([string]$url, [string]$sha, [string]$ra) {
    for ($lan = 1; $lan -le 2; $lan++) {
        try {
            Invoke-WebRequest $url -OutFile $ra -UseBasicParsing -Headers @{ 'User-Agent' = 'all1-cai-dat' }
            $th = (Get-FileHash $ra -Algorithm SHA256).Hash
            if ($th -ne $sha.ToUpper()) { Remove-Item $ra -Force; throw "Mã SHA256 không khớp cho $url" }
            return
        } catch {
            if ($lan -eq 2) { throw }
            Write-Ghi "Lần tải 1 lỗi: $($_.Exception.Message). Thử lại..."
        }
    }
}

function Remove-ThuMuc([string]$p) {
    # Xoá thư mục kể cả khi bên trong có đường dẫn dài hơn 260 ký tự (torch, node_modules).
    if (-not (Test-Path $p)) { return }
    $full = (Resolve-Path $p).ProviderPath
    cmd /c "rd /s /q `"\\?\$full`"" | Out-Null
    if (Test-Path $p) { throw "Không xoá được $p" }
}

function Expand-VaoThuMuc([string]$zip, [string]$dich) {
    # Giải nén; nếu trong zip chỉ có một thư mục gốc thì bỏ lớp đó.
    # Ưu tiên tar.exe có sẵn trong Windows 10/11 và Server 2019 trở lên: chịu được đường dẫn dài (node_modules).
    $tar = Join-Path $env:SystemRoot 'System32\tar.exe'
    if (Test-Path $tar) {
        $ErrorActionPreference = 'Continue'
        $ds = @(& $tar -tf $zip | Where-Object { $_ })
        $goc = @($ds | ForEach-Object { ($_ -split '[\\/]')[0] } | Select-Object -Unique)
        $boLop = if ($goc.Count -eq 1 -and ($ds | Where-Object { $_ -match '[\\/].' })) { 1 } else { 0 }
        Remove-ThuMuc $dich
        New-Item -ItemType Directory -Force $dich | Out-Null
        & $tar -xf $zip -C $dich --strip-components $boLop
        if ($LASTEXITCODE -ne 0) { throw "tar giải nén $zip lỗi (mã $LASTEXITCODE)" }
        return
    }
    $tam = "$dich.tam"
    Remove-ThuMuc $tam
    Expand-Archive $zip -DestinationPath $tam -Force
    $con = @(Get-ChildItem $tam -Force)
    $nguon = if ($con.Count -eq 1 -and $con[0].PSIsContainer) { $con[0].FullName } else { $tam }
    Remove-ThuMuc $dich
    Move-Item $nguon $dich
    Remove-ThuMuc $tam
}

function New-ThuMucTai {
    $d = Join-Path $ThuMuc 'tai-ve'
    New-Item -ItemType Directory -Force $d | Out-Null
    $d
}

# ---------------- Kiểm ----------------

function Get-PythonChon {
    # Python dùng cho ALL1: môi trường riêng nếu đã có; không thì Python của máy nếu nó đã chạy được
    # thư viện video cơ bản; không thì chưa có (sẽ tạo môi trường riêng khi cài).
    if (Test-Path $VenvPy) { return $VenvPy }
    if ($TaiMoi) { return $null }
    $sys = Get-Lenh 'python'
    if ($sys -and (Test-NhapDuoc $sys 'import numpy, cv2, faster_whisper, edge_tts')) { return $sys }
    $null
}

function Get-VideoflowApp {
    foreach ($p in @(
        (Join-Path $ThuMuc 'apps\tta-videoflow\tta-videoflow.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\TTA VideoFlow\tta-videoflow.exe')
    )) {
        if (Test-Path -LiteralPath $p) { return $p }
    }
    $null
}

function Get-VideoflowMcp {
    foreach ($p in @(
        (Join-Path $Tools 'videoflow-mcp\tta-videoflow-mcp.exe'),
        (Join-Path $env:USERPROFILE 'TTA-VideoFlow-MCP\tta-videoflow-mcp.exe')
    )) {
        if (Test-Path -LiteralPath $p) { return $p }
    }
    $null
}

function Get-TrangThai {
    $node = Get-Lenh 'node'; $ff = Get-Lenh 'ffmpeg'; $fp = Get-Lenh 'ffprobe'; $git = Get-Lenh 'git'; $gh = Get-Lenh 'gh'
    $nodeVer = if ($node) { Get-PhienBan $node @('-v') } else { '' }
    $nodeOk = $false
    if ($nodeVer -match '^v(\d+)') { $nodeOk = [int]$Matches[1] -ge 20 }
    $pyOk = $false; $pyDayDu = $false; $zerotts = $false; $pyVer = ''
    $py = Get-PythonChon
    if ($py) {
        $pyVer = Get-PhienBan $py @('--version')
        $pyOk = Test-NhapDuoc $py 'import numpy, cv2, faster_whisper, edge_tts'
        $pyDayDu = Test-NhapDuoc $py 'import PIL, scipy, playwright, rembg, yt_dlp, resemblyzer, torch'
        $zerotts = Test-NhapDuoc $py 'import zerotts'
    }
    $vfApp = Get-VideoflowApp
    $vfMcp = Get-VideoflowMcp
    $vfVer = if ($vfApp) { Get-PhienBan $vfApp @('--version') } else { '' }
    $os = Get-CimInstance Win32_OperatingSystem
    $laAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    $oDia = (Split-Path -Qualifier $ThuMuc)
    $trong = [math]::Round((Get-PSDrive ($oDia.TrimEnd(':'))).Free / 1GB, 1)
    [pscustomobject]@{
        may            = [pscustomobject]@{
            ten = $env:COMPUTERNAME; nguoiDung = $env:USERNAME; heDieuHanh = $os.Caption; kienTruc = $Arch
            dieuKhienTuXa = [bool]($env:SESSIONNAME -like 'RDP-*'); quanTri = $laAdmin
            winget = [bool](Get-Lenh 'winget'); choco = [bool](Get-Lenh 'choco'); oDiaTrongGB = $trong; thuMucAll1 = $ThuMuc
        }
        node           = [pscustomobject]@{ co = $nodeOk; noi = $node; phienBan = $nodeVer }
        ffmpeg         = [pscustomobject]@{ co = [bool]($ff -and $fp); noi = $ff; phienBan = $(if ($ff) { Get-PhienBan $ff @('-version') } else { '' }) }
        python         = [pscustomobject]@{ co = $pyOk; noi = $py; phienBan = $pyVer }
        'python-day-du' = [pscustomobject]@{ co = $pyDayDu }
        zerotts        = [pscustomobject]@{ co = $zerotts }
        git            = [pscustomobject]@{ co = [bool]($git -and $gh); noi = $git; phienBan = $(if ($git) { Get-PhienBan $git @('--version') } else { '' }); gh = $gh }
        videoflow      = [pscustomobject]@{ co = [bool]($vfApp -and $vfMcp); app = $vfApp; mcp = $vfMcp; phienBan = $vfVer }
    }
}

function Show-TrangThai($t) {
    $m = $t.may
    Write-Host ''
    Write-Host "Máy: $($m.ten) | $($m.heDieuHanh) | $($m.kienTruc) | người dùng $($m.nguoiDung)"
    if ($m.dieuKhienTuXa) { Write-Host "CHÚ Ý: đây là phiên điều khiển từ xa (Remote Desktop). Phần mềm sẽ cài trên máy '$($m.ten)', không phải máy bạn đang ngồi." }
    Write-Host ("Quyền quản trị: {0} (không bắt buộc) | winget: {1} | choco: {2} | ổ đĩa trống: {3} GB" -f $(if ($m.quanTri) { 'có' } else { 'không' }), $(if ($m.winget) { 'có' } else { 'không' }), $(if ($m.choco) { 'có' } else { 'không' }), $m.oDiaTrongGB)
    Write-Host ''
    $vfGhiChu = if ($t.videoflow.co) { $t.videoflow.phienBan } elseif ($t.videoflow.app) { 'có app, thiếu MCP' } elseif ($t.videoflow.mcp) { 'có MCP, thiếu app' } else { '' }
    $hang = @(
        @('node', 'Node.js >= 20', $t.node.co, $t.node.phienBan),
        @('ffmpeg', 'FFmpeg + ffprobe', $t.ffmpeg.co, $t.ffmpeg.phienBan),
        @('python', 'Python ALL1 + thư viện video cơ bản', $t.python.co, $t.python.phienBan),
        @('python-day-du', 'Thư viện video đầy đủ (Pillow, rembg, torch...)', $t.'python-day-du'.co, ''),
        @('git', 'Git + GitHub CLI', $t.git.co, $t.git.phienBan),
        @('zerotts', 'ZeroTTS (vai san-xuat)', $t.zerotts.co, ''),
        @('videoflow', 'TTA VideoFlow App + MCP (/tta-flow)', $t.videoflow.co, $vfGhiChu)
    )
    foreach ($h in $hang) { Write-Host ("  [{0}] {1,-14} {2,-48} {3}" -f $(if ($h[2]) { ' OK ' } else { 'THIẾU' }), $h[0], $h[1], $h[3]) }
    Write-Host ''
}

# ---------------- Cài từng phần ----------------

function Install-Node {
    $idx = @(Invoke-RestMethod 'https://nodejs.org/dist/index.json' | ForEach-Object { $_ })
    $lts = $idx | Where-Object { $_.lts -and $_.lts -ne $false -and $_.files -contains "win-$Arch-zip" } | Select-Object -First 1
    if (-not $lts) { throw 'Không tìm thấy bản Node.js LTS trên nodejs.org' }
    $v = $lts.version; $ten = "node-$v-win-$Arch.zip"
    $sums = (Invoke-WebRequest "https://nodejs.org/dist/$v/SHASUMS256.txt" -UseBasicParsing).Content
    $dong = ($sums -split "`n") | Where-Object { $_ -match "\s$([regex]::Escape($ten))\s*$" } | Select-Object -First 1
    if (-not $dong) { throw "SHASUMS256.txt không có $ten" }
    $sha = ($dong -split '\s+')[0]
    $zip = Join-Path (New-ThuMucTai) $ten
    Write-Ghi "Tải Node.js $v từ nodejs.org"
    Save-DaKiem "https://nodejs.org/dist/$v/$ten" $sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'node')
    Add-DuongDan (Join-Path $Tools 'node')
    Add-DuongDan (Join-Path $env:APPDATA 'npm')
}

function Install-Ffmpeg {
    $a = Get-TaiSanGitHub 'BtbN/FFmpeg-Builds' "^ffmpeg-n[\d.]+-latest-win64-gpl-[\d.]+\.zip$" -MoiNhat
    $zip = Join-Path (New-ThuMucTai) $a.Ten
    Write-Ghi "Tải $($a.Ten) từ github.com/BtbN/FFmpeg-Builds"
    Save-DaKiem $a.Url $a.Sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'ffmpeg')
    Add-DuongDan (Join-Path $Tools 'ffmpeg\bin')
}

function Install-Uv {
    $uvExe = Join-Path $Tools 'uv\uv.exe'
    if (Test-Path $uvExe) { return $uvExe }
    $kt = if ($Arch -eq 'arm64') { 'aarch64' } else { 'x86_64' }
    $a = Get-TaiSanGitHub 'astral-sh/uv' "^uv-$kt-pc-windows-msvc\.zip$"
    $zip = Join-Path (New-ThuMucTai) $a.Ten
    Write-Ghi "Tải uv $($a.PhienBan) từ github.com/astral-sh/uv"
    Save-DaKiem $a.Url $a.Sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'uv')
    $uvExe
}

function Invoke-Uv([string[]]$thamSo) {
    $uv = Install-Uv
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $ThuMuc 'python'
    $env:UV_PYTHON_BIN_DIR = Join-Path $ThuMuc 'python\bin'
    $env:UV_CACHE_DIR = Join-Path $ThuMuc 'cache'
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    & $uv @thamSo
    if ($LASTEXITCODE -ne 0) { throw "uv $($thamSo -join ' ') báo lỗi (mã $LASTEXITCODE)" }
}

function Install-PythonAll1 {
    # Trả về đường dẫn Python sẽ nhận thư viện. Python máy đã chạy được thư viện cơ bản thì dùng luôn.
    $py = Get-PythonChon
    if (-not $py) {
        Write-Ghi 'Cài Python 3.12 riêng cho ALL1 (không đụng Python đang có trên máy)'
        Invoke-Uv @('python', 'install', '3.12')
        Invoke-Uv @('venv', $Venv, '--python', '3.12', '--seed')
        $py = $VenvPy
    }
    Set-BienNguoiDung 'ALL1_HOME' $ThuMuc
    Set-BienNguoiDung 'ALL1_PYTHON' $py
    if ($py -eq $VenvPy) { Add-DuongDan (Join-Path $Venv 'Scripts') }
    $py
}

function Install-Python {
    $py = Install-PythonAll1
    Write-Ghi "Cài thư viện vào $py : $($GoiPython -join ', ')"
    Invoke-Uv (@('pip', 'install', '--python', $py) + $GoiPython)
}

function Install-PythonDayDu {
    $py = Install-PythonAll1
    Write-Ghi 'Cài torch bản chạy bằng CPU (nhẹ hơn bản GPU)'
    Invoke-Uv @('pip', 'install', '--python', $py, 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu')
    Write-Ghi "Cài thư viện: $($GoiPythonDayDu -join ', '), resemblyzer"
    Invoke-Uv (@('pip', 'install', '--python', $py) + $GoiPythonDayDu)
    Invoke-Uv @('pip', 'install', '--python', $py, '--no-deps', 'resemblyzer')
}

function Install-Zerotts {
    $py = Install-PythonAll1
    Write-Ghi 'Cài zerotts (khoảng 900 MB giọng đọc tải ở lần đọc đầu)'
    Invoke-Uv @('pip', 'install', '--python', $py, 'zerotts')
}

function Install-Git {
    if ($TaiMoi -or -not (Get-Lenh 'git')) {
        $a = Get-TaiSanGitHub 'git-for-windows/git' "^PortableGit-[\d.]+-$(if ($Arch -eq 'arm64') { 'arm64' } else { '64-bit' })\.7z\.exe$"
        $exe = Join-Path (New-ThuMucTai) $a.Ten
        Write-Ghi "Tải $($a.Ten) từ github.com/git-for-windows/git"
        Save-DaKiem $a.Url $a.Sha $exe
        $dich = Join-Path $Tools 'git'
        Remove-ThuMuc $dich
        $p = Start-Process $exe -ArgumentList @("-o`"$dich`"", '-y') -Wait -PassThru -WindowStyle Hidden
        if ($p.ExitCode -ne 0) { throw "Giải nén PortableGit lỗi (mã $($p.ExitCode))" }
        Add-DuongDan (Join-Path $dich 'cmd')
    }
    if ($TaiMoi -or -not (Get-Lenh 'gh')) {
        $a = Get-TaiSanGitHub 'cli/cli' "^gh_[\d.]+_windows_$(if ($Arch -eq 'arm64') { 'arm64' } else { 'amd64' })\.zip$"
        $zip = Join-Path (New-ThuMucTai) $a.Ten
        Write-Ghi "Tải $($a.Ten) từ github.com/cli/cli"
        Save-DaKiem $a.Url $a.Sha $zip
        Expand-VaoThuMuc $zip (Join-Path $Tools 'gh')
        Add-DuongDan (Join-Path $Tools 'gh\bin')
    }
}

function Install-Videoflow {
    # 1. Cài và đăng ký MCP tta-videoflow có sẵn trong gói plugin (không cần tải mạng).
    $pluginRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
    $mcpScript = Join-Path $pluginRoot 'mcp\tta-videoflow\install.ps1'
    if (-not (Test-Path -LiteralPath $mcpScript)) {
        throw "Không thấy bộ cài MCP trong gói plugin: $mcpScript"
    }
    $mcpDir = Join-Path $Tools 'videoflow-mcp'
    Write-Ghi "Cài máy chủ MCP tta-videoflow từ gói plugin vào $mcpDir"
    & $mcpScript -InstallDir $mcpDir
    if ($LASTEXITCODE -ne 0) { throw "Cài MCP tta-videoflow lỗi (mã $LASTEXITCODE)" }

    # 2. Cài app TTA VideoFlow (bản portable) nếu máy chưa có.
    if (-not $TaiMoi -and (Get-VideoflowApp)) {
        Write-Ghi "Ứng dụng TTA VideoFlow đã có sẵn tại: $(Get-VideoflowApp)"
        return
    }
    $vfRepo = if ($env:ALL1_VIDEOFLOW_REPO) { $env:ALL1_VIDEOFLOW_REPO } else { 'T-Thanh-An-Group/TTA-VideoFlow' }
    $vfTag  = $env:ALL1_VIDEOFLOW_TAG
    $mau    = '^TTA-VideoFlow-[\d.]+-windows-x86_64-portable\.zip$'
    $tai    = New-ThuMucTai
    $gh     = Get-Lenh 'gh'
    $rel    = $null
    if ($gh) {
        $ep = if ($vfTag) { "repos/$vfRepo/releases/tags/$vfTag" } else { "repos/$vfRepo/releases?per_page=5" }
        $raw = & $gh api $ep 2>$null
        if ($LASTEXITCODE -eq 0 -and $raw) {
            $parsed = $raw | ConvertFrom-Json
            $rel = if ($parsed -is [array]) { $parsed | Select-Object -First 1 } else { $parsed }
        }
    }
    if (-not $rel) {
        $h = @{ 'User-Agent' = 'all1-cai-dat'; Accept = 'application/vnd.github+json' }
        $ep = if ($vfTag) { "https://api.github.com/repos/$vfRepo/releases/tags/$vfTag" } else { "https://api.github.com/repos/$vfRepo/releases?per_page=5" }
        try {
            $parsed = Invoke-RestMethod $ep -Headers $h
            $rel = if ($parsed -is [array]) { $parsed | Select-Object -First 1 } else { $parsed }
        } catch {
            throw "Không đọc được bản phát hành của $vfRepo (kho đang riêng tư thì hãy chạy 'gh auth login' trước rồi cài lại): $($_.Exception.Message)"
        }
    }
    if (-not $rel) { throw "Kho $vfRepo chưa có bản phát hành nào." }
    $a = @($rel.assets | Where-Object { $_.name -match $mau }) | Select-Object -First 1
    if (-not $a) { throw "Bản phát hành $($rel.tag_name) của $vfRepo chưa có gói Windows portable ($mau)." }
    if (-not $a.digest -or $a.digest -notmatch '^sha256:') {
        throw "GitHub không cung cấp mã SHA256 cho $($a.name); dừng để an toàn."
    }
    $sha = $a.digest.Substring(7).ToUpper()
    $zip = Join-Path $tai $a.name
    Write-Ghi "Tải $($a.name) ($($rel.tag_name)) từ github.com/$vfRepo"
    if ($gh) {
        & $gh release download $rel.tag_name -R $vfRepo -p $a.name -D $tai --clobber
        if ($LASTEXITCODE -ne 0) { throw "gh release download $($a.name) lỗi (mã $LASTEXITCODE)" }
        $th = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash
        if ($th -ne $sha) { Remove-Item -LiteralPath $zip -Force; throw "Mã SHA256 không khớp cho $($a.name)" }
    } else {
        Save-DaKiem $a.browser_download_url $sha $zip
    }
    $appDir = Join-Path $ThuMuc 'apps\tta-videoflow'
    Expand-VaoThuMuc $zip $appDir
    Add-DuongDan $appDir
    Write-Ghi "Đã cài TTA VideoFlow tại $appDir"
}

# ---------------- Cập nhật plugin, gỡ ----------------

function Update-Plugin {
    $dich = Join-Path $env:USERPROFILE '.claude\skills\all1-company'
    $ip = Join-Path $env:USERPROFILE '.claude\plugins\installed_plugins.json'
    if ((Test-Path $ip) -and ((Get-Content $ip -Raw) -match 'all1-company@')) {
        Write-Host 'Plugin đang cài qua marketplace. Cập nhật bằng lệnh:  claude plugin marketplace update all1  rồi  claude plugin update all1-company@all1'
        return
    }
    $tai = New-ThuMucTai
    $zip = Join-Path $tai 'all1-company-main.zip'
    Write-Buoc "Tải bản mới nhất từ github.com/$Repo"
    Invoke-WebRequest "https://github.com/$Repo/archive/refs/heads/main.zip" -OutFile $zip -UseBasicParsing
    $giai = Join-Path $tai 'plugin-moi'
    Remove-ThuMuc $giai
    Expand-Archive $zip -DestinationPath $giai -Force
    $moi = Get-ChildItem $giai -Directory | Select-Object -First 1 | ForEach-Object { Join-Path $_.FullName 'plugins\all1-company' }
    if (-not (Test-Path (Join-Path $moi '.claude-plugin\plugin.json'))) { throw 'Bản tải về không có plugins\all1-company\.claude-plugin\plugin.json' }
    $vMoi = (Get-Content (Join-Path $moi '.claude-plugin\plugin.json') -Raw -Encoding UTF8 | ConvertFrom-Json).version
    Set-Location $env:USERPROFILE
    if (Test-Path $dich) {
        $vCu = (Get-Content (Join-Path $dich '.claude-plugin\plugin.json') -Raw -Encoding UTF8 | ConvertFrom-Json).version
        if ($vCu -eq $vMoi) { Write-Host "Plugin đã là bản mới nhất ($vMoi)."; return }
        $sl = Join-Path $env:USERPROFILE (".claude\all1-company-backup-$vCu-" + (Get-Date -Format 'yyyyMMdd-HHmm'))
        Move-Item $dich $sl
        Write-Ghi "Sao lưu bản $vCu tại $sl"
    } else { $vCu = 'chưa có' }
    New-Item -ItemType Directory -Force (Split-Path $dich) | Out-Null
    Copy-Item $moi $dich -Recurse
    Write-Host "Plugin: $vCu -> $vMoi tại $dich. Mở phiên mới để thấy lệnh mới."
}

function Update-PluginVaDon {
    try { Update-Plugin } finally { try { Remove-ThuMuc (Join-Path $ThuMuc 'tai-ve') } catch {} }
}

function Remove-All1 {
    if (-not $KhongSuaPath) {
        $u = [Environment]::GetEnvironmentVariable('Path', 'User')
        $giu = @($u -split ';' | Where-Object { $_ -and -not $_.StartsWith($ThuMuc, [StringComparison]::OrdinalIgnoreCase) })
        [Environment]::SetEnvironmentVariable('Path', ($giu -join ';'), 'User')
        foreach ($b in 'ALL1_HOME', 'ALL1_PYTHON') { [Environment]::SetEnvironmentVariable($b, $null, 'User') }
    }
    if (Test-Path $ThuMuc) {
        if (-not (Test-Path (Join-Path $ThuMuc '.all1-cai-dat'))) { throw "$ThuMuc không phải thư mục do cai-dat.ps1 tạo (thiếu tệp đánh dấu .all1-cai-dat); không xoá" }
        Remove-ThuMuc $ThuMuc
    }
    Write-Host "Đã gỡ $ThuMuc và các dòng PATH của nó. Phần mềm cài từ nơi khác không bị đụng tới."
}

# ---------------- Chạy ----------------

if ($Go) { Remove-All1; exit 0 }
if ($CapNhatPlugin) { Update-PluginVaDon; exit 0 }

Update-PathPhien
$truoc = Get-TrangThai

$canCai = @()
if ($Phan) { $canCai = $Phan }
else {
    switch ($Muc) {
        '1' { $canCai = @('node') }
        '2' { $canCai = @('ffmpeg', 'python') }
        '3' { $canCai = @('ffmpeg', 'python', 'python-day-du', 'node') }
        '4' { $canCai = @('ffmpeg', 'python', 'python-day-du', 'node', 'git') }
    }
}

if (-not $canCai) {
    Show-TrangThai $truoc
    if ($Json) { $truoc | ConvertTo-Json -Depth 5 | Set-Content $Json -Encoding UTF8 }
    exit 0
}

New-Item -ItemType Directory -Force $Tools | Out-Null
Set-Content (Join-Path $ThuMuc '.all1-cai-dat') 'Thư mục này do cai-dat.ps1 của all1-company tạo. Gỡ: cai-dat.ps1 -Go' -Encoding UTF8
$loi = 0
foreach ($p in $canCai) {
    $daCo = $truoc.$p.co
    if ($daCo -and -not $TaiMoi) {
        Write-Buoc "$p : đã có, bỏ qua"
        [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'đã có' })
        continue
    }
    Write-Buoc "$p : đang cài"
    try {
        switch ($p) {
            'node' { Install-Node }
            'ffmpeg' { Install-Ffmpeg }
            'python' { Install-Python }
            'python-day-du' { Install-PythonDayDu }
            'git' { Install-Git }
            'zerotts' { Install-Zerotts }
            'videoflow' { Install-Videoflow }
        }
        [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'đã cài' })
    } catch {
        $loi++
        Write-Host "    LỖI: $($_.Exception.Message)"
        Write-Host "    Tự cài thủ công: $($LinkChinhThuc[$p])"
        [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'lỗi'; loi = $_.Exception.Message; link = $LinkChinhThuc[$p] })
    }
}

$tai = Join-Path $ThuMuc 'tai-ve'
try { Remove-ThuMuc $tai } catch {}

$sau = Get-TrangThai
Show-TrangThai $sau

$pyChon = Get-PythonChon
if ($pyChon -and ($canCai -match 'python|zerotts')) {
    Set-BienNguoiDung 'ALL1_HOME' $ThuMuc
    Set-BienNguoiDung 'ALL1_PYTHON' $pyChon
}
$kiemVideo = Join-Path $PSScriptRoot '..\..\autovideo\scripts\kiem_moi_truong.py'
if ($pyChon -and (Test-Path $kiemVideo) -and ($canCai -match 'python|ffmpeg')) {
    Write-Buoc "Kiểm môi trường làm video bằng $pyChon"
    $env:PYTHONIOENCODING = 'utf-8'
    & $pyChon $kiemVideo
}
if ($pyChon) { Write-Host "Python của ALL1: $pyChon (biến ALL1_PYTHON)" }

if ($Json) { [pscustomobject]@{ truoc = $truoc; sau = $sau; ketQua = $KetQua } | ConvertTo-Json -Depth 6 | Set-Content $Json -Encoding UTF8 }

Write-Host ''
Write-Host 'Phiên đang mở: chạy lệnh có dòng nạp lại PATH (xem SKILL.md). Phiên mở sau khi khởi động lại app sẽ tự thấy.'
if ($loi) { Write-Host "Có $loi phần lỗi, xem dòng LỖI ở trên."; exit 1 }
exit 0
