<#
.SYNOPSIS
  Đăng ký hoặc gỡ bỏ 15 lịch Windows Task Scheduler chạy nền 24/7 cho VanPhongAI.

.DESCRIPTION
  Đăng ký các tác vụ trỏ tuyệt đối vào `start-office.ps1` và `run-scheduled-ops.ps1`:
    1. AI-Office-Startup      (Khởi động cùng Windows, tự dựng :8080 & :3100)
    2. AI-Office-Ops-3h       (Quét im lặng task kẹt mỗi 3 giờ)
    3. AI-Office-Daily-07h    (Sức khỏe & kiểm toán an toàn 07:00 + Lv.5 tech)
    4. AI-Office-Daily-08h    (Hàng đợi duyệt 08:00 + Lv.5 quet-noi-dau-08h)
    5. AI-Office-Daily-21h    (Báo cáo CEO 21:00 + Lv.5 tong-ket-21h)
    6. AI-Office-Daily-22h    (Đối soát doanh thu/ROI 22:00 + Lv.5 doi-soat-22h)
    7. AI-Office-Backup-03h   (Sao lưu nguyên tử SQLite & WAL checkpoint 03:00)
    (Thêm: AI-Office-Telegram — bot Telegram của chủ, chạy hay nằm chờ theo thẻ Telegram trong trang Cài đặt web.)
    (Thêm: AI-Office-Ads — máy quảng cáo Meta chạy mãi, cùng kiểu logon-watch, cài đặt riêng không giới hạn thời gian.)
    8. AI-Office-Desktop      (Watchdog mỗi 2 phút trong phiên Windows của chủ: mở lại Claude Desktop, gọi Trực ban
                               vào ca sau khi app/máy khởi động lại; giữ web :8080/:3100 chạy, chết thì bật lại qua
                               AI-Office-Startup. Luôn kiểu Interactive vì phải mở được ứng dụng.)

    9-15. Vòng tuần fanpage (chạy `ai-office vong-tuan <bước>` khi người dùng đã đăng nhập, docs/27):
       AI-Office-Tuan-KeHoach (thứ Sáu 07:00), AI-Office-Tuan-SanXuat (thứ Sáu, Bảy, Chủ nhật 07:00),
       AI-Office-Tuan-GuiLo (Chủ nhật 17:00), AI-Office-HenGio (hằng ngày 06:30-22:00, mỗi 5 phút),
       AI-Office-KiemDaLen (08:30 và 21:00), AI-Office-Nhac (mỗi 30 phút), AI-Office-Gac (mỗi 30 phút),
       AI-Office-TinKhach (mỗi phút, 24/24: đánh thức vai Sale kiểm tin khách ALL1 Chat theo nhịp 1/5/15 phút),
       AI-Office-SoLieuKenh (09:00 và 21:30; ngày thường chỉ tối, thứ Năm bản đầy đủ có đọc bình luận),
       AI-Office-PheuTuKhoa (thứ Năm 15:00: vai Leader rút phễu và từ khoá).

  `-ChiDesktop` chỉ đăng ký/gỡ task số 8 (máy đã có 7 task cũ).

  `-ChiThieu` chỉ đăng ký các tác vụ vòng tuần chưa có trên máy (cap-nhat.ps1 gọi sau mỗi lần cập nhật, để bản mới thêm
  tác vụ như AI-Office-TinKhach, AI-Office-SoLieuKenh thì máy đã cài từ trước cũng có). Không đụng tác vụ đang có.

  Hỗ trợ `-DryRun` (xem trước không đụng Task Scheduler thật) và `-Unregister` (gỡ lịch sạch).

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\register-tasks.ps1 -DryRun
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\register-tasks.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\register-tasks.ps1 -Unregister
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$Unregister,
    [string]$TaskPrefix = 'AI-Office',
    [string]$UserId = '',
    [switch]$RunWithoutLogon,
    [switch]$ChiDesktop,
    [switch]$ChiThieu,
    [string]$ChiChoTaiKhoan = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

# KHOI-DONG-VAN-PHONG xin quyền quản trị rồi gọi vào đây. Người dùng gõ một tài khoản quản trị KHÁC thì thư mục hồ sơ là của
# tài khoản đó: dừng, không đăng ký nhầm.
if ($ChiChoTaiKhoan -and $ChiChoTaiKhoan -ine $env:USERNAME) {
    Write-Host ("LỖI: văn phòng cài cho tài khoản Windows '{0}' nhưng quyền quản trị là của '{1}'. Cho '{0}' vào nhóm Administrators rồi làm lại." -f $ChiChoTaiKhoan, $env:USERNAME)
    exit 1
}
if ([string]::IsNullOrWhiteSpace($UserId)) {
    $UserId = $env:USERNAME
}

$startScript = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'start-office.ps1')).Path
$opsScript = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'run-scheduled-ops.ps1')).Path
$psExe = Join-Path (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0') 'powershell.exe'
if (-not (Test-Path -LiteralPath $psExe -PathType Leaf)) {
    $psExe = 'powershell.exe'
}

# Watchdog Claude Desktop (giai đoạn 4): pythonw để không hiện cửa sổ mỗi 2 phút.
$aiHome = Get-AiOfficeHome
$pythonw = Join-Path $aiHome 'venv\Scripts\pythonw.exe'
$desktopSpec = [pscustomobject]@{
    Name        = "$TaskPrefix-Desktop"
    Schedule    = 'AtLogOn + every 2 min'
    TriggerKind = 'logon-watch'
    At          = ''
    Execute     = $pythonw
    Arguments   = '-m ai_office.cli desktop-watch'
    Description = 'Watchdog Claude Desktop: mở lại app và gọi Trực ban vào ca sau khi app hoặc máy khởi động lại (docs/21); giữ web :8080/:3100 chạy, chết thì bật lại qua AI-Office-Startup.'
}

# Máy quảng cáo (Meta): một tiến trình chạy mãi, không phụ thuộc :8080. Task bắn lại mỗi 2 phút chỉ để dựng lại nếu
# tiến trình chết; bản đang sống giữ khoá nên bản mới thoát ngay (MultipleInstances IgnoreNew + khoá tệp).
$adsSpec = [pscustomobject]@{
    Name        = "$TaskPrefix-Ads"
    Schedule    = 'AtLogOn + every 2 min'
    TriggerKind = 'logon-watch'
    At          = ''
    Execute     = $pythonw
    Arguments   = '-m ai_office.quang_cao chay'
    SettingsKind = 'ads'
    Description = 'Máy quảng cáo Meta: quyết, thực hiện đề nghị đã duyệt, thu số và cầu chì tiền. Chạy mãi, không giới hạn thời gian.'
}

# Truy cập từ xa: giữ Cloudflare Tunnel chạy hay tắt theo công tắc trong trang Cài đặt (thẻ Truy cập từ xa).
# Tắt công tắc thì tiến trình này vẫn sống nhưng không chạy cloudflared; không có gì mở ra ngoài.
$tuXaSpec = [pscustomobject]@{
    Name        = "$TaskPrefix-TuXa"
    Schedule    = 'AtLogOn + every 2 min'
    TriggerKind = 'logon-watch'
    At          = ''
    Execute     = $pythonw
    Arguments   = '-m ai_office.cli tunnel giu'
    SettingsKind = 'ads'
    Description = 'Truy cập từ xa: bật hoặc tắt Cloudflare Tunnel theo công tắc trong trang Cài đặt web (đăng nhập bằng mật khẩu).'
}

# Bot Telegram của chủ: chạy hay nằm chờ theo mã bot và công tắc trong trang Cài đặt (thẻ Telegram). Có quyền quản trị thì
# chạy từ lúc máy khởi động, chưa ai đăng nhập cũng chạy, vì bot là nơi báo chủ "máy đang chờ đăng nhập Windows".
$telegramSpec = [pscustomobject]@{
    Name        = "$TaskPrefix-Telegram"
    Schedule    = 'AtStartup + every 2 min'
    TriggerKind = 'startup-watch'
    At          = ''
    Execute     = $pythonw
    Arguments   = '-m ai_office.cli telegram chay'
    SettingsKind = 'ads'
    PrincipalKind = 's4u-neu-quan-tri'
    Description = 'Bot Telegram của chủ: duyệt, chỉ đạo, báo trạng thái. Chạy hay nằm chờ theo thẻ Telegram trong trang Cài đặt web.'
}

function New-VongTuanSpec {
    param([string]$Name, [string]$Buoc, [string]$Schedule, [string]$TriggerKind, $At, [string[]]$DaysOfWeek = @(), [int]$DurationMinutes = 0, [string]$Description)
    [pscustomobject]@{
        Name            = "$TaskPrefix-$Name"
        Schedule        = $Schedule
        TriggerKind     = $TriggerKind
        At              = $At
        DaysOfWeek      = $DaysOfWeek
        DurationMinutes = $DurationMinutes
        Execute         = $pythonw
        Arguments       = "-m ai_office.cli vong-tuan $Buoc"
        Description     = $Description
    }
}

# Vòng tuần fanpage: mỗi tác vụ gọi một bước `ai-office vong-tuan <bước>` khi người dùng đã đăng nhập.
$vongTuanSpecs = @(
    (New-VongTuanSpec -Name 'Tuan-KeHoach' -Buoc 'lap-ke-hoach' -Schedule 'Weekly Fri 07:00' -TriggerKind 'weekly' -At '07:00' -DaysOfWeek @('Friday') -Description 'Vòng tuần: lập kế hoạch 6 bài tuần sau (lo-bai.json).'),
    (New-VongTuanSpec -Name 'Tuan-SanXuat' -Buoc 'san-xuat' -Schedule 'Weekly Fri,Sat,Sun 07:00' -TriggerKind 'weekly' -At '07:00' -DaysOfWeek @('Friday', 'Saturday', 'Sunday') -Description 'Vòng tuần: làm các tệp còn thiếu của lô bài tuần sau.'),
    (New-VongTuanSpec -Name 'Tuan-GuiLo' -Buoc 'gui-lo' -Schedule 'Weekly Sun 17:00' -TriggerKind 'weekly' -At '17:00' -DaysOfWeek @('Sunday') -Description 'Vòng tuần: gửi chủ shop lô bài tuần sau qua Telegram.'),
    (New-VongTuanSpec -Name 'HenGio' -Buoc 'hen-gio' -Schedule 'Daily 06:30-22:00 every 5 min' -TriggerKind 'daily-repeat5' -At '06:30' -DurationMinutes 930 -Description 'Vòng tuần: lập lượt bài đã duyệt cho vai Đăng bài hẹn giờ.'),
    (New-VongTuanSpec -Name 'KiemDaLen' -Buoc 'kiem-da-len' -Schedule 'Daily 08:30 and 21:00' -TriggerKind 'daily' -At @('08:30', '21:00') -Description 'Vòng tuần: vai Đăng bài đọc danh sách bài đã đăng và ghi sổ.'),
    (New-VongTuanSpec -Name 'Nhac' -Buoc 'nhac' -Schedule 'Every 30 min' -TriggerKind 'daily-repeat30' -At '00:00' -DurationMinutes 1440 -Description 'Vòng tuần: nhắc chủ shop bài chưa duyệt còn 4 giờ nữa tới giờ đăng.'),
    (New-VongTuanSpec -Name 'Gac' -Buoc 'gac' -Schedule 'Every 30 min' -TriggerKind 'daily-repeat30' -At '00:00' -DurationMinutes 1440 -Description 'Người gác: báo đổi màu đèn, bước quá hạn, bài hẹn giờ kẹt.'),
    (New-VongTuanSpec -Name 'TinKhach' -Buoc 'tin-khach' -Schedule 'Every 1 min' -TriggerKind 'daily-repeat1' -At '00:00' -DurationMinutes 1440 -Description 'Trực tin nhắn 24/24: đánh thức vai Sale kiểm tin khách ALL1 Chat theo nhịp 1/5/15 phút.'),
    (New-VongTuanSpec -Name 'SoLieuSang' -Buoc 'so-lieu-kenh' -Schedule 'Daily 06:00' -TriggerKind 'daily' -At '06:00' -Description 'Vai Social thu số liệu Fanpage mỗi sáng 06:00, cả cuối tuần (ALL1 Chat MCP, kéo lại 7 ngày); thứ Năm bản đầy đủ có đọc bình luận bằng Claude in Chrome.'),
    (New-VongTuanSpec -Name 'SoLieuKenh' -Buoc 'so-lieu-kenh' -Schedule 'Daily 09:00 and 21:30' -TriggerKind 'daily' -At @('09:00', '21:30') -Description 'Lượt bù thu số liệu Fanpage: chỉ gọi vai Social khi hôm nay chưa có tệp số liệu.'),
    (New-VongTuanSpec -Name 'PheuTuKhoa' -Buoc 'pheu-tu-khoa' -Schedule 'Weekly Thu 15:00' -TriggerKind 'weekly' -At '15:00' -DaysOfWeek @('Thursday') -Description 'Lượt dự phòng: vai Leader rút phễu khách và từ khoá (người gác đã gọi ngay khi Social xong buổi sáng thứ Năm).'),
    (New-VongTuanSpec -Name 'DonDep' -Buoc 'don-dep' -Schedule 'Daily 03:30' -TriggerKind 'daily' -At '03:30' -Description 'Dọn ổ đĩa mỗi đêm: video cũ hơn 3 ngày (bài đã đăng để lại link), bản chép hội thoại cũ, bản lưu nâng cấp cũ, nhật ký cũ; báo khi ổ còn dưới 10 GB.')
)

$taskSpecs = @(
    [pscustomobject]@{
        Name        = "$TaskPrefix-Startup"
        Schedule    = 'AtStartup (+30s)'
        TriggerKind = 'startup'
        At          = ''
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}"' -f $startScript)
        Description = 'Khởi chạy tự động VanPhongAI Python Core (:8080) và Pixel Office (:3100) cho công ty đang active.'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Ops-3h"
        Schedule    = 'Every 3 hours (00:00+)'
        TriggerKind = 'every3h'
        At          = '00:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 3h' -f $opsScript)
        Description = 'Quét im lặng task kẹt >3h (Silent-When-Healthy) cho công ty đang active.'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Daily-07h"
        Schedule    = 'Daily 07:00'
        TriggerKind = 'daily'
        At          = '07:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 07h' -f $opsScript)
        Description = 'Kiểm sức khỏe & kiểm toán an toàn 07:00 + lịch Lv.5 kham-thanh-toan-07h30.'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Daily-08h"
        Schedule    = 'Daily 08:00'
        TriggerKind = 'daily'
        At          = '08:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 08h' -f $opsScript)
        Description = 'Hàng đợi duyệt 08:00 + lịch Lv.5 quet-noi-dau-08h (Thứ Hai thêm phan-tich-doi-thu-t2).'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Daily-21h"
        Schedule    = 'Daily 21:00'
        TriggerKind = 'daily'
        At          = '21:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 21h' -f $opsScript)
        Description = 'Báo cáo điều hành CEO 4 dòng 21:00 + lịch Lv.5 tong-ket-21h.'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Daily-22h"
        Schedule    = 'Daily 22:00'
        TriggerKind = 'daily'
        At          = '22:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 22h' -f $opsScript)
        Description = 'Đối soát doanh thu & ROI 22:00 + lịch Lv.5 doi-soat-22h (Chủ Nhật thêm bao-cao-roi-cn).'
    },
    [pscustomobject]@{
        Name        = "$TaskPrefix-Backup-03h"
        Schedule    = 'Daily 03:00'
        TriggerKind = 'daily'
        At          = '03:00'
        Arguments   = ('-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{0}" -Job 03h' -f $opsScript)
        Description = 'Sao lưu nguyên tử SQLite office_brain.db + checkpoint WAL & kiểm toán an toàn 03:00.'
    },
    $desktopSpec,
    $adsSpec,
    $tuXaSpec,
    $telegramSpec
) + $vongTuanSpecs
if ($ChiDesktop) { $taskSpecs = @($desktopSpec) }
if ($ChiThieu) {
    $taskSpecs = @(@($vongTuanSpecs) + @($tuXaSpec) + @($telegramSpec) | Where-Object { $null -eq (Get-ScheduledTask -TaskName $_.Name -ErrorAction SilentlyContinue) })
    if ($taskSpecs.Count -eq 0) {
        Write-Host '[chi-thieu] Máy đã có đủ tác vụ vòng tuần, không thêm gì.'
        exit 0
    }
    Write-Host ('[chi-thieu] Thêm tác vụ còn thiếu: ' + (($taskSpecs | ForEach-Object { $_.Name }) -join ', '))
}

if ($Unregister) {
    if ($DryRun) {
        Write-Host '[DRY-RUN] Danh sách lịch Windows Task Scheduler sẽ được gỡ bỏ (không thay đổi hệ thống):'
        foreach ($spec in $taskSpecs) {
            Write-Host ("  - [UNREGISTER] {0,-24} ({1})" -f $spec.Name, $spec.Schedule)
        }
        exit 0
    }

    foreach ($spec in $taskSpecs) {
        $existing = Get-ScheduledTask -TaskName $spec.Name -ErrorAction SilentlyContinue
        if ($null -ne $existing) {
            Unregister-ScheduledTask -TaskName $spec.Name -Confirm:$false
            Write-Host ("[unregister] Đã gỡ tác vụ: {0}" -f $spec.Name)
        } else {
            Write-Host ("[unregister] Không tồn tại (bỏ qua): {0}" -f $spec.Name)
        }
    }
    exit 0
}

if ($DryRun) {
    Write-Host ("[DRY-RUN] Danh sách {0} tác vụ Windows Task Scheduler dự kiến đăng ký (không thay đổi hệ thống):" -f $taskSpecs.Count)
    Write-Host ("  Tài khoản chạy : {0} (LogonType: {1}; {2}-Desktop luôn Interactive)" -f $UserId, $(if ($RunWithoutLogon) { 'S4U' } else { 'Interactive' }), $TaskPrefix)
    Write-Host ''
    foreach ($spec in $taskSpecs) {
        $exe = if ($spec.PSObject.Properties['Execute']) { $spec.Execute } else { $psExe }
        Write-Host ("  [TASK] {0,-24} | {1,-22} | {2} {3}" -f $spec.Name, $spec.Schedule, $exe, $spec.Arguments)
        if ($spec.PSObject.Properties['SettingsKind'] -and $spec.SettingsKind -eq 'ads') {
            Write-Host '         (cài đặt riêng: ExecutionTimeLimit = 0 là không giới hạn, MultipleInstances = IgnoreNew)'
        }
    }
    exit 0
}

$logonType = if ($RunWithoutLogon) { 'S4U' } else { 'Interactive' }
$principal = New-ScheduledTaskPrincipal -UserId $UserId -LogonType $logonType -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1) `
    -MultipleInstances IgnoreNew

$interactivePrincipal = New-ScheduledTaskPrincipal -UserId $UserId -LogonType Interactive -RunLevel Limited
$watchSettings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 5) `
    -MultipleInstances IgnoreNew

# Máy quảng cáo chạy mãi: không được dùng giới hạn 5 phút của $watchSettings (Windows sẽ giết tiến trình).
$adsSettings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew

$laQuanTri = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$s4uPrincipal = New-ScheduledTaskPrincipal -UserId $UserId -LogonType S4U -RunLevel Limited

# Thư mục .pixel-agents tạo lúc chạy bằng quyền quản trị chỉ quản trị viên dùng được: trả quyền cho chính tài khoản chạy
# tác vụ, không thì tunnel và web chạy quyền thường báo "Permission denied".
$pixelDir = Join-Path $env:USERPROFILE '.pixel-agents'
if ($laQuanTri -and (Test-Path -LiteralPath $pixelDir -PathType Container)) {
    $prevEapQ = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    & icacls.exe $pixelDir /grant ("{0}:(OI)(CI)F" -f $UserId) /T /C /Q 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Host ("CẢNH BÁO: chưa trả được quyền thư mục {0} cho {1}." -f $pixelDir, $UserId) }
    $global:LASTEXITCODE = 0
    $ErrorActionPreference = $prevEapQ
}

$registered = 0
foreach ($spec in $taskSpecs) {
    $taskPrincipal = $principal
    $taskSettings = $settings
    if ($spec.PSObject.Properties['Execute']) {
        if (-not (Test-Path -LiteralPath $spec.Execute -PathType Leaf)) {
            Write-Host ("[skip] {0}: không thấy {1} (cài môi trường Python trước: cai-dat.ps1 -Muc 1)." -f $spec.Name, $spec.Execute)
            continue
        }
        $action = New-ScheduledTaskAction -Execute $spec.Execute -Argument $spec.Arguments -WorkingDirectory $aiHome
        $taskPrincipal = $interactivePrincipal
        if ($laQuanTri -and $spec.PSObject.Properties['PrincipalKind'] -and $spec.PrincipalKind -eq 's4u-neu-quan-tri') { $taskPrincipal = $s4uPrincipal }
        $taskSettings = if ($spec.PSObject.Properties['SettingsKind'] -and $spec.SettingsKind -eq 'ads') { $adsSettings } else { $watchSettings }
    } else {
        $action = New-ScheduledTaskAction -Execute $psExe -Argument $spec.Arguments -WorkingDirectory $PSScriptRoot
    }
    switch ($spec.TriggerKind) {
        'startup' {
            $trigger = New-ScheduledTaskTrigger -AtStartup
            $trigger.Delay = 'PT30S'
        }
        'every3h' {
            $trigger = New-ScheduledTaskTrigger -Once -At $spec.At -RepetitionInterval (New-TimeSpan -Hours 3)
        }
        'daily' {
            $trigger = @(@($spec.At) | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ })
        }
        'weekly' {
            $trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek $spec.DaysOfWeek -At $spec.At
        }
        'daily-repeat30' {
            $trigger = New-ScheduledTaskTrigger -Daily -At $spec.At
            $trigger.Repetition = (New-ScheduledTaskTrigger -Once -At $spec.At -RepetitionInterval (New-TimeSpan -Minutes 30) -RepetitionDuration (New-TimeSpan -Minutes $spec.DurationMinutes)).Repetition
        }
        # Hẹn giờ: chạy 5 phút một lần (10/12/2026), để bài chủ vừa Đồng ý được giao Đăng bài chậm nhất 5 phút sau 15 phút chờ rút lại.
        'daily-repeat5' {
            $trigger = New-ScheduledTaskTrigger -Daily -At $spec.At
            $trigger.Repetition = (New-ScheduledTaskTrigger -Once -At $spec.At -RepetitionInterval (New-TimeSpan -Minutes 5) -RepetitionDuration (New-TimeSpan -Minutes $spec.DurationMinutes)).Repetition
        }
        # Trực tin nhắn ALL1 Chat: tác vụ chạy mỗi phút, bước tin-khach tự giãn nhịp 1/5/15 phút (10/12/2026).
        'daily-repeat1' {
            $trigger = New-ScheduledTaskTrigger -Daily -At $spec.At
            $trigger.Repetition = (New-ScheduledTaskTrigger -Once -At $spec.At -RepetitionInterval (New-TimeSpan -Minutes 1) -RepetitionDuration (New-TimeSpan -Minutes $spec.DurationMinutes)).Repetition
        }
        'startup-watch' {
            $nowTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 2)
            if ($laQuanTri) {
                $dau = New-ScheduledTaskTrigger -AtStartup
            } else {
                $dau = New-ScheduledTaskTrigger -AtLogOn -User $UserId
            }
            $dau.Delay = 'PT1M'
            $trigger = @($dau, $nowTrigger)
        }
        'logon-watch' {
            $trigger = New-ScheduledTaskTrigger -AtLogOn -User $UserId
            $trigger.Delay = 'PT1M'
            $trigger.Repetition = (New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Minutes 2)).Repetition
            # Phiên Windows đang mở lúc đăng ký: bắt đầu lặp ngay, không phải đợi lần đăng nhập sau.
            $nowTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 2)
            $trigger = @($trigger, $nowTrigger)
        }
    }

    $taskSettings.Priority = $(if ($script:DichVuUuTien -contains $spec.Name) { 5 } else { 7 })
    # Đăng ký lại đè việc cũ: việc chủ đã tắt thì giữ tắt.
    $dangTat = $false
    try { $dangTat = [string](Get-ScheduledTask -TaskName $spec.Name -ErrorAction SilentlyContinue).State -eq 'Disabled' } catch {}
    Register-ScheduledTask `
        -TaskName $spec.Name `
        -Action $action `
        -Trigger $trigger `
        -Settings $taskSettings `
        -Principal $taskPrincipal `
        -Description $spec.Description `
        -Force | Out-Null

    if ($dangTat) { Disable-ScheduledTask -TaskName $spec.Name | Out-Null }
    Write-Host ("[register] Đã đăng ký: {0,-24} ({1}){2}" -f $spec.Name, $spec.Schedule, $(if ($dangTat) { ' - giữ TẮT như trước' } else { '' }))
    $registered++
}

Write-Host ''
Write-Host ('Hoàn tất đăng ký {0} tác vụ. Kiểm tra bằng: Get-ScheduledTask -TaskName "AI-Office-*"' -f $registered)
exit 0
