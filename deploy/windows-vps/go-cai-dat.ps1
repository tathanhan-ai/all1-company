<#
.SYNOPSIS
  Gỡ bản cài VanPhongAI để cài lại từ đầu (docs/22). Mọi thứ được dời vào thư mục sao lưu, không xoá.

.DESCRIPTION
  Mặc định (giữ dữ liệu công ty):
    - gỡ đăng ký các task AI-Office-*, dừng :8080/:3100, bot Telegram, tunnel;
    - dời thư mục cài (C:\VanPhongAI), thư mục cập nhật (<thư mục cài>-cap-nhat) và
      %LOCALAPPDATA%\ai-office (venv, công cụ, bí mật, trạng thái) vào <NoiSaoLuu>\<giờ>\;
    - giữ nguyên thư mục công ty và chép lại workspaces.json để công ty vẫn có trong danh sách;
    - bỏ các đường dẫn ai-office khỏi PATH người dùng và các biến AI_OFFICE_* do bộ cài đặt.
  -XoaCaDuLieu: dời thêm các thư mục công ty (C:\CongTyAI\<slug>) vào bản sao lưu.

  Không bao giờ đụng: thư mục có .git (thư mục code), %USERPROFILE%\.claude, Claude Desktop và
  tài khoản. Script in ra các bước còn phải làm tay trong Claude Desktop.
  Phải gõ đúng "đồng ý" (hoặc truyền -XacNhan 'đồng ý') mới chạy thật.
  -BoQuaDichVu: chỉ dời thư mục; không đụng task, tiến trình, PATH và biến người dùng (dùng cho test).

  Trước khi dời, script thử đổi tên từng thư mục; thư mục đang bị khoá (đoạn chat Claude Desktop đứng
  trong thư mục công ty, cửa sổ Explorer) thì dừng, bật lại task và web, chưa dời gì.

  Mã thoát: 0 = xong; 1 = từ chối, chưa xác nhận hoặc có thư mục bị khoá, chưa dời gì; 2 = làm dở, đọc thông báo.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\go-cai-dat.ps1 -DryRun
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\go-cai-dat.ps1 -XoaCaDuLieu
#>
[CmdletBinding()]
param(
    [switch]$XoaCaDuLieu,
    [string]$XacNhan = '',
    [string]$ThuMucCai = '',
    [string]$NoiSaoLuu = 'C:\SaoLuu-VanPhongAI',
    [switch]$DryRun,
    [switch]$BoQuaDichVu
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

$AiOfficeHome = [System.IO.Path]::GetFullPath((Get-AiOfficeHome)).TrimEnd('\')

function Write-Go([string]$Text) { Write-Host ('[go-cai-dat] ' + $Text) }

function Test-CoGit([string]$Dir) { return (Test-Path -LiteralPath (Join-Path $Dir '.git')) }

function Test-ThuMucNguyHiem([string]$Dir) {
    # Không bao giờ dời ổ đĩa gốc, thư mục người dùng, hay thư mục code (.git + pyproject.toml).
    $full = [System.IO.Path]::GetFullPath($Dir).TrimEnd('\')
    if ($full.Length -le 3) { return $true }
    $profileDir = [System.IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\')
    foreach ($bad in @($profileDir, (Join-Path $profileDir 'AppData'), (Join-Path $profileDir 'AppData\Local'), (Join-Path $profileDir '.claude'), $env:SystemRoot, $env:ProgramFiles)) {
        if ($bad -and $full -ieq ([System.IO.Path]::GetFullPath($bad).TrimEnd('\'))) { return $true }
    }
    if ((Test-CoGit $full) -and (Test-Path -LiteralPath (Join-Path $full 'pyproject.toml') -PathType Leaf)) { return $true }
    return $false
}

function Move-SangSaoLuu([string]$From, [string]$To) {
    $parent = Split-Path -Parent $To
    if (-not (Test-Path -LiteralPath $parent -PathType Container)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    $sameDrive = ([System.IO.Path]::GetPathRoot($From)) -ieq ([System.IO.Path]::GetPathRoot($To))
    for ($i = 1; $i -le 5; $i++) {
        try {
            if ($sameDrive) {
                Move-Item -LiteralPath $From -Destination $To -ErrorAction Stop
            } else {
                Copy-Item -LiteralPath $From -Destination $To -Recurse -Force -ErrorAction Stop
                Remove-Item -LiteralPath $From -Recurse -Force -ErrorAction Stop
            }
            return
        } catch {
            if ($i -eq 5) { throw ("Không dời được '{0}' sang '{1}': {2}" -f $From, $To, $_.Exception.Message) }
            Start-Sleep -Seconds 2
        }
    }
}

# 0. Xác định thư mục cài như cap-nhat.ps1: chạy từ thư mục code thì lấy engine_root đã đăng ký.
$registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
if ([string]::IsNullOrWhiteSpace($ThuMucCai)) {
    $scriptEngine = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
    if (-not (Test-CoGit $scriptEngine)) {
        $ThuMucCai = $scriptEngine
    } else {
        $ThuMucCai = [string](Get-SafeProp -Obj $registry -Name 'engine_root' -Default '')
    }
}
$items = @()
if (-not [string]::IsNullOrWhiteSpace($ThuMucCai)) {
    $ThuMucCai = [System.IO.Path]::GetFullPath($ThuMucCai.Trim()).TrimEnd('\')
    if (Test-ThuMucNguyHiem $ThuMucCai) {
        Write-Go ("LỖI: {0} là thư mục code hoặc thư mục hệ thống. Từ chối gỡ." -f $ThuMucCai)
        exit 1
    }
    if (Test-Path -LiteralPath $ThuMucCai -PathType Container) {
        $items += [pscustomobject]@{ Kind = 'ban-cai'; Path = $ThuMucCai; Dest = 'ban-cai' }
    }
    $workRoot = $ThuMucCai + '-cap-nhat'
    if (Test-Path -LiteralPath $workRoot -PathType Container) {
        $items += [pscustomobject]@{ Kind = 'cap-nhat'; Path = $workRoot; Dest = 'cap-nhat' }
    }
}
if (Test-ThuMucNguyHiem $AiOfficeHome) {
    Write-Go ("LỖI: AI_OFFICE_HOME = {0} là thư mục hệ thống hoặc thư mục code. Từ chối gỡ." -f $AiOfficeHome)
    exit 1
}
if (Test-Path -LiteralPath $AiOfficeHome -PathType Container) {
    $items += [pscustomobject]@{ Kind = 'ai-office'; Path = $AiOfficeHome; Dest = 'ai-office' }
}
# VPS-07: bản cài cũ để dữ liệu ở %LOCALAPPDATA%\ai-office. Còn sót mà không phải thư mục đang dùng thì dời luôn.
$homeCu = [System.IO.Path]::GetFullPath((Join-Path $env:USERPROFILE 'AppData\Local\ai-office')).TrimEnd('\')
if (($homeCu -ine $AiOfficeHome) -and (Test-Path -LiteralPath $homeCu -PathType Container)) {
    $items += [pscustomobject]@{ Kind = 'ai-office-cu'; Path = $homeCu; Dest = 'ai-office-cu' }
}
$pixelAgents = Join-Path $env:USERPROFILE '.pixel-agents'
if (Test-Path -LiteralPath $pixelAgents -PathType Container) {
    $items += [pscustomobject]@{ Kind = 'pixel-agents'; Path = $pixelAgents; Dest = 'pixel-agents' }
}

$companies = @()
$companiesObj = Get-SafeProp -Obj $registry -Name 'companies' -Default $null
if ($null -ne $companiesObj) {
    foreach ($p in $companiesObj.PSObject.Properties) {
        $ws = [string](Get-SafeProp -Obj $p.Value -Name 'workspace_path' -Default '')
        if ($ws -and (Test-Path -LiteralPath $ws -PathType Container)) {
            $companies += [pscustomobject]@{ Slug = $p.Name; Path = [System.IO.Path]::GetFullPath($ws).TrimEnd('\') }
        }
    }
}
if ($XoaCaDuLieu) {
    foreach ($c in $companies) {
        if (Test-ThuMucNguyHiem $c.Path) {
            Write-Go ("LỖI: Thư mục công ty {0} ({1}) là thư mục code hoặc hệ thống. Từ chối gỡ." -f $c.Slug, $c.Path)
            exit 1
        }
        $items += [pscustomobject]@{ Kind = 'cong-ty'; Path = $c.Path; Dest = ('cong-ty\' + $c.Slug) }
    }
}

$tasks = @()
if (-not $BoQuaDichVu) {
    $tasks = @(Get-ScheduledTask -TaskName 'AI-Office-*' -ErrorAction SilentlyContinue)
}
$pathParts = @()
$pathDrop = @()
$envSet = @()
if (-not $BoQuaDichVu) {
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $pathParts = @($userPath -split ';' | Where-Object { $_ })
    $pathDrop = @($pathParts | Where-Object { $_.StartsWith($AiOfficeHome, [StringComparison]::OrdinalIgnoreCase) -or $_.StartsWith($homeCu, [StringComparison]::OrdinalIgnoreCase) })
    $envNames = @('AI_OFFICE_HOME', 'AI_OFFICE_ENGINE_ROOT', 'AI_OFFICE_PYTHON', 'ALL1_PYTHON')
    $envSet = @($envNames | Where-Object { [Environment]::GetEnvironmentVariable($_, 'User') })
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backup = Join-Path $NoiSaoLuu $stamp

Write-Go ("Chế độ: {0}" -f $(if ($XoaCaDuLieu) { 'gỡ bản cài VÀ dời cả dữ liệu công ty' } else { 'gỡ bản cài, giữ dữ liệu công ty' }))
Write-Go ("Sao lưu vào: {0}" -f $backup)
foreach ($it in $items) { Write-Go ("  dời {0,-12} {1}" -f $it.Kind, $it.Path) }
if (-not $XoaCaDuLieu) {
    foreach ($c in $companies) { Write-Go ("  giữ công ty   {0} ({1})" -f $c.Slug, $c.Path) }
}
Write-Go ("  task gỡ       : {0}" -f $(if ($BoQuaDichVu) { 'bỏ qua (-BoQuaDichVu)' } elseif ($tasks.Count) { ($tasks | ForEach-Object { $_.TaskName }) -join ', ' } else { 'không có' }))
Write-Go ("  PATH bỏ       : {0}" -f $(if ($pathDrop.Count) { $pathDrop -join '; ' } else { 'không có' }))
Write-Go ("  biến bỏ       : {0}" -f $(if ($envSet.Count) { $envSet -join ', ' } else { 'không có' }))

if ($items.Count -eq 0 -and $tasks.Count -eq 0) {
    Write-Go 'Máy này không có bản cài VanPhongAI nào để gỡ.'
    exit 0
}
if ($DryRun) {
    Write-Go 'Chạy thử, không thay đổi gì.'
    exit 0
}

if (([string]$XacNhan).Trim().Normalize([Text.NormalizationForm]::FormC) -ne 'đồng ý') {
    try {
        $XacNhan = Read-Host 'Gõ đúng "đồng ý" để gỡ (mọi thứ được dời vào bản sao lưu, không xoá)'
    } catch {
        $XacNhan = ''
    }
}
if (([string]$XacNhan).Trim().Normalize([Text.NormalizationForm]::FormC) -ne 'đồng ý') {
    Write-Go 'Chưa xác nhận. Không đổi gì.'
    exit 1
}

# 1. Tắt tạm task (chưa gỡ) và dừng dịch vụ, để tiến trình của bộ cài thôi giữ file.
$webDangChay = $false
$taskDaTat = @()
if (-not $BoQuaDichVu) {
    try { $webDangChay = @(Get-NetTCPConnection -LocalPort 8080 -State Listen -ErrorAction SilentlyContinue).Count -gt 0 } catch {}
    foreach ($t in $tasks) {
        try {
            if ([string]$t.State -eq 'Running') { Stop-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop }
            if ([string]$t.State -ne 'Disabled') {
                Disable-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop | Out-Null
                $taskDaTat += $t
            }
        } catch {
            Write-Go ("Cảnh báo: không tắt được task {0}: {1}" -f $t.TaskName, $_.Exception.Message)
        }
    }
    $stopScript = if ($ThuMucCai) { Join-Path (Join-Path (Join-Path $ThuMucCai 'deploy') 'windows-vps') 'stop-office.ps1' } else { '' }
    if ($stopScript -and (Test-Path -LiteralPath $stopScript -PathType Leaf)) {
        $prev = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $stopScript 2>&1 | ForEach-Object { Write-Go ('  ' + "$_") }
        $ErrorActionPreference = $prev
    }
    $procs = @(Get-CimInstance -ClassName Win32_Process -ErrorAction SilentlyContinue | Where-Object {
            $_.CommandLine -and (
                (($_.Name -ieq 'python.exe' -or $_.Name -ieq 'pythonw.exe') -and $_.CommandLine -match 'ai_office\.cli') -or
                ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($AiOfficeHome + '\', [StringComparison]::OrdinalIgnoreCase)) -or
                ($_.ExecutablePath -and $_.ExecutablePath.StartsWith($homeCu + '\', [StringComparison]::OrdinalIgnoreCase)) -or
                ($_.Name -ieq 'node.exe' -and $_.CommandLine -match 'pixel-office[\\/]+dist[\\/]+cli\.js')
            )
        })
    foreach ($p in $procs) {
        if ([int]$p.ProcessId -eq $PID) { continue }
        try {
            Stop-Process -Id ([int]$p.ProcessId) -Force -ErrorAction Stop
            Write-Go ("Đã dừng {0} (PID {1})." -f $p.Name, $p.ProcessId)
        } catch {}
    }
}

# 2. Thử trước: đổi tên từng thư mục rồi đổi lại. Thư mục đang bị khoá (đoạn chat Claude Desktop
#    đứng trong thư mục công ty, cửa sổ Explorer, tệp đang mở) thì dừng ở đây, chưa dời gì.
Set-Location -LiteralPath ([System.IO.Path]::GetTempPath())
Start-Sleep -Seconds 1
$biKhoa = @()
foreach ($it in $items) {
    $thu = $it.Path + '.~kiem-' + $stamp
    $ok = $false
    for ($i = 1; $i -le 3 -and -not $ok; $i++) {
        try {
            [System.IO.Directory]::Move($it.Path, $thu)
            [System.IO.Directory]::Move($thu, $it.Path)
            $ok = $true
        } catch {
            if ((-not (Test-Path -LiteralPath $it.Path)) -and (Test-Path -LiteralPath $thu)) {
                try { [System.IO.Directory]::Move($thu, $it.Path) } catch {}
            }
            Start-Sleep -Seconds 2
        }
    }
    if (-not $ok) { $biKhoa += $it }
}
if ($biKhoa.Count -gt 0) {
    foreach ($it in $biKhoa) { Write-Go ("BỊ KHOÁ: {0} ({1}) đang có chương trình dùng." -f $it.Path, $it.Kind) }
    if (@($biKhoa | Where-Object { $_.Kind -eq 'cong-ty' }).Count -gt 0) {
        Write-Go 'Thư mục công ty thường bị khoá bởi đoạn chat Claude Desktop đang mở ở đó: lưu trữ (archive) các đoạn chat đó, hoặc thoát hẳn Claude Desktop.'
    }
    Write-Go 'Đóng cửa sổ Explorer hay chương trình đang mở các thư mục trên rồi chạy lại. Chưa dời gì.'
    foreach ($t in $taskDaTat) {
        try { Enable-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -ErrorAction Stop | Out-Null } catch {}
    }
    if ($webDangChay) {
        $startScript = Join-Path (Join-Path (Join-Path $ThuMucCai 'deploy') 'windows-vps') 'start-office.ps1'
        if (Test-Path -LiteralPath $startScript -PathType Leaf) {
            Write-Go 'Bật lại web như trước khi gỡ...'
            $prev = $ErrorActionPreference
            $ErrorActionPreference = 'Continue'
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $startScript 2>&1 | Out-Null
            $ErrorActionPreference = $prev
        }
    }
    exit 1
}

# 3. Gỡ task.
foreach ($t in $tasks) {
    try {
        Unregister-ScheduledTask -TaskName $t.TaskName -TaskPath $t.TaskPath -Confirm:$false -ErrorAction Stop
        Write-Go ("Đã gỡ task {0}." -f $t.TaskName)
    } catch {
        Write-Go ("Cảnh báo: không gỡ được task {0}: {1}" -f $t.TaskName, $_.Exception.Message)
    }
}

# 4. Dời mọi thứ vào bản sao lưu.
$done = @()
$failed = @()
foreach ($it in $items) {
    $dest = Join-Path $backup $it.Dest
    try {
        Move-SangSaoLuu $it.Path $dest
        $done += $it
        Write-Go ("Đã dời {0} -> {1}" -f $it.Path, $dest)
    } catch {
        $failed += $it
        Write-Go ("LỖI: {0}" -f $_.Exception.Message)
    }
}

# 5. Giữ dữ liệu: công ty vẫn nằm trong danh sách sau khi cài lại.
$movedHome = @($done | Where-Object { $_.Kind -eq 'ai-office' }).Count -gt 0
if (-not $XoaCaDuLieu -and $movedHome) {
    $savedReg = Join-Path (Join-Path $backup 'ai-office') 'workspaces.json'
    if (Test-Path -LiteralPath $savedReg -PathType Leaf) {
        New-Item -ItemType Directory -Path $AiOfficeHome -Force | Out-Null
        Copy-Item -LiteralPath $savedReg -Destination (Join-Path $AiOfficeHome 'workspaces.json') -Force
        Write-Go 'Đã chép lại workspaces.json để giữ danh sách công ty.'
    }
}

# 6. PATH và biến người dùng do bộ cài đặt.
if ($pathDrop.Count -gt 0) {
    $keep = @($pathParts | Where-Object { -not ($_.StartsWith($AiOfficeHome, [StringComparison]::OrdinalIgnoreCase) -or $_.StartsWith($homeCu, [StringComparison]::OrdinalIgnoreCase)) })
    [Environment]::SetEnvironmentVariable('Path', ($keep -join ';'), 'User')
}
foreach ($n in $envSet) { [Environment]::SetEnvironmentVariable($n, $null, 'User') }

$note = @(
    "Bản sao lưu VanPhongAI tạo lúc $stamp bởi go-cai-dat.ps1.",
    '',
    'Thư mục trong này:'
)
foreach ($it in $done) { $note += ("- {0}  <=  {1}" -f $it.Dest, $it.Path) }
$note += @(
    '',
    'Muốn khôi phục: dời từng thư mục về đúng đường dẫn bên phải, chạy lại CAI-DAT-NHANH.cmd.',
    'Thư mục ai-office có bí mật (token bot, khoá web): giữ kín, xoá khi không cần nữa.'
)
if ($done.Count -gt 0) {
    New-Item -ItemType Directory -Path $backup -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $backup 'DOC-TRUOC.txt'), (($note -join "`r`n") + "`r`n"), (New-Object System.Text.UTF8Encoding($true)))
}

Write-Go ''
Write-Go 'Còn phải làm tay trong Claude Desktop (script không đụng app và tài khoản):'
Write-Go '  - Muốn thử cài plugin lại từ đầu: vào Plugins, gỡ plugin VanPhongAI.'
Write-Go '  - Đoạn chat Trực ban cũ có thể lưu trữ (archive); cài lại sẽ tạo đoạn chat mới.'
Write-Go '  - Connector all1 gắn với tài khoản Claude, giữ nguyên.'
if (-not $XoaCaDuLieu -and $companies.Count -gt 0) {
    Write-Go '  - Hook trong thư mục công ty sẽ báo lỗi cho tới khi cài lại xong (venv đã bị dời đi).'
}
if ($failed.Count -gt 0) {
    Write-Go ("Làm dở: {0} mục chưa dời được (xem lỗi ở trên). Đóng chương trình đang mở file rồi chạy lại." -f $failed.Count)
    exit 2
}
Write-Go ("Xong. Mọi thứ nằm trong {0}. Cài lại: giải nén gói, chạy CAI-DAT-NHANH.cmd." -f $backup)
exit 0
