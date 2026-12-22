<#
.SYNOPSIS
  Khởi chạy dịch vụ nền singleton của VanPhongAI trên Windows VPS:
    - Python FastAPI Core (127.0.0.1:8080, `ai-office serve`)
    - Pixel Office 2D/3D (127.0.0.1:3100, `node pixel-office/dist/cli.js`)

.DESCRIPTION
  Đọc `active_company` từ `<AI_OFFICE_HOME>\workspaces.json` (mặc định `%USERPROFILE%\.ai-office`; bản cài cũ: `%LOCALAPPDATA%\ai-office`),
  nạp bí mật riêng của công ty từ `<AI_OFFICE_HOME>\secrets\<slug>.env` vào tiến trình `:8080`
  (tuyệt đối không đọc `.env` trong workspace, không in giá trị bí mật ra log/stdout, không truyền
  `ANTHROPIC_API_KEY`), ghi PID vào `<AI_OFFICE_HOME>\pids.json` và kiểm chứng
  `http://127.0.0.1:8080/api/overview`.

  Nhiều công ty trên một máy: công ty chính (`active_company`) giữ :8080 và :3100, web của nó kiêm cửa vào chung. Công ty
  khác có `status: active` chạy song song ở cặp cổng riêng ghi trong `companies.<slug>.cong` (tệp `pids-<slug>.json`).
  Không truyền -Company: bật công ty chính rồi bật các công ty song song đang tắt. `-Company <slug>` của công ty song
  song: chỉ bật công ty đó, không đụng công ty khác. Tệp `state\can-bat.json` do trang web ghi: chỉ bật các công ty ghi
  trong đó khi công ty chính vẫn khoẻ.
#>
[CmdletBinding()]
param(
    [string]$Company = '',
    [int]$CorePort = 8080,
    [int]$PixelPort = 3100,
    [string]$BindHost = '127.0.0.1',
    [int]$HealthTimeoutSec = 30,
    [switch]$SkipPixel,
    # Công ty song song đang chạy khoẻ thì mặc định để yên; có cờ này thì dừng rồi bật lại.
    [switch]$Restart
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$Registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome

if ($null -eq $Registry) {
    Write-Error "Không tìm thấy sổ đăng ký doanh nghiệp tại $(Join-Path $AiOfficeHome 'workspaces.json'). Hãy chạy ai-office init-company trước."
    exit 1
}

$activeSlug = [string](Get-SafeProp -Obj $Registry -Name 'active_company' -Default '')
$sideCompany = ''

# Trang web vừa nhờ bật thêm công ty (`nhieu_cong_ty.nho_bat`): công ty chính còn khoẻ thì chỉ bật các công ty đó.
$canBatFile = Join-Path (Join-Path $AiOfficeHome 'state') 'can-bat.json'
if ([string]::IsNullOrWhiteSpace($Company) -and (Test-Path -LiteralPath $canBatFile -PathType Leaf)) {
    $canBat = @()
    try {
        $canBat = @((Get-Content -LiteralPath $canBatFile -Raw -Encoding UTF8 | ConvertFrom-Json).cong_ty | Where-Object { Test-AiOfficeSlug -Slug ([string]$_) })
    } catch {}
    Remove-Item -LiteralPath $canBatFile -Force -ErrorAction SilentlyContinue
    if ($canBat.Count -gt 0 -and $null -ne (Test-LoopbackOverview -BindHost $BindHost -CorePort $CorePort -TimeoutSec 5)) {
        $rcCanBat = 0
        foreach ($slug in $canBat) {
            if ($slug -eq $activeSlug) { continue }
            try {
                & $PSCommandPath -Company $slug -BindHost $BindHost -HealthTimeoutSec $HealthTimeoutSec
                if ($LASTEXITCODE -ne 0) { $rcCanBat = $LASTEXITCODE }
            } catch {
                Write-Host ("[start] CẢNH BÁO: công ty '{0}' chưa bật được: {1}" -f $slug, $_.Exception.Message)
                $rcCanBat = 1
            }
        }
        exit $rcCanBat
    }
}

if (-not [string]::IsNullOrWhiteSpace($Company)) {
    $requestedSlug = $Company.Trim()
    if (-not (Test-AiOfficeSlug -Slug $requestedSlug)) {
        Write-Error "Slug công ty không hợp lệ: $requestedSlug"
        exit 1
    }
    if ($activeSlug -and $activeSlug -ne $requestedSlug) {
        if (@(Get-RunningSideCompanies -Registry $Registry) -notcontains $requestedSlug) {
            Write-Error "Công ty '$requestedSlug' chưa được bật chạy song song (công ty chính là '$activeSlug'). Bật trên trang web, hoặc bằng 'ai-office switch $requestedSlug --song-song'; chạy switch-company.ps1 -Company $requestedSlug để chuyển hẳn sang công ty đó."
            exit 1
        }
        $sideCompany = $requestedSlug
        $sidePorts = Get-CompanyPorts -Entry (Get-RegistryCompanyEntry -Registry $Registry -Slug $requestedSlug)
        if (-not $PSBoundParameters.ContainsKey('CorePort')) { $CorePort = $sidePorts.Core }
        if (-not $PSBoundParameters.ContainsKey('PixelPort')) { $PixelPort = $sidePorts.Web }
    }
    $targetSlug = $requestedSlug
} else {
    $targetSlug = $activeSlug
}

if ([string]::IsNullOrWhiteSpace($targetSlug)) {
    Write-Host 'Không có công ty nào đang active trong workspaces.json (active_company = null). Dùng switch-company.ps1 -Company <slug> để bật.'
    exit 1
}

if (-not (Test-AiOfficeSlug -Slug $targetSlug)) {
    Write-Error "Slug trong workspaces.json không hợp lệ: $targetSlug"
    exit 1
}

$entry = Get-RegistryCompanyEntry -Registry $Registry -Slug $targetSlug
if ($null -eq $entry) {
    Write-Error "Không tìm thấy thông tin công ty '$targetSlug' trong workspaces.json."
    exit 1
}
$entryStatus = [string](Get-SafeProp -Obj $entry -Name 'status' -Default '')
if ($entryStatus -ne 'active') {
    Write-Error "Công ty '$targetSlug' đang ở trạng thái '$entryStatus'. Hãy chạy switch-company.ps1 -Company $targetSlug để kích hoạt."
    exit 1
}

$workspacePath = [string](Get-SafeProp -Obj $entry -Name 'workspace_path' -Default '')
if ([string]::IsNullOrWhiteSpace($workspacePath) -or -not (Test-Path -LiteralPath $workspacePath -PathType Container)) {
    Write-Error "Thư mục workspace của '$targetSlug' không tồn tại: $workspacePath"
    exit 1
}
$workspacePath = (Resolve-Path -LiteralPath $workspacePath).Path

# Kiểm tra pids.json cũ để tránh chạy trùng dịch vụ
$pidFile = Get-OfficePidFile -AiOfficeHome $AiOfficeHome -SideCompany $sideCompany
if (Test-Path -LiteralPath $pidFile -PathType Leaf) {
    try {
        $oldPids = Get-Content -LiteralPath $pidFile -Raw -Encoding UTF8 | ConvertFrom-Json
        $oldCore = Get-SafeProp -Obj $oldPids -Name 'core' -Default $null
        $oldPixel = Get-SafeProp -Obj $oldPids -Name 'pixel' -Default $null
        $oldCorePid = Get-SafeProp -Obj $oldCore -Name 'pid' -Default 0
        $oldPixelPid = Get-SafeProp -Obj $oldPixel -Name 'pid' -Default 0
        $oldCompany = [string](Get-SafeProp -Obj $oldPids -Name 'company_slug' -Default '')
        $coreAlive = $false
        $pixelAlive = $false
        if ($oldCorePid -and ([int]$oldCorePid -gt 0)) {
            $coreAlive = ($null -ne (Get-Process -Id ([int]$oldCorePid) -ErrorAction SilentlyContinue))
        }
        if ($oldPixelPid -and ([int]$oldPixelPid -gt 0)) {
            $pixelAlive = ($null -ne (Get-Process -Id ([int]$oldPixelPid) -ErrorAction SilentlyContinue))
        }
        if ($sideCompany -and -not $Restart -and $coreAlive -and $pixelAlive -and
            $null -ne (Test-LoopbackOverview -BindHost $BindHost -CorePort $CorePort -TimeoutSec 5)) {
            Write-Host "[start] Công ty '$sideCompany' đang chạy sẵn (:$CorePort, :$PixelPort)."
            exit 0
        }
        if ($coreAlive -or $pixelAlive) {
            Write-Host "[start] Đang có phiên cũ (công ty '$oldCompany', core PID $oldCorePid, pixel PID $oldPixelPid). Dừng sạch trước khi khởi chạy lại..."
            & (Join-Path $PSScriptRoot 'stop-office.ps1') -Company $targetSlug -CorePort $CorePort -PixelPort $PixelPort
        }
    } catch {}
}

$runtimeLogDir = Join-Path (Join-Path $workspacePath 'nhat-ky') 'runtime'
New-Item -ItemType Directory -Force -Path $runtimeLogDir | Out-Null

$coreOutLog = Join-Path $runtimeLogDir ("core-{0}.out.log" -f $CorePort)
$coreErrLog = Join-Path $runtimeLogDir ("core-{0}.err.log" -f $CorePort)
$pixelOutLog = Join-Path $runtimeLogDir ("pixel-{0}.out.log" -f $PixelPort)
$pixelErrLog = Join-Path $runtimeLogDir ("pixel-{0}.err.log" -f $PixelPort)
# Nhật ký cũ của :3100 từng in địa chỉ kèm mã đăng nhập: xoá mã trước khi AI có thể đọc.
Hide-TokenInLogs -Folder $runtimeLogDir
foreach ($lf in $coreOutLog, $coreErrLog, $pixelOutLog, $pixelErrLog) {
    Invoke-LogRotation -LogPath $lf
}

# Giải quyết Python & nạp bí mật công ty (CHỈ từ <AI_OFFICE_HOME>\secrets\<slug>.env, KHÔNG bao giờ in giá trị)
$pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
$secretMap = Import-AiOfficeSecretEnv -CompanySlug $targetSlug -AiOfficeHome $AiOfficeHome -ForbiddenKeysUpper @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')
$srcDir = Join-Path $EngineRoot 'src'

# Bản mới giải nén sang thư mục khác: công ty cũ còn gọi thư mục bản trước thì hook và MCP bộ nhớ đều lỗi. Trỏ lại.
if (-not (Test-Path -LiteralPath (Join-Path $EngineRoot '.git'))) {
    $prevPyDd = $env:PYTHONPATH
    $prevEapDd = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $env:PYTHONPATH = $srcDir
        $ddArgs = @()
        if ($pyInfo.Prefix.Count -gt 0) { $ddArgs += $pyInfo.Prefix }
        $ddArgs += @('-m', 'ai_office.cli', '--workspace', $workspacePath, 'sua-duong-dan', '--engine-root', $EngineRoot)
        $ddOut = (& $pyInfo.Exe @ddArgs 2>&1 | ForEach-Object { "$_" }) -join "`n"
        if ($ddOut -match '"doi":\s*true') {
            Write-Host ("[start] Đã trỏ công ty '{0}' về bản cài {1}. Đoạn chat đang mở trong Claude Desktop: thoát hẳn Claude rồi mở lại." -f $targetSlug, $EngineRoot)
        }
    } finally {
        $ErrorActionPreference = $prevEapDd
        if ($null -ne $prevPyDd) { $env:PYTHONPATH = $prevPyDd } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    }
}

# Sao lưu env trước khi nạp bí mật tạm thời cho tiến trình con :8080
$savedEnv = @{}
$injectedKeys = New-Object System.Collections.Generic.List[string]
$prevPythonPath = $env:PYTHONPATH
$prevAiOfficeRoot = $env:AI_OFFICE_ROOT
$prevPixelUrl = $env:AI_OFFICE_PIXEL_URL
$prevChayRieng = $env:AI_OFFICE_CHAY_RIENG

$corePid = 0
try {
    Remove-ForbiddenChildEnvVars -Keys @('ANTHROPIC_API_KEY', 'AI_OFFICE_DB')
    foreach ($k in $secretMap.Keys) {
        if (Test-Path -LiteralPath ("Env:{0}" -f $k)) {
            $savedEnv[$k] = (Get-Item -LiteralPath ("Env:{0}" -f $k)).Value
        } else {
            [void]$injectedKeys.Add($k)
        }
        Set-Item -LiteralPath ("Env:{0}" -f $k) -Value $secretMap[$k]
    }

    $env:AI_OFFICE_ROOT = $workspacePath
    $env:AI_OFFICE_PIXEL_URL = ("http://127.0.0.1:{0}" -f $PixelPort)
    # Máy chủ này chạy bằng kịch bản bật riêng từng công ty: tạo hay chọn công ty khác không đổi kho của nó.
    $env:AI_OFFICE_CHAY_RIENG = '1'
    if ($prevPythonPath) {
        $env:PYTHONPATH = "$srcDir$([System.IO.Path]::PathSeparator)$prevPythonPath"
    } else {
        $env:PYTHONPATH = $srcDir
    }

    $coreArgs = @()
    if ($pyInfo.Prefix.Count -gt 0) {
        $coreArgs += $pyInfo.Prefix
    }
    $coreArgs += @('-m', 'ai_office.cli', '--workspace', $workspacePath, 'serve', '--host', $BindHost, '--port', [string]$CorePort)

    Write-Host ("[start] Khởi chạy Python FastAPI Core (:{0}) cho công ty '{1}' (đã nạp {2} biến cấu hình ngoài workspace)..." -f $CorePort, $targetSlug, $secretMap.Count)
    $corePid = Start-DetachedOfficeProcess `
        -PythonExe $pyInfo.Exe `
        -PythonPrefix $pyInfo.Prefix `
        -FilePath $pyInfo.Exe `
        -ArgumentList $coreArgs `
        -WorkingDirectory $workspacePath `
        -StdoutPath $coreOutLog `
        -StderrPath $coreErrLog
} finally {
    # Xóa sạch bí mật khỏi phiên cha ngay sau khi spawn :8080 để không truyền sang :3100
    foreach ($k in $injectedKeys) {
        Remove-Item -LiteralPath ("Env:{0}" -f $k) -ErrorAction SilentlyContinue
    }
    foreach ($k in $savedEnv.Keys) {
        Set-Item -LiteralPath ("Env:{0}" -f $k) -Value $savedEnv[$k]
    }
    if ($null -ne $prevPythonPath) { $env:PYTHONPATH = $prevPythonPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    if ($null -ne $prevAiOfficeRoot) { $env:AI_OFFICE_ROOT = $prevAiOfficeRoot } else { Remove-Item Env:AI_OFFICE_ROOT -ErrorAction SilentlyContinue }
    if ($null -ne $prevPixelUrl) { $env:AI_OFFICE_PIXEL_URL = $prevPixelUrl } else { Remove-Item Env:AI_OFFICE_PIXEL_URL -ErrorAction SilentlyContinue }
    if ($null -ne $prevChayRieng) { $env:AI_OFFICE_CHAY_RIENG = $prevChayRieng } else { Remove-Item Env:AI_OFFICE_CHAY_RIENG -ErrorAction SilentlyContinue }
}

# Kiểm chứng /api/overview trên :8080
$overview = $null
$deadline = (Get-Date).AddSeconds($HealthTimeoutSec)
while ((Get-Date) -lt $deadline) {
    if ($corePid -le 0 -or $null -eq (Get-Process -Id $corePid -ErrorAction SilentlyContinue)) {
        break
    }
    $overview = Test-LoopbackOverview -BindHost $BindHost -CorePort $CorePort -TimeoutSec 3
    if ($null -ne $overview) {
        break
    }
    Start-Sleep -Milliseconds 500
}

if ($null -eq $overview) {
    Write-Host ("[start] LỖI: Python Core (:{0}) không phản hồi /api/overview sau {1}s." -f $CorePort, $HealthTimeoutSec)
    if ($corePid -gt 0 -and $null -ne (Get-Process -Id $corePid -ErrorAction SilentlyContinue)) {
        Stop-VerifiedOfficeProcess -TargetPid $corePid -ExpectedPatterns @('ai_office\.cli') -ExpectedProcessNames @('python.exe', 'pythonw.exe', 'py.exe') -Label 'ai-office-core' | Out-Null
    }
    if (Test-Path -LiteralPath $coreErrLog -PathType Leaf) {
        Write-Host '--- 20 dòng cuối core stderr ---'
        Get-Content -LiteralPath $coreErrLog -Tail 20 -Encoding UTF8 | ForEach-Object { Write-Host $_ }
    }
    exit 1
}

Write-Host ("[start] OK: Python Core http://127.0.0.1:{0}/api/overview sẵn sàng (PID {1})." -f $CorePort, $corePid)

# Khởi chạy Pixel Office 2D/3D (:3100)
$pixelPid = 0
if (-not $SkipPixel) {
    $pixelEntry = Join-Path (Join-Path (Join-Path $EngineRoot 'pixel-office') 'dist') 'cli.js'
    if (-not (Test-Path -LiteralPath $pixelEntry -PathType Leaf)) {
        Write-Host "[start] CẢNH BÁO: Chưa có $pixelEntry. Chạy 'cd pixel-office; npm.cmd run build' hoặc 'cai-dat.ps1 -Phan pixel-office' để bật Văn phòng 2D/3D."
    } else {
        $nodeExe = $null
        $nodeCmd = Get-Command 'node' -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
        if ($null -ne $nodeCmd) {
            $nodeExe = $nodeCmd.Source
        } else {
            $portableNode = Join-Path (Join-Path (Join-Path $AiOfficeHome 'tools') 'node') 'node.exe'
            if (Test-Path -LiteralPath $portableNode -PathType Leaf) {
                $nodeExe = $portableNode
            }
        }
        if (-not $nodeExe) {
            Write-Host "[start] CẢNH BÁO: Không tìm thấy node trên PATH hoặc tools\node\node.exe; bỏ qua Pixel Office (:$PixelPort)."
        } else {
            # VPS-02: thiếu gói runtime (fastify...) thì :3100 thoát ngay với MODULE_NOT_FOUND.
            # Tự cài bằng npm.cmd, chạy ngay trong thư mục pixel-office (không dùng --prefix).
            $pixelDir = Join-Path $EngineRoot 'pixel-office'
            $fastifyDir = Join-Path (Join-Path $pixelDir 'node_modules') 'fastify'
            if (-not (Test-Path -LiteralPath $fastifyDir -PathType Container)) {
                $npmExe = $null
                $npmCmd = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue | Where-Object { $_.Source -notmatch '\\WindowsApps\\' } | Select-Object -First 1
                if ($null -ne $npmCmd) {
                    $npmExe = $npmCmd.Source
                } else {
                    $npmNextToNode = Join-Path (Split-Path -Parent $nodeExe) 'npm.cmd'
                    if (Test-Path -LiteralPath $npmNextToNode -PathType Leaf) { $npmExe = $npmNextToNode }
                }
                if (-not $npmExe) {
                    Write-Host "[start] CẢNH BÁO: Thiếu $fastifyDir và không tìm thấy npm.cmd. Chạy 'cai-dat.ps1 -Phan pixel-office' rồi bật lại."
                } else {
                    Write-Host "[start] Thiếu gói runtime của Pixel Office (fastify). Đang cài bằng $npmExe tại $pixelDir ..."
                    Push-Location -LiteralPath $pixelDir
                    try {
                        & $npmExe install --omit=dev --ignore-scripts --workspaces=false --no-save
                        if ($LASTEXITCODE -ne 0) {
                            Write-Host ("[start] CẢNH BÁO: npm install cho pixel-office thất bại (mã {0})." -f $LASTEXITCODE)
                        }
                    } finally {
                        Pop-Location
                    }
                    if (-not (Test-Path -LiteralPath $fastifyDir -PathType Container)) {
                        Write-Host "[start] CẢNH BÁO: Vẫn thiếu $fastifyDir sau khi cài; :$PixelPort có thể thoát với MODULE_NOT_FOUND."
                    }
                }
            }
            $prevPyUrl = $env:AI_OFFICE_PYTHON_URL
            $prevStrict = $env:AI_OFFICE_STRICT_AUTH
            $prev20x = $env:AI_OFFICE_CLAUDE_20X_ONLY
            $prevAllowed = $env:AI_OFFICE_ALLOWED_HOSTS
            $prevKyChu = $env:AI_OFFICE_KY_CHU_PATH
            $prevCongTy = $env:AI_OFFICE_CONG_TY
            $prevCua = $env:AI_OFFICE_CUA_CHUNG
            $prevHomeEnv = $env:AI_OFFICE_HOME
            try {
                $hostSet = New-Object 'System.Collections.Generic.List[string]'
                [void]$hostSet.Add('.trycloudflare.com')
                foreach ($hk in 'AI_OFFICE_ALLOWED_HOSTS', 'CLOUDFLARE_TUNNEL_HOSTNAME', 'CLOUDFLARE_WEBHOOK_HOSTNAME') {
                    if ($secretMap.ContainsKey($hk) -and -not [string]::IsNullOrWhiteSpace($secretMap[$hk])) {
                        foreach ($part in ($secretMap[$hk] -split ',')) {
                            $trimmed = $part.Trim()
                            if ($trimmed -and -not $hostSet.Contains($trimmed)) {
                                [void]$hostSet.Add($trimmed)
                            }
                        }
                    }
                }
                $env:AI_OFFICE_PYTHON_URL = ("http://127.0.0.1:{0}" -f $CorePort)
                $env:AI_OFFICE_STRICT_AUTH = '1'
                $env:AI_OFFICE_CLAUDE_20X_ONLY = '1'
                $env:AI_OFFICE_ALLOWED_HOSTS = ($hostSet -join ',')
                # Web nào của công ty nào; chỉ web của công ty chính làm cửa vào chung (đọc workspaces.json trong AI_OFFICE_HOME).
                $env:AI_OFFICE_CONG_TY = $targetSlug
                $env:AI_OFFICE_CUA_CHUNG = $(if ($sideCompany) { '0' } else { '1' })
                $env:AI_OFFICE_HOME = $AiOfficeHome
                # Khoá ký của chủ (Core :8080 tạo lúc khởi động): :3100 đọc mỗi lần ký lời duyệt quảng cáo của chủ.
                $env:AI_OFFICE_KY_CHU_PATH = Join-Path (Join-Path $AiOfficeHome 'secrets') 'ky-chu.key'
                $pixelArgs = @($pixelEntry, '--host', $BindHost, '--port', [string]$PixelPort)
                Write-Host ("[start] Khởi chạy Pixel Office 2D/3D (:{0})..." -f $PixelPort)
                $pixelPid = Start-DetachedOfficeProcess `
                    -PythonExe $pyInfo.Exe `
                    -PythonPrefix $pyInfo.Prefix `
                    -FilePath $nodeExe `
                    -ArgumentList $pixelArgs `
                    -WorkingDirectory $workspacePath `
                    -StdoutPath $pixelOutLog `
                    -StderrPath $pixelErrLog
            } finally {
                if ($null -ne $prevPyUrl) { $env:AI_OFFICE_PYTHON_URL = $prevPyUrl } else { Remove-Item Env:AI_OFFICE_PYTHON_URL -ErrorAction SilentlyContinue }
                if ($null -ne $prevStrict) { $env:AI_OFFICE_STRICT_AUTH = $prevStrict } else { Remove-Item Env:AI_OFFICE_STRICT_AUTH -ErrorAction SilentlyContinue }
                if ($null -ne $prev20x) { $env:AI_OFFICE_CLAUDE_20X_ONLY = $prev20x } else { Remove-Item Env:AI_OFFICE_CLAUDE_20X_ONLY -ErrorAction SilentlyContinue }
                if ($null -ne $prevAllowed) { $env:AI_OFFICE_ALLOWED_HOSTS = $prevAllowed } else { Remove-Item Env:AI_OFFICE_ALLOWED_HOSTS -ErrorAction SilentlyContinue }
                if ($null -ne $prevKyChu) { $env:AI_OFFICE_KY_CHU_PATH = $prevKyChu } else { Remove-Item Env:AI_OFFICE_KY_CHU_PATH -ErrorAction SilentlyContinue }
                if ($null -ne $prevCongTy) { $env:AI_OFFICE_CONG_TY = $prevCongTy } else { Remove-Item Env:AI_OFFICE_CONG_TY -ErrorAction SilentlyContinue }
                if ($null -ne $prevCua) { $env:AI_OFFICE_CUA_CHUNG = $prevCua } else { Remove-Item Env:AI_OFFICE_CUA_CHUNG -ErrorAction SilentlyContinue }
                if ($null -ne $prevHomeEnv) { $env:AI_OFFICE_HOME = $prevHomeEnv } else { Remove-Item Env:AI_OFFICE_HOME -ErrorAction SilentlyContinue }
            }

            Start-Sleep -Milliseconds 1200
            if ($pixelPid -le 0 -or $null -eq (Get-Process -Id $pixelPid -ErrorAction SilentlyContinue)) {
                Write-Host ("[start] CẢNH BÁO: Pixel Office (:{0}) thoát sớm. Xem log: {1}" -f $PixelPort, $pixelErrLog)
                $pixelPid = 0
            } else {
                Write-Host ("[start] OK: Pixel Office 2D/3D http://127.0.0.1:{0} (PID {1})." -f $PixelPort, $pixelPid)
            }
        }
    }
}

$pidPayload = [pscustomobject]@{
    company_slug   = $targetSlug
    workspace_path = $workspacePath
    engine_root    = $EngineRoot
    started_at     = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    core           = [pscustomobject]@{
        pid    = $corePid
        port   = $CorePort
        marker = 'ai_office.cli'
    }
    pixel          = $(if ($pixelPid -gt 0) {
        [pscustomobject]@{
            pid    = $pixelPid
            port   = $PixelPort
            marker = 'pixel-office'
        }
    } else { $null })
}
Write-JsonAtomicUtf8 -Path $pidFile -Data $pidPayload

Write-Host ''
Write-Host ("Công ty đang hoạt động : {0}" -f $targetSlug)
Write-Host ("Thư mục workspace      : {0}" -f $workspacePath)
Write-Host ("Core API / Web UI      : http://127.0.0.1:{0}/api/overview" -f $CorePort)
if ($pixelPid -gt 0) {
    Write-Host ("Văn phòng 2D/3D        : http://127.0.0.1:{0}" -f $PixelPort)
    # Đầu ra bị chuyển hướng (cap-nhat.ps1 ghi nhật ký) thì KHÔNG in mã đăng nhập.
    $pixelLocalUrl = Get-PixelOfficeShownUrl -Port $PixelPort -WaitSeconds 8
    if ($pixelLocalUrl -match '\?token=') {
        Write-Host ("Mở lần đầu trên máy này: {0}" -f $pixelLocalUrl)
        Write-Host '  (Liên kết có mã đăng nhập; không gửi cho người khác.)'
    } else {
        Write-Host '  Mã đăng nhập nằm ở ~\.pixel-agents\standalone-token (không in vào nhật ký).'
    }
}
Write-Host ("Nhật ký vận hành       : {0}" -f $runtimeLogDir)

# Các công ty chạy song song: đang chạy khoẻ thì để yên. Một công ty không lên được không làm hỏng công ty chính.
if ([string]::IsNullOrWhiteSpace($Company)) {
    foreach ($slug in @(Get-RunningSideCompanies -Registry $Registry)) {
        Write-Host ''
        try {
            & $PSCommandPath -Company $slug -BindHost $BindHost -HealthTimeoutSec $HealthTimeoutSec -SkipPixel:$SkipPixel
            if ($LASTEXITCODE -ne 0) { Write-Host "[start] CẢNH BÁO: công ty '$slug' chưa bật được (mã $LASTEXITCODE)." }
        } catch {
            Write-Host ("[start] CẢNH BÁO: công ty '{0}' chưa bật được: {1}" -f $slug, $_.Exception.Message)
        }
    }
}
exit 0
