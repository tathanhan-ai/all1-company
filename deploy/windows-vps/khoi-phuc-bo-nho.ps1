<#
.SYNOPSIS
  Lấy bộ nhớ công ty từ kho GitHub của lần cài trước về máy này.

.DESCRIPTION
  Dùng khi: cài lại máy, chuyển sang máy khác, hoặc máy cũ hỏng, và lần cài trước đã bật sao lưu GitHub.
    1. Hỏi địa chỉ kho và mã Token GitHub (gõ ẩn; Enter = dùng mã đã lưu trên web). Token không nằm trên dòng lệnh.
    2. Xem kho có gì (ngày sao lưu, gói đầy đủ, số trang wiki) và chờ gõ KHOI PHUC mới làm.
    3. Dừng dịch vụ, cất bản đang có vào luu-tru\truoc-khoi-phuc-<giờ>, nạp bộ nhớ, wiki, ops, phiếu, kỹ năng đã học.
    4. Nâng luật và skill của bản cũ lên bản đang cài (upgrade-company), rồi bật lại dịch vụ.
  Đoạn chat Claude Desktop của máy cũ không chuyển sang được: sổ phiên lưu trữ chúng, CEO mở lại đội bằng "Mở đội ngay".
  Ảnh, video và mã bí mật (Telegram, tunnel, Google, Meta) không nằm trong bản sao lưu: phải nhập lại.

  Mã thoát: 0 = xong; 1 = chưa đổi gì hoặc khôi phục lỗi; 3 = người dùng dừng.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\khoi-phuc-bo-nho.ps1
.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\khoi-phuc-bo-nho.ps1 -Kho ten-chu/ten-kho -ChiXem
#>
[CmdletBinding()]
param(
    [string]$Kho = '',
    [string]$Nhanh = 'main',
    [string]$ThuMucCongTy = '',
    [switch]$ChiXem,
    [switch]$DongY,
    [switch]$KhongDungDichVu
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

$AiOfficeHome = Get-AiOfficeHome
$EngineRoot = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot
$srcDir = Join-Path $EngineRoot 'src'

try {
    $pyInfo = Resolve-AiOfficePython -EngineRoot $EngineRoot
} catch {
    Write-Host 'Máy chưa cài phần mềm. Chạy CAI-DAT-NHANH.cmd trước, rồi chạy lại tệp này.'
    exit 1
}

if ([string]::IsNullOrWhiteSpace($ThuMucCongTy)) {
    $reg = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
    $slug = if ($null -ne $reg) { [string](Get-SafeProp -Obj $reg -Name 'active_company' -Default '') } else { '' }
    if (-not [string]::IsNullOrWhiteSpace($slug)) {
        $entry = Get-RegistryCompanyEntry -Registry $reg -Slug $slug
        $ThuMucCongTy = [string](Get-SafeProp -Obj $entry -Name 'workspace_path' -Default '')
    }
}
if ([string]::IsNullOrWhiteSpace($ThuMucCongTy) -or -not (Test-Path -LiteralPath $ThuMucCongTy -PathType Container)) {
    Write-Host 'Chưa có công ty nào trên máy này. Chạy KHOI-DONG-VAN-PHONG.cmd để tạo công ty (đặt đúng tên cũ), rồi chạy lại tệp này.'
    exit 1
}

function Invoke-AiOfficeCliJson([string[]]$CliArgs) {
    $a = @()
    if ($pyInfo.Prefix.Count -gt 0) { $a += $pyInfo.Prefix }
    $a += @('-m', 'ai_office.cli', '--workspace', $ThuMucCongTy) + $CliArgs
    $prevEap = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = (& $pyInfo.Exe @a 2>&1 | ForEach-Object { "$_" }) -join "`n"
        $rc = $LASTEXITCODE
    } finally { $ErrorActionPreference = $prevEap }
    $obj = $null
    $i = $out.IndexOf('{')
    $j = $out.LastIndexOf('}')
    if ($i -ge 0 -and $j -gt $i) { try { $obj = $out.Substring($i, $j - $i + 1) | ConvertFrom-Json } catch {} }
    return [pscustomobject]@{ Rc = $rc; Json = $obj; Text = $out }
}

function Get-LoiGon($r) {
    $e = [string](Get-SafeProp -Obj $r.Json -Name 'error' -Default '')
    if ([string]::IsNullOrWhiteSpace($e)) { $e = ($r.Text -split "`n" | Select-Object -Last 3) -join ' ' }
    return $e
}

$prevPyPath = $env:PYTHONPATH
$prevIo = $env:PYTHONIOENCODING
$env:PYTHONPATH = $srcDir
$env:PYTHONIOENCODING = 'utf-8'
$daDung = $false
$rcCuoi = 1
try {
    Write-Host ''
    Write-Host '======================================================================'
    Write-Host '  KHÔI PHỤC BỘ NHỚ CÔNG TY TỪ GITHUB'
    Write-Host ("  Công ty trên máy này: {0}" -f $ThuMucCongTy)
    Write-Host '======================================================================'
    while ([string]::IsNullOrWhiteSpace($Kho)) {
        $Kho = (Read-Host '1. Địa chỉ kho bộ nhớ trên GitHub (ví dụ: ten-chu/ten-cong-ty-memory)').Trim()
    }
    if ([string]::IsNullOrWhiteSpace($env:AI_OFFICE_RESTORE_TOKEN)) {
        Write-Host '2. Mã Token GitHub đọc được kho đó (chữ không hiện ra). Đã lưu Token ở trang Sao lưu trên web thì bấm Enter.'
        $sec = Read-Host '   Mã Token' -AsSecureString
        if ($sec.Length -gt 0) {
            $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
            try { $env:AI_OFFICE_RESTORE_TOKEN = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr).Trim() }
            finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
        }
    }

    Write-Host '==> Đang xem kho...'
    $xem = Invoke-AiOfficeCliJson @('restore-github', '--repo', $Kho, '--branch', $Nhanh, '--xem-truoc')
    if ($xem.Rc -ne 0 -or $null -eq $xem.Json) {
        Write-Host ("KHÔNG ĐỌC ĐƯỢC KHO: {0}" -f (Get-LoiGon $xem))
        Write-Host 'Chưa đổi gì trên máy.'
        exit 1
    }
    $x = $xem.Json
    Write-Host ("   Kho            : {0} (nhánh {1})" -f $x.repo, $x.branch)
    Write-Host ("   Sao lưu cuối   : {0}" -f $x.ngay_sao_luu)
    if ($x.goi_day_du) {
        Write-Host ("   Gói đầy đủ     : {0} ({1} MB)" -f $x.goi_day_du, $x.goi_day_du_mb)
    } else {
        Write-Host '   Gói đầy đủ     : không có; dựng lại từ các tệp chữ trong kho'
    }
    Write-Host ("   Trang wiki     : {0}   Phiếu việc: {1}" -f $x.so_trang_wiki, $x.so_phieu)
    if (-not $x.co_bo_nho) {
        Write-Host 'Kho này không có bộ nhớ của VanPhongAI. Kiểm lại địa chỉ. Chưa đổi gì trên máy.'
        exit 1
    }
    if ($ChiXem) { $rcCuoi = 0; exit 0 }

    if (-not $DongY) {
        Write-Host ''
        Write-Host 'Bộ nhớ, wiki, ops và phiếu đang có trên máy sẽ được thay bằng bản trong kho.'
        Write-Host 'Bản đang có được cất vào luu-tru\truoc-khoi-phuc-<giờ> trước khi thay.'
        $tl = (Read-Host 'Gõ KHOI PHUC để làm, Enter để dừng').Trim()
        if ($tl -notmatch '^(?i)(khoi phuc|khôi phục)$') {
            Write-Host 'Đã dừng. Chưa đổi gì trên máy.'
            exit 3
        }
    }

    if (-not $KhongDungDichVu) {
        Write-Host '==> Dừng dịch vụ...'
        $daDung = $true
        try { & (Join-Path $PSScriptRoot 'stop-office.ps1') } catch { Write-Host ("Cảnh báo: {0}" -f $_.Exception.Message) }
    }
    Write-Host '==> Đang tải và nạp bộ nhớ (vài phút)...'
    $kq = Invoke-AiOfficeCliJson @('restore-github', '--repo', $Kho, '--branch', $Nhanh)
    if ($kq.Rc -ne 0 -or $null -eq $kq.Json -or -not $kq.Json.ok) {
        Write-Host ("KHÔI PHỤC LỖI: {0}" -f (Get-LoiGon $kq))
        Write-Host 'Bản trước khi khôi phục (nếu đã thay) nằm trong luu-tru\truoc-khoi-phuc-<giờ>.'
        exit 1
    }
    $k = $kq.Json
    Write-Host '==> Nâng luật và skill của bản cũ lên bản đang cài...'
    $up = Invoke-AiOfficeCliJson @('upgrade-company', '--apply', '--engine-root', $EngineRoot)
    if ($up.Rc -ne 0) { Write-Host ("Cảnh báo: upgrade-company trả mã {0}. Bộ nhớ đã về đủ; chạy lại /nang-cap trong Claude Desktop." -f $up.Rc) }

    Write-Host ''
    Write-Host '[OK] BỘ NHỚ CŨ ĐÃ VỀ MÁY NÀY.'
    Write-Host ("   Tệp đã lấy về: {0}   Dùng gói đầy đủ: {1}" -f $k.restored_files_count, $(if ($k.used_release_zip) { 'có' } else { 'không' }))
    if ($k.ban_truoc_khi_khoi_phuc) { Write-Host ("   Bản trước khi thay: {0}" -f $k.ban_truoc_khi_khoi_phuc) }
    Write-Host ''
    Write-Host 'VIỆC CÒN LẠI:'
    Write-Host '   1. Trong Claude Desktop, mở đoạn chat CEO và gõ /truc-ban. Đội chưa mở thì nhắn "Mở đội ngay".'
    Write-Host '   2. Nhập lại trên web (không nằm trong bản sao lưu): bot Telegram, mở web từ xa, mã Google, kết nối quảng cáo.'
    Write-Host '   3. Vào trang Lịch, xem bài còn hẹn từ trước: bài nào không muốn đăng nữa thì bỏ.'
    $rcCuoi = 0
} finally {
    Remove-Item Env:AI_OFFICE_RESTORE_TOKEN -ErrorAction SilentlyContinue
    if ($null -ne $prevPyPath) { $env:PYTHONPATH = $prevPyPath } else { Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue }
    if ($null -ne $prevIo) { $env:PYTHONIOENCODING = $prevIo } else { Remove-Item Env:PYTHONIOENCODING -ErrorAction SilentlyContinue }
    if ($daDung) {
        Write-Host '==> Bật lại dịch vụ...'
        try { & (Join-Path $PSScriptRoot 'start-office.ps1') } catch { Write-Host ("Cảnh báo: chưa bật lại được dịch vụ ({0}). Nhấp đúp KHOI-DONG-VAN-PHONG.cmd." -f $_.Exception.Message) }
    }
}
exit $rcCuoi
