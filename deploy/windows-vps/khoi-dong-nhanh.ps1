<#
.SYNOPSIS
  Trình khởi tạo tên thương hiệu 1-chạm & bật Văn phòng Sống 2D/3D (:3100) cho VanPhongAI v5.0.

.DESCRIPTION
  Giúp chủ doanh nghiệp trên Windows / Windows VPS thiết lập công ty đầu tiên (hoặc thêm công ty mới)
  mà không cần mở PowerShell copy bất kỳ dòng lệnh nào:
    1. Nếu máy chưa cài Python/Node lõi: tự gọi `cai-dat.ps1 -Muc 1 -DangKyPlugin`.
    2. Nếu chưa có công ty nào trong `workspaces.json` (hoặc truyền `-TaoCongTyMoi` / `-TenThuongHieu`):
       hỏi ngắn gọn Tên thương hiệu + chọn số 1–6 cho Mẫu ngành, tự đổi mã `slug` không dấu,
       tự tạo thư mục `<Ổ_đĩa>:\CongTyAI\<slug>`, tự cấy `.mcp.json` & `.claude\settings.json`.
    3. Tự chép đường dẫn thư mục công ty vào Clipboard Windows để dán thẳng vào Claude Desktop.
    4. Khởi chạy Python Core (:8080) + Văn phòng 2D/3D (:3100) và mở trình duyệt
       `http://127.0.0.1:3100/?token=<standalone-token>` (đổi lấy cookie đăng nhập khi bật AI_OFFICE_STRICT_AUTH).
    5. Lần tạo công ty đầu tiên: nếu chưa có lịch `AI-Office-Startup`, hỏi 1 chạm để chạy
       `register-tasks.ps1 -RunWithoutLogon` (lỗi thì thử lại kiểu Interactive) để VPS reboot vẫn tự bật lại.
    6. (giai đoạn 4) Đăng ký watchdog `AI-Office-Desktop` nếu thiếu, kiểm Claude Desktop đã cài, hỏi bật tự đăng
       nhập Windows (mặc định KHÔNG; bật phải gõ "đồng ý" trong `tu-dang-nhap.ps1`), rồi mở Claude Desktop ở thư mục
       công ty với `/truc-ban` điền sẵn: chủ chỉ cần nhấn Enter (và bấm Tin cậy lần đầu).
#>
[CmdletBinding()]
param(
    [string]$TenThuongHieu = '',
    [string]$Slug = '',
    [string]$Nganh = '',
    [string]$ThuMucGocCongTy = '',
    [switch]$TaoCongTyMoi,
    [switch]$TuBoCai,
    [switch]$ChiTaoCongTy,
    [switch]$KhongMoTrinhDuyet,
    [switch]$KhongHoiTuKhoiDong,
    [switch]$KhongHoiTuDangNhap
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

function ConvertTo-AiOfficeSlug {
    param([string]$InputText)
    if ([string]::IsNullOrWhiteSpace($InputText)) {
        return ''
    }
    $replaced = $InputText.Replace([char]0x0111, 'd').Replace([char]0x0110, 'D')
    $formD = $replaced.Normalize([System.Text.NormalizationForm]::FormD)
    $sb = New-Object System.Text.StringBuilder
    foreach ($ch in $formD.ToCharArray()) {
        $cat = [System.Globalization.CharUnicodeInfo]::GetUnicodeCategory($ch)
        if ($cat -ne [System.Globalization.UnicodeCategory]::NonSpacingMark) {
            [void]$sb.Append($ch)
        }
    }
    $ascii = $sb.ToString().Normalize([System.Text.NormalizationForm]::FormC).ToLowerInvariant()
    $clean = [regex]::Replace($ascii, '[^a-z0-9]+', '-').Trim('-')
    if ($clean.Length -gt 48) {
        $clean = $clean.Substring(0, 48).Trim('-')
    }
    return $clean
}

function Resolve-IndustryCode {
    param([string]$RawChoice)
    $trimmed = if ($null -eq $RawChoice) { '' } else { $RawChoice.Trim().ToLowerInvariant() }
    switch ($trimmed) {
        ''                    { return 'ban-hang-online' }
        '1'                   { return 'ban-hang-online' }
        'ban-hang-online'     { return 'ban-hang-online' }
        '2'                   { return 'an-uong' }
        'an-uong'             { return 'an-uong' }
        '3'                   { return 'b2b-dich-vu' }
        'b2b-dich-vu'         { return 'b2b-dich-vu' }
        '4'                   { return 'dich-vu-dia-phuong' }
        'dich-vu-dia-phuong'  { return 'dich-vu-dia-phuong' }
        '5'                   { return 'giao-duc-chuyen-gia' }
        'giao-duc-chuyen-gia' { return 'giao-duc-chuyen-gia' }
        '6'                   { return 'phan-mem-ung-dung' }
        'phan-mem-ung-dung'   { return 'phan-mem-ung-dung' }
        'tong-hop'            { return 'tong-hop' }
        default               { return '' }
    }
}

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$srcDir = Join-Path $EngineRoot 'src'

# 1. Bảo đảm đã có trình thông dịch Python của VanPhongAI
$pyInfo = $null
try {
    $pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
} catch {
    $pyInfo = $null
}

if ($null -eq $pyInfo) {
    Write-Host '==> Chưa thấy môi trường Python lõi — tự động chạy bộ cài chuẩn (Mức 1)...'
    & (Join-Path $PSScriptRoot 'cai-dat.ps1') -Muc 1 -DangKyPlugin
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
    $pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
}

$Registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
$companiesObj = if ($null -ne $Registry) { Get-SafeProp -Obj $Registry -Name 'companies' -Default $null } else { $null }
$registeredSlugs = @()
if ($null -ne $companiesObj) {
    $registeredSlugs = @($companiesObj.PSObject.Properties | ForEach-Object { $_.Name })
}

$needWizard = $TaoCongTyMoi -or (-not [string]::IsNullOrWhiteSpace($TenThuongHieu)) -or ($registeredSlugs.Count -eq 0)

if ($TuBoCai) {
    if ($registeredSlugs.Count -gt 0) {
        # Đã có công ty từ trước -> không làm phiền sau khi cập nhật bộ cài
        exit 0
    }
    Write-Host ''
    Write-Host '======================================================================'
    Write-Host '  THIẾT LẬP NHANH CÔNG TY ĐẦU TIÊN (KHÔNG CẦN GÕ LỆNH POWERSHELL)'
    Write-Host '======================================================================'
    $ans = Read-Host 'Bạn có muốn đặt tên thương hiệu và mở ngay Văn phòng 2D/3D (:3100) không? [C/k] (Enter = Có)'
    if (-not [string]::IsNullOrWhiteSpace($ans) -and $ans.Trim() -notmatch '^(?i)(c|co|có|y|yes)$') {
        Write-Host 'Đã bỏ qua. Khi nào cần mở, chỉ cần nhấp đúp tệp KHOI-DONG-VAN-PHONG.cmd.'
        exit 0
    }
    $needWizard = $true
}

$targetSlug = ''
$targetWsPath = ''

if ($needWizard) {
    $finalName = $TenThuongHieu.Trim()
    while ([string]::IsNullOrWhiteSpace($finalName) -or [string]::IsNullOrWhiteSpace((ConvertTo-AiOfficeSlug -InputText $finalName))) {
        Write-Host ''
        $finalName = (Read-Host '1. Nhập tên thương hiệu của bạn (ví dụ: Mỹ Phẩm Xanh)').Trim()
    }

    $autoSlug = ConvertTo-AiOfficeSlug -InputText $finalName
    $finalSlug = if (-not [string]::IsNullOrWhiteSpace($Slug)) { ConvertTo-AiOfficeSlug -InputText $Slug } else { $autoSlug }
    if (-not (Test-AiOfficeSlug -Slug $finalSlug)) {
        Write-Error "Mã công ty (slug) không hợp lệ: '$finalSlug'."
        exit 1
    }

    $finalIndustry = Resolve-IndustryCode -RawChoice $Nganh
    if ([string]::IsNullOrWhiteSpace($finalIndustry)) {
        if (-not [string]::IsNullOrWhiteSpace($Nganh)) {
            Write-Error "Mẫu ngành không hợp lệ: '$Nganh'."
            exit 1
        }
        Write-Host ''
        Write-Host '2. Chọn mẫu ngành kinh doanh:'
        Write-Host '   [1] Bán hàng online / TMĐT (Mặc định)'
        Write-Host '   [2] Nhà hàng / Quán cà phê / F&B'
        Write-Host '   [3] B2B / Agency / Tư vấn doanh nghiệp'
        Write-Host '   [4] Spa / Phòng khám / Dịch vụ địa phương'
        Write-Host '   [5] Giáo dục / Khóa học / Chuyên gia'
        Write-Host '   [6] Phần mềm / SaaS / Sản phẩm số'
        while ([string]::IsNullOrWhiteSpace($finalIndustry)) {
            $pick = Read-Host '   Nhập số [1-6] (bấm Enter để chọn 1)'
            $finalIndustry = Resolve-IndustryCode -RawChoice $pick
        }
    }

    $baseParent = $ThuMucGocCongTy.Trim()
    if ([string]::IsNullOrWhiteSpace($baseParent)) {
        $driveRoot = [System.IO.Path]::GetPathRoot($EngineRoot)
        if ([string]::IsNullOrWhiteSpace($driveRoot)) {
            $driveRoot = 'C:\'
        }
        $defaultParent = Join-Path $driveRoot 'CongTyAI'
        if ([string]::IsNullOrWhiteSpace($TenThuongHieu)) {
            Write-Host ''
            $customParent = (Read-Host ("3. Thư mục gốc chứa các công ty (Enter = {0})" -f $defaultParent)).Trim()
            $baseParent = if ([string]::IsNullOrWhiteSpace($customParent)) { $defaultParent } else { $customParent }
        } else {
            $baseParent = $defaultParent
        }
    }

    New-Item -ItemType Directory -Force -Path $baseParent | Out-Null
    $baseParentResolved = (Resolve-Path -LiteralPath $baseParent).Path
    $targetWsPath = Join-Path $baseParentResolved $finalSlug

    $prevPyPath = $env:PYTHONPATH
    $env:PYTHONPATH = if ($prevPyPath) { "$srcDir$([System.IO.Path]::PathSeparator)$prevPyPath" } else { $srcDir }
    try {
        Write-Host ''
        Write-Host ("==> Đang dựng không gian riêng cho '{0}' tại {1} ..." -f $finalName, $targetWsPath)
        $initArgs = @()
        if ($pyInfo.Prefix.Count -gt 0) { $initArgs += $pyInfo.Prefix }
        $initArgs += @(
            '-m', 'ai_office.cli',
            'init-company',
            '--slug', $finalSlug,
            '--name', $finalName,
            '--path', $targetWsPath,
            '--industry', $finalIndustry,
            '--preset', 'modular_v5'
        )
        $null = & $pyInfo.Exe @initArgs
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Khởi tạo công ty '$finalSlug' thất bại (mã $LASTEXITCODE)."
            exit $LASTEXITCODE
        }

        # Bảo đảm công ty vừa tạo trở thành active_company
        $RegistryAfter = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
        $activeAfter = [string](Get-SafeProp -Obj $RegistryAfter -Name 'active_company' -Default '')
        if ($activeAfter -ne $finalSlug) {
            $swArgs = @()
            if ($pyInfo.Prefix.Count -gt 0) { $swArgs += $pyInfo.Prefix }
            $swArgs += @('-m', 'ai_office.cli', 'switch', $finalSlug)
            $null = & $pyInfo.Exe @swArgs
            if ($LASTEXITCODE -ne 0) {
                Write-Error "Kích hoạt công ty '$finalSlug' thất bại (mã $LASTEXITCODE)."
                exit $LASTEXITCODE
            }
        }
    } finally {
        if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    }

    $targetSlug = $finalSlug
    try {
        Set-Clipboard -Value $targetWsPath -ErrorAction SilentlyContinue
    } catch {}

    Write-Host ("[OK] Đã tạo xong công ty '{0}' ({1})." -f $finalName, $finalSlug)
    Write-Host ("     Thư mục công ty (đã chép sẵn vào Clipboard): {0}" -f $targetWsPath)
} else {
    $activeNow = [string](Get-SafeProp -Obj $Registry -Name 'active_company' -Default '')
    if ([string]::IsNullOrWhiteSpace($activeNow)) {
        $targetSlug = [string]$registeredSlugs[0]
        Write-Host ("==> Công ty '{0}' đang tạm dừng — kích hoạt lại..." -f $targetSlug)
        & (Join-Path $PSScriptRoot 'switch-company.ps1') -Company $targetSlug
        if ($LASTEXITCODE -ne 0) {
            exit $LASTEXITCODE
        }
        $Registry = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
    } else {
        $targetSlug = $activeNow
    }
    $entryNow = Get-RegistryCompanyEntry -Registry $Registry -Slug $targetSlug
    $targetWsPath = [string](Get-SafeProp -Obj $entryNow -Name 'workspace_path' -Default '')
    if (-not [string]::IsNullOrWhiteSpace($targetWsPath)) {
        try {
            Set-Clipboard -Value $targetWsPath -ErrorAction SilentlyContinue
        } catch {}
    }
}

if ($ChiTaoCongTy) {
    exit 0
}

& (Join-Path $PSScriptRoot 'start-office.ps1')
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

# VPS-06: đăng ký lịch tự khởi động ngay lần tạo công ty đầu tiên để VPS mất điện/reboot vẫn tự bật lại.
function Register-AiOfficeAutoStart {
    $existing = $null
    try { $existing = Get-ScheduledTask -TaskName 'AI-Office-Startup' -ErrorAction SilentlyContinue } catch {}
    if ($null -ne $existing) { return }
    Write-Host ''
    $ans = Read-Host 'Đăng ký tự bật lại Văn phòng khi VPS khởi động lại hoặc mất điện? [C/k] (Enter = Có)'
    if (-not [string]::IsNullOrWhiteSpace($ans) -and $ans.Trim() -notmatch '^(?i)(c|co|có|y|yes)$') {
        Write-Host 'Đã bỏ qua. Đăng ký sau bằng: deploy\windows-vps\register-tasks.ps1 -RunWithoutLogon'
        return
    }
    $regScript = Join-Path $PSScriptRoot 'register-tasks.ps1'
    $psExe = Join-Path (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0') 'powershell.exe'
    if (-not (Test-Path -LiteralPath $psExe -PathType Leaf)) { $psExe = 'powershell.exe' }
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $global:LASTEXITCODE = 0
        & $psExe -NoProfile -ExecutionPolicy Bypass -File $regScript -RunWithoutLogon
        if ($LASTEXITCODE -eq 0) {
            Write-Host '[OK] Đã đăng ký lịch chạy nền (S4U: chạy cả khi chưa đăng nhập).'
            return
        }
        Write-Host 'Chế độ chạy khi chưa đăng nhập (S4U) không đăng ký được (thường cần quyền quản trị). Thử kiểu Interactive...'
        $global:LASTEXITCODE = 0
        & $psExe -NoProfile -ExecutionPolicy Bypass -File $regScript
        if ($LASTEXITCODE -eq 0) {
            Write-Host '[OK] Đã đăng ký lịch chạy nền (Interactive: tự bật lại sau khi tài khoản này đăng nhập).'
        } else {
            Write-Host ("CẢNH BÁO: Không đăng ký được lịch (mã {0}). Chạy tay bằng PowerShell quản trị: deploy\windows-vps\register-tasks.ps1 -RunWithoutLogon" -f $LASTEXITCODE)
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

$pixelLocalUrl = Get-PixelOfficeLocalUrl -Port 3100 -WaitSeconds 10
if (-not $KhongMoTrinhDuyet) {
    try {
        Start-Process $pixelLocalUrl | Out-Null
    } catch {}
}

if ($needWizard -and -not $KhongHoiTuKhoiDong) {
    Register-AiOfficeAutoStart
}

# --- Giai đoạn 4: Claude Desktop tự vào ca --------------------------------------------------
function Test-ClaudeDesktopDaCai {
    try {
        if (Get-AppxPackage -Name 'Claude' -ErrorAction SilentlyContinue) { return $true }
    } catch {}
    foreach ($p in @("$env:LOCALAPPDATA\AnthropicClaude\claude.exe", "$env:LOCALAPPDATA\Programs\Claude\Claude.exe")) {
        if ($p -and (Test-Path -LiteralPath $p -PathType Leaf)) { return $true }
    }
    return $false
}

function Register-AiOfficeDesktopWatch {
    $hasStartup = $null; $hasWatch = $null
    try { $hasStartup = Get-ScheduledTask -TaskName 'AI-Office-Startup' -ErrorAction SilentlyContinue } catch {}
    try { $hasWatch = Get-ScheduledTask -TaskName 'AI-Office-Desktop' -ErrorAction SilentlyContinue } catch {}
    if ($null -eq $hasStartup -or $null -ne $hasWatch) { return }
    $regScript = Join-Path $PSScriptRoot 'register-tasks.ps1'
    $psExe = Join-Path (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0') 'powershell.exe'
    if (-not (Test-Path -LiteralPath $psExe -PathType Leaf)) { $psExe = 'powershell.exe' }
    Write-Host '==> Đăng ký watchdog Claude Desktop (AI-Office-Desktop: mỗi 2 phút gọi Trực ban vào ca nếu mất tín hiệu)...'
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $global:LASTEXITCODE = 0
        & $psExe -NoProfile -ExecutionPolicy Bypass -File $regScript -ChiDesktop
        if ($LASTEXITCODE -ne 0) {
            Write-Host ("CẢNH BÁO: chưa đăng ký được watchdog (mã {0}). Chạy tay: deploy\windows-vps\register-tasks.ps1 -ChiDesktop" -f $LASTEXITCODE)
        }
    } finally {
        $ErrorActionPreference = $prevEap
    }
}

function Request-AiOfficeTuDangNhap {
    $props = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon' -ErrorAction SilentlyContinue
    if ($props -and $props.PSObject.Properties['AutoAdminLogon'] -and [string]$props.AutoAdminLogon -eq '1') { return }
    Write-Host ''
    Write-Host 'Claude Desktop chỉ chạy khi có người đăng nhập Windows. Sau khi VPS khởi động lại, nếu không bật tự đăng nhập'
    Write-Host 'thì cần đăng nhập Remote Desktop 1 lần để Trực ban vào ca (web sẽ nhắc).'
    $ans = Read-Host 'Bật tự đăng nhập Windows? Mật khẩu lưu dạng bí mật LSA, ai mở được màn hình máy là vào được. [c/K] (Enter = Không)'
    if ([string]::IsNullOrWhiteSpace($ans) -or $ans.Trim() -notmatch '^(?i)(c|co|có|y|yes)$') {
        Write-Host 'Đã bỏ qua. Bật sau bằng PowerShell quản trị: deploy\windows-vps\tu-dang-nhap.ps1 -Bat'
        return
    }
    & (Join-Path $PSScriptRoot 'tu-dang-nhap.ps1') -Bat
}

function Open-AiOfficeCeoChat([string]$wsPath) {
    if ([string]::IsNullOrWhiteSpace($wsPath)) { return '' }
    $duty = Join-Path $wsPath '.claude\state\truc_ban.json'
    if (Test-Path -LiteralPath $duty -PathType Leaf) { return '' }
    $link = 'claude://code/new?folder=' + [Uri]::EscapeDataString($wsPath) + '&q=' + [Uri]::EscapeDataString('/truc-ban')
    if (-not $KhongMoTrinhDuyet) {
        try { Start-Process $link | Out-Null } catch {}
    }
    return $link
}

Register-AiOfficeDesktopWatch
$desktopDaCai = Test-ClaudeDesktopDaCai
if (-not $desktopDaCai) {
    Write-Host ''
    Write-Host 'CHƯA THẤY CLAUDE DESKTOP. Tải và cài từ https://claude.ai/download , đăng nhập tài khoản Claude, rồi chạy lại tệp này.'
    if (-not $KhongMoTrinhDuyet) {
        try { Start-Process 'https://claude.ai/download' | Out-Null } catch {}
    }
}
if ($needWizard -and -not $KhongHoiTuDangNhap) {
    Request-AiOfficeTuDangNhap
}
$ceoLink = if ($desktopDaCai) { Open-AiOfficeCeoChat $targetWsPath } else { '' }

Write-Host ''
Write-Host '======================================================================'
Write-Host '  VĂN PHÒNG AI 2D/3D ĐÃ SẴN SÀNG!'
Write-Host ("  • Giao diện Web 2D/3D : {0}" -f $pixelLocalUrl)
if ($pixelLocalUrl -match '\?token=') {
    Write-Host '    (Liên kết có mã đăng nhập; không gửi cho người khác.)'
}
if (-not [string]::IsNullOrWhiteSpace($ceoLink)) {
    Write-Host '  • Claude Desktop đã mở đoạn chat CEO với /truc-ban điền sẵn: nhấn Enter (lần đầu bấm Tin cậy thư mục).'
    Write-Host '    Từ đó web tự gửi việc cho CEO; không cần mở Claude Desktop nữa.'
} elseif (-not [string]::IsNullOrWhiteSpace($targetWsPath)) {
    Write-Host ("  • Thư mục công ty trên Claude Desktop: {0}" -f $targetWsPath)
}
Write-Host '======================================================================'
exit 0
