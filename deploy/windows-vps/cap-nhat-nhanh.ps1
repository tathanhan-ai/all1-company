<#
.SYNOPSIS
  Cập nhật VanPhongAI bằng một lần nhấp đúp (CAP-NHAT.cmd).

.DESCRIPTION
  Hai cách dùng, cùng một tệp:
    - Giải nén gói mới ra chỗ bất kỳ, nhấp đúp CAP-NHAT.cmd trong thư mục vừa giải nén: lấy chính thư mục đó làm bản mới.
    - Nhấp đúp CAP-NHAT.cmd trong thư mục đang cài: tự tìm VanPhongAI-v*.zip mới nhất ở Tải xuống, Màn hình nền và cạnh
      thư mục cài; không thấy thì mở hộp chọn tệp. Kéo thả tệp .zip vào CAP-NHAT.cmd cũng được.
  Bản mới được đặt vào đúng thư mục đang cài (đường dẫn không đổi nên đoạn chat, việc hẹn giờ, lối tắt vẫn dùng được).
  Dữ liệu công ty, mật khẩu, bot Telegram, truy cập từ xa giữ nguyên. Phần thay bản, tự quay về khi lỗi nằm ở cap-nhat.ps1.

  Mã thoát: 0 = xong hoặc đã là bản mới nhất hoặc chủ không đồng ý; còn lại theo cap-nhat.ps1.
#>
[CmdletBinding()]
param(
    [string]$Goi = '',
    [switch]$KhongHoi,
    [switch]$KhongMo,
    [switch]$BoQuaDichVu,
    [switch]$KhongVideo,
    [switch]$DaLenQuyen,
    [string]$NhaAiOffice = '',
    [string]$ThuMucGoi = '',
    [string]$ThuMucCai = ''
)

$ErrorActionPreference = 'Stop'
# Quyền quản trị có thể là tài khoản Windows khác: giữ đúng thư mục dữ liệu của người đang dùng máy.
if ($NhaAiOffice) { $env:AI_OFFICE_HOME = $NhaAiOffice }
. (Join-Path $PSScriptRoot '_common.ps1')
Initialize-AiOfficeConsole

function Stop-Cua([int]$Ma) {
    if (-not $KhongHoi -and -not $DaLenQuyen) {
        Write-Host ''
        [void](Read-Host 'Nhấn Enter để đóng cửa sổ này')
    }
    exit $Ma
}

function Get-BanTrongThuMuc([string]$Dir) {
    $f = Join-Path $Dir 'pyproject.toml'
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { return $null }
    $m = [regex]::Match((Get-Content -LiteralPath $f -Raw -Encoding UTF8), '(?m)^\s*version\s*=\s*"(\d+(?:\.\d+){1,3})')
    if ($m.Success) { return [version]$m.Groups[1].Value }
    return $null
}

function Get-BanTrongTen([string]$Name) {
    $m = [regex]::Match($Name, '^VanPhongAI-v(\d+(?:\.\d+){1,3})')
    if ($m.Success) { return [version]$m.Groups[1].Value }
    return $null
}

function Find-GoiMoi([string]$Cai, $BanCai) {
    $cho = @((Split-Path -Parent $Cai))
    try {
        $cho += [Environment]::ExpandEnvironmentVariables([string](Get-ItemProperty -LiteralPath 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders' -ErrorAction Stop).'{374DE290-123F-4565-9164-39C4925E467B}')
    } catch {}
    $cho += (Join-Path $env:USERPROFILE 'Downloads')
    $cho += [Environment]::GetFolderPath('Desktop')
    $ds = @()
    foreach ($d in ($cho | Where-Object { $_ } | Select-Object -Unique)) {
        $ds += @(Get-ChildItem -LiteralPath $d -Filter 'VanPhongAI-v*.zip' -File -ErrorAction SilentlyContinue)
    }
    $ds = @($ds | Where-Object { $v = Get-BanTrongTen $_.Name; $null -ne $v -and ($null -eq $BanCai -or $v -gt $BanCai) } |
            Sort-Object @{ Expression = { Get-BanTrongTen $_.Name }; Descending = $true }, @{ Expression = { $_.Name.Length } })
    if ($ds.Count) { return $ds[0].FullName }
    return ''
}

function Select-GoiBangHop {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        $hop = New-Object System.Windows.Forms.OpenFileDialog
        $hop.Title = 'Chọn tệp VanPhongAI-v….zip của bản mới'
        $hop.Filter = 'Gói VanPhongAI (*.zip)|*.zip'
        $hop.InitialDirectory = Join-Path $env:USERPROFILE 'Downloads'
        if ($hop.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) { return $hop.FileName }
    } catch {}
    return ''
}

$AiOfficeHome = Get-AiOfficeHome
$thuMucNay = Get-AiOfficeEngineRoot -ScriptDir $PSScriptRoot

if (-not $DaLenQuyen) {
    Write-Host '======================================================================'
    Write-Host '  CẬP NHẬT VĂN PHÒNG AI'
    Write-Host '======================================================================'

    $reg = Read-AiOfficeRegistry -AiOfficeHome $AiOfficeHome
    $ThuMucCai = [string](Get-SafeProp -Obj $reg -Name 'engine_root' -Default '')
    $coBanCai = $ThuMucCai -and $null -ne (Get-BanTrongThuMuc $ThuMucCai)
    $dungThuMucNay = -not (Test-Path -LiteralPath (Join-Path $thuMucNay '.git'))

    if (-not $coBanCai) {
        if ($null -eq $reg -or -not $ThuMucCai) {
            Write-Host 'Máy này chưa cài Văn phòng AI. Nhấp đúp CAI-DAT-NHANH.cmd để cài.'
            Stop-Cua 1
        }
        # Chủ đã xoá thư mục cài cũ, dữ liệu công ty vẫn còn: cài phần mềm từ thư mục này rồi trỏ công ty sang.
        Write-Host ("Thư mục cài cũ {0} không còn. Dữ liệu công ty vẫn còn nguyên." -f $ThuMucCai)
        Write-Host 'Nhấp đúp CAI-DAT-NHANH.cmd trong thư mục này để cài lại phần mềm; công ty cũ được giữ.'
        Stop-Cua 1
    }
    $ThuMucCai = [System.IO.Path]::GetFullPath($ThuMucCai).TrimEnd('\')
    $banCai = Get-BanTrongThuMuc $ThuMucCai

    # Chọn bản mới: tệp hoặc thư mục kéo thả; thư mục vừa giải nén; gói .zip mới nhất tìm thấy; hộp chọn tệp.
    if ($Goi -and (Test-Path -LiteralPath $Goi -PathType Container)) {
        $ThuMucGoi = $Goi; $Goi = ''
        $con = Join-Path $ThuMucGoi (Split-Path -Leaf $ThuMucGoi)
        if ($null -eq (Get-BanTrongThuMuc $ThuMucGoi) -and $null -ne (Get-BanTrongThuMuc $con)) { $ThuMucGoi = $con }
    } elseif (-not $Goi -and $dungThuMucNay -and $thuMucNay.TrimEnd('\') -ine $ThuMucCai) {
        $ThuMucGoi = $thuMucNay
    } elseif (-not $Goi) {
        $Goi = Find-GoiMoi $ThuMucCai $banCai
        if (-not $Goi) {
            Write-Host ("Đang dùng bản {0}. Chưa thấy gói mới hơn ở Tải xuống, Màn hình nền." -f $banCai)
            if ($KhongHoi) { exit 0 }
            Write-Host 'Chọn tệp .zip của bản mới trong hộp vừa mở (bấm Huỷ nếu chưa có).'
            $Goi = Select-GoiBangHop
            if (-not $Goi) {
                Write-Host 'Chưa chọn gói nào, không đổi gì.'
                Stop-Cua 0
            }
        }
    }
    $banMoi = if ($ThuMucGoi) { Get-BanTrongThuMuc $ThuMucGoi } else { Get-BanTrongTen (Split-Path -Leaf $Goi) }
    $nguon = if ($ThuMucGoi) { $ThuMucGoi } else { $Goi }
    if ($null -eq $banMoi) {
        Write-Host ("Đây không phải gói VanPhongAI: {0}" -f $nguon)
        Stop-Cua 1
    }
    if ($banMoi -eq $banCai) {
        Write-Host ("Máy đã ở bản {0}, không cần cập nhật." -f $banCai)
        Stop-Cua 0
    }
    if ($banMoi -lt $banCai) {
        Write-Host ("Gói này là bản {0}, cũ hơn bản đang dùng {1}. Không đổi gì." -f $banMoi, $banCai)
        Stop-Cua 1
    }

    Write-Host ("  Đang dùng : {0}" -f $banCai)
    Write-Host ("  Bản mới   : {0}  ({1})" -f $banMoi, $nguon)
    Write-Host ("  Cài vào   : {0}" -f $ThuMucCai)
    Write-Host '  Dữ liệu công ty, bot Telegram, truy cập từ xa được giữ nguyên. Web tạm ngừng khoảng 1 phút.'
    Write-Host '  Lỗi giữa chừng thì tự quay về bản đang dùng.'
    if (-not $KhongHoi) {
        $tl = Read-Host 'Cập nhật bây giờ? [C/k] (Enter = Có)'
        if (-not [string]::IsNullOrWhiteSpace($tl) -and $tl.Trim() -notmatch '^(?i)(c|co|có|y|yes)$') {
            Write-Host 'Không đổi gì.'
            Stop-Cua 0
        }
    }

    # Gói .zip gửi qua Zalo hay thiếu tệp .sha256 đi kèm: giải nén (Windows tự kiểm lỗi tệp) rồi dùng như thư mục.
    $tam = ''
    if ($Goi -and -not (Test-Path -LiteralPath "$Goi.sha256" -PathType Leaf)) {
        $tam = Join-Path ($ThuMucCai + '-cap-nhat') ('goi-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        try {
            Expand-Archive -LiteralPath $Goi -DestinationPath $tam -Force
        } catch {
            Write-Host ("Không mở được gói ({0}). Tải lại tệp .zip rồi thử lại. Chưa đổi gì." -f $_.Exception.Message)
            Stop-Cua 1
        }
        $ThuMucGoi = @(Get-ChildItem -LiteralPath $tam -Directory | Select-Object -First 1 -ExpandProperty FullName)[0]
        $Goi = ''
    }

    # Tạm tắt việc hẹn giờ cần quyền quản trị; không có thì việc hẹn giờ có thể bật bản cũ lên giữa lúc thay.
    $laQuanTri = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    $ts = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', ('"{0}"' -f $PSCommandPath), '-DaLenQuyen',
        '-NhaAiOffice', ('"{0}"' -f $AiOfficeHome), '-ThuMucCai', ('"{0}"' -f $ThuMucCai))
    if ($ThuMucGoi) { $ts += @('-ThuMucGoi', ('"{0}"' -f $ThuMucGoi)) } else { $ts += @('-Goi', ('"{0}"' -f $Goi)) }
    if ($BoQuaDichVu) { $ts += '-BoQuaDichVu' }
    if ($KhongVideo) { $ts += '-KhongVideo' }
    $ma = 1
    try {
        if ($laQuanTri -or $BoQuaDichVu) {
            $p = Start-Process -FilePath 'powershell.exe' -ArgumentList ($ts -join ' ') -Wait -PassThru -NoNewWindow
        } else {
            Write-Host 'Windows sẽ hỏi quyền quản trị: bấm Yes.'
            $p = Start-Process -FilePath 'powershell.exe' -ArgumentList ($ts -join ' ') -Verb RunAs -Wait -PassThru
        }
        $ma = $p.ExitCode
    } catch {
        Write-Host ("Chưa có quyền quản trị, chưa đổi gì ({0})." -f $_.Exception.Message)
        Stop-Cua 1
    } finally {
        if ($tam) { Remove-Item -LiteralPath $tam -Recurse -Force -ErrorAction SilentlyContinue }
    }

    $banSau = Get-BanTrongThuMuc $ThuMucCai
    Write-Host ''
    if ($ma -ne 0) {
        if ($ma -eq 2) {
            Write-Host ("Cập nhật lỗi, đã quay về bản {0}. Văn phòng vẫn dùng bình thường." -f $banSau)
        } elseif ($ma -eq 3) {
            Write-Host 'Cập nhật lỗi và chưa quay về được bản cũ. Gọi người cài đặt.'
        } else {
            Write-Host 'Chưa cập nhật được, bản đang dùng giữ nguyên. Đóng cửa sổ đang mở trong thư mục cài rồi thử lại.'
        }
        Write-Host ("Nhật ký: {0}" -f (Join-Path $AiOfficeHome 'logs\cap-nhat.log'))
        Stop-Cua $ma
    }
    Write-Host '======================================================================'
    Write-Host ("  ĐÃ CẬP NHẬT: {0} -> {1}" -f $banCai, $banSau)
    Write-Host ("  Tên thư mục {0} giữ như cũ để mọi đoạn chat vẫn chạy." -f $ThuMucCai)
    Write-Host '  Khi đội rảnh, đóng hẳn rồi mở lại Claude Desktop để các đoạn chat dùng bản mới.'
    Write-Host '======================================================================'
    if (-not $KhongMo -and -not $BoQuaDichVu) {
        # Kiểm việc hẹn giờ, mở web và đoạn chat CEO như mọi lần khởi động.
        $mo = Join-Path $ThuMucCai 'deploy\windows-vps\khoi-dong-nhanh.ps1'
        if (Test-Path -LiteralPath $mo -PathType Leaf) {
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $mo
        }
    }
    Stop-Cua 0
}

# --- Phần chạy bằng quyền quản trị ----------------------------------------------------------
$capNhat = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $PSScriptRoot 'cap-nhat.ps1'), '-ThuMucCai', $ThuMucCai)
if ($ThuMucGoi) { $capNhat += @('-ThuMucGoi', $ThuMucGoi) } else { $capNhat += @('-Goi', $Goi) }
if ($BoQuaDichVu) { $capNhat += '-BoQuaDichVu' }
if ($KhongVideo) { $capNhat += '-KhongVideo' }
$ErrorActionPreference = 'Continue'
& powershell.exe @capNhat
exit $LASTEXITCODE
