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
    [switch]$KhongHoiTuDangNhap,
    [switch]$CeoMoi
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
        # Đã có công ty: không hỏi tạo mới, nhưng vẫn làm nốt phần còn lại (cập nhật hướng dẫn, việc hẹn giờ, bật dịch vụ).
        # Trước 5.3.67 thoát luôn ở đây nên cài lại trên máy đã có công ty thì bot Telegram và tunnel không bao giờ chạy.
        Write-Host '==> Máy đã có công ty: cập nhật và bật lại văn phòng.'
    } else {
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

# Cài lại hoặc chuyển máy: lấy bộ nhớ cũ về TRƯỚC khi đội bắt đầu làm, để không phỏng vấn lại và không sao lưu đè bản cũ.
if ($needWizard -and [string]::IsNullOrWhiteSpace($TenThuongHieu)) {
    Write-Host ''
    $ansCu = Read-Host 'Công ty này đã từng sao lưu bộ nhớ lên GitHub ở lần cài trước chưa? Lấy về luôn? [c/K] (Enter = Không)'
    if (-not [string]::IsNullOrWhiteSpace($ansCu) -and $ansCu.Trim() -match '^(?i)(c|co|có|y|yes)$') {
        & (Join-Path $PSScriptRoot 'khoi-phuc-bo-nho.ps1') -ThuMucCongTy $targetWsPath -KhongDungDichVu
        if ($LASTEXITCODE -ne 0) {
            Write-Host 'Chưa lấy được bộ nhớ cũ. Văn phòng vẫn mở bình thường; làm lại sau bằng cách nhấp đúp KHOI-PHUC-BO-NHO.cmd.'
        }
    }
}

# Cài bản mới chỉ thay phần mềm; luật và skill nằm trong thư mục công ty. Công ty tạo từ bản cũ phải được cập nhật,
# không thì CEO vẫn làm theo hướng dẫn cũ (máy `banhang` 15/12/2026: mở đội xếp phẳng dù đã cài bản mới).
if (-not $needWizard -and -not [string]::IsNullOrWhiteSpace($targetWsPath) -and -not (Test-Path -LiteralPath (Join-Path $EngineRoot '.git'))) {
    $prevPyUp = $env:PYTHONPATH
    $prevEapUp = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $env:PYTHONPATH = $srcDir
        $upArgs = @()
        if ($pyInfo.Prefix.Count -gt 0) { $upArgs += $pyInfo.Prefix }
        $upArgs += @('-m', 'ai_office.cli', '--workspace', $targetWsPath, 'upgrade-company', '--apply', '--neu-can', '--engine-root', $EngineRoot)
        $upOut = (& $pyInfo.Exe @upArgs 2>&1 | ForEach-Object { "$_" }) -join "`n"
        if ($LASTEXITCODE -ne 0) {
            Write-Host 'CẢNH BÁO: chưa cập nhật được hướng dẫn của công ty. Văn phòng vẫn mở; chạy /nang-cap trong đoạn chat CEO.'
        } elseif ($upOut -notmatch '"da_moi"') {
            Write-Host '[OK] Đã cập nhật luật và skill của công ty theo bản đang cài. Đoạn chat đang mở: nhắn "đọc lại skill" hoặc mở đoạn chat mới.'
        }
    } finally {
        $ErrorActionPreference = $prevEapUp
        if ($null -ne $prevPyUp) { $env:PYTHONPATH = $prevPyUp } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    }
}

# VPS-06: việc hẹn giờ lo phần tự bật lại khi máy khởi động, bot Telegram, tunnel, bộ gác Claude, lịch và sao lưu. Kiểm mỗi
# lần bật, không chỉ lần tạo công ty đầu: máy khách 15/12/2026 đã có công ty nên không được đăng ký, bot và tunnel kẹt
# "Đang khởi động" cho tới khi gõ lệnh tay.
$laQuanTri = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

function Test-ViecHenGioDu {
    foreach ($ten in 'Startup', 'Desktop', 'Telegram', 'TuXa', 'Gac', 'Backup-03h') {
        $t = $null
        try { $t = Get-ScheduledTask -TaskName "AI-Office-$ten" -ErrorAction SilentlyContinue } catch {}
        if ($null -eq $t) { return $false }
        # Việc hẹn giờ của bản cài trước gọi thư mục cũ: coi như chưa có.
        if ($ten -eq 'Startup' -and ([string]@($t.Actions)[0].Arguments).IndexOf($PSScriptRoot, [StringComparison]::OrdinalIgnoreCase) -lt 0) { return $false }
    }
    return $true
}

function Register-AiOfficeAutoStart {
    if (Test-ViecHenGioDu) { return }
    Write-Host ''
    $ans = Read-Host 'Đăng ký việc chạy nền (tự bật lại Văn phòng khi VPS khởi động lại, bot Telegram, truy cập từ xa, sao lưu)? [C/k] (Enter = Có)'
    if (-not [string]::IsNullOrWhiteSpace($ans) -and $ans.Trim() -notmatch '^(?i)(c|co|có|y|yes)$') {
        Write-Host 'Đã bỏ qua. Bot Telegram và truy cập từ xa sẽ chưa chạy. Nhấp đúp lại KHOI-DONG-VAN-PHONG.cmd để đăng ký.'
        return
    }
    $regScript = Join-Path $PSScriptRoot 'register-tasks.ps1'
    $psExe = Join-Path (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0') 'powershell.exe'
    if (-not (Test-Path -LiteralPath $psExe -PathType Leaf)) { $psExe = 'powershell.exe' }
    $lenh = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -RunWithoutLogon -ChiChoTaiKhoan "{1}"' -f $regScript, $env:USERNAME
    try {
        if ($laQuanTri) {
            Start-Process -FilePath $psExe -ArgumentList $lenh -Wait -NoNewWindow
        } else {
            Write-Host '   Windows sẽ hỏi quyền quản trị: bấm Yes.'
            Start-Process -FilePath $psExe -ArgumentList $lenh -Verb RunAs -Wait
        }
    } catch {
        Write-Host ("   Chưa có quyền quản trị ({0})." -f $_.Exception.Message)
    }
    if (Test-ViecHenGioDu) {
        Write-Host '[OK] Đã đăng ký việc chạy nền. Bot Telegram và truy cập từ xa chạy theo công tắc ở trang Cài đặt, trong 2 phút.'
    } else {
        Write-Host 'CẢNH BÁO: chưa đăng ký được việc chạy nền, bot Telegram và truy cập từ xa sẽ chưa chạy.'
        Write-Host '   Nhấp đúp lại KHOI-DONG-VAN-PHONG.cmd và bấm Yes khi Windows hỏi quyền quản trị.'
    }
}

if (-not $KhongHoiTuKhoiDong) {
    Register-AiOfficeAutoStart
}

# Chạy bằng quyền quản trị: bật dịch vụ qua việc hẹn giờ để chúng chạy bằng quyền thường như mọi ngày. Bật thẳng thì tiến
# trình và tệp thuộc quản trị viên, lần sau quyền thường không tắt và không ghi được.
$daBatQuaTask = $false
if ($laQuanTri -and -not $KhongHoiTuKhoiDong -and (Test-ViecHenGioDu)) {
    try { & (Join-Path $PSScriptRoot 'stop-office.ps1') | Out-Null } catch {}
    try {
        Start-ScheduledTask -TaskName 'AI-Office-Startup' -ErrorAction Stop
        $hanBat = (Get-Date).AddSeconds(90)
        while ((Get-Date) -lt $hanBat -and -not $daBatQuaTask) {
            Start-Sleep -Seconds 2
            $daBatQuaTask = @(Get-NetTCPConnection -State Listen -LocalPort 8080, 3100 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty LocalPort -Unique).Count -eq 2
        }
    } catch {}
    if ($daBatQuaTask) { Write-Host '[OK] Văn phòng đã chạy (:8080, :3100).' }
}
if (-not $daBatQuaTask) {
    & (Join-Path $PSScriptRoot 'start-office.ps1')
    if ($LASTEXITCODE -ne 0) {
        exit $LASTEXITCODE
    }
}

$pixelLocalUrl = Get-PixelOfficeLocalUrl -Port 3100 -WaitSeconds 10
if (-not $KhongMoTrinhDuyet) {
    try {
        Start-Process $pixelLocalUrl | Out-Null
    } catch {}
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

function Get-LinkDoanChatCeo([string]$wsPath) {
    # CEO đã từng nhận ca: mở lại đúng đoạn chat đó theo sổ phiên, không tạo đoạn chat CEO thứ hai.
    $so = Join-Path $wsPath 'ops\so-phien.md'
    if (-not (Test-Path -LiteralPath $so -PathType Leaf)) { return '' }
    $m = [regex]::Match([System.IO.File]::ReadAllText($so), '(?m)^\|\s*CEO\s*\|[^\r\n]*?\b(local_[0-9A-Za-z-]+)')
    if (-not $m.Success) { return '' }
    return ('claude://claude.ai/epitaxy/' + $m.Groups[1].Value)
}

function Open-AiOfficeCeoChat([string]$wsPath) {
    if ([string]::IsNullOrWhiteSpace($wsPath)) { return '' }
    # -CeoMoi: chủ đã xoá đoạn chat CEO cũ; sổ phiên còn địa chỉ chết nên phải mở đoạn chat mới.
    $cu = if ($CeoMoi) { '' } else { Get-LinkDoanChatCeo $wsPath }
    if ($cu) {
        if (-not $KhongMoTrinhDuyet) {
            try { Start-Process $cu | Out-Null } catch {}
        }
        return $cu
    }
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
if ($ceoLink -like 'claude://claude.ai/epitaxy/*') {
    Write-Host '  • Claude Desktop đã mở lại đoạn chat CEO. CEO chưa tự vào ca thì gõ /truc-ban rồi nhấn Enter.'
    Write-Host '    Đã xoá đoạn chat CEO cũ? Chạy: KHOI-DONG-VAN-PHONG.cmd -CeoMoi'
} elseif (-not [string]::IsNullOrWhiteSpace($ceoLink)) {
    Write-Host '  • Claude Desktop đã mở đoạn chat CEO với /truc-ban điền sẵn: nhấn Enter (lần đầu bấm Tin cậy thư mục).'
    Write-Host '    Từ đó web tự gửi việc cho CEO; không cần mở Claude Desktop nữa.'
} elseif (-not [string]::IsNullOrWhiteSpace($targetWsPath)) {
    Write-Host ("  • Thư mục công ty trên Claude Desktop: {0}" -f $targetWsPath)
}
Write-Host '======================================================================'
exit 0
