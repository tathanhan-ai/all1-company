<#
.SYNOPSIS
  Cài đặt phần mềm portable cho VanPhongAI trên Windows (không cần winget, không cần quyền quản trị).

.DESCRIPTION
  Port & mở rộng bộ cài SHA256 của all1-company cho nền tảng VanPhongAI v5.0.
  Mọi công cụ tải về đặt gọn trong thư mục người dùng (mặc định AI_OFFICE_HOME hoặc %USERPROFILE%\.ai-office;
  bản cài cũ đã có ở %LOCALAPPDATA%\ai-office thì giữ chỗ cũ):
    tools\node    Node.js LTS bản zip từ nodejs.org (kiểm SHASUMS256.txt)
    tools\ffmpeg  FFmpeg bản GPL từ github.com/BtbN/FFmpeg-Builds (kiểm SHA256 của GitHub)
                  Script dựng video gọi FFmpeg bằng đường dẫn tuyệt đối trong thư mục này, không chờ PATH.
    tools\uv      uv từ github.com/astral-sh/uv (kiểm SHA256 của GitHub)
    tools\git     PortableGit từ github.com/git-for-windows/git (kiểm SHA256 của GitHub)
    tools\gh      GitHub CLI từ github.com/cli/cli (kiểm SHA256 của GitHub)
    python        Python 3.12 do uv cài (uv tự kiểm)
    venv          Môi trường Python riêng chứa thư viện lõi VanPhongAI [neural,web,creative] & video
  Chế độ mặc định `-Muc kiem` chỉ đọc 100%, không tạo thư mục, không sửa PATH và trả mã thoát 0.

.PARAMETER Muc
  kiem  Chỉ kiểm tra môi trường, hoàn toàn chỉ đọc (mặc định)
  0     Lõi VanPhongAI: Python venv [neural,web,creative] + cài/dựng pixel-office (tự cài Node.js LTS nếu thiếu npm)
  1     Văn phòng trực quan 2D/3D + dựng video cơ bản (mặc định của CAI-DAT-NHANH.cmd):
        node, vanphong-core, pixel-office, git-bash, ffmpeg, giong-doc. Thêm -KhongVideo để bỏ ffmpeg, giong-doc
  2     Video cơ bản + lõi: ffmpeg, python, vanphong-core
  3     Video đầy đủ + Văn phòng 2D/3D: ffmpeg, python, python-day-du, node, vanphong-core, pixel-office
  4     Đầy đủ VPS 24/7: mức 3 cộng git (PortableGit + GitHub CLI)

.PARAMETER Phan
  Chọn từng phần riêng lẻ thay cho -Muc: node, ffmpeg, python, python-day-du, git, zerotts, vanphong-core, pixel-office,
  git-bash (chỉ Git kèm Git Bash cho Claude, không có GitHub CLI; chưa cài được thì chỉ cảnh báo),
  giong-doc (edge-tts ghim phiên bản, cho giọng đọc tiếng Việt), video-co-ban (= ffmpeg + giong-doc, docs/26),
  videoflow (kiểm và nối vào VanPhongAI: người cài tự cài ứng dụng ALL1 WorkFlow / TTA VideoFlow và MCP tta-videoflow;
  bộ cài đăng ký MCP vào Claude Code, dời skill TTA mức máy, tạo thư mục làm việc, docs/26).

.PARAMETER AppVideoflow
  Đường dẫn ứng dụng ALL1 WorkFlow (.exe), thắng đường dẫn đọc từ lối tắt Start Menu. Chỉ dùng với -Phan videoflow.

.PARAMETER GiuSkillTta
  Với -Phan videoflow: không dời skill TTA mức máy (tta-flow, autovideo, humanizer) ra khỏi ~/.claude/skills.

.PARAMETER DryRun
  Chỉ áp dụng cho -Phan videoflow: in việc sẽ làm, không ghi gì.

.PARAMETER KhongVideo
  Với -Muc 1: không cài ffmpeg và giong-doc (máy không cần dựng video).

.PARAMETER DangKyPlugin
  Đăng ký Plugin nội bộ vanphong-ai (.claude-plugin\) vào Claude Code CLI cục bộ (tự lọc cây plugin sạch nếu chạy từ kho Git, và in hướng dẫn gắn trong Claude Desktop nếu chưa có lệnh claude).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Muc kiem
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Muc 1 -DangKyPlugin
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Muc 3
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Phan zerotts
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Go
#>
[CmdletBinding()]
param(
    [ValidateSet('kiem', '0', '1', '2', '3', '4')]
    [string]$Muc = 'kiem',
    [ValidateSet('node', 'ffmpeg', 'python', 'python-day-du', 'git', 'git-bash', 'zerotts', 'vanphong-core', 'pixel-office', 'giong-doc', 'video-co-ban', 'videoflow')]
    [string[]]$Phan,
    [switch]$KhongVideo,
    [string]$ThuMuc = '',
    [string]$EngineRoot = '',
    [switch]$KhongSuaPath,
    [switch]$TaiMoi,
    [Alias('CapNhatPlugin')]
    [switch]$DangKyPlugin,
    [switch]$Go,
    [string]$Json,
    [string]$AppVideoflow = '',
    [switch]$GiuSkillTta,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
} catch {}

if ([string]::IsNullOrWhiteSpace($ThuMuc)) {
    # VPS-07: không đặt trong %LOCALAPPDATA% (Claude Desktop MSIX ảo hoá AppData, task chạy ngoài không thấy).
    $cu = Join-Path $env:USERPROFILE 'AppData\Local\ai-office'
    # Biến trong tiến trình có thể đã cũ: Claude Desktop mở lúc bản cài cũ ở AppData còn, rồi bộ gỡ xoá
    # thư mục và biến người dùng. Chỉ bỏ qua đúng trường hợp đó. Đường dẫn đặt có chủ ý vẫn được dùng,
    # kể cả khi thư mục chưa tạo.
    $homeTienTrinh = if ($env:AI_OFFICE_HOME) { $env:AI_OFFICE_HOME.Trim() } else { '' }
    $homeNguoiDung = ([string][Environment]::GetEnvironmentVariable('AI_OFFICE_HOME', 'User')).Trim()
    $laChoCu = $false
    if ($homeTienTrinh) {
        try { $laChoCu = [System.IO.Path]::GetFullPath($homeTienTrinh).TrimEnd('\') -ieq [System.IO.Path]::GetFullPath($cu).TrimEnd('\') } catch {}
    }
    # Chỗ cũ chỉ còn hiệu lực khi thật sự có bản cài ở đó. Trong app, thư mục có thể "có" chỉ vì một tiến trình
    # mang biến cũ vừa tạo lại nó (ví dụ secrets\) trong kho ảo hoá; cài vào đó thì ngoài app không thấy.
    $coCaiDatCu = (Test-Path -LiteralPath (Join-Path $cu 'workspaces.json') -PathType Leaf) -or
        (Test-Path -LiteralPath (Join-Path $cu 'venv\Scripts\python.exe') -PathType Leaf)
    if ($laChoCu -and -not $coCaiDatCu) {
        $homeTienTrinh = ''
        $nguoiDungLaChoCu = $false
        if ($homeNguoiDung) {
            try { $nguoiDungLaChoCu = [System.IO.Path]::GetFullPath($homeNguoiDung).TrimEnd('\') -ieq [System.IO.Path]::GetFullPath($cu).TrimEnd('\') } catch {}
        }
        if ($homeNguoiDung -and -not $nguoiDungLaChoCu) { $homeTienTrinh = $homeNguoiDung }
    }
    if ($homeTienTrinh) {
        $ThuMuc = $homeTienTrinh
    } else {
        if ((Test-Path -LiteralPath (Join-Path $cu 'workspaces.json') -PathType Leaf) -or
            (Test-Path -LiteralPath (Join-Path $cu 'venv\Scripts\python.exe') -PathType Leaf)) {
            $ThuMuc = $cu
        } else {
            $ThuMuc = Join-Path $env:USERPROFILE '.ai-office'
        }
    }
}

if ([string]::IsNullOrWhiteSpace($EngineRoot)) {
    $parent1 = Split-Path -Parent $PSScriptRoot
    $parent2 = Split-Path -Parent $parent1
    $EngineRoot = (Resolve-Path -LiteralPath $parent2).Path
}

$Tools = Join-Path $ThuMuc 'tools'
$Venv = Join-Path $ThuMuc 'venv'
$VenvPy = Join-Path (Join-Path $Venv 'Scripts') 'python.exe'
$EngineVenvPy = Join-Path (Join-Path (Join-Path $EngineRoot '.venv') 'Scripts') 'python.exe'
$Arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'x64' }
$KetQua = New-Object System.Collections.ArrayList

# edge-tts không phải API chính thức, Microsoft đổi cơ chế theo đợt (lỗi 403): ghim bản đã thử, nâng có kiểm soát (docs/26).
$PhienBanEdgeTts = '7.4.2'
$GoiGiongDoc = @("edge-tts==$PhienBanEdgeTts")
$GoiPython = @('numpy', 'opencv-python-headless==4.10.0.84', 'faster-whisper') + $GoiGiongDoc
# resemblyzer cài riêng với --no-deps: webrtcvad cần trình biên dịch C; webrtcvad-wheels là bản dựng sẵn cùng tên mô-đun.
$GoiPythonDayDu = @('pillow', 'scipy', 'playwright', 'rembg', 'yt-dlp', 'librosa', 'webrtcvad-wheels')
$LinkChinhThuc = @{
    node            = 'https://nodejs.org'
    ffmpeg          = 'https://ffmpeg.org/download.html'
    python          = 'https://www.python.org/downloads/windows/'
    'python-day-du' = 'https://pypi.org'
    git             = 'https://git-scm.com/download/win  và  https://cli.github.com'
    'git-bash'      = 'https://git-scm.com/download/win'
    zerotts         = 'https://pypi.org/project/zerotts/'
    'giong-doc'     = 'https://pypi.org/project/edge-tts/'
    'vanphong-core' = 'pyproject.toml ([neural,web,creative])'
    'pixel-office'  = 'cd pixel-office; npm.cmd install; npm.cmd run build'
}

function Write-Buoc([string]$m) { Write-Host "==> $m" }
function Write-Ghi([string]$m) { Write-Host "    $m" }

function Update-PathPhien {
    $m = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $u = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = (@($m, $u) | Where-Object { $_ }) -join ';'
}

function Add-DuongDan([string]$dir) {
    if (-not ($env:Path -split ';' | Where-Object { $_.TrimEnd('\') -ieq $dir.TrimEnd('\') })) {
        $env:Path = "$dir;$env:Path"
    }
    if ($KhongSuaPath) { return }
    $u = [Environment]::GetEnvironmentVariable('Path', 'User')
    $parts = @($u -split ';' | Where-Object { $_ })
    if ($parts | Where-Object { $_.TrimEnd('\') -ieq $dir.TrimEnd('\') }) { return }
    [Environment]::SetEnvironmentVariable('Path', ((@($dir) + $parts) -join ';'), 'User')
}

function Set-BienNguoiDung([string]$ten, [string]$giaTri) {
    Set-Item -Path "env:$ten" -Value $giaTri
    if (-not $KhongSuaPath) {
        [Environment]::SetEnvironmentVariable($ten, $giaTri, 'User')
    }
}

function Get-Lenh([string]$ten) {
    $c = Get-Command $ten -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
    if ($c) { $c.Source } else { $null }
}

# VPS-02: luôn dùng npm.cmd (npm.ps1 có thể bị chặn bởi ExecutionPolicy hoặc làm lệch tham số).
function Get-Npm {
    $c = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
    if ($c) { return $c.Source }
    $p = Get-Lenh 'npm'
    if ($p -and $p -match '\.ps1$') {
        $cmd = [System.IO.Path]::ChangeExtension($p, '.cmd')
        if (Test-Path -LiteralPath $cmd -PathType Leaf) { return $cmd }
    }
    return $p
}

# VPS-02: Node 22.x có bản npm bỏ qua --prefix khi đọc package.json (ENOENT ở thư mục đang đứng).
# Chạy npm ngay trong thư mục dự án thay vì dựa vào --prefix.
function Invoke-NpmTai([string]$npm, [string]$thuMuc, [string[]]$thamSo) {
    Push-Location -LiteralPath $thuMuc
    try {
        & $npm @thamSo
    } finally {
        Pop-Location
    }
}

function Get-PhienBan([string]$exe, [string[]]$thamSo) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $o = & $exe @thamSo 2>&1 | Select-Object -First 1
        "$o".Trim()
    } catch {
        ''
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Test-NhapDuoc([string]$py, [string]$maPython) {
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $null = & $py -c $maPython 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Test-VanPhongCoreDungThuMuc([string]$py, [string]$engineDir) {
    if (-not $py -or -not $engineDir) { return $false }
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $code = 'import os, sys; from pathlib import Path; import ai_office, yaml, fastapi, uvicorn, sqlite_vec, onnxruntime, PIL, playwright; from tokenizers import Tokenizer; Tokenizer.enable_padding; mod = Path(os.path.normcase(str(Path(ai_office.__file__).resolve()))); root = Path(os.path.normcase(str(Path(sys.argv[1]).resolve()))); sys.exit(0 if mod.is_relative_to(root) else 2)'
        $null = & $py -c $code $engineDir 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Get-PythonDeChayScript {
    $py = Get-PythonChon
    if ($py) { return [pscustomobject]@{ Exe = $py; Prefix = @() } }
    foreach ($name in @('python', 'python3')) {
        $cand = Get-Lenh $name
        if ($cand) { return [pscustomobject]@{ Exe = $cand; Prefix = @() } }
    }
    $pyLauncher = Get-Lenh 'py'
    if ($pyLauncher) { return [pscustomobject]@{ Exe = $pyLauncher; Prefix = @('-3') } }
    return $null
}

function Get-ClaudeLenh {
    $all = @(Get-Command 'claude' -All -ErrorAction SilentlyContinue | Where-Object {
        $_.Source -and $_.Source -notmatch '\\WindowsApps\\'
    })
    if ($all.Count -eq 0) { return $null }

    # Ưu tiên .exe/.cmd/.bat hơn .ps1 trong cùng thư mục, bỏ qua tệp shim POSIX không có phần mở rộng trên Windows
    $byDir = New-Object System.Collections.Specialized.OrderedDictionary
    foreach ($cmd in $all) {
        $src = $cmd.Source
        $ext = [System.IO.Path]::GetExtension($src).ToLowerInvariant()
        if ($ext -notin @('.exe', '.cmd', '.bat', '.ps1')) { continue }
        $dir = (Split-Path -Parent $src).ToLowerInvariant()
        $rank = switch ($ext) {
            '.exe' { 1 }
            '.cmd' { 2 }
            '.bat' { 3 }
            default { 4 }
        }
        if (-not $byDir.Contains($dir) -or $rank -lt $byDir[$dir].Rank) {
            $byDir[$dir] = [pscustomobject]@{ Source = $src; Rank = $rank }
        }
    }

    $candidates = @($byDir.Values | ForEach-Object { $_.Source })
    if ($candidates.Count -eq 0) {
        return (Get-Lenh 'claude')
    }
    if ($candidates.Count -eq 1) {
        return $candidates[0]
    }

    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        foreach ($cand in $candidates) {
            $global:LASTEXITCODE = 0
            $probe = @(& $cand --version 2>&1 | ForEach-Object { "$_" })
            $rcProbe = $LASTEXITCODE
            $txtProbe = ($probe -join ' ').Trim()
            if ($rcProbe -eq 0) {
                return $cand
            }
            if ($txtProbe -notmatch 'is not recognized|cannot find|ENOENT|không nhận dạng') {
                return $cand
            }
        }
    } finally {
        $ErrorActionPreference = $prev
    }
    return $candidates[0]
}

function Get-TaiSanGitHub([string]$repo, [string]$mau, [switch]$MoiNhat) {
    $h = @{ 'User-Agent' = 'vanphongai-cai-dat'; Accept = 'application/vnd.github+json' }
    $rel = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/latest" -Headers $h
    $ds = @($rel.assets | Where-Object { $_.name -match $mau })
    if ($MoiNhat) {
        $ds = @($ds | Sort-Object { [regex]::Match($_.name, '\d+(\.\d+)+').Value -as [version] } -Descending)
    }
    $a = $ds | Select-Object -First 1
    if (-not $a) { throw "Không tìm thấy tệp khớp '$mau' trong bản phát hành mới nhất của $repo" }
    if (-not $a.digest -or $a.digest -notmatch '^sha256:') {
        throw "GitHub không cung cấp mã SHA256 cho $($a.name); dừng để an toàn"
    }
    [pscustomobject]@{
        Ten      = $a.name
        Url      = $a.browser_download_url
        Sha      = $a.digest.Substring(7).ToUpper()
        PhienBan = $rel.tag_name
    }
}

function Save-DaKiem([string]$url, [string]$sha, [string]$ra) {
    for ($lan = 1; $lan -le 2; $lan++) {
        try {
            Invoke-WebRequest $url -OutFile $ra -UseBasicParsing -Headers @{ 'User-Agent' = 'vanphongai-cai-dat' }
            $th = (Get-FileHash $ra -Algorithm SHA256).Hash
            if ($th -ne $sha.ToUpper()) {
                Remove-Item -LiteralPath $ra -Force -ErrorAction SilentlyContinue
                throw "Mã SHA256 không khớp cho $url"
            }
            return
        } catch {
            if ($lan -eq 2) { throw }
            Write-Ghi "Lần tải 1 lỗi: $($_.Exception.Message). Thử lại..."
        }
    }
}

function Remove-ThuMuc([string]$p) {
    if (-not (Test-Path -LiteralPath $p)) { return }
    $full = (Resolve-Path -LiteralPath $p).ProviderPath
    cmd /c "rd /s /q `"\\?\$full`"" | Out-Null
    if (Test-Path -LiteralPath $p) { throw "Không xoá được $p" }
}

function Expand-VaoThuMuc([string]$zip, [string]$dich) {
    $tar = Join-Path $env:SystemRoot 'System32\tar.exe'
    if (Test-Path -LiteralPath $tar) {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $ds = @(& $tar -tf $zip | Where-Object { $_ })
            $goc = @($ds | ForEach-Object { ($_ -split '[\\/]')[0] } | Select-Object -Unique)
            $boLop = if ($goc.Count -eq 1 -and ($ds | Where-Object { $_ -match '[\\/].' })) { 1 } else { 0 }
            Remove-ThuMuc $dich
            New-Item -ItemType Directory -Force $dich | Out-Null
            & $tar -xf $zip -C $dich --strip-components $boLop
            if ($LASTEXITCODE -ne 0) { throw "tar giải nén $zip lỗi (mã $LASTEXITCODE)" }
            return
        } finally {
            $ErrorActionPreference = $prev
        }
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

# ---------------- Kiểm tra chỉ đọc ----------------

function Get-PythonChon {
    if (-not $TaiMoi) {
        if (Test-Path -LiteralPath $EngineVenvPy -PathType Leaf) { return $EngineVenvPy }
        if (Test-Path -LiteralPath $VenvPy -PathType Leaf) { return $VenvPy }
        if ($env:AI_OFFICE_PYTHON -and (Test-Path -LiteralPath $env:AI_OFFICE_PYTHON -PathType Leaf)) { return $env:AI_OFFICE_PYTHON }
        if ($env:ALL1_PYTHON -and (Test-Path -LiteralPath $env:ALL1_PYTHON -PathType Leaf)) { return $env:ALL1_PYTHON }
        $sys = Get-Lenh 'python'
        if ($sys -and (Test-NhapDuoc $sys 'import numpy, cv2, faster_whisper, edge_tts')) { return $sys }
    } elseif (Test-Path -LiteralPath $VenvPy -PathType Leaf) {
        return $VenvPy
    }
    return $null
}

# Git Bash mà Claude dùng được: biến người dùng chỉ sẵn, bản do bộ cài đặt, chỗ cài mặc định, hay cạnh git.exe trên PATH.
function Get-GitBash {
    $cho = @($env:CLAUDE_CODE_GIT_BASH_PATH, [Environment]::GetEnvironmentVariable('CLAUDE_CODE_GIT_BASH_PATH', 'User'),
        (Join-Path $Tools 'git\bin\bash.exe'))
    foreach ($g in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:USERPROFILE 'AppData\Local\Programs'))) {
        if ($g) { $cho += (Join-Path $g 'Git\bin\bash.exe') }
    }
    $git = Get-Lenh 'git'
    if ($git) { $cho += (Join-Path (Split-Path -Parent (Split-Path -Parent $git)) 'bin\bash.exe') }
    foreach ($c in $cho) { if ($c -and (Test-Path -LiteralPath $c -PathType Leaf)) { return $c } }
    return ''
}

# FFmpeg do bộ cài đặt nằm ở tools\ffmpeg\bin. Tiến trình mở trước lúc cài (Claude Desktop và mọi lệnh con)
# chưa thấy PATH mới, nên kiểm thêm đúng chỗ đó.
function Get-LenhFfmpeg([string]$ten) {
    $c = Get-Lenh $ten
    if ($c) { return $c }
    $p = Join-Path (Join-Path (Join-Path $Tools 'ffmpeg') 'bin') "$ten.exe"
    if (Test-Path -LiteralPath $p -PathType Leaf) { return $p }
    return $null
}

function Get-TrangThai {
    $node = Get-Lenh 'node'
    $ff = Get-LenhFfmpeg 'ffmpeg'
    $fp = Get-LenhFfmpeg 'ffprobe'
    $git = Get-Lenh 'git'
    $gh = Get-Lenh 'gh'
    $nodeVer = if ($node) { Get-PhienBan $node @('-v') } else { '' }
    $nodeOk = $false
    if ($nodeVer -match '^v(\d+)') { $nodeOk = ([int]$Matches[1] -ge 20) }

    $pyOk = $false
    $pyDayDu = $false
    $zerotts = $false
    $giongDoc = $false
    $coreOk = $false
    $coreNote = ''
    $pyVer = ''
    $py = Get-PythonChon
    if ($py) {
        $pyVer = Get-PhienBan $py @('--version')
        $pyOk = Test-NhapDuoc $py 'import numpy, cv2, faster_whisper, edge_tts'
        $pyDayDu = Test-NhapDuoc $py 'import PIL, scipy, playwright, rembg, yt_dlp, resemblyzer, torch'
        $zerotts = Test-NhapDuoc $py 'import zerotts'
        $giongDoc = Test-NhapDuoc $py 'import edge_tts'
        $coreOk = Test-VanPhongCoreDungThuMuc $py $EngineRoot
        if (-not $coreOk -and (Test-NhapDuoc $py 'import ai_office')) {
            $coreNote = '(đang trỏ Engine cũ -> cần cập nhật)'
        }
    }

    $pixelCli = Join-Path (Join-Path (Join-Path $EngineRoot 'pixel-office') 'dist') 'cli.js'
    $pixelWeb = Join-Path (Join-Path (Join-Path (Join-Path $EngineRoot 'pixel-office') 'dist') 'webview') 'index.html'
    $pixelFastify = Join-Path (Join-Path (Join-Path $EngineRoot 'pixel-office') 'node_modules') 'fastify'
    $pixelOk = (Test-Path -LiteralPath $pixelCli -PathType Leaf) -and (Test-Path -LiteralPath $pixelWeb -PathType Leaf) -and (Test-Path -LiteralPath $pixelFastify -PathType Container)

    $osCaption = 'Windows'
    try { $osCaption = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).Caption } catch {}
    $laAdmin = $false
    try {
        $laAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {}
    $trong = 0.0
    try {
        $oDia = Split-Path -Qualifier $ThuMuc
        if ($oDia) {
            $trong = [math]::Round((Get-PSDrive ($oDia.TrimEnd(':'))).Free / 1GB, 1)
        }
    } catch {}

    [pscustomobject]@{
        may             = [pscustomobject]@{
            ten           = $env:COMPUTERNAME
            nguoiDung     = $env:USERNAME
            heDieuHanh    = $osCaption
            kienTruc      = $Arch
            dieuKhienTuXa = [bool]($env:SESSIONNAME -like 'RDP-*')
            quanTri       = $laAdmin
            winget        = [bool](Get-Lenh 'winget')
            choco         = [bool](Get-Lenh 'choco')
            oDiaTrongGB   = $trong
            thuMucCaiDat  = $ThuMuc
            engineRoot    = $EngineRoot
        }
        node            = [pscustomobject]@{ co = $nodeOk; noi = $node; phienBan = $nodeVer }
        ffmpeg          = [pscustomobject]@{ co = [bool]($ff -and $fp); noi = $ff; phienBan = $(if ($ff) { Get-PhienBan $ff @('-version') } else { '' }) }
        python          = [pscustomobject]@{ co = $pyOk; noi = $py; phienBan = $pyVer }
        'python-day-du' = [pscustomobject]@{ co = $pyDayDu }
        'vanphong-core' = [pscustomobject]@{ co = $coreOk; noi = $py; phienBan = $(if ($coreNote) { "$pyVer $coreNote".Trim() } else { $pyVer }) }
        'pixel-office'  = [pscustomobject]@{ co = $pixelOk; noi = $pixelCli }
        git             = [pscustomobject]@{ co = [bool]($git -and $gh); noi = $git; phienBan = $(if ($git) { Get-PhienBan $git @('--version') } else { '' }); gh = $gh }
        'git-bash'      = [pscustomobject]@{ co = [bool](Get-GitBash); noi = (Get-GitBash) }
        zerotts         = [pscustomobject]@{ co = $zerotts }
        'giong-doc'     = [pscustomobject]@{ co = $giongDoc; noi = $py }
    }
}

function Show-TrangThai($t) {
    $m = $t.may
    Write-Host ''
    Write-Host "Máy: $($m.ten) | $($m.heDieuHanh) | $($m.kienTruc) | người dùng $($m.nguoiDung)"
    Write-Host "Engine: $($m.engineRoot) | Thư mục công cụ: $($m.thuMucCaiDat)"
    if ($m.dieuKhienTuXa) {
        Write-Host "CHÚ Ý: đây là phiên điều khiển từ xa (Remote Desktop). Phần mềm sẽ cài trên máy '$($m.ten)'."
    }
    Write-Host ("Quyền quản trị: {0} (không bắt buộc) | winget: {1} | choco: {2} | ổ đĩa trống: {3} GB" -f `
        $(if ($m.quanTri) { 'có' } else { 'không' }), `
        $(if ($m.winget) { 'có' } else { 'không' }), `
        $(if ($m.choco) { 'có' } else { 'không' }), `
        $m.oDiaTrongGB)
    Write-Host ''
    $hang = @(
        @('node', 'Node.js >= 20', $t.node.co, $t.node.phienBan),
        @('ffmpeg', 'FFmpeg + ffprobe', $t.ffmpeg.co, $t.ffmpeg.phienBan),
        @('vanphong-core', 'VanPhongAI Python [neural,web,creative]', $t.'vanphong-core'.co, $t.'vanphong-core'.phienBan),
        @('pixel-office', 'Pixel Office 2D/3D (dist/cli.js + webview)', $t.'pixel-office'.co, ''),
        @('python', 'Python + thư viện video cơ bản (autovideo)', $t.python.co, $t.python.phienBan),
        @('python-day-du', 'Thư viện video đầy đủ (Pillow, rembg, torch...)', $t.'python-day-du'.co, ''),
        @('git-bash', 'Git Bash cho Claude', $t.'git-bash'.co, $t.'git-bash'.noi),
        @('git', 'Git + GitHub CLI', $t.git.co, $t.git.phienBan),
        @('giong-doc', "Giọng đọc edge-tts (dựng video, bản $PhienBanEdgeTts)", $t.'giong-doc'.co, ''),
        @('zerotts', 'ZeroTTS (giọng đọc offline dự phòng)', $t.zerotts.co, '')
    )
    foreach ($h in $hang) {
        Write-Host ("  [{0}] {1,-15} {2,-48} {3}" -f $(if ($h[2]) { ' OK ' } else { 'THIẾU' }), $h[0], $h[1], $h[3])
    }
    Write-Host ''
}

# ---------------- Cài từng phần ----------------

function Install-Node {
    $idx = @(Invoke-RestMethod 'https://nodejs.org/dist/index.json' | ForEach-Object { $_ })
    $lts = $idx | Where-Object { $_.lts -and $_.lts -ne $false -and $_.files -contains "win-$Arch-zip" } | Select-Object -First 1
    if (-not $lts) { throw 'Không tìm thấy bản Node.js LTS trên nodejs.org' }
    $v = $lts.version
    $ten = "node-$v-win-$Arch.zip"
    $sums = (Invoke-WebRequest "https://nodejs.org/dist/$v/SHASUMS256.txt" -UseBasicParsing).Content
    $dong = ($sums -split "`n") | Where-Object { $_ -match "\s$([regex]::Escape($ten))\s*$" } | Select-Object -First 1
    if (-not $dong) { throw "SHASUMS256.txt không có $ten" }
    $sha = ($dong -split '\s+')[0]
    $zip = Join-Path (New-ThuMucTai) $ten
    Write-Ghi "Tải Node.js $v từ nodejs.org (kiểm SHA256)"
    Save-DaKiem "https://nodejs.org/dist/$v/$ten" $sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'node')
    Add-DuongDan (Join-Path $Tools 'node')
    Add-DuongDan (Join-Path $env:APPDATA 'npm')
}

function Install-Ffmpeg {
    $a = Get-TaiSanGitHub 'BtbN/FFmpeg-Builds' "^ffmpeg-n[\d.]+-latest-win64-gpl-[\d.]+\.zip$" -MoiNhat
    $zip = Join-Path (New-ThuMucTai) $a.Ten
    Write-Ghi "Tải $($a.Ten) từ github.com/BtbN/FFmpeg-Builds (kiểm SHA256)"
    Save-DaKiem $a.Url $a.Sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'ffmpeg')
    Add-DuongDan (Join-Path (Join-Path $Tools 'ffmpeg') 'bin')
}

function Install-Uv {
    $uvExe = Join-Path (Join-Path $Tools 'uv') 'uv.exe'
    if (Test-Path -LiteralPath $uvExe -PathType Leaf) { return $uvExe }
    $kt = if ($Arch -eq 'arm64') { 'aarch64' } else { 'x86_64' }
    $a = Get-TaiSanGitHub 'astral-sh/uv' "^uv-$kt-pc-windows-msvc\.zip$"
    $zip = Join-Path (New-ThuMucTai) $a.Ten
    Write-Ghi "Tải uv $($a.PhienBan) từ github.com/astral-sh/uv (kiểm SHA256)"
    Save-DaKiem $a.Url $a.Sha $zip
    Expand-VaoThuMuc $zip (Join-Path $Tools 'uv')
    $uvExe
}

function Invoke-Uv([string[]]$thamSo) {
    $uv = Install-Uv
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $ThuMuc 'python'
    $env:UV_PYTHON_BIN_DIR = Join-Path (Join-Path $ThuMuc 'python') 'bin'
    $env:UV_CACHE_DIR = Join-Path $ThuMuc 'cache'
    $env:UV_PYTHON_PREFERENCE = 'only-managed'
    # uv in tiến trình ra stderr; PS 5.1 biến dòng đó thành lỗi khi đầu ra bị chuyển hướng (*> log) -> chỉ xét mã thoát.
    $ErrorActionPreference = 'Continue'
    & $uv @thamSo
    if ($LASTEXITCODE -ne 0) { throw "uv $($thamSo -join ' ') báo lỗi (mã $LASTEXITCODE)" }
}

function Install-PythonMoiTruong {
    $py = Get-PythonChon
    if (-not $py) {
        Write-Ghi 'Cài Python 3.12 riêng cho VanPhongAI (không đụng Python đang có trên máy)'
        Invoke-Uv @('python', 'install', '3.12')
        Invoke-Uv @('venv', $Venv, '--python', '3.12', '--seed')
        $py = $VenvPy
    }
    Set-BienNguoiDung 'AI_OFFICE_HOME' $ThuMuc
    Set-BienNguoiDung 'AI_OFFICE_ENGINE_ROOT' $EngineRoot
    Set-BienNguoiDung 'AI_OFFICE_PYTHON' $py
    Set-BienNguoiDung 'ALL1_PYTHON' $py
    if ($py -eq $VenvPy) {
        Add-DuongDan (Join-Path $Venv 'Scripts')
    }
    $py
}

function Install-VanPhongCore {
    $py = Install-PythonMoiTruong
    $pyproject = Join-Path $EngineRoot 'pyproject.toml'
    if (-not (Test-Path -LiteralPath $pyproject -PathType Leaf)) {
        throw "Không tìm thấy pyproject.toml tại $EngineRoot"
    }
    Set-BienNguoiDung 'AI_OFFICE_HOME' $ThuMuc
    Set-BienNguoiDung 'AI_OFFICE_ENGINE_ROOT' $EngineRoot
    Set-BienNguoiDung 'AI_OFFICE_PYTHON' $py
    Set-BienNguoiDung 'ALL1_PYTHON' $py
    $spec = "${EngineRoot}[neural,web,creative]"
    Write-Ghi "Cài lõi VanPhongAI [neural,web,creative] vào $py"
    Invoke-Uv @('pip', 'install', '--python', $py, '-e', $spec)
}

function Install-PixelOffice {
    $pixelDir = Join-Path $EngineRoot 'pixel-office'
    if (-not (Test-Path -LiteralPath (Join-Path $pixelDir 'package.json') -PathType Leaf)) {
        throw "Không tìm thấy pixel-office\package.json tại $pixelDir"
    }
    $npm = Get-Npm
    if (-not $npm) {
        Write-Ghi 'Chưa có npm trên PATH — tự động cài Node.js LTS portable trước khi cài Pixel Office...'
        Install-Node
        if (-not $KhongSuaPath) { Update-PathPhien }
        $nodeDir = Join-Path $Tools 'node'
        if (Test-Path -LiteralPath $nodeDir -PathType Container) {
            Add-DuongDan $nodeDir
        }
        $npm = Get-Npm
        if (-not $npm) {
            $npmLocal = Join-Path $nodeDir 'npm.cmd'
            if (Test-Path -LiteralPath $npmLocal -PathType Leaf) { $npm = $npmLocal }
        }
        if (-not $npm) {
            throw 'Đã cài Node.js nhưng vẫn chưa tìm thấy npm trên PATH.'
        }
    }
    $pixelCli = Join-Path (Join-Path $pixelDir 'dist') 'cli.js'
    $pixelWeb = Join-Path (Join-Path (Join-Path $pixelDir 'dist') 'webview') 'index.html'
    $fastifyDir = Join-Path (Join-Path $pixelDir 'node_modules') 'fastify'
    $nodeMods = Join-Path $pixelDir 'node_modules'
    $hasPrebuiltDist = (Test-Path -LiteralPath $pixelCli -PathType Leaf) -and (Test-Path -LiteralPath $pixelWeb -PathType Leaf)
    $hasBuildSources = (Test-Path -LiteralPath (Join-Path $pixelDir 'esbuild.js') -PathType Leaf) -and (Test-Path -LiteralPath (Join-Path $pixelDir 'server') -PathType Container)

    if ($hasPrebuiltDist -and -not $hasBuildSources) {
        if ($TaiMoi -and (Test-Path -LiteralPath $nodeMods -PathType Container)) {
            Write-Ghi "Gỡ node_modules cũ tại $pixelDir để cài mới gói runtime (--omit=dev)..."
            Remove-ThuMuc $nodeMods
        }
        if ($TaiMoi -or -not (Test-Path -LiteralPath $fastifyDir -PathType Container)) {
            Write-Ghi "Gói .zip dựng sẵn (dist\): chỉ cài gói runtime (--omit=dev) tại $pixelDir"
            Invoke-NpmTai $npm $pixelDir @('install', '--omit=dev', '--ignore-scripts', '--workspaces=false', '--no-save')
            if ($LASTEXITCODE -ne 0) { throw "npm install --omit=dev cho pixel-office thất bại (mã $LASTEXITCODE)" }
        } else {
            Write-Ghi 'Pixel Office đã dựng sẵn và đủ gói runtime Fastify, bỏ qua bước cài lại.'
        }
        return
    }

    if ($hasPrebuiltDist -and -not $TaiMoi) {
        if (-not (Test-Path -LiteralPath $fastifyDir -PathType Container)) {
            Write-Ghi "Phát hiện Pixel Office đã dựng sẵn (dist\); chỉ cài gói runtime (--omit=dev) tại $pixelDir"
            Invoke-NpmTai $npm $pixelDir @('install', '--omit=dev', '--ignore-scripts', '--workspaces=false', '--no-save')
            if ($LASTEXITCODE -ne 0) { throw "npm install --omit=dev cho pixel-office thất bại (mã $LASTEXITCODE)" }
        } else {
            Write-Ghi 'Pixel Office đã dựng sẵn và đủ gói runtime Fastify, bỏ qua bước build lại.'
        }
        return
    }

    if (-not $hasBuildSources) {
        throw "Thiếu cả pixel-office\dist dựng sẵn lẫn mã nguồn build (esbuild.js / server\) tại $pixelDir."
    }

    Write-Ghi "Kiểm tra & dựng Pixel Office 2D/3D tại $pixelDir"
    if ($TaiMoi -or -not (Test-Path -LiteralPath $nodeMods -PathType Container)) {
        Invoke-NpmTai $npm $pixelDir @('install')
        if ($LASTEXITCODE -ne 0) { throw "npm install cho pixel-office thất bại (mã $LASTEXITCODE)" }
    }
    Invoke-NpmTai $npm $pixelDir @('run', 'build')
    if ($LASTEXITCODE -ne 0) { throw "npm run build cho pixel-office thất bại (mã $LASTEXITCODE)" }
}

# VPS-04: hộp "Tải lên Plugin" của Claude Desktop chỉ nhận tệp .zip có .claude-plugin\plugin.json
# ngay ở gốc (không bọc thư mục con, dấu /). Dựng sẵn <EngineRoot>anphong-ai-plugin.zip.
function New-VanPhongPluginZip {
    $out = Join-Path $EngineRoot 'vanphong-ai-plugin.zip'
    $srcDir = Join-Path $EngineRoot 'src'
    $bundler = Join-Path (Join-Path $srcDir 'ai_office') 'plugin_bundle.py'
    if (-not (Test-Path -LiteralPath $bundler -PathType Leaf)) {
        if (Test-Path -LiteralPath $out -PathType Leaf) { return $out }
        Write-Host "    LỖI: Thiếu srci_office\plugin_bundle.py để dựng $out."
        return $null
    }
    $pyInfo = Get-PythonDeChayScript
    if (-not $pyInfo) {
        if (Test-Path -LiteralPath $out -PathType Leaf) { return $out }
        Write-Host '    LỖI: Không tìm thấy Python để dựng vanphong-ai-plugin.zip.'
        return $null
    }
    $prevPyPath = $env:PYTHONPATH
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $env:PYTHONPATH = $srcDir
        $global:LASTEXITCODE = 0
        $zipArgs = @()
        if ($pyInfo.Prefix) { $zipArgs += $pyInfo.Prefix }
        $zipArgs += @('-m', 'ai_office.plugin_bundle', '--engine-root', $EngineRoot, '--out', $out)
        $outZip = @(& $pyInfo.Exe @zipArgs 2>&1 | ForEach-Object { "$_" })
        if ($LASTEXITCODE -ne 0) {
            Write-Host "    LỖI: Không dựng được $out (mã $LASTEXITCODE): $(($outZip -join ' ').Trim())"
            if (Test-Path -LiteralPath $out -PathType Leaf) { return $out }
            return $null
        }
    } finally {
        $ErrorActionPreference = $prevEap
        if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    }
    return $out
}

function Show-HuongDanTaiPluginZip([string]$zipPath) {
    if (-not $zipPath) { return }
    Write-Buoc 'Cài Plugin vanphong-ai trên Claude Desktop (giao diện)'
    Write-Ghi 'Claude Desktop -> Plugins -> Tải lên Plugin -> trong hộp thoại Open chọn thẳng tệp:'
    Write-Ghi "    $zipPath"
    Write-Ghi 'Chọn đúng tệp .zip này (không chọn thư mục, không chọn VanPhongAI-v*.zip bản phát hành).'
}

function Register-LocalClaudePlugin {
    $pluginDir = Join-Path $EngineRoot '.claude-plugin'
    $mktFile = Join-Path $pluginDir 'marketplace.json'
    $plgFile = Join-Path $pluginDir 'plugin.json'
    if (-not (Test-Path -LiteralPath $mktFile -PathType Leaf) -or -not (Test-Path -LiteralPath $plgFile -PathType Leaf)) {
        Write-Host "    LỖI: Thiếu .claude-plugin\marketplace.json hoặc .claude-plugin\plugin.json tại $EngineRoot."
        return $false
    }

    $pluginSourceDir = $EngineRoot
    $isDevCheckout = (Test-Path -LiteralPath (Join-Path $EngineRoot 'agents') -PathType Container) -or (Test-Path -LiteralPath (Join-Path $EngineRoot '.mcp.json') -PathType Leaf)
    if ($isDevCheckout) {
        $packager = Join-Path (Join-Path $EngineRoot 'scripts') 'package_release.py'
        if (-not (Test-Path -LiteralPath $packager -PathType Leaf)) {
            Write-Host "    LỖI: Phát hiện kho Git có agents\ hoặc .mcp.json gốc nhưng thiếu scripts\package_release.py tại $EngineRoot."
            return $false
        }
        $pyInfo = Get-PythonDeChayScript
        if (-not $pyInfo) {
            Write-Host '    LỖI: Không tìm thấy Python để dựng thư mục plugin sạch (package_release.py --extract-to).'
            return $false
        }
        $stagedDir = Join-Path $ThuMuc 'plugin-src'
        Write-Buoc "Phát hiện kho Git phát triển — lọc cây plugin sạch vào $stagedDir"
        $prevStage = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $global:LASTEXITCODE = 0
            $stageArgs = @()
            if ($pyInfo.Prefix) { $stageArgs += $pyInfo.Prefix }
            $stageArgs += @($packager, '--repo-root', $EngineRoot, '--extract-to', $stagedDir)
            $outStage = @(& $pyInfo.Exe @stageArgs 2>&1 | ForEach-Object { "$_" })
            $rcStage = $LASTEXITCODE
            if ($rcStage -ne 0) {
                $txtStage = ($outStage -join ' ').Trim()
                Write-Host "    LỖI: Không thể dựng cây plugin sạch tại $stagedDir (mã $rcStage): $txtStage"
                return $false
            }
        } finally {
            $ErrorActionPreference = $prevStage
        }
        $pluginSourceDir = $stagedDir
    }

    $pluginZip = New-VanPhongPluginZip
    $claudeExe = Get-ClaudeLenh
    if (-not $claudeExe) {
        Write-Buoc 'Đăng ký Plugin nội bộ (vanphong-ai): chưa thấy lệnh claude trên PATH'
        if ($pluginZip) {
            Show-HuongDanTaiPluginZip $pluginZip
        } else {
            Write-Ghi "Claude Desktop: mở Plugins -> Add local marketplace -> chọn thư mục $pluginSourceDir"
        }
        Write-Ghi "Claude Code CLI (sau khi cài): claude plugin marketplace add `"$pluginSourceDir`"  và  claude plugin install vanphong-ai@vanphong-ai"
        return $true
    }

    Write-Buoc "Đăng ký Plugin nội bộ vanphong-ai từ $pluginSourceDir"
    $prev = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $global:LASTEXITCODE = 0
        $outRm = @(& $claudeExe plugin marketplace remove 'vanphong-ai' 2>&1 | ForEach-Object { "$_" })
        $rcRm = $LASTEXITCODE
        if ($rcRm -eq 0) {
            Write-Ghi 'Đã gỡ liên kết local marketplace cũ (vanphong-ai) để trỏ sang phiên bản mới.'
        } else {
            $txtRm = ($outRm -join ' ').Trim()
            if ($txtRm -and $txtRm -notmatch 'not found|not installed|does not exist|không tìm thấy|chưa có') {
                Write-Ghi "Ghi chú marketplace remove (mã $rcRm): $txtRm"
            }
        }

        $global:LASTEXITCODE = 0
        $outAdd = @(& $claudeExe plugin marketplace add "$pluginSourceDir" 2>&1 | ForEach-Object { "$_" })
        $rcAdd = $LASTEXITCODE
        $txtAdd = ($outAdd -join ' ').Trim()
        if ($rcAdd -ne 0) {
            Write-Host "    LỖI: claude plugin marketplace add thất bại (mã $rcAdd): $txtAdd"
            return $false
        }
        Write-Ghi "Đã thêm local marketplace: $pluginSourceDir"

        $global:LASTEXITCODE = 0
        $outInst = @(& $claudeExe plugin install 'vanphong-ai@vanphong-ai' 2>&1 | ForEach-Object { "$_" })
        $rcInst = $LASTEXITCODE
        $txtInst = ($outInst -join ' ').Trim()
        if ($rcInst -eq 0 -and $txtInst -notmatch 'already|exists|đã tồn tại') {
            Write-Ghi 'Đã cài plugin vanphong-ai@vanphong-ai thành công.'
            return $true
        }
        if ($txtInst -match 'already|exists|đã tồn tại' -or ($rcInst -ne 0 -and $txtInst -match 'installed|đã cài')) {
            Write-Ghi "Plugin vanphong-ai@vanphong-ai đã cài trước đó — chạy cập nhật để trỏ sang $pluginSourceDir..."
            $global:LASTEXITCODE = 0
            $outUpd = @(& $claudeExe plugin update 'vanphong-ai@vanphong-ai' 2>&1 | ForEach-Object { "$_" })
            $rcUpd = $LASTEXITCODE
            $txtUpd = ($outUpd -join ' ').Trim()
            if ($rcUpd -eq 0) {
                Write-Ghi 'Đã cập nhật plugin vanphong-ai@vanphong-ai thành công.'
                return $true
            }
            Write-Host "    LỖI: claude plugin update vanphong-ai@vanphong-ai thất bại (mã $rcUpd): $txtUpd"
            return $false
        }

        Write-Host "    LỖI: claude plugin install vanphong-ai@vanphong-ai thất bại (mã $rcInst): $txtInst"
        Write-Ghi "Nếu cần gắn thủ công trên Claude Desktop: Plugins -> Add local marketplace -> chọn thư mục $pluginSourceDir"
        return $false
    } finally {
        $ErrorActionPreference = $prev
    }
}

function Install-Python {
    $py = Install-PythonMoiTruong
    Write-Ghi "Cài thư viện video cơ bản vào $py : $($GoiPython -join ', ')"
    Invoke-Uv (@('pip', 'install', '--python', $py) + $GoiPython)
}

function Install-PythonDayDu {
    $py = Install-PythonMoiTruong
    Write-Ghi 'Cài torch bản chạy bằng CPU (nhẹ hơn bản GPU)'
    Invoke-Uv @('pip', 'install', '--python', $py, 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu')
    Write-Ghi "Cài thư viện video đầy đủ: $($GoiPythonDayDu -join ', '), resemblyzer"
    Invoke-Uv (@('pip', 'install', '--python', $py) + $GoiPythonDayDu)
    Invoke-Uv @('pip', 'install', '--python', $py, '--no-deps', 'resemblyzer')
}

function Install-GiongDoc {
    $py = Install-PythonMoiTruong
    Write-Ghi "Cài giọng đọc edge-tts $PhienBanEdgeTts vào $py (lời đọc gửi tới dịch vụ đọc của Microsoft Edge, cần mạng)"
    Invoke-Uv (@('pip', 'install', '--python', $py) + $GoiGiongDoc)
}

function Install-Zerotts {
    $py = Install-PythonMoiTruong
    Write-Ghi 'Cài zerotts (giọng đọc offline dự phòng; khoảng 900 MB tải ở lần đọc đầu)'
    Invoke-Uv @('pip', 'install', '--python', $py, 'zerotts')
}

function Install-GitBash {
    if ($TaiMoi -or -not (Get-GitBash)) {
        $a = Get-TaiSanGitHub 'git-for-windows/git' "^PortableGit-[\d.]+-$(if ($Arch -eq 'arm64') { 'arm64' } else { '64-bit' })\.7z\.exe$"
        $exe = Join-Path (New-ThuMucTai) $a.Ten
        Write-Ghi "Tải $($a.Ten) từ github.com/git-for-windows/git (kiểm SHA256)"
        Save-DaKiem $a.Url $a.Sha $exe
        $dich = Join-Path $Tools 'git'
        Remove-ThuMuc $dich
        $p = Start-Process $exe -ArgumentList @("-o`"$dich`"", '-y') -Wait -PassThru -WindowStyle Hidden
        if ($p.ExitCode -ne 0) { throw "Giải nén PortableGit lỗi (mã $($p.ExitCode))" }
        Add-DuongDan (Join-Path $dich 'cmd')
        # Bản portable không nằm ở chỗ Claude tự tìm: chỉ đường cho nó. Claude Desktop đọc biến này ở lần mở sau.
        $bash = Join-Path $dich 'bin\bash.exe'
        if (-not (Test-Path -LiteralPath $bash -PathType Leaf)) { throw 'Giải nén xong nhưng thiếu bin\bash.exe' }
        Set-BienNguoiDung 'CLAUDE_CODE_GIT_BASH_PATH' $bash
    }
}

function Install-Git {
    Install-GitBash
    if ($TaiMoi -or -not (Get-Lenh 'gh')) {
        $a = Get-TaiSanGitHub 'cli/cli' "^gh_[\d.]+_windows_$(if ($Arch -eq 'arm64') { 'arm64' } else { 'amd64' })\.zip$"
        $zip = Join-Path (New-ThuMucTai) $a.Ten
        Write-Ghi "Tải $($a.Ten) từ github.com/cli/cli (kiểm SHA256)"
        Save-DaKiem $a.Url $a.Sha $zip
        Expand-VaoThuMuc $zip (Join-Path $Tools 'gh')
        Add-DuongDan (Join-Path (Join-Path $Tools 'gh') 'bin')
    }
}

function Remove-CongCuDaCai {
    if (-not $KhongSuaPath) {
        $u = [Environment]::GetEnvironmentVariable('Path', 'User')
        $giu = @($u -split ';' | Where-Object { $_ -and -not $_.StartsWith($ThuMuc, [StringComparison]::OrdinalIgnoreCase) })
        [Environment]::SetEnvironmentVariable('Path', ($giu -join ';'), 'User')
        foreach ($b in 'AI_OFFICE_PYTHON', 'ALL1_PYTHON') {
            [Environment]::SetEnvironmentVariable($b, $null, 'User')
        }
    }
    $marker = Join-Path $ThuMuc '.ai-office-cai-dat'
    if (Test-Path -LiteralPath $ThuMuc) {
        if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) {
            throw "$ThuMuc thiếu tệp đánh dấu .ai-office-cai-dat; từ chối xoá để bảo toàn dữ liệu."
        }
        # Chỉ gỡ thư mục công cụ portable, luôn giữ nguyên workspaces.json và secrets\ nếu có!
        foreach ($sub in 'tools', 'venv', 'python', 'cache', 'tai-ve') {
            Remove-ThuMuc (Join-Path $ThuMuc $sub)
        }
        Remove-Item -LiteralPath $marker -Force -ErrorAction SilentlyContinue
    }
    Write-Host "Đã gỡ công cụ portable tại $ThuMuc (giữ nguyên workspaces.json và secrets\ nếu có)."
}

# ---------------- ALL1 WorkFlow (kiểm và nối, docs/26) ----------------

function Show-KiemVideoflow {
    # Ứng dụng TTA VideoFlow và gói TTA-VideoFlow-MCP do chủ tự cài từ gói của TTA (máy chủ MCP theo AGPL-3.0,
    # VanPhongAI không đóng kèm). Hàm này chỉ xem tệp có hay không và tìm tên MCP trong tệp cấu hình Claude:
    # không đọc automation.json của ứng dụng, không chạy máy chủ MCP.
    Write-Buoc "videoflow : kiểm và nối vào VanPhongAI (người cài tự cài ứng dụng và MCP)"
    $app = @((Join-Path $env:LOCALAPPDATA 'Programs\TTA VideoFlow'), (Join-Path $env:ProgramFiles 'TTA VideoFlow')) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Container) } | Select-Object -First 1
    $mcp = @($env:TTA_VIDEOFLOW_MCP, (Join-Path $env:USERPROFILE 'TTA-VideoFlow-MCP\tta-videoflow-mcp.exe')) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
    $cfgs = @((Join-Path $env:USERPROFILE '.claude.json'), (Join-Path $env:APPDATA 'Claude\claude_desktop_config.json')) +
        @(Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA 'Packages\Claude_*\LocalCache\Roaming\Claude\claude_desktop_config.json') -File -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    $dangKy = @($cfgs | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) -and
        (Select-String -LiteralPath $_ -Pattern '"tta-videoflow"\s*:\s*\{' -Quiet -ErrorAction SilentlyContinue) })
    $skillMay = @('autovideo', 'tta-flow', 'humanizer' | Where-Object {
        Test-Path -LiteralPath (Join-Path $env:USERPROFILE ".claude\skills\$_\SKILL.md") -PathType Leaf })
    Write-Host ("    Ứng dụng TTA VideoFlow : " + $(if ($app) { $app } else { 'không thấy ở chỗ cài thường gặp' }))
    Write-Host ("    Máy chủ MCP            : " + $(if ($mcp) { $mcp } else { 'chưa có' }))
    Write-Host ("    MCP đăng ký với Claude : " + $(if ($dangKy) { $dangKy -join '; ' } else { 'chưa' }))
    if (-not $mcp -or -not $dangKy) {
        Write-Host "    Chủ tự cài (không ai cài hộ):"
        Write-Host "      1. Ứng dụng TTA VideoFlow (TTA-VideoFlow-Setup.exe) từ TTA."
        Write-Host "      2. Thoát hẳn Claude, bấm CAI-DAT.cmd trong gói TTA-VideoFlow-MCP. Gói này sửa cấu hình Claude Desktop,"
        Write-Host "         Claude Code và thêm luật chặn đọc vào ~/.claude/settings.json (có bản .bak)."
    }
    Write-Host "    Khi dùng: mở ứng dụng, vào một dự án, chủ bật Cài đặt > Tự động hóa > Script và ứng dụng (chủ dự án chọn để bật sẵn)."
    if ($skillMay) {
        Write-Host ("    LƯU Ý: skill mức máy " + ($skillMay -join ', ') + " ở ~/.claude/skills (gói TTA-Flow-Skills chép vào).")
        Write-Host "    Skill mức máy thắng skill cùng tên của công ty: autovideo của TTA đè bản autovideo VanPhongAI đã sửa."
        Write-Host "    Bước sau sẽ dời ba skill này sang lưu trữ (thêm -GiuSkillTta để giữ)."
    }
    [void]$KetQua.Add([pscustomobject]@{ phan = 'videoflow'; ketQua = $(if ($mcp -and $dangKy) { 'có' } else { 'chưa đủ' });
        ungDung = $app; mcp = $mcp; dangKy = $dangKy; skillMucMay = $skillMay })
}

function Get-AppVideoflowTuLoiTat {
    # Chỉ đọc các tệp .lnk trong Start Menu và TargetPath của chúng; không đụng thư mục cài của ứng dụng.
    $goc = @((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'),
             (Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs')) |
        Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Container) }
    $lnks = @()
    foreach ($g in $goc) {
        foreach ($mau in @('*VideoFlow*.lnk', '*WorkFlow*.lnk')) {
            $lnks += @(Get-ChildItem -LiteralPath $g -Filter $mau -File -Recurse -ErrorAction SilentlyContinue)
        }
    }
    if (-not $lnks) { return $null }
    try { $sh = New-Object -ComObject WScript.Shell } catch { return $null }
    # Bỏ lối tắt gỡ cài (tên lối tắt hoặc tên tệp đích): đường dẫn này được lưu vào cấu hình máy và có thể bị khởi chạy lại.
    $goCai = '(?i)uninstall|unins|gỡ|go[ _-]?cai'
    $ungVien = @()
    foreach ($l in ($lnks | Sort-Object FullName -Unique)) {
        if ($l.BaseName -match $goCai) { continue }
        try {
            $t = $sh.CreateShortcut($l.FullName).TargetPath
            if ($t -and $t -match '\.exe$' -and ((Split-Path -Leaf $t) -notmatch $goCai) -and
                (Test-Path -LiteralPath $t -PathType Leaf)) {
                $ungVien += [pscustomobject]@{ Ten = $l.BaseName; Dich = $t }
            }
        } catch {}
    }
    if ($ungVien.Count -eq 0) { return $null }
    $uuTien = @($ungVien | Where-Object { $_.Ten -match '(?i)VideoFlow' })
    if ($uuTien.Count -gt 0) { $ungVien = $uuTien }
    $dich = @($ungVien | ForEach-Object { $_.Dich } | Sort-Object -Unique)
    if ($dich.Count -eq 1) { return $dich[0] }
    Write-Ghi 'Có nhiều lối tắt có thể là ALL1 WorkFlow, không đoán. Chọn một và chạy lại với -AppVideoflow <đường dẫn .exe>:'
    foreach ($d in $dich) { Write-Ghi "  - $d" }
    return $null
}

function Invoke-NoiVideoflow {
    $app = $null
    if ($AppVideoflow) { $app = $AppVideoflow } else { $app = Get-AppVideoflowTuLoiTat }
    if ($app) { Write-Ghi "Ứng dụng ALL1 WorkFlow: $app" }
    else { Write-Ghi "Không thấy lối tắt ALL1 WorkFlow trong Start Menu: đưa đường dẫn bằng -AppVideoflow <đường dẫn .exe>." }
    $pyInfo = Get-PythonDeChayScript
    if (-not $pyInfo) { Write-Ghi 'LỖI: Không tìm thấy Python để chạy ai_office.cli.'; return }
    $args2 = @()
    if ($pyInfo.Prefix) { $args2 += $pyInfo.Prefix }
    $args2 += @('-m', 'ai_office.cli', 'videoflow', 'noi')
    if ($app) { $args2 += @('--app', $app) }
    if ($GiuSkillTta) { $args2 += '--giu-skill-tta' }
    if ($DryRun) { $args2 += '--dry-run' }
    $prevPyPath = $env:PYTHONPATH
    $prevEnc = $env:PYTHONIOENCODING
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $env:PYTHONPATH = Join-Path $EngineRoot 'src'
        $env:PYTHONIOENCODING = 'utf-8'
        $global:LASTEXITCODE = 0
        $ra = @(& $pyInfo.Exe @args2 2>&1 | ForEach-Object { "$_" })
    } finally {
        $ErrorActionPreference = $prevEap
        if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
        if ($null -ne $prevEnc) { $env:PYTHONIOENCODING = $prevEnc } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
    }
    $code = $LASTEXITCODE
    $txt = ($ra -join "`n")
    Write-Host $txt
    if ($code -ne 0) { Write-Ghi "LỖI: lệnh nối videoflow trả mã $code."; return }
    try {
        $kq = $txt | ConvertFrom-Json
        foreach ($v in @($kq.viec_tay)) { if ($v) { Write-Ghi "VIỆC TAY: $v" } }
    } catch {}
}

# ---------------- Chạy ----------------

if ($Go) { Remove-CongCuDaCai; exit 0 }

$canCai = @()
$kiemFlow = $false
if ($Phan) {
    # video-co-ban là tên gộp (docs/26): FFmpeg + giọng đọc, đủ cho video khung dọc.
    foreach ($ph in $Phan) {
        if ($ph -eq 'videoflow') { $kiemFlow = $true; continue }
        if ($ph -eq 'video-co-ban') { $canCai += @('ffmpeg', 'giong-doc') } else { $canCai += $ph }
    }
    $canCai = @($canCai | Select-Object -Unique)
} else {
    switch ($Muc) {
        '0' { $canCai = @('vanphong-core', 'pixel-office') }
        '1' {
            $canCai = @('node', 'vanphong-core', 'pixel-office', 'git-bash')
            if (-not $KhongVideo) { $canCai += @('ffmpeg', 'giong-doc') }
        }
        '2' { $canCai = @('ffmpeg', 'python', 'vanphong-core') }
        '3' { $canCai = @('ffmpeg', 'python', 'python-day-du', 'node', 'vanphong-core', 'pixel-office') }
        '4' { $canCai = @('ffmpeg', 'python', 'python-day-du', 'node', 'git', 'vanphong-core', 'pixel-office') }
    }
}

if ($kiemFlow) {
    Show-KiemVideoflow
    Invoke-NoiVideoflow
    if (-not $canCai) { exit 0 }
}

# Chế độ -Muc kiem hoàn toàn chỉ đọc: không sửa PATH phiên, không tạo thư mục
if (-not $canCai) {
    if ($DangKyPlugin) {
        $okPlg = Register-LocalClaudePlugin
        if (-not $okPlg) { exit 1 }
        exit 0
    }
    $truoc = Get-TrangThai
    Show-TrangThai $truoc
    if ($Json) {
        $truoc | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $Json -Encoding UTF8
    }
    exit 0
}

Update-PathPhien
$truoc = Get-TrangThai

New-Item -ItemType Directory -Force $Tools | Out-Null
Set-Content -LiteralPath (Join-Path $ThuMuc '.ai-office-cai-dat') 'Thư mục công cụ do deploy\windows-vps\cai-dat.ps1 tạo. Gỡ công cụ: cai-dat.ps1 -Go' -Encoding UTF8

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
            'node'          { Install-Node }
            'ffmpeg'        { Install-Ffmpeg }
            'python'        { Install-Python }
            'python-day-du' { Install-PythonDayDu }
            'vanphong-core' { Install-VanPhongCore }
            'pixel-office'  { Install-PixelOffice }
            'git'           { Install-Git }
            'git-bash'      { Install-GitBash }
            'zerotts'       { Install-Zerotts }
            'giong-doc'     { Install-GiongDoc }
        }
        [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'đã cài' })
    } catch {
        if ($p -eq 'git-bash') {
            # Văn phòng chạy được khi chưa có Git (hook gọi thẳng Python): thiếu thì vài việc phụ chưa dùng được, không phải lỗi.
            Write-Host "    Chưa cài được Git: $($_.Exception.Message)"
            Write-Host "    Văn phòng vẫn chạy bình thường. Muốn có thì tải tại $($LinkChinhThuc[$p]) rồi mở lại Claude Desktop."
            [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'chưa cài được' })
            continue
        }
        $loi++
        Write-Host "    LỖI: $($_.Exception.Message)"
        Write-Host "    Hướng dẫn thủ công: $($LinkChinhThuc[$p])"
        [void]$KetQua.Add([pscustomobject]@{ phan = $p; ketQua = 'lỗi'; loi = $_.Exception.Message; link = $LinkChinhThuc[$p] })
    }
}

try { Remove-ThuMuc (Join-Path $ThuMuc 'tai-ve') } catch {}

$sau = Get-TrangThai
Show-TrangThai $sau

$pyChon = Get-PythonChon
if ($pyChon -and ($canCai -match 'python|zerotts|vanphong-core|giong-doc')) {
    Set-BienNguoiDung 'AI_OFFICE_HOME' $ThuMuc
    Set-BienNguoiDung 'AI_OFFICE_ENGINE_ROOT' $EngineRoot
    Set-BienNguoiDung 'AI_OFFICE_PYTHON' $pyChon
    Set-BienNguoiDung 'ALL1_PYTHON' $pyChon
}

if ($DangKyPlugin) {
    if (-not (Register-LocalClaudePlugin)) {
        $loi++
    }
} elseif ($canCai -contains 'vanphong-core') {
    Show-HuongDanTaiPluginZip (New-VanPhongPluginZip)
}

$kiemVideo = Join-Path (Join-Path (Join-Path (Join-Path (Join-Path $EngineRoot 'templates') 'skills') 'autovideo') 'scripts') 'kiem_moi_truong.py'
if ($pyChon -and (Test-Path -LiteralPath $kiemVideo -PathType Leaf) -and ($canCai -match 'python|ffmpeg')) {
    Write-Buoc "Kiểm môi trường Autovideo bằng $pyChon"
    $env:PYTHONUTF8 = '1'
    $env:PYTHONIOENCODING = 'utf-8'
    & $pyChon $kiemVideo
}
if ($pyChon) {
    Write-Host "Python của VanPhongAI: $pyChon (biến AI_OFFICE_PYTHON)"
}

if ($Json) {
    [pscustomobject]@{ truoc = $truoc; sau = $sau; ketQua = $KetQua } | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $Json -Encoding UTF8
}

Write-Host ''
Write-Host 'Hoàn tất. Kiểm tra nhanh: .\bin\ai-office.cmd doctor --audit-safety  và  .\bin\ai-office.cmd video check-env'
if ($loi) {
    Write-Host "Có $loi phần lỗi, xem dòng LỖI ở trên."
    exit 1
}
exit 0
