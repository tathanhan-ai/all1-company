<#
.SYNOPSIS
  Truy cập Văn Phòng AI từ xa (điện thoại, máy khác) qua Cloudflare Tunnel (docs/21, giai đoạn 5).

.DESCRIPTION
  Web :3100 chỉ nghe trong máy. Cloudflare Tunnel mở một đường HTTPS từ máy ra ngoài, không cần mở cổng:
    * Quick Tunnel (mặc định): địa chỉ ngẫu nhiên *.trycloudflare.com, đổi mỗi lần tunnel chạy lại.
    * Named Tunnel: tên miền riêng. Đặt biến môi trường người dùng CLOUDFLARE_TUNNEL_TOKEN và
      CLOUDFLARE_TUNNEL_HOSTNAME (setx), thêm tên miền vào AI_OFFICE_ALLOWED_HOSTS trong secrets\<slug>.env, rồi -Bat.
  Đi qua tunnel thì web đòi đăng nhập bằng mật khẩu (ai-office web-tu-xa mat-khau, hoặc trang Cài đặt trên máy chủ).
  Bot Telegram đã ghép chỉ nhận địa chỉ, không kèm mã.

.PARAMETER CaiDat
  Cài cloudflared: dùng bản đã có trên PATH, nếu không thì tải bản Windows chính thức từ GitHub của Cloudflare về
  <AI_OFFICE_HOME>\tools\cloudflared\cloudflared.exe và chỉ giữ lại khi chữ ký số hợp lệ của Cloudflare.

.PARAMETER Bat
  Bật công tắc truy cập từ xa (cũng bật được trong trang Cài đặt web, thẻ Truy cập từ xa).

.PARAMETER Tat
  Tắt công tắc truy cập từ xa (web không còn truy cập được từ ngoài).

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

function Invoke-WebTuXa([string[]]$ThamSo) {
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        Write-Host ("LỖI: không thấy {0}. Cài môi trường Python trước (cai-dat.ps1 -Muc 1)." -f $python)
        exit 1
    }
    $prev = $env:PYTHONIOENCODING
    $env:PYTHONIOENCODING = 'utf-8'
    try { & $python -m ai_office.cli web-tu-xa @ThamSo; return $LASTEXITCODE }
    finally { if ($null -ne $prev) { $env:PYTHONIOENCODING = $prev } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue } }
}

# Từ 5.3.31: bật tắt bằng công tắc (trang Cài đặt web, thẻ Truy cập từ xa); tác vụ AI-Office-TuXa làm theo trong vài
# giây. Task AI-Office-Tunnel kiểu cũ (luôn chạy, gửi link kèm mã) bị gỡ khi gặp.
function Remove-TaskTunnelCu {
    $cu = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -ne $cu) {
        try { Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue } catch {}
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host ("Đã gỡ task kiểu cũ {0}." -f $TaskName)
    }
}

if ($Tat) {
    if ($DryRun) {
        Write-Host '[DRY-RUN] Sẽ tắt công tắc truy cập từ xa (ai-office web-tu-xa tat).'
        exit 0
    }
    Remove-TaskTunnelCu
    exit (Invoke-WebTuXa @('tat'))
}

if ($Bat) {
    $cheDo = if ($Mode -eq 'auto') { '' } else { $Mode }
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ bật công tắc truy cập từ xa (ai-office web-tu-xa bat {0}); tác vụ AI-Office-TuXa chạy cloudflared." -f $cheDo)
        exit 0
    }
    if (-not (Find-Cloudflared)) {
        Write-Host 'Chưa có cloudflared. Chạy trước: tu-xa.ps1 -CaiDat'
        exit 1
    }
    Remove-TaskTunnelCu
    $thamSo = @('bat')
    if ($cheDo) { $thamSo += $cheDo }
    exit (Invoke-WebTuXa $thamSo)
}

Show-TrangThaiTuXa
exit 0
