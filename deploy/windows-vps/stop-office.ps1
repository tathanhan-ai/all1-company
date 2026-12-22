<#
.SYNOPSIS
  Dừng sạch dịch vụ nền VanPhongAI (:3100 Pixel Office trước, :8080 Python Core sau).

.DESCRIPTION
  Đọc PID đã lưu tại `<AI_OFFICE_HOME>\pids.json`, chờ `worker.lock` của công ty đang hoạt động
  nếu có tác vụ nền đang chạy, xác minh dòng lệnh tiến trình trước khi dừng (tuyệt đối không giết
  nhầm PID bị hệ điều hành tái sử dụng), có bước quét dự phòng an toàn theo mẫu lệnh cổng
  `:3100`/`:8080`, dọn tệp `pids.json` cũ và chạy `PRAGMA wal_checkpoint(TRUNCATE);` trên
  `.memory\office_brain.db` của công ty đang hoạt động.

  Không truyền -Company: dừng mọi công ty trên máy (các công ty chạy song song trước, công ty chính sau).
  `-Company <slug>`: chỉ dừng công ty đó.
#>
[CmdletBinding()]
param(
    [string]$Company = '',
    [int]$CorePort = 8080,
    [int]$PixelPort = 3100,
    [int]$WaitSec = 10,
    [int]$LockWaitSec = 15
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$sideCompany = ''
$chinhSlug = ''
try { $chinhSlug = [string](Get-SafeProp -Obj (Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome) -Name 'active_company' -Default '') } catch {}
if ([string]::IsNullOrWhiteSpace($Company)) {
    foreach ($tep in @(Get-ChildItem -LiteralPath $AiOfficeHome -Filter 'pids-*.json' -File -ErrorAction SilentlyContinue)) {
        $slug = $tep.BaseName.Substring(5)
        if (Test-AiOfficeSlug -Slug $slug) { & $PSCommandPath -Company $slug -WaitSec $WaitSec -LockWaitSec $LockWaitSec }
    }
} elseif ($Company.Trim() -ne $chinhSlug) {
    $sideCompany = $Company.Trim()
    if (-not (Test-AiOfficeSlug -Slug $sideCompany)) {
        Write-Error "Slug công ty không hợp lệ: $sideCompany"
        exit 1
    }
}
$pidFile = Get-OfficePidFile -AiOfficeHome $AiOfficeHome -SideCompany $sideCompany
if ($sideCompany) {
    # Cổng của công ty song song lấy từ tệp PID của nó, không có thì từ sổ máy; không bao giờ rơi về cổng công ty chính.
    $sidePorts = $null
    try {
        $cu = Get-Content -LiteralPath $pidFile -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
        $sidePorts = Get-CompanyPorts -Entry ([pscustomobject]@{ cong = [pscustomobject]@{ core = $cu.core.port; web = $(if ($cu.pixel) { $cu.pixel.port } else { 0 }) } })
    } catch {}
    if ($null -eq $sidePorts) {
        $sidePorts = Get-CompanyPorts -Entry (Get-RegistryCompanyEntry -Registry (Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome) -Slug $sideCompany)
    }
    if ($null -eq $sidePorts) {
        Write-Host "[stop] Công ty '$sideCompany' không có cổng riêng nào đang ghi: không có gì để dừng."
        exit 0
    }
    if (-not $PSBoundParameters.ContainsKey('CorePort')) { $CorePort = $sidePorts.Core }
    if (-not $PSBoundParameters.ContainsKey('PixelPort')) { $PixelPort = $sidePorts.Web }
}

# 0. Tra cứu thư mục công ty đang hoạt động & chờ worker.lock (nếu đang chạy tác vụ headless)
$activeWsPath = $null
try {
    $reg = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
    if ($null -ne $reg) {
        $activeSlug = $(if ($sideCompany) { $sideCompany } else { [string](Get-SafeProp -Obj $reg -Name 'active_company' -Default '') })
        if (-not [string]::IsNullOrWhiteSpace($activeSlug)) {
            $entry = Get-RegistryCompanyEntry -Registry $reg -Slug $activeSlug.Trim()
            $wsRaw = [string](Get-SafeProp -Obj $entry -Name 'workspace_path' -Default '')
            if (-not [string]::IsNullOrWhiteSpace($wsRaw)) {
                $activeWsPath = $wsRaw.Trim()
            }
        }
    }
} catch {
    Write-Host ("[stop] Cảnh báo: không đọc được danh bạ workspaces.json ({0}); tiếp tục dừng dịch vụ." -f $_.Exception.Message)
}

if ($activeWsPath) {
    $lockPath = Join-Path (Join-Path (Join-Path $activeWsPath '.claude') 'state') 'worker.lock'
    if (Test-Path -LiteralPath $lockPath -PathType Leaf) {
        $waitBudget = [Math]::Max(0, $LockWaitSec)
        Write-Host ("[stop] Phát hiện worker.lock tại '{0}' — chờ tối đa {1}s để tác vụ nền hoàn tất..." -f $lockPath, $waitBudget)
        $lockDeadline = (Get-Date).AddSeconds($waitBudget)
        while ((Test-Path -LiteralPath $lockPath -PathType Leaf) -and ((Get-Date) -lt $lockDeadline)) {
            Start-Sleep -Milliseconds 500
        }
        if (Test-Path -LiteralPath $lockPath -PathType Leaf) {
            Write-Host ("[stop] Cảnh báo: worker.lock vẫn còn sau {0}s; tiếp tục dừng dịch vụ an toàn." -f $waitBudget)
        } else {
            Write-Host '[stop] worker.lock đã được giải phóng sạch.'
        }
    }
}

$pixelPatterns = @('pixel-office[\\/]+dist[\\/]+cli\.js')
$corePatterns = @('ai_office\.cli.+serve')
$pixelProcNames = @('node.exe')
$coreProcNames = @('python.exe', 'pythonw.exe', 'py.exe')

$stoppedAny = $false
$savedCorePid = 0
$savedPixelPid = 0

if (Test-Path -LiteralPath $pidFile -PathType Leaf) {
    try {
        $pidData = Get-Content -LiteralPath $pidFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $pxObj = Get-SafeProp -Obj $pidData -Name 'pixel' -Default $null
        $coObj = Get-SafeProp -Obj $pidData -Name 'core' -Default $null
        $pxPidVal = Get-SafeProp -Obj $pxObj -Name 'pid' -Default 0
        $coPidVal = Get-SafeProp -Obj $coObj -Name 'pid' -Default 0
        if ($pxPidVal) { $savedPixelPid = [int]$pxPidVal }
        if ($coPidVal) { $savedCorePid = [int]$coPidVal }
    } catch {
        Write-Host "[stop] Cảnh báo: không đọc được $pidFile ($($_.Exception.Message)); chuyển sang quét dự phòng."
    }
}

# 1. Dừng Pixel Office (:3100) trước
if ($savedPixelPid -gt 0) {
    if (Stop-VerifiedOfficeProcess -TargetPid $savedPixelPid -ExpectedPatterns $pixelPatterns -ExpectedProcessNames $pixelProcNames -Label "pixel-office (:$PixelPort)" -WaitSec $WaitSec) {
        $stoppedAny = $true
    }
}

# 2. Dừng Python Core (:8080) sau
if ($savedCorePid -gt 0) {
    if (Stop-VerifiedOfficeProcess -TargetPid $savedCorePid -ExpectedPatterns $corePatterns -ExpectedProcessNames $coreProcNames -Label "ai-office-core (:$CorePort)" -WaitSec $WaitSec) {
        $stoppedAny = $true
    }
}

# 3. Quét dự phòng an toàn theo tên tiến trình (node.exe / python.exe) + mẫu dòng lệnh đúng cổng
try {
    $candidates = @(Get-CimInstance -ClassName Win32_Process -ErrorAction SilentlyContinue | Where-Object {
        $_.CommandLine -and (
            ($_.Name -ieq 'node.exe' -and $_.CommandLine -match "pixel-office[\\/]+dist[\\/]+cli\.js" -and $_.CommandLine -match ("--port\s+{0}(\s|$)" -f $PixelPort)) -or
            (($_.Name -ieq 'python.exe' -or $_.Name -ieq 'pythonw.exe' -or $_.Name -ieq 'py.exe') -and $_.CommandLine -match "ai_office\.cli" -and $_.CommandLine -match "\bserve\b" -and $_.CommandLine -match ("--port\s+{0}(\s|$)" -f $CorePort))
        )
    })
    foreach ($cand in $candidates) {
        $cid = [int]$cand.ProcessId
        if ($cid -eq $PID) { continue }
        $isPixel = ($cand.Name -ieq 'node.exe')
        $pats = if ($isPixel) { $pixelPatterns } else { $corePatterns }
        $names = if ($isPixel) { $pixelProcNames } else { $coreProcNames }
        $lbl = if ($isPixel) { "pixel-office (:$PixelPort, fallback)" } else { "ai-office-core (:$CorePort, fallback)" }
        if (Stop-VerifiedOfficeProcess -TargetPid $cid -ExpectedPatterns $pats -ExpectedProcessNames $names -Label $lbl -WaitSec $WaitSec) {
            $stoppedAny = $true
        }
    }
} catch {}

# 4. Xóa tệp pids.json cũ
if (Test-Path -LiteralPath $pidFile -PathType Leaf) {
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
}

# 5. Checkpoint SQLite WAL (TRUNCATE) cho công ty đang hoạt động sau khi :3100/:8080 đã dừng
if ($activeWsPath) {
    $dbPath = Join-Path (Join-Path $activeWsPath '.memory') 'office_brain.db'
    if (Test-Path -LiteralPath $dbPath -PathType Leaf) {
        try {
            $pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
            $walArgs = New-Object 'System.Collections.Generic.List[string]'
            foreach ($pref in $pyInfo.Prefix) {
                if (-not [string]::IsNullOrEmpty($pref)) {
                    [void]$walArgs.Add($pref)
                }
            }
            [void]$walArgs.Add('-c')
            [void]$walArgs.Add("import sqlite3, sys; c = sqlite3.connect(sys.argv[1], timeout=10.0); r = c.execute('PRAGMA wal_checkpoint(TRUNCATE);').fetchone(); c.commit(); c.close(); print(r)")
            [void]$walArgs.Add($dbPath)
            $walArgArr = $walArgs.ToArray()
            $prevEap = $ErrorActionPreference
            try {
                $ErrorActionPreference = 'Continue'
                $walOut = & $pyInfo.Exe @walArgArr 2>&1
                $walRc = $LASTEXITCODE
            } finally {
                $ErrorActionPreference = $prevEap
            }
            if ($walRc -eq 0) {
                Write-Host ("[stop] Đã checkpoint SQLite WAL (TRUNCATE) sạch cho '{0}'." -f $dbPath)
            } else {
                Write-Host ("[stop] Cảnh báo: SQLite WAL checkpoint trả mã {0} ({1})." -f $walRc, (($walOut | Out-String).Trim()))
            }
        } catch {
            Write-Host ("[stop] Cảnh báo: không thể checkpoint SQLite WAL ({0})." -f $_.Exception.Message)
        }
    }
}

if ($stoppedAny) {
    Write-Host '[stop] Đã dừng sạch dịch vụ nền VanPhongAI và dọn pids.json.'
} else {
    Write-Host '[stop] Không có dịch vụ nền VanPhongAI nào đang chạy.'
}
exit 0
