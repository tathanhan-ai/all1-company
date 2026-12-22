<#
.SYNOPSIS
  Đổi công ty chính (công ty giữ :8080/:3100, web của nó là cửa vào chung) hoặc tạm dừng toàn bộ doanh nghiệp trên Windows VPS.

.DESCRIPTION
  Quy trình an toàn 100% chống rò rỉ dữ liệu & hỏng SQLite WAL:
    1. Gọi stop-office.ps1 dừng sạch :3100 và :8080.
    2. Chờ worker headless (worker.lock) nếu đang chạy xong gọn.
    3. Gọi .\bin\ai-office.cmd pause (nếu -PauseOnly) HOẶC .\bin\ai-office.cmd switch <slug>
       (ép PRAGMA wal_checkpoint(TRUNCATE), đánh dấu công ty cũ là paused, kích hoạt công ty mới).
    4. Nếu không truyền -PauseOnly: gọi start-office.ps1, kiểm chứng http://127.0.0.1:8080/api/overview
       và in rõ đường dẫn thư mục workspace cần mở trong app Claude Desktop.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\switch-company.ps1 -Company nha-khoa-a
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\switch-company.ps1 -PauseOnly
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$Company = '',
    [switch]$PauseOnly,
    [int]$CorePort = 8080,
    [int]$PixelPort = 3100,
    [int]$LockWaitSec = 15,
    [switch]$SkipStart
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

if (-not $PauseOnly) {
    if ([string]::IsNullOrWhiteSpace($Company)) {
        Write-Error 'Thiếu tham số -Company <slug>. Truyền -Company <slug> để chuyển công ty, hoặc truyền -PauseOnly để tạm dừng công ty hiện tại.'
        exit 1
    }
    $Company = $Company.Trim()
    if (-not (Test-AiOfficeSlug -Slug $Company)) {
        Write-Error "Slug công ty không hợp lệ: '$Company' (chỉ chấp nhận chữ thường a-z, số 0-9, dấu '-' hoặc '_')."
        exit 1
    }
}

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$CliCmd = Join-Path (Join-Path $EngineRoot 'bin') 'ai-office.cmd'
if (-not (Test-Path -LiteralPath $CliCmd -PathType Leaf)) {
    Write-Error "Không tìm thấy CLI launcher tại $CliCmd"
    exit 1
}

# 1. Đợi nhẹ nếu worker headless của công ty hiện tại đang giữ worker.lock
$currentReg = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
$prevActiveSlug = [string](Get-SafeProp -Obj $currentReg -Name 'active_company' -Default '')
if ($null -ne $currentReg -and -not [string]::IsNullOrWhiteSpace($prevActiveSlug)) {
    $prevEntry = Get-RegistryCompanyEntry -Registry $currentReg -Slug $prevActiveSlug
    $prevWsPath = [string](Get-SafeProp -Obj $prevEntry -Name 'workspace_path' -Default '')
    if (-not [string]::IsNullOrWhiteSpace($prevWsPath)) {
        $lockPath = Join-Path (Join-Path (Join-Path $prevWsPath '.claude') 'state') 'worker.lock'
        if (Test-Path -LiteralPath $lockPath -PathType Leaf) {
            Write-Host "[switch] Phát hiện worker.lock của '$prevActiveSlug'; chờ tối đa ${LockWaitSec}s để tác vụ hoàn tất..."
            $deadline = (Get-Date).AddSeconds($LockWaitSec)
            while ((Test-Path -LiteralPath $lockPath -PathType Leaf) -and ((Get-Date) -lt $deadline)) {
                Start-Sleep -Milliseconds 500
            }
            if (Test-Path -LiteralPath $lockPath -PathType Leaf) {
                Write-Host "[switch] CẢNH BÁO: $lockPath vẫn tồn tại sau ${LockWaitSec}s; tiếp tục dừng dịch vụ."
            }
        }
    }
}

# 2. Dừng sạch :3100 và :8080 trước khi checkpoint WAL
Write-Host '[switch] Bước 1/3: Dừng dịch vụ nền (:3100 và :8080)...'
& (Join-Path $PSScriptRoot 'stop-office.ps1') -CorePort $CorePort -PixelPort $PixelPort
if ($LASTEXITCODE -ne 0) {
    Write-Error "stop-office.ps1 báo lỗi (mã $LASTEXITCODE)."
    exit $LASTEXITCODE
}

# 3. Gọi .\bin\ai-office.cmd pause hoặc switch <slug>
$prevAiHome = $env:AI_OFFICE_HOME
$prevEap = $ErrorActionPreference
$outText = ''
try {
    $env:AI_OFFICE_HOME = $AiOfficeHome
    $ErrorActionPreference = 'Continue'
    if ($PauseOnly) {
        Write-Host '[switch] Bước 2/3: Checkpoint SQLite WAL & tạm dừng công ty hiện tại...'
        $rawOut = & $CliCmd pause 2>&1
        $rc = $LASTEXITCODE
        $stdoutOnly = @($rawOut | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] })
        $allText = (($rawOut | ForEach-Object { "$_" }) -join "`n").Trim()
        $outText = (($stdoutOnly | ForEach-Object { "$_" }) -join "`n").Trim()
        if ($rc -ne 0) {
            $ErrorActionPreference = $prevEap
            Write-Error "ai-office pause thất bại (mã $rc): $allText"
            exit $rc
        }
        Write-Host $outText
        Write-Host ''
        Write-Host '[switch] ĐÃ TẠM DỪNG TOÀN BỘ DOANH NGHIỆP (active_company = null).'
        Write-Host '         Mọi lịch Windows Task Scheduler sẽ tự bỏ qua an toàn ("skipped: company paused").'
        exit 0
    }

    Write-Host ("[switch] Bước 2/3: Chuyển active_company sang '{0}' (checkpoint WAL công ty cũ)..." -f $Company)
    $rawOut = & $CliCmd switch $Company 2>&1
    $rc = $LASTEXITCODE
    $stdoutOnly = @($rawOut | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] })
    $allText = (($rawOut | ForEach-Object { "$_" }) -join "`n").Trim()
    $outText = (($stdoutOnly | ForEach-Object { "$_" }) -join "`n").Trim()
    if ($rc -ne 0) {
        $ErrorActionPreference = $prevEap
        Write-Error "ai-office switch $Company thất bại (mã $rc): $allText"
        exit $rc
    }
} finally {
    $ErrorActionPreference = $prevEap
    if ($null -ne $prevAiHome) { $env:AI_OFFICE_HOME = $prevAiHome } else { Remove-Item Env:AI_OFFICE_HOME -ErrorAction SilentlyContinue }
}

$switchResult = $null
try {
    $switchResult = $outText | ConvertFrom-Json
} catch {
    Write-Error "Không phân tích được kết quả JSON từ ai-office switch: $outText"
    exit 1
}

$workspacePath = [string](Get-SafeProp -Obj $switchResult -Name 'workspace_path' -Default '')
$secretEnvPath = [string](Get-SafeProp -Obj $switchResult -Name 'secret_env_path' -Default '')

# 4. Khởi động lại dịch vụ nền cho công ty mới & kiểm chứng /api/overview
if (-not $SkipStart) {
    Write-Host ("[switch] Bước 3/3: Khởi chạy dịch vụ nền cho '{0}'..." -f $Company)
    # Không truyền -Company: $Company vừa thành công ty chính, và các công ty đang chạy song song cũng được bật lại.
    & (Join-Path $PSScriptRoot 'start-office.ps1') -CorePort $CorePort -PixelPort $PixelPort
    if ($LASTEXITCODE -ne 0) {
        Write-Error "start-office.ps1 thất bại cho công ty '$Company' (mã $LASTEXITCODE)."
        exit $LASTEXITCODE
    }

    $overview = Test-LoopbackOverview -CorePort $CorePort -TimeoutSec 5
    if ($null -eq $overview) {
        Write-Error "Không xác minh được http://127.0.0.1:$CorePort/api/overview sau khi chuyển công ty."
        exit 1
    }
}

Write-Host ''
Write-Host '===================================================================='
Write-Host (" ĐÃ CHUYỂN SANG DOANH NGHIỆP : {0}" -f $Company)
Write-Host (" MỞ THƯ MỤC TRONG CLAUDE DESKTOP : {0}" -f $workspacePath)
Write-Host (" TỆP BÍ MẬT NGOÀI WORKSPACE  : {0}" -f $secretEnvPath)
if (-not $SkipStart) {
    Write-Host (" API / WEB COMMAND CENTER    : http://127.0.0.1:{0}/api/overview" -f $CorePort)
    $pixelActive = $false
    $pidFile = Join-Path $AiOfficeHome 'pids.json'
    if (Test-Path -LiteralPath $pidFile -PathType Leaf) {
        try {
            $pidObj = Get-Content -LiteralPath $pidFile -Raw -Encoding UTF8 | ConvertFrom-Json
            $pxEntry = Get-SafeProp -Obj $pidObj -Name 'pixel' -Default $null
            if ($null -ne $pxEntry -and [int](Get-SafeProp -Obj $pxEntry -Name 'pid' -Default 0) -gt 0) {
                $pixelActive = $true
            }
        } catch {}
    }
    if ($pixelActive) {
        Write-Host (" VĂN PHÒNG 2D/3D PIXEL       : http://127.0.0.1:{0}" -f $PixelPort)
    } else {
        Write-Host ' VĂN PHÒNG 2D/3D PIXEL       : (chưa bật / bị bỏ qua)'
    }
}
Write-Host ' LƯU Ý CHỐNG NHẮN NHẦM PHIÊN : Kiểm tra dòng "Thương hiệu · Thư mục"'
Write-Host '                               trong ops\so-phien.md trước khi nhắn!'
Write-Host '===================================================================='
exit 0
