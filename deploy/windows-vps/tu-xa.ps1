<#
.SYNOPSIS
  Truy cập Văn Phòng AI từ xa (điện thoại, máy khác) qua Cloudflare Tunnel (docs/21, giai đoạn 5).

.DESCRIPTION
  Web :3100 chỉ nghe trong máy. Cloudflare Tunnel mở một đường HTTPS từ máy ra ngoài, không cần mở cổng:
    * Quick Tunnel (mặc định): địa chỉ ngẫu nhiên *.trycloudflare.com, đổi mỗi lần tunnel chạy lại.
    * Named Tunnel: tên miền riêng. Đặt biến môi trường người dùng CLOUDFLARE_TUNNEL_TOKEN và
      CLOUDFLARE_TUNNEL_HOSTNAME (setx), thêm tên miền vào AI_OFFICE_ALLOWED_HOSTS trong secrets\<slug>.env, rồi -Bat.
  Ai có địa chỉ vẫn phải có token điều hành mới vào được (web chạy chế độ xác thực chặt). Link kèm token được gửi
  riêng qua bot Telegram đã ghép (telegram.ps1), không in ra log.

.PARAMETER CaiDat
  Cài cloudflared: dùng bản đã có trên PATH, nếu không thì tải bản Windows chính thức từ GitHub của Cloudflare về
  <AI_OFFICE_HOME>\tools\cloudflared\cloudflared.exe và chỉ giữ lại khi chữ ký số hợp lệ của Cloudflare.

.PARAMETER Bat
  Đăng ký và chạy ngay task AI-Office-Tunnel (tự chạy lại khi lỗi hoặc máy khởi động lại).

.PARAMETER Tat
  Dừng và gỡ task AI-Office-Tunnel (web không còn truy cập được từ ngoài).

.PARAMETER TrangThai
  Xem trạng thái (mặc định). Không in token.

.PARAMETER Mode
  auto (mặc định: Named nếu đã khai báo token tunnel, không thì Quick), quick hoặc named.

.PARAMETER DryRun
  Với -CaiDat / -Bat / -Tat: in việc sẽ làm, không tải, không đổi gì.
#>
[CmdletBinding()]
param(
    [switch]$CaiDat,
    [switch]$Bat,
    [switch]$Tat,
    [switch]$TrangThai,
    [ValidateSet('auto', 'quick', 'named')]
    [string]$Mode = 'auto',
    [string]$TaskName = 'AI-Office-Tunnel',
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
$toolDir = Join-Path $aiHome 'tools\cloudflared'
$localBin = Join-Path $toolDir 'cloudflared.exe'
$downloadUrl = 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe'

if (@($CaiDat, $Bat, $Tat | Where-Object { $_ }).Count -gt 1) {
    Write-Host 'LỖI: mỗi lần chỉ chọn một trong -CaiDat, -Bat, -Tat.'
    exit 2
}

function Find-Cloudflared {
    if (Test-Path -LiteralPath $localBin -PathType Leaf) { return $localBin }
    $cmd = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return ''
}

function Test-ChuKyCloudflare([string]$Path) {
    $sig = Get-AuthenticodeSignature -LiteralPath $Path
    $subject = if ($sig.SignerCertificate) { [string]$sig.SignerCertificate.Subject } else { '' }
    return ($sig.Status -eq 'Valid' -and $subject -match 'Cloudflare')
}

function Test-LaQuanTri {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return ([Security.Principal.WindowsPrincipal]$id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Show-TrangThaiTuXa {
    $bin = Find-Cloudflared
    Write-Host ("cloudflared: {0}" -f $(if ($bin) { $bin } else { 'chưa cài (chạy tu-xa.ps1 -CaiDat)' }))
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -eq $task) {
        Write-Host ("Task {0}: chưa đăng ký." -f $TaskName)
    } else {
        $info = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
        Write-Host ("Task {0}: {1} (kiểu {2}), lần chạy cuối {3}" -f $TaskName, $task.State, $task.Principal.LogonType, $info.LastRunTime)
    }
    if (Test-Path -LiteralPath $python -PathType Leaf) {
        $prev = $env:PYTHONIOENCODING
        $env:PYTHONIOENCODING = 'utf-8'
        try {
            $raw = & $python -m ai_office.cli tunnel status 2>$null
            $st = ($raw | Out-String) | ConvertFrom-Json
            # Chỉ in trường an toàn: privileged_url có token, không in.
            Write-Host ("Tunnel: {0} · chế độ {1} · địa chỉ {2}" -f $(if ($st.running) { 'đang chạy' } else { 'không chạy' }), $st.mode, $(if ($st.public_url) { $st.public_url } else { '(chưa có)' }))
            Write-Host ("Gửi link qua Telegram: {0}" -f $(if ($st.telegram_configured) { 'có (biến TELEGRAM_*)' } else { 'qua bot đã ghép nếu có (telegram.ps1)' }))
        } catch {
            Write-Host 'Chưa đọc được trạng thái tunnel.'
        } finally {
            if ($null -ne $prev) { $env:PYTHONIOENCODING = $prev } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
        }
    }
}

if ($CaiDat) {
    $found = Find-Cloudflared
    if ($found) {
        Write-Host ("Đã có cloudflared: {0}" -f $found)
        exit 0
    }
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ tải {0}" -f $downloadUrl)
        Write-Host ("[DRY-RUN] về {0}, chỉ giữ khi chữ ký số Cloudflare hợp lệ." -f $localBin)
        exit 0
    }
    New-Item -ItemType Directory -Force -Path $toolDir | Out-Null
    $tmp = Join-Path $toolDir ('cloudflared-{0}.download' -f [guid]::NewGuid().ToString('N'))
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        Write-Host ("Đang tải cloudflared từ GitHub của Cloudflare...")
        Invoke-WebRequest -Uri $downloadUrl -OutFile $tmp -UseBasicParsing
        if (-not (Test-ChuKyCloudflare $tmp)) {
            Write-Host 'LỖI: tệp tải về không có chữ ký số hợp lệ của Cloudflare. Đã xoá, không cài.'
            exit 1
        }
        Move-Item -LiteralPath $tmp -Destination $localBin -Force
        Write-Host ("Đã cài cloudflared: {0}" -f $localBin)
        exit 0
    } finally {
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    }
}

if ($Tat) {
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ dừng và gỡ task {0}." -f $TaskName)
        exit 0
    }
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -eq $task) {
        Write-Host ("Task {0} chưa đăng ký, không có gì để tắt." -f $TaskName)
        exit 0
    }
    try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
    Get-CimInstance Win32_Process -Filter "Name='cloudflared.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.ExecutablePath -eq $localBin } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Host ("Đã tắt truy cập từ xa (gỡ task {0})." -f $TaskName)
    exit 0
}

if ($Bat) {
    $bin = Find-Cloudflared
    $admin = Test-LaQuanTri
    $userId = if ($env:USERDOMAIN) { "$env:USERDOMAIN\$env:USERNAME" } else { $env:USERNAME }
    $kieu = if ($admin) { 'S4U (chạy cả khi chưa ai đăng nhập, bật khi máy khởi động)' } else { 'Interactive (chạy khi chủ đăng nhập Windows)' }
    $binShown = if ($bin) { $bin } else { $localBin }
    $args2 = ('-m ai_office.cli tunnel run --mode {0} --cloudflared-bin "{1}"' -f $Mode, $binShown)
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ đăng ký task {0}: {1} {2}" -f $TaskName, $pythonw, $args2)
        Write-Host ("[DRY-RUN] Tài khoản {0}, kiểu {1}; tự chạy lại mỗi 1 phút khi lỗi; chạy ngay sau khi đăng ký." -f $userId, $kieu)
        exit 0
    }
    if (-not $bin) {
        Write-Host 'Chưa có cloudflared. Chạy trước: tu-xa.ps1 -CaiDat'
        exit 1
    }
    if (-not (Test-Path -LiteralPath $pythonw -PathType Leaf)) {
        Write-Host ("LỖI: không thấy {0}. Cài môi trường Python trước (cai-dat.ps1 -Muc 1)." -f $pythonw)
        exit 1
    }
    $action = New-ScheduledTaskAction -Execute $pythonw -Argument $args2 -WorkingDirectory $aiHome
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
        -Description 'Cloudflare Tunnel cho web Văn Phòng AI: truy cập từ điện thoại, gửi link qua Telegram (docs/21).' -Force | Out-Null
    Start-ScheduledTask -TaskName $TaskName
    Write-Host ("Đã bật truy cập từ xa (task {0}, kiểu {1})." -f $TaskName, $kieu)
    Write-Host 'Khoảng 10 giây nữa link kèm token sẽ được gửi qua bot Telegram đã ghép. Xem địa chỉ: tu-xa.ps1 -TrangThai'
    exit 0
}

Show-TrangThaiTuXa
exit 0
