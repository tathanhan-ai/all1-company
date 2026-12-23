<#
.SYNOPSIS
  Hàm dùng chung cho bộ vận hành Windows VPS 24/7 của VanPhongAI.

.DESCRIPTION
  Được nạp (dot-source) bởi start-office.ps1, stop-office.ps1, switch-company.ps1,
  run-scheduled-ops.ps1 và register-tasks.ps1.
  Bảo đảm thống nhất quy tắc:
    - Tách Engine vs Company Workspace (AI_OFFICE_HOME / %USERPROFILE%\.ai-office)
    - Bí mật nằm hoàn toàn ngoài thư mục công ty (<AI_OFFICE_HOME>\secrets\<slug>.env)
    - Không bao giờ in giá trị bí mật ra stdout/log và không truyền ANTHROPIC_API_KEY vào claude -p
    - Dừng tiến trình an toàn có xác minh dòng lệnh (không giết nhầm PID tái sử dụng)
#>

Set-StrictMode -Version Latest

function Initialize-AiOfficeConsole {
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    try {
        [Console]::InputEncoding = $utf8NoBom
        [Console]::OutputEncoding = $utf8NoBom
    } catch {}
    $global:OutputEncoding = $utf8NoBom
    $env:PYTHONUTF8 = '1'
    $env:PYTHONIOENCODING = 'utf-8'
}

function Get-AiOfficeHome {
    # VPS-07: Claude Desktop (MSIX) ảo hoá AppData của tiến trình con. Thư mục mới tạo trong %LOCALAPPDATA%
    # từ một đoạn chat Claude nằm ở kho riêng của app; task và dịch vụ chạy ngoài không thấy. Gốc hồ sơ người
    # dùng thì không bị ảo hoá, nên bản cài mới dùng %USERPROFILE%\.ai-office. Bản cài cũ ở AppData giữ nguyên chỗ.
    $profileDir = if ($env:USERPROFILE -and $env:USERPROFILE.Trim()) { $env:USERPROFILE.Trim() } else { [Environment]::GetFolderPath('UserProfile') }
    $cu = Join-Path $profileDir 'AppData\Local\ai-office'
    if ($env:AI_OFFICE_HOME -and $env:AI_OFFICE_HOME.Trim()) {
        $h = $env:AI_OFFICE_HOME.Trim()
        # Biến trong tiến trình có thể đã cũ: Claude Desktop mở lúc bản cài cũ ở AppData còn, rồi bộ gỡ xoá
        # thư mục và biến người dùng. Chỉ bỏ qua đúng trường hợp đó. Đường dẫn đặt có chủ ý vẫn được dùng,
        # kể cả khi thư mục chưa tạo.
        $reg = [string][Environment]::GetEnvironmentVariable('AI_OFFICE_HOME', 'User')
        $laChoCu = $false
        try { $laChoCu = [System.IO.Path]::GetFullPath($h).TrimEnd('\') -ieq [System.IO.Path]::GetFullPath($cu).TrimEnd('\') } catch {}
        # Chỗ cũ chỉ còn hiệu lực khi thật sự có bản cài ở đó. Trong app, thư mục này có thể "có" chỉ vì một
        # tiến trình mang biến cũ vừa tạo lại nó (ví dụ secrets\) trong kho ảo hoá: vẫn coi là biến cũ.
        $coCaiDat = (Test-Path -LiteralPath (Join-Path $h 'workspaces.json') -PathType Leaf) -or
            (Test-Path -LiteralPath (Join-Path $h 'venv\Scripts\python.exe') -PathType Leaf)
        if (-not ($laChoCu -and -not $coCaiDat)) {
            return $h
        }
        # Biến cũ: biến người dùng trong registry (không bị app giữ bản cũ) là giá trị đúng.
        $regSach = $reg.Trim()
        $regLaChoCu = $false
        if ($regSach) {
            try { $regLaChoCu = [System.IO.Path]::GetFullPath($regSach).TrimEnd('\') -ieq [System.IO.Path]::GetFullPath($cu).TrimEnd('\') } catch {}
            if (-not $regLaChoCu) { return $regSach }
        }
    }
    if ((Test-Path -LiteralPath (Join-Path $cu 'workspaces.json') -PathType Leaf) -or
        (Test-Path -LiteralPath (Join-Path $cu 'venv\Scripts\python.exe') -PathType Leaf)) {
        return $cu
    }
    return (Join-Path $profileDir '.ai-office')
}

function Get-AiOfficeEngineRoot {
    param(
        [string]$ScriptDir = $PSScriptRoot
    )
    $parent1 = Split-Path -Parent $ScriptDir
    $parent2 = Split-Path -Parent $parent1
    return (Resolve-Path -LiteralPath $parent2).Path
}

function Test-AiOfficeSlug {
    param(
        [string]$Slug
    )
    if ([string]::IsNullOrWhiteSpace($Slug)) {
        return $false
    }
    return ($Slug.Trim() -cmatch '^[a-z0-9][a-z0-9_-]{0,63}$')
}

function Read-AiOfficeRegistry {
    param(
        [string]$AiOfficeHome = (Get-AiOfficeHome)
    )
    $regPath = Join-Path $AiOfficeHome 'workspaces.json'
    if (-not (Test-Path -LiteralPath $regPath -PathType Leaf)) {
        return $null
    }
    $raw = Get-Content -LiteralPath $regPath -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
        return $null
    }
    return ($raw | ConvertFrom-Json)
}

function Get-SafeProp {
    param(
        $Obj,
        [Parameter(Mandatory = $true)]
        [string]$Name,
        $Default = $null
    )
    if ($null -eq $Obj) {
        return $Default
    }
    $prop = $Obj.PSObject.Properties[$Name]
    if ($null -eq $prop) {
        return $Default
    }
    return $prop.Value
}

function Get-RegistryCompanyEntry {
    param(
        [Parameter(Mandatory = $true)]
        $Registry,
        [Parameter(Mandatory = $true)]
        [string]$Slug
    )
    $companies = Get-SafeProp -Obj $Registry -Name 'companies' -Default $null
    if ($null -eq $companies) {
        return $null
    }
    return (Get-SafeProp -Obj $companies -Name $Slug -Default $null)
}

function Get-RunningSideCompanies {
    # Các công ty chạy song song với công ty chính (`active_company`): status = active và đã có cặp cổng riêng (`cong`).
    param(
        [Parameter(Mandatory = $true)]
        $Registry
    )
    $chinh = [string](Get-SafeProp -Obj $Registry -Name 'active_company' -Default '')
    $companies = Get-SafeProp -Obj $Registry -Name 'companies' -Default $null
    if ($null -eq $companies) { return @() }
    return @($companies.PSObject.Properties | Where-Object {
        $_.Name -ne $chinh -and (Test-AiOfficeSlug -Slug $_.Name) -and
        [string](Get-SafeProp -Obj $_.Value -Name 'status' -Default '') -eq 'active' -and
        $null -ne (Get-CompanyPorts -Entry $_.Value)
    } | ForEach-Object { $_.Name })
}

function Get-CompanyPorts {
    param($Entry)
    $cong = Get-SafeProp -Obj $Entry -Name 'cong' -Default $null
    $core = [int](Get-SafeProp -Obj $cong -Name 'core' -Default 0)
    $web = [int](Get-SafeProp -Obj $cong -Name 'web' -Default 0)
    if ($core -lt 1 -or $core -gt 65535 -or $web -lt 1 -or $web -gt 65535) { return $null }
    return [pscustomobject]@{ Core = $core; Web = $web }
}

function Get-OfficePidFile {
    # Công ty chính: pids.json như trước. Công ty chạy song song: pids-<slug>.json.
    param(
        [Parameter(Mandatory = $true)][string]$AiOfficeHome,
        [string]$SideCompany = ''
    )
    if ($SideCompany) { return (Join-Path $AiOfficeHome ("pids-{0}.json" -f $SideCompany)) }
    return (Join-Path $AiOfficeHome 'pids.json')
}

function Resolve-AiOfficePython {
    param(
        [Parameter(Mandatory = $true)]
        [string]$EngineRoot
    )
    $venvWin = Join-Path (Join-Path (Join-Path $EngineRoot '.venv') 'Scripts') 'python.exe'
    if (Test-Path -LiteralPath $venvWin -PathType Leaf) {
        return [pscustomobject]@{ Exe = $venvWin; Prefix = @() }
    }
    $homeVenvWin = Join-Path (Join-Path (Join-Path (Get-AiOfficeHome) 'venv') 'Scripts') 'python.exe'
    if (Test-Path -LiteralPath $homeVenvWin -PathType Leaf) {
        return [pscustomobject]@{ Exe = $homeVenvWin; Prefix = @() }
    }
    if ($env:AI_OFFICE_PYTHON -and (Test-Path -LiteralPath $env:AI_OFFICE_PYTHON -PathType Leaf)) {
        return [pscustomobject]@{ Exe = $env:AI_OFFICE_PYTHON; Prefix = @() }
    }
    if ($env:ALL1_PYTHON -and (Test-Path -LiteralPath $env:ALL1_PYTHON -PathType Leaf)) {
        return [pscustomobject]@{ Exe = $env:ALL1_PYTHON; Prefix = @() }
    }
    $pyCmd = Get-Command 'py' -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($pyCmd) {
        $prevEap = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            & $pyCmd.Source -3 -c "import sys" *> $null
            if ($LASTEXITCODE -eq 0) {
                return [pscustomobject]@{ Exe = $pyCmd.Source; Prefix = @('-3') }
            }
        } finally {
            $ErrorActionPreference = $prevEap
        }
    }
    $pythonCmd = Get-Command 'python' -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
    if ($pythonCmd) {
        return [pscustomobject]@{ Exe = $pythonCmd.Source; Prefix = @() }
    }
    throw 'Không tìm thấy trình thông dịch Python (.venv\Scripts\python.exe, AI_OFFICE_PYTHON, ALL1_PYTHON, py -3, python).'
}

function Import-AiOfficeSecretEnv {
    <#
    .SYNOPSIS
      Đọc các cặp KEY=VALUE từ <AI_OFFICE_HOME>\secrets\<slug>.env (tuyệt đối ngoài workspace).
      Không bao giờ in giá trị bí mật ra stdout/stderr.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$CompanySlug,
        [string]$AiOfficeHome = (Get-AiOfficeHome),
        [string[]]$ForbiddenKeysUpper = @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')
    )
    if (-not (Test-AiOfficeSlug -Slug $CompanySlug)) {
        throw "Slug doanh nghiệp không hợp lệ: $CompanySlug"
    }
    $secretsDir = Join-Path $AiOfficeHome 'secrets'
    $secretPath = Join-Path $secretsDir ("{0}.env" -f $CompanySlug)
    $result = @{}
    if (-not (Test-Path -LiteralPath $secretPath -PathType Leaf)) {
        return $result
    }

    $resolvedSecretsDir = (Resolve-Path -LiteralPath $secretsDir).Path.TrimEnd('\') + '\'
    $resolvedSecretFile = (Resolve-Path -LiteralPath $secretPath).Path
    if (-not $resolvedSecretFile.StartsWith($resolvedSecretsDir, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Đường dẫn tệp bí mật vượt khỏi thư mục secrets: $resolvedSecretFile"
    }

    $forbiddenSet = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($fk in $ForbiddenKeysUpper) {
        [void]$forbiddenSet.Add($fk)
    }

    $lines = Get-Content -LiteralPath $resolvedSecretFile -Encoding UTF8
    foreach ($rawLine in $lines) {
        if ($null -eq $rawLine) { continue }
        $line = $rawLine.Trim()
        if ([string]::IsNullOrWhiteSpace($line) -or $line.StartsWith('#')) {
            continue
        }
        if ($line.StartsWith('export ')) {
            $line = $line.Substring(7).Trim()
        }
        $eqIdx = $line.IndexOf('=')
        if ($eqIdx -le 0) {
            continue
        }
        $key = $line.Substring(0, $eqIdx).Trim()
        if ($key -cnotmatch '^[A-Za-z_][A-Za-z0-9_]*$') {
            continue
        }
        if ($forbiddenSet.Contains($key)) {
            continue
        }
        $val = $line.Substring($eqIdx + 1).Trim()
        if ($val.Length -ge 2) {
            $first = $val[0]
            $last = $val[$val.Length - 1]
            if ($first -eq '"' -and $last -eq '"') {
                $inner = $val.Substring(1, $val.Length - 2)
                $val = [regex]::Replace($inner, '\\(["\\nr])', {
                    param($m)
                    $ch = $m.Groups[1].Value
                    if ($ch -eq 'n') { return "`n" }
                    if ($ch -eq 'r') { return "`r" }
                    return $ch
                })
            } elseif ($first -eq "'" -and $last -eq "'") {
                $val = $val.Substring(1, $val.Length - 2)
            }
        }
        $result[$key] = $val
    }
    return $result
}

function Remove-ForbiddenChildEnvVars {
    param(
        [string[]]$Keys = @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')
    )
    $targetUpper = New-Object 'System.Collections.Generic.HashSet[string]' ([System.StringComparer]::OrdinalIgnoreCase)
    foreach ($k in $Keys) {
        [void]$targetUpper.Add($k)
    }
    foreach ($item in @(Get-ChildItem Env:)) {
        if ($targetUpper.Contains($item.Name)) {
            Remove-Item -LiteralPath ("Env:{0}" -f $item.Name) -ErrorAction SilentlyContinue
        }
    }
}

function Write-JsonAtomicUtf8 {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,
        [Parameter(Mandatory = $true)]
        $Data,
        [int]$Depth = 6
    )
    $parent = Split-Path -Parent $Path
    if ($parent -and -not (Test-Path -LiteralPath $parent -PathType Container)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $jsonText = ($Data | ConvertTo-Json -Depth $Depth)
    $normalized = ($jsonText -replace "`r`n", "`n").Normalize([System.Text.NormalizationForm]::FormC) + "`n"
    $tmpPath = "{0}.{1}.tmp" -f $Path, $PID
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($tmpPath, $normalized, $utf8NoBom)
    Move-Item -LiteralPath $tmpPath -Destination $Path -Force
}

function Invoke-LogRotation {
    param(
        [Parameter(Mandatory = $true)]
        [string]$LogPath,
        [int64]$MaxBytes = 5242880
    )
    if (-not (Test-Path -LiteralPath $LogPath -PathType Leaf)) {
        return
    }
    $item = Get-Item -LiteralPath $LogPath -ErrorAction SilentlyContinue
    if ($null -eq $item -or $item.Length -lt $MaxBytes) {
        return
    }
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $archived = "{0}.{1}.bak" -f $LogPath, $stamp
    try {
        Move-Item -LiteralPath $LogPath -Destination $archived -Force
    } catch {}
}

function Test-LoopbackOverview {
    param(
        [string]$BindHost = '127.0.0.1',
        [int]$CorePort = 8080,
        [int]$TimeoutSec = 5
    )
    $probeHost = if ($BindHost -eq '0.0.0.0' -or $BindHost -eq '::' -or [string]::IsNullOrWhiteSpace($BindHost)) { '127.0.0.1' } else { $BindHost }
    $uri = "http://{0}:{1}/api/overview" -f $probeHost, $CorePort
    try {
        $resp = Invoke-RestMethod -Uri $uri -Method Get -TimeoutSec $TimeoutSec -ErrorAction Stop
        if ($null -ne $resp -and (Get-SafeProp -Obj $resp -Name 'ok' -Default $false) -eq $true) {
            return $resp
        }
    } catch {
        return $null
    }
    return $null
}

# VPS-06: :3100 chạy AI_OFFICE_STRICT_AUTH=1, lần mở đầu cần `?token=<standalone-token>` để nhận cookie
# pa_session. Token do Pixel Office ghi ở %USERPROFILE%\.pixel-agents\standalone-token khi khởi động.
function Hide-TokenInLogs {
    <#
    .SYNOPSIS
      Thay mọi `token=<giá trị>` trong các tệp nhật ký (*.log*) của thư mục bằng `token=<ẩn>`.
      Giá trị chạy đến `&`, khoảng trắng, `"`, `'` hoặc hết dòng. Không bao giờ in giá trị ra.
      Đọc/ghi UTF-8 không BOM; tệp không đổi thì không ghi lại.
      Tệp đã xoay vòng (*.bak) không ai ghi thêm nữa: làm sạch một lần, ghi tên và cỡ vào da-lam-sach.txt rồi bỏ qua. Đọc lại
      hết mỗi lần bật thì nhật ký vài trăm MB làm web lên rất chậm khi máy bận (22/12/2026: 12 phút).
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$Folder
    )
    if (-not (Test-Path -LiteralPath $Folder -PathType Container)) {
        return
    }
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $hidden = 'token=<ẩn>'
    $pattern = 'token=(?!<ẩn>)[^&\s"'']+'
    $soDaSach = Join-Path $Folder 'da-lam-sach.txt'
    $daSach = @{}
    try { foreach ($d in [System.IO.File]::ReadAllLines($soDaSach)) { $daSach[$d] = $true } } catch {}
    $conLai = New-Object System.Collections.Generic.List[string]
    $files = Get-ChildItem -LiteralPath $Folder -File -Filter '*.log*' -ErrorAction SilentlyContinue
    foreach ($f in $files) {
        $laBak = $f.Name.EndsWith('.bak', [System.StringComparison]::OrdinalIgnoreCase)
        $khoa = '{0}|{1}' -f $f.Name, $f.Length
        if ($laBak -and $daSach.ContainsKey($khoa)) {
            $conLai.Add($khoa)
            continue
        }
        try {
            $text = [System.IO.File]::ReadAllText($f.FullName, $utf8NoBom)
            if ([regex]::IsMatch($text, $pattern)) {
                [System.IO.File]::WriteAllText($f.FullName, [regex]::Replace($text, $pattern, $hidden), $utf8NoBom)
            }
            if ($laBak) { $conLai.Add(('{0}|{1}' -f $f.Name, (Get-Item -LiteralPath $f.FullName).Length)) }
        } catch {
            Write-Host ("[start] CẢNH BÁO: không làm sạch được mã trong {0}." -f $f.Name)
        }
    }
    if ($conLai.Count -gt 0) {
        try { [System.IO.File]::WriteAllLines($soDaSach, $conLai, $utf8NoBom) } catch {}
    }
}

# Tác vụ hẹn giờ của Windows mặc định ở mức 7: CPU và đĩa đều ưu tiên thấp, tiến trình con thừa hưởng. Web, bot Telegram và
# truy cập từ xa là thứ chủ đang chờ trả lời, nên chạy ở mức 5 (bình thường).
$script:DichVuUuTien = @('AI-Office-Startup', 'AI-Office-Telegram', 'AI-Office-TuXa')

function Set-UuTienDichVu {
    param([string[]]$Ten = $script:DichVuUuTien)
    foreach ($t in $Ten) {
        try {
            $viec = Get-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue
            if ($null -eq $viec -or $viec.Settings.Priority -le 6) { continue }
            $viec.Settings.Priority = 5
            Set-ScheduledTask -TaskName $viec.TaskName -TaskPath $viec.TaskPath -Settings $viec.Settings -ErrorAction Stop | Out-Null
            Write-Output $t
        } catch {}
    }
}

function Get-PixelOfficeLocalUrl {
    param(
        [int]$Port = 3100,
        [int]$WaitSeconds = 0
    )
    $baseUrl = "http://127.0.0.1:{0}" -f $Port
    $profileDir = if (-not [string]::IsNullOrWhiteSpace($env:USERPROFILE)) { $env:USERPROFILE } else { [Environment]::GetFolderPath('UserProfile') }
    $tokenFile = Join-Path (Join-Path $profileDir '.pixel-agents') 'standalone-token'
    $deadline = (Get-Date).AddSeconds([Math]::Max(0, $WaitSeconds))
    do {
        if (Test-Path -LiteralPath $tokenFile -PathType Leaf) {
            try {
                $tok = ([System.IO.File]::ReadAllText($tokenFile)).Trim()
                if ($tok -match '^[A-Za-z0-9-]{16,128}$') {
                    return ("{0}/?token={1}" -f $baseUrl, [uri]::EscapeDataString($tok))
                }
            } catch {}
        }
        if ((Get-Date) -ge $deadline) { break }
        Start-Sleep -Milliseconds 500
    } while ($true)
    return $baseUrl
}

function Get-PixelOfficeShownUrl {
    <#
    .SYNOPSIS
      Địa chỉ Văn phòng để IN RA. Chỉ khi đầu ra là màn hình thật mới kèm `?token=`; đầu ra bị chuyển hướng
      (cap-nhat.ps1 ghi vào tệp nhật ký, Task Scheduler...) thì chỉ trả địa chỉ trần.
    #>
    param(
        [int]$Port = 3100,
        [int]$WaitSeconds = 0,
        [Nullable[bool]]$OutputRedirected = $null
    )
    $redirected = if ($null -ne $OutputRedirected) { [bool]$OutputRedirected } else { [Console]::IsOutputRedirected }
    if ($redirected) {
        return ("http://127.0.0.1:{0}" -f $Port)
    }
    return (Get-PixelOfficeLocalUrl -Port $Port -WaitSeconds $WaitSeconds)
}

function Start-DetachedOfficeProcess {
    <#
    .SYNOPSIS
      Khởi chạy tiến trình nền tách biệt hoàn toàn khỏi pipe stdout/stderr của phiên cha.
      Tránh lỗi kế thừa handle của .NET Process.Start khiến Task Scheduler hoặc
      subprocess.run(capture_output=True) bị treo chờ EOF vô hạn.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [string]$PythonExe,
        [string[]]$PythonPrefix = @(),
        [Parameter(Mandatory = $true)]
        [string]$FilePath,
        [string[]]$ArgumentList = @(),
        [Parameter(Mandatory = $true)]
        [string]$WorkingDirectory,
        [Parameter(Mandatory = $true)]
        [string]$StdoutPath,
        [Parameter(Mandatory = $true)]
        [string]$StderrPath
    )

    foreach ($logFile in $StdoutPath, $StderrPath) {
        $logParent = Split-Path -Parent $logFile
        if ($logParent -and -not (Test-Path -LiteralPath $logParent -PathType Container)) {
            New-Item -ItemType Directory -Force -Path $logParent | Out-Null
        }
    }

    # Không dùng dấu ngoặc kép (") trong mã Python -c và đóng gói {cwd, out_log, err_log, cmd}
    # thành 1 tham số Base64-JSON ASCII duy nhất để PowerShell 5.1 không bao giờ tách nhầm dấu cách,
    # dấu ngoặc kép, dấu "\" cuối đường dẫn (D:\) hoặc ký tự tiếng Việt.
    # Dùng CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP (bỏ DETACHED_PROCESS vì xung đột với CREATE_NO_WINDOW).
    $cmdList = New-Object 'System.Collections.Generic.List[string]'
    [void]$cmdList.Add($FilePath)
    foreach ($arg in $ArgumentList) {
        [void]$cmdList.Add([string]$arg)
    }
    $payloadObj = [pscustomobject]@{
        cwd     = $WorkingDirectory
        out_log = $StdoutPath
        err_log = $StderrPath
        cmd     = [string[]]$cmdList.ToArray()
    }
    $payloadJson = ($payloadObj | ConvertTo-Json -Depth 4 -Compress).Normalize([System.Text.NormalizationForm]::FormC)
    $payloadB64 = [Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes($payloadJson))

    $pySpawner = "import base64, json, subprocess, sys; cfg = json.loads(base64.b64decode(sys.argv[1]).decode('utf-8')); cmd = cfg['cmd'] if isinstance(cfg['cmd'], list) else [cfg['cmd']]; fl = getattr(subprocess, 'CREATE_NO_WINDOW', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0); out_f = open(cfg['out_log'], 'ab'); err_f = open(cfg['err_log'], 'ab'); p = subprocess.Popen(cmd, cwd=cfg['cwd'], stdin=subprocess.DEVNULL, stdout=out_f, stderr=err_f, close_fds=True, creationflags=fl); out_f.close(); err_f.close(); print(p.pid)"

    $launcherArgs = New-Object 'System.Collections.Generic.List[string]'
    foreach ($pref in $PythonPrefix) {
        if (-not [string]::IsNullOrEmpty($pref)) {
            [void]$launcherArgs.Add($pref)
        }
    }
    [void]$launcherArgs.Add('-c')
    [void]$launcherArgs.Add($pySpawner)
    [void]$launcherArgs.Add($payloadB64)
    $argArray = $launcherArgs.ToArray()

    $prevEap = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        $rawOut = & $PythonExe @argArray 2>&1
        $rc = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $prevEap
    }

    $stdoutLines = @(
        $rawOut |
            Where-Object { $_ -isnot [System.Management.Automation.ErrorRecord] } |
            ForEach-Object { "$_".Trim() } |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    )
    $stderrLines = @(
        $rawOut |
            Where-Object { $_ -is [System.Management.Automation.ErrorRecord] } |
            ForEach-Object { "$_".Trim() } |
            Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    )

    if ($rc -ne 0) {
        $errDetail = ($stderrLines -join '; ')
        if ([string]::IsNullOrWhiteSpace($errDetail)) {
            $errDetail = ($stdoutLines -join '; ')
        }
        throw ("Không thể khởi chạy tiến trình nền '{0}' (mã {1}): {2}" -f $FilePath, $rc, $errDetail)
    }

    $pidText = if ($stdoutLines.Count -gt 0) { $stdoutLines[$stdoutLines.Count - 1] } else { '' }
    $parsedPid = 0
    if (-not [int]::TryParse($pidText, [ref]$parsedPid) -or $parsedPid -le 0) {
        throw ("Tiến trình khởi chạy '{0}' không trả về PID hợp lệ (đầu ra: '{1}')." -f $FilePath, $pidText)
    }
    return $parsedPid
}

function Stop-VerifiedOfficeProcess {
    <#
    .SYNOPSIS
      Chỉ dừng tiến trình nếu PID còn tồn tại, tên tệp thực thi đúng (python/node)
      VÀ CommandLine khớp mẫu kỳ vọng (chống giết nhầm PID tái sử dụng).
      Sau khi xác minh hợp lệ, thu gom toàn bộ cây tiến trình con (ví dụ:
      .venv\Scripts\python.exe -> Python312\python.exe) và dừng sạch toàn cây.
    #>
    param(
        [Parameter(Mandatory = $true)]
        [int]$TargetPid,
        [Parameter(Mandatory = $true)]
        [string[]]$ExpectedPatterns,
        [string[]]$ExpectedProcessNames = @(),
        [string]$Label = 'service',
        [int]$WaitSec = 10
    )
    if ($TargetPid -le 0) {
        return $false
    }
    $procInfo = $null
    try {
        $procInfo = Get-CimInstance -ClassName Win32_Process -Filter ("ProcessId = {0}" -f $TargetPid) -ErrorAction SilentlyContinue
    } catch {
        $procInfo = $null
    }
    if ($null -eq $procInfo) {
        return $false
    }

    if ($ExpectedProcessNames.Count -gt 0) {
        $procName = [string]$procInfo.Name
        $nameMatched = $false
        foreach ($expectedName in $ExpectedProcessNames) {
            if ($procName -ieq $expectedName) {
                $nameMatched = $true
                break
            }
        }
        if (-not $nameMatched) {
            Write-Host ("[stop] CẢNH BÁO: PID {0} ({1}) là tiến trình '{2}', không khớp dịch vụ AI Office; từ chối dừng." -f $TargetPid, $Label, $procName)
            return $false
        }
    }

    $cmdLine = [string]$procInfo.CommandLine
    if ([string]::IsNullOrWhiteSpace($cmdLine)) {
        Write-Host ("[stop] Bỏ qua PID {0} ({1}): không đọc được dòng lệnh để xác minh an toàn." -f $TargetPid, $Label)
        return $false
    }

    $matched = $false
    foreach ($pat in $ExpectedPatterns) {
        if ($cmdLine -match $pat) {
            $matched = $true
            break
        }
    }
    if (-not $matched) {
        Write-Host ("[stop] CẢNH BÁO: PID {0} ({1}) không khớp dịch vụ AI Office (PID đã tái sử dụng), từ chối dừng." -f $TargetPid, $Label)
        return $false
    }

    # Thu gom đệ quy toàn bộ tiến trình con của $TargetPid đã xác minh
    # Kiểm tra CreationDate >= parent CreationDate để chống giết nhầm tiến trình cũ khi Windows tái sử dụng ParentProcessId.
    $descendants = New-Object 'System.Collections.Generic.List[int]'
    $parentCreation = $procInfo.CreationDate
    if ($null -ne $parentCreation) {
        try {
            $allProcs = @(Get-CimInstance -ClassName Win32_Process -Property ProcessId, ParentProcessId, CreationDate -ErrorAction SilentlyContinue | Where-Object { $null -ne $_ })
            $childrenByParent = @{}
            foreach ($p in $allProcs) {
                if ($null -eq $p.ProcessId -or $null -eq $p.ParentProcessId -or $null -eq $p.CreationDate) { continue }
                $cpid = [int]$p.ProcessId
                $ppid = [int]$p.ParentProcessId
                if (-not $childrenByParent.ContainsKey($ppid)) {
                    $childrenByParent[$ppid] = New-Object 'System.Collections.Generic.List[object]'
                }
                [void]$childrenByParent[$ppid].Add($p)
            }
            $visited = New-Object 'System.Collections.Generic.HashSet[int]'
            [void]$visited.Add($TargetPid)
            $queue = New-Object 'System.Collections.Generic.Queue[object]'
            $queue.Enqueue([pscustomobject]@{ Pid = $TargetPid; CreationDate = $parentCreation })
            while ($queue.Count -gt 0) {
                $curr = $queue.Dequeue()
                $currPid = [int]$curr.Pid
                $currCreation = $curr.CreationDate
                if ($childrenByParent.ContainsKey($currPid)) {
                    foreach ($c in $childrenByParent[$currPid]) {
                        $childId = [int]$c.ProcessId
                        if ($childId -gt 0 -and $childId -ne $PID -and $null -ne $c.CreationDate -and $c.CreationDate -ge $parentCreation -and $c.CreationDate -ge $currCreation) {
                            if ($visited.Add($childId)) {
                                [void]$descendants.Add($childId)
                                $queue.Enqueue([pscustomobject]@{ Pid = $childId; CreationDate = $c.CreationDate })
                            }
                        }
                    }
                }
            }
        } catch {}
    }

    $stopOrder = New-Object 'System.Collections.Generic.List[int]'
    for ($i = $descendants.Count - 1; $i -ge 0; $i--) {
        [void]$stopOrder.Add($descendants[$i])
    }
    [void]$stopOrder.Add($TargetPid)

    if ($descendants.Count -gt 0) {
        Write-Host ("[stop] Đang dừng {0} (PID {1}, cùng {2} tiến trình con: {3})..." -f $Label, $TargetPid, $descendants.Count, ($descendants -join ', '))
    } else {
        Write-Host ("[stop] Đang dừng {0} (PID {1})..." -f $Label, $TargetPid)
    }

    foreach ($pidToStop in $stopOrder) {
        try {
            Stop-Process -Id $pidToStop -ErrorAction SilentlyContinue
        } catch {}
    }

    $deadline = (Get-Date).AddSeconds($WaitSec)
    while ((Get-Date) -lt $deadline) {
        $anyAlive = $false
        foreach ($pidToCheck in $stopOrder) {
            if ($null -ne (Get-Process -Id $pidToCheck -ErrorAction SilentlyContinue)) {
                $anyAlive = $true
                break
            }
        }
        if (-not $anyAlive) {
            return $true
        }
        Start-Sleep -Milliseconds 250
    }

    foreach ($pidToForce in $stopOrder) {
        try {
            if ($null -ne (Get-Process -Id $pidToForce -ErrorAction SilentlyContinue)) {
                Stop-Process -Id $pidToForce -Force -ErrorAction SilentlyContinue
            }
        } catch {}
    }
    Start-Sleep -Milliseconds 300
    return $true
}
