<#
.SYNOPSIS
  Bot Telegram của chủ: cài token, tạo mã ghép, bật / tắt bot chạy nền (docs/21, giai đoạn 5).

.DESCRIPTION
  Bot cho chủ vận hành từ điện thoại:
    * nhận thẻ Làn Đỏ mới với nút Duyệt (phải bấm xác nhận lần hai) / Yêu cầu sửa / Bác bỏ;
    * gõ tin nhắn thường = chỉ đạo gửi Trực ban, câu trả lời của Trực ban được chuyển về Telegram;
    * được báo khi Trực ban cần chủ (chưa đăng nhập Windows, chưa nhận ca) và khi trực lại.

  Cách thường dùng: mở web ngay trên máy chủ, trang Cài đặt, thẻ Telegram, dán mã của @BotFather, quét mã QR. Không cần
  script này. Script giữ lại cho người cài đặt làm bằng dòng lệnh:
    1. Trên Telegram, nhắn @BotFather lệnh /newbot, đặt tên, nhận token.
    2. Chạy script này với -CaiToken và dán token (chữ không hiện ra). Token lưu ở
       <AI_OFFICE_HOME>\secrets\telegram.json, ngoài thư mục công ty, không in ra log. Mỗi công ty một bot: script này lo bot
       của công ty chính, công ty khác cài trên web của nó hoặc ai-office telegram cai-token --cong-ty <mã>.
    3. Chạy với -Bat: bật công tắc và đăng ký task AI-Office-Telegram nếu máy chưa có.
    4. Chạy với -MaGhep rồi nhắn /start <mã> cho bot trong 10 phút. Từ đó bot chỉ nghe đúng tài khoản Telegram này.

.PARAMETER CaiToken
  Gõ token bot (ẩn). Telegram xác nhận token đúng mới lưu.

.PARAMETER MaGhep
  In mã ghép 6 số (sống 10 phút).

.PARAMETER Bat
  Bật công tắc của bot, đăng ký task AI-Office-Telegram nếu chưa có, và chạy ngay. Nên mở PowerShell quản trị: khi đó bot
  chạy cả lúc chưa ai đăng nhập Windows.

.PARAMETER Tat
  Tắt công tắc của bot (giữ token và giữ task, để bật lại được trên web; xoá hẳn: ai-office telegram xoa --xac-nhan).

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
        Write-Host '[DRY-RUN] Sẽ tắt công tắc bot Telegram. Token và task vẫn giữ.'
        exit 0
    }
    exit (Invoke-AiOfficeTelegramCli @('tat'))
}

if ($Bat) {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($DryRun) {
        Write-Host '[DRY-RUN] Sẽ bật công tắc bot Telegram.'
        if ($null -eq $task) { Write-Host ("[DRY-RUN] Sẽ đăng ký task {0} (register-tasks.ps1 -ChiThieu)." -f $TaskName) }
        Write-Host ("[DRY-RUN] Sẽ chạy task {0}." -f $TaskName)
        exit 0
    }
    $ma = Invoke-AiOfficeTelegramCli @('bat')
    if ($ma -ne 0) { exit $ma }
    if ($null -eq $task) {
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'register-tasks.ps1') -ChiThieu | Out-Host
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
    Start-ScheduledTask -TaskName $TaskName
    exit 0
}

Show-TrangThaiTelegram
exit 0
