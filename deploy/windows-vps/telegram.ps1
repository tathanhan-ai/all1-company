<#
.SYNOPSIS
  Bot Telegram của chủ: cài token, tạo mã ghép, bật / tắt bot chạy nền (docs/21, giai đoạn 5).

.DESCRIPTION
  Bot cho chủ vận hành từ điện thoại:
    * nhận thẻ Làn Đỏ mới với nút Duyệt (phải bấm xác nhận lần hai) / Yêu cầu sửa / Bác bỏ;
    * gõ tin nhắn thường = chỉ đạo gửi Trực ban, câu trả lời của Trực ban được chuyển về Telegram;
    * được báo khi Trực ban cần chủ (chưa đăng nhập Windows, chưa nhận ca) và khi trực lại.

  Các bước lần đầu:
    1. Trên Telegram, nhắn @BotFather lệnh /newbot, đặt tên, nhận token.
    2. Chạy script này với -CaiToken và dán token (chữ không hiện ra). Token lưu ở
       <AI_OFFICE_HOME>\secrets\telegram.json, ngoài thư mục công ty, không in ra log.
    3. Chạy với -MaGhep (hoặc bấm "Tạo mã ghép" trên web), rồi nhắn /start <mã> cho bot trong 10 phút.
       Từ đó bot chỉ nghe đúng tài khoản Telegram này.
    4. Chạy với -Bat để đăng ký task AI-Office-Telegram (chạy nền, tự chạy lại khi lỗi hoặc máy khởi động lại).

.PARAMETER CaiToken
  Gõ token bot (ẩn). Telegram xác nhận token đúng mới lưu.

.PARAMETER MaGhep
  In mã ghép 6 số (sống 10 phút).

.PARAMETER Bat
  Đăng ký và chạy ngay task AI-Office-Telegram. Có quyền quản trị: chạy cả khi chưa ai đăng nhập (S4U, khi máy
  khởi động). Không có: chạy khi chủ đăng nhập Windows (Interactive).

.PARAMETER Tat
  Dừng và gỡ task AI-Office-Telegram (giữ token; xoá hẳn: ai-office telegram xoa --xac-nhan).

.PARAMETER TrangThai
  Xem trạng thái (mặc định khi không truyền gì). Không in token.

.PARAMETER DryRun
  Với -Bat / -Tat: in việc sẽ làm, không đổi gì.
#>
[CmdletBinding()]
param(
    [switch]$CaiToken,
    [switch]$MaGhep,
    [switch]$Bat,
    [switch]$Tat,
    [switch]$TrangThai,
    [string]$TaskName = 'AI-Office-Telegram',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

# VPS-07: bản cài mới ở %USERPROFILE%\.ai-office (Claude Desktop MSIX ảo hoá AppData); bản cũ ở AppData giữ chỗ cũ.
# Biến AI_OFFICE_HOME của tiến trình bỏ qua khi đã cũ: thư mục không còn và biến người dùng đã xoá.
$aiHome = if ($env:AI_OFFICE_HOME) { $env:AI_OFFICE_HOME.Trim() } else { '' }
if ($aiHome -and -not (Test-Path -LiteralPath $aiHome) -and -not ([string][Environment]::GetEnvironmentVariable('AI_OFFICE_HOME', 'User')).Trim()) { $aiHome = '' }
if (-not $aiHome) {
    $aiHomeCu = Join-Path $env:USERPROFILE 'AppData\Local\ai-office'
    $aiHome = if (Test-Path -LiteralPath (Join-Path $aiHomeCu 'venv\Scripts\python.exe') -PathType Leaf) { $aiHomeCu } else { Join-Path $env:USERPROFILE '.ai-office' }
}
$venvScripts = Join-Path $aiHome 'venv\Scripts'
$python = Join-Path $venvScripts 'python.exe'
$pythonw = Join-Path $venvScripts 'pythonw.exe'
$botArgs = '-m ai_office.cli telegram chay'

if ($Bat -and $Tat) {
    Write-Host 'LỖI: chọn một trong -Bat hoặc -Tat.'
    exit 2
}

function Invoke-AiOfficeTelegramCli([string[]]$CliArgs) {
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        Write-Host ("LỖI: không thấy {0}. Cài môi trường Python trước (cai-dat.ps1 -Muc 1)." -f $python)
        exit 1
    }
    $prev = $env:PYTHONIOENCODING
    $env:PYTHONIOENCODING = 'utf-8'
    try {
        # Out-Host: the CLI's lines go to the screen, only the exit code is returned.
        & $python -m ai_office.cli telegram @CliArgs | Out-Host
        return $LASTEXITCODE
    } finally {
        if ($null -ne $prev) { $env:PYTHONIOENCODING = $prev } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
    }
}

function Test-LaQuanTri {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Show-TrangThaiTelegram {
    if (Test-Path -LiteralPath $python -PathType Leaf) {
        [void](Invoke-AiOfficeTelegramCli @('trang-thai'))
    } else {
        Write-Host 'Chưa có môi trường Python của Văn Phòng AI.'
    }
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -eq $task) {
        Write-Host ("Task {0}: chưa đăng ký." -f $TaskName)
    } else {
        $info = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
        Write-Host ("Task {0}: {1} (kiểu {2}), lần chạy cuối {3}, kết quả {4}" -f $TaskName, $task.State, $task.Principal.LogonType, $info.LastRunTime, $info.LastTaskResult)
    }
}

if ($CaiToken) {
    exit (Invoke-AiOfficeTelegramCli @('cai-token'))
}

if ($MaGhep) {
    exit (Invoke-AiOfficeTelegramCli @('ma-ghep'))
}

if ($Tat) {
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ dừng và gỡ task {0}. Token vẫn giữ." -f $TaskName)
        exit 0
    }
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -eq $task) {
        Write-Host ("Task {0} chưa đăng ký, không có gì để tắt." -f $TaskName)
        exit 0
    }
    try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host ("Đã tắt bot Telegram (gỡ task {0}). Token vẫn giữ để bật lại bằng -Bat." -f $TaskName)
    exit 0
}

if ($Bat) {
    $admin = Test-LaQuanTri
    $userId = if ($env:USERDOMAIN) { "$env:USERDOMAIN\$env:USERNAME" } else { $env:USERNAME }
    $kieu = if ($admin) { 'S4U (chạy cả khi chưa ai đăng nhập, bật khi máy khởi động)' } else { 'Interactive (chạy khi chủ đăng nhập Windows)' }
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ đăng ký task {0}: {1} {2}" -f $TaskName, $pythonw, $botArgs)
        Write-Host ("[DRY-RUN] Tài khoản {0}, kiểu {1}; tự chạy lại mỗi 1 phút khi lỗi; chạy ngay sau khi đăng ký." -f $userId, $kieu)
        exit 0
    }
    if (-not (Test-Path -LiteralPath $pythonw -PathType Leaf)) {
        Write-Host ("LỖI: không thấy {0}. Cài môi trường Python trước (cai-dat.ps1 -Muc 1)." -f $pythonw)
        exit 1
    }
    $status = $null
    try {
        $prev = $env:PYTHONIOENCODING
        $env:PYTHONIOENCODING = 'utf-8'
        $status = (& $python -m ai_office.cli telegram trang-thai) | ConvertFrom-Json
        if ($null -ne $prev) { $env:PYTHONIOENCODING = $prev } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
    } catch {}
    if ($null -eq $status -or -not $status.da_co_token) {
        Write-Host 'Chưa cài token bot. Chạy trước: telegram.ps1 -CaiToken'
        exit 1
    }
    $action = New-ScheduledTaskAction -Execute $pythonw -Argument $botArgs -WorkingDirectory $aiHome
    $settings = New-ScheduledTaskSettingsSet `
        -AllowStartIfOnBatteries `
        -DontStopIfGoingOnBatteries `
        -StartWhenAvailable `
        -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 999 `
        -RestartInterval (New-TimeSpan -Minutes 1) `
        -MultipleInstances IgnoreNew
    if ($admin) {
        $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType S4U -RunLevel Limited
        $trigger = New-ScheduledTaskTrigger -AtStartup
    } else {
        $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
        $trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
    }
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
        -Description 'Bot Telegram của chủ Văn Phòng AI: duyệt Làn Đỏ, chỉ đạo Trực ban, báo trạng thái (docs/21).' -Force | Out-Null
    Start-ScheduledTask -TaskName $TaskName
    Write-Host ("Đã bật bot Telegram (task {0}, kiểu {1})." -f $TaskName, $kieu)
    if (-not $status.da_ghep) {
        Write-Host 'Chưa ghép tài khoản: chạy telegram.ps1 -MaGhep (hoặc bấm "Tạo mã ghép" trên web), rồi nhắn /start <mã> cho bot.'
    }
    exit 0
}

Show-TrangThaiTelegram
exit 0
