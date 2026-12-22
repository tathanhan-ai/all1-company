<#
.SYNOPSIS
  Bộ chạy nhịp vận hành tự động 24/7 trên Windows Task Scheduler cho VanPhongAI.

.DESCRIPTION
  Không truyền -Company: chạy lần lượt cho mọi công ty đang chạy trên máy (công ty chính sau cùng).
  Đọc `active_company` từ `<AI_OFFICE_HOME>\workspaces.json` (mặc định `%USERPROFILE%\.ai-office`; bản cài cũ: `%LOCALAPPDATA%\ai-office`).
  - Nếu `active_company` là null/rỗng hoặc trạng thái doanh nghiệp là `paused`:
    ghi log "skipped: company paused" và thoát sạch với mã 0 (không bao giờ chạy nhầm công ty cũ).
  - Xóa cứng `ANTHROPIC_API_KEY` và `AI_OFFICE_DB` khỏi môi trường tiến trình trước khi chạy.
  - Chạy các lệnh Python xác định (0 token) cho đúng workspace đang active và kích hoạt
    `ai-office run-scheduled-agent --schedule <name>` cho các lịch Lv.5 đến giờ
    (sử dụng CLAUDE_CODE_OAUTH_TOKEN từ secrets/_runtime.env).

.PARAMETER Job
  07h   Kiểm sức khỏe & kiểm toán an toàn buổi sáng + lịch Lv.5 kham-thanh-toan-07h30
  08h   Tổng hợp hàng đợi duyệt sáng + lịch Lv.5 quet-noi-dau-08h (Thứ Hai thêm phan-tich-doi-thu-t2)
  3h    Quét im lặng (Silent-When-Healthy) task kẹt >3h (chỉ ghi cảnh báo khi có việc kẹt)
  21h   Xuất báo cáo CEO 4 dòng 21:00 + lịch Lv.5 tong-ket-21h
  22h   Đối soát doanh thu/ROI 22:00 + lịch Lv.5 doi-soat-22h (Chủ Nhật thêm bao-cao-roi-cn)
  03h   Sao lưu nguyên tử SQLite (.backup) + checkpoint WAL nhẹ + kiểm toán an toàn đêm
  all   Chạy tuần tự tất cả các mốc trên (dùng cho kiểm thử/bảo trì)
#>
[CmdletBinding()]
param(
    [ValidateSet('07h', '08h', '3h', '21h', '22h', '03h', 'all')]
    [string]$Job = '3h',
    [switch]$DryRun,
    # Bỏ trống: chạy lần lượt cho mọi công ty đang chạy trên máy.
    [string]$Company = '',
    [int]$AgentTimeoutSec = 600
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

# Phòng vệ nhiều lớp: tuyệt đối không truyền ANTHROPIC_API_KEY hay AI_OFFICE_DB vào luồng lịch tự động
Remove-ForbiddenChildEnvVars -Keys @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$Registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome

if ($null -eq $Registry) {
    Write-Host 'skipped: company paused (không tìm thấy workspaces.json)'
    exit 0
}

$activeSlug = [string](Get-SafeProp -Obj $Registry -Name 'active_company' -Default '')
if (-not [string]::IsNullOrWhiteSpace($Company)) {
    $activeSlug = $Company
} else {
    # Công ty chạy song song trước, công ty chính sau (phần còn lại của kịch bản). Một công ty lỗi không cản công ty khác.
    foreach ($slug in @(Get-RunningSideCompanies -Registry $Registry)) {
        try {
            & $PSCommandPath -Job $Job -DryRun:$DryRun -AgentTimeoutSec $AgentTimeoutSec -Company $slug
        } catch {
            Write-Host ("[{0}] lỗi: {1}" -f $slug, $_.Exception.Message)
        }
    }
}
if ([string]::IsNullOrWhiteSpace($activeSlug)) {
    Write-Host 'skipped: company paused (active_company is null)'
    exit 0
}
$activeSlug = $activeSlug.Trim()
if (-not (Test-AiOfficeSlug -Slug $activeSlug)) {
    Write-Error "Slug active_company không hợp lệ trong workspaces.json: $activeSlug"
    exit 1
}

$entry = Get-RegistryCompanyEntry -Registry $Registry -Slug $activeSlug
$entryStatus = [string](Get-SafeProp -Obj $entry -Name 'status' -Default '')
if ($null -eq $entry -or $entryStatus -ne 'active') {
    Write-Host ("skipped: company paused ({0})" -f $activeSlug)
    exit 0
}

$workspacePath = [string](Get-SafeProp -Obj $entry -Name 'workspace_path' -Default '')
if ([string]::IsNullOrWhiteSpace($workspacePath) -or -not (Test-Path -LiteralPath $workspacePath -PathType Container)) {
    Write-Error "Thư mục workspace của công ty đang active '$activeSlug' không tồn tại: $workspacePath"
    exit 1
}
$workspacePath = (Resolve-Path -LiteralPath $workspacePath).Path

$today = Get-Date -Format 'yyyy-MM-dd'
$reportsDir = Join-Path (Join-Path $workspacePath 'ops') 'reports'
$schedLogDir = Join-Path (Join-Path $workspacePath 'nhat-ky') 'scheduler'
New-Item -ItemType Directory -Force -Path $reportsDir | Out-Null
New-Item -ItemType Directory -Force -Path $schedLogDir | Out-Null
$schedLogFile = Join-Path $schedLogDir ("ops-{0}.log" -f $today)

function Write-SchedLog {
    param([string]$Message)
    $stamp = Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK'
    $line = ("[{0}] [{1}] [{2}] {3}" -f $stamp, $activeSlug, $Job, $Message)
    Write-Host $line
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::AppendAllText($schedLogFile, ($line.Normalize([System.Text.NormalizationForm]::FormC) + "`n"), $utf8NoBom)
}

function Write-Utf8NfcFile {
    param([string]$Path, [string]$Content)
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $norm = ($Content -replace "`r`n", "`n").Normalize([System.Text.NormalizationForm]::FormC)
    [System.IO.File]::WriteAllText($Path, $norm, $utf8NoBom)
}

function Write-AlertLogLine {
    param([string]$Message)
    $alertFile = Join-Path $reportsDir ("alerts-{0}.log" -f $today)
    $stamp = Get-Date -Format 'yyyy-MM-ddTHH:mm:ssK'
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $norm = ("[{0}] {1}`n" -f $stamp, $Message).Normalize([System.Text.NormalizationForm]::FormC)
    [System.IO.File]::AppendAllText($alertFile, $norm, $utf8NoBom)
    return $alertFile
}

function Test-DeterministicCliStep {
    param(
        [Parameter(Mandatory = $true)]
        $Res,
        [Parameter(Mandatory = $true)]
        [string]$Label,
        [Parameter(Mandatory = $true)]
        [string]$OutPath,
        [switch]$WriteAlertOnFailure
    )
    if ($Res.ExitCode -ne 0) {
        $script:ErrorCount++
        $errBrief = if (-not [string]::IsNullOrWhiteSpace($Res.Stderr)) { $Res.Stderr } else { "xem $OutPath" }
        Write-SchedLog ("{0} ERROR (exit={1}): {2}" -f $Label, $Res.ExitCode, $errBrief)
        if ($WriteAlertOnFailure) {
            [void](Write-AlertLogLine -Message ("CẢNH BÁO {0} thất bại (exit={1}) -> xem báo cáo: {2}" -f $Label, $Res.ExitCode, $OutPath))
        }
        return $false
    }
    return $true
}

$pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
$srcDir = Join-Path $EngineRoot 'src'
$script:ErrorCount = 0

function Invoke-OfficeCliDirect {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$CliArgs
    )
    $prevEap = $ErrorActionPreference
    $prevPythonPath = $env:PYTHONPATH
    $prevRoot = $env:AI_OFFICE_ROOT
    $prevHome = $env:AI_OFFICE_HOME
    try {
        Remove-ForbiddenChildEnvVars -Keys @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')
        $env:AI_OFFICE_HOME = $AiOfficeHome
        $env:AI_OFFICE_ROOT = $workspacePath
        $env:PYTHONPATH = if ($prevPythonPath) { "$srcDir$([System.IO.Path]::PathSeparator)$prevPythonPath" } else { $srcDir }
        $ErrorActionPreference = 'Continue'
        $allArgs = @()
        if ($pyInfo.Prefix.Count -gt 0) { $allArgs += $pyInfo.Prefix }
        $allArgs += @('-m', 'ai_office.cli')
        $allArgs += $CliArgs
        $output = & $pyInfo.Exe @allArgs 2>&1
        $rc = $LASTEXITCODE
        $stdoutOnly = @($output | Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] })
        $stderrOnly = @($output | Where-Object { $_ -is [System.Management.Automation.ErrorRecord] })
        return [pscustomobject]@{
            ExitCode = $rc
            Output   = (($stdoutOnly | ForEach-Object { "$_" }) -join "`n").Trim()
            Stderr   = (($stderrOnly | ForEach-Object { "$_" }) -join "`n").Trim()
        }
    } finally {
        $ErrorActionPreference = $prevEap
        if ($null -ne $prevPythonPath) { $env:PYTHONPATH = $prevPythonPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
        if ($null -ne $prevRoot) { $env:AI_OFFICE_ROOT = $prevRoot } else { Remove-Item Env:AI_OFFICE_ROOT -ErrorAction SilentlyContinue }
        if ($null -ne $prevHome) { $env:AI_OFFICE_HOME = $prevHome } else { Remove-Item Env:AI_OFFICE_HOME -ErrorAction SilentlyContinue }
    }
}

function Invoke-Lv5ScheduledAgent {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ScheduleName
    )
    $cliArgs = @('run-scheduled-agent', '--schedule', $ScheduleName, '--company', $activeSlug, '--timeout', [string]$AgentTimeoutSec)
    if ($DryRun) {
        $cliArgs += '--dry-run'
    }
    $res = Invoke-OfficeCliDirect -CliArgs $cliArgs
    $parsed = $null
    try { $parsed = $res.Output | ConvertFrom-Json } catch {}

    if ($null -ne $parsed) {
        $isSkipped = (Get-SafeProp -Obj $parsed -Name 'skipped' -Default $false) -eq $true
        $isBlocked = (Get-SafeProp -Obj $parsed -Name 'blocked' -Default $false) -eq $true
        $isOk = (Get-SafeProp -Obj $parsed -Name 'ok' -Default $false) -eq $true
        $reason = [string](Get-SafeProp -Obj $parsed -Name 'reason' -Default '')
        $logPath = [string](Get-SafeProp -Obj $parsed -Name 'log_path' -Default '')
        $errMsg = [string](Get-SafeProp -Obj $parsed -Name 'error' -Default '')

        if ($isSkipped) {
            Write-SchedLog ("schedule {0}: skipped ({1})" -f $ScheduleName, $reason)
            return
        }
        if ($isBlocked -and ($reason -in @('trust_level_below_lv5', 'role_not_active'))) {
            Write-SchedLog ("schedule {0}: gated ({1})" -f $ScheduleName, $reason)
            return
        }
        if ($isOk) {
            Write-SchedLog ("schedule {0}: OK (log={1})" -f $ScheduleName, $logPath)
            return
        }
        Write-SchedLog ("schedule {0}: ERROR (exit={1}, reason={2})" -f $ScheduleName, $res.ExitCode, $errMsg)
        $script:ErrorCount++
        return
    }

    if ($res.ExitCode -ne 0) {
        Write-SchedLog ("schedule {0}: ERROR (exit={1}, stderr={2})" -f $ScheduleName, $res.ExitCode, $res.Stderr)
        $script:ErrorCount++
    } else {
        Write-SchedLog ("schedule {0}: OK" -f $ScheduleName)
    }
}

function Invoke-Job07h {
    $res = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'doctor', '--audit-safety', '--no-neural')
    $outPath = Join-Path $reportsDir ("morning-health-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $outPath -Content ($res.Output + "`n")
    Write-SchedLog ("07h doctor --audit-safety -> {0} (exit={1})" -f $outPath, $res.ExitCode)
    [void](Test-DeterministicCliStep -Res $res -Label '07h doctor --audit-safety' -OutPath $outPath -WriteAlertOnFailure)
    Invoke-Lv5ScheduledAgent -ScheduleName 'kham-thanh-toan-07h30'
}

function Invoke-Job08h {
    $res = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'quick-cmd', 'Duyệt gì hôm nay?')
    $outPath = Join-Path $reportsDir ("pending-08h-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $outPath -Content ($res.Output + "`n")
    Write-SchedLog ("08h pending decisions -> {0} (exit={1})" -f $outPath, $res.ExitCode)
    [void](Test-DeterministicCliStep -Res $res -Label '08h pending decisions' -OutPath $outPath)
    Invoke-Lv5ScheduledAgent -ScheduleName 'quet-noi-dau-08h'
    if ((Get-Date).DayOfWeek -eq [System.DayOfWeek]::Monday) {
        Invoke-Lv5ScheduledAgent -ScheduleName 'phan-tich-doi-thu-t2'
    }
}

function Invoke-Job3h {
    $res = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'quick-cmd', 'Ai đang kẹt?')
    if ($res.ExitCode -ne 0) {
        Write-SchedLog ("3h scan-stuck ERROR (exit={0})" -f $res.ExitCode)
        $script:ErrorCount++
        return
    }
    $parsed = $null
    try { $parsed = $res.Output | ConvertFrom-Json } catch {}
    $blockedList = Get-SafeProp -Obj $parsed -Name 'blocked_tasks' -Default $null
    $blockedCount = if ($null -ne $blockedList) { @($blockedList).Count } else { 0 }
    if ($blockedCount -gt 0) {
        $alertFile = Write-AlertLogLine -Message ("CẢNH BÁO {0} TASK KẸT: {1}" -f $blockedCount, $res.Output)
        Write-SchedLog ("3h scan-stuck: CẢNH BÁO {0} task kẹt -> {1}" -f $blockedCount, $alertFile)
    } else {
        Write-SchedLog '3h scan-stuck: sạch (0 task kẹt — Silent-When-Healthy)'
    }
}

function Invoke-Job21h {
    $res = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'quick-cmd', 'Báo cáo nhanh')
    $outPath = Join-Path $reportsDir ("ceo-21h-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $outPath -Content ($res.Output + "`n")
    Write-SchedLog ("21h CEO quick report -> {0} (exit={1})" -f $outPath, $res.ExitCode)
    [void](Test-DeterministicCliStep -Res $res -Label '21h CEO quick report' -OutPath $outPath)
    Invoke-Lv5ScheduledAgent -ScheduleName 'tong-ket-21h'
}

function Invoke-Job22h {
    $res = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'quick-cmd', 'Tổng kết tuần')
    $outPath = Join-Path $reportsDir ("finance-22h-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $outPath -Content ($res.Output + "`n")
    Write-SchedLog ("22h finance & ROI summary -> {0} (exit={1})" -f $outPath, $res.ExitCode)
    [void](Test-DeterministicCliStep -Res $res -Label '22h finance & ROI summary' -OutPath $outPath)
    Invoke-Lv5ScheduledAgent -ScheduleName 'doi-soat-22h'
    if ((Get-Date).DayOfWeek -eq [System.DayOfWeek]::Sunday) {
        Invoke-Lv5ScheduledAgent -ScheduleName 'bao-cao-roi-cn'
    }
}

function Invoke-Job03h {
    $dbPath = Join-Path (Join-Path $workspacePath '.memory') 'office_brain.db'
    $backupDir = Join-Path (Join-Path $workspacePath 'luu-tru') 'backup-db'
    New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

    if (Test-Path -LiteralPath $dbPath -PathType Leaf) {
        $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
        $destDb = Join-Path $backupDir ("office_brain-{0}.db" -f $stamp)
        $pyBackup = 'import sqlite3, sys; s=sqlite3.connect(sys.argv[1], timeout=15.0); s.execute("PRAGMA wal_checkpoint(PASSIVE);"); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.commit(); d.close(); s.close(); print(sys.argv[2])' -replace '"', "'"
        $prevEap = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            $bArgs = @()
            if ($pyInfo.Prefix.Count -gt 0) { $bArgs += $pyInfo.Prefix }
            $bArgs += @('-c', $pyBackup, $dbPath, $destDb)
            $bOut = & $pyInfo.Exe @bArgs 2>&1
            if ($LASTEXITCODE -ne 0) {
                Write-SchedLog ("03h SQLite backup ERROR: {0}" -f (($bOut | Out-String).Trim()))
                $script:ErrorCount++
            } else {
                Write-SchedLog ("03h SQLite atomic backup OK -> {0}" -f $destDb)
                # Giữ lại 14 bản sao lưu gần nhất
                $oldBackups = @(Get-ChildItem -LiteralPath $backupDir -Filter 'office_brain-*.db' -File | Sort-Object LastWriteTime -Descending | Select-Object -Skip 14)
                foreach ($old in $oldBackups) {
                    Remove-Item -LiteralPath $old.FullName -Force -ErrorAction SilentlyContinue
                }
            }
        } finally {
            $ErrorActionPreference = $prevEap
        }
    } else {
        Write-SchedLog ("03h SQLite backup skipped: không thấy {0}" -f $dbPath)
    }

    $ghSyncRes = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'backup-sync')
    $ghSyncPath = Join-Path $reportsDir ("nightly-backup-sync-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $ghSyncPath -Content ($ghSyncRes.Output + "`n")
    Write-SchedLog ("03h backup-sync (GitHub & ai-learning) -> {0} (exit={1})" -f $ghSyncPath, $ghSyncRes.ExitCode)
    [void](Test-DeterministicCliStep -Res $ghSyncRes -Label '03h backup-sync' -OutPath $ghSyncPath -WriteAlertOnFailure)

    $auditRes = Invoke-OfficeCliDirect -CliArgs @('--workspace', $workspacePath, 'doctor', '--audit-safety', '--no-neural')
    $auditPath = Join-Path $reportsDir ("nightly-audit-{0}.json" -f $today)
    Write-Utf8NfcFile -Path $auditPath -Content ($auditRes.Output + "`n")
    Write-SchedLog ("03h nightly safety audit -> {0} (exit={1})" -f $auditPath, $auditRes.ExitCode)
    [void](Test-DeterministicCliStep -Res $auditRes -Label '03h nightly safety audit' -OutPath $auditPath -WriteAlertOnFailure)
}

switch ($Job) {
    '07h' { Invoke-Job07h }
    '08h' { Invoke-Job08h }
    '3h'  { Invoke-Job3h }
    '21h' { Invoke-Job21h }
    '22h' { Invoke-Job22h }
    '03h' { Invoke-Job03h }
    'all' {
        Invoke-Job07h
        Invoke-Job08h
        Invoke-Job3h
        Invoke-Job21h
        Invoke-Job22h
        Invoke-Job03h
    }
}

if ($script:ErrorCount -gt 0) {
    Write-SchedLog ("Hoàn tất mốc {0} với {1} lỗi." -f $Job, $script:ErrorCount)
    exit 1
}
exit 0
