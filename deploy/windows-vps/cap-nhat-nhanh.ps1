<#
.SYNOPSIS
  Cập nhật VanPhongAI bằng một lần nhấp đúp (CAP-NHAT.cmd).

.DESCRIPTION
  Hai cách dùng, cùng một tệp:
    - Giải nén gói mới ra chỗ bất kỳ, nhấp đúp CAP-NHAT.cmd trong thư mục vừa giải nén: lấy chính thư mục đó làm bản mới.
    - Nhấp đúp CAP-NHAT.cmd trong thư mục đang cài: tự tìm VanPhongAI-v*.zip mới nhất ở Tải xuống, Màn hình nền và cạnh
      thư mục cài; không thấy thì mở hộp chọn tệp. Kéo thả tệp .zip vào CAP-NHAT.cmd cũng được.
  Bản mới được đặt vào đúng thư mục đang cài (đường dẫn không đổi nên đoạn chat, việc hẹn giờ, lối tắt vẫn dùng được).
  Tự nhận ra bản đã cài và làm luôn, không hỏi. Lỡ xoá thư mục cài (hoặc xoá dở) mà dữ liệu công ty còn thì cài lại vào
  đúng đường dẫn cũ, kể cả khi web vẫn đang chạy trong bộ nhớ.
  Dữ liệu công ty, mật khẩu, bot Telegram, truy cập từ xa giữ nguyên. Phần thay bản, tự quay về khi lỗi nằm ở cap-nhat.ps1.

  Mã thoát: 0 = xong hoặc đã là bản mới nhất hoặc chưa chọn gói; còn lại theo cap-nhat.ps1.
#>
[CmdletBinding()]
param(
    [string]$Goi = '',
    [switch]$KhongHoi,
    [switch]$KhongMo,
    [switch]$BoQuaDichVu,
    [switch]$KhongVideo,
    [switch]$DaLenQuyen,
    [switch]$CaiLai,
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

$TEP_CAN = @('pyproject.toml', 'src\ai_office\cli.py', 'deploy\windows-vps\cap-nhat.ps1', 'deploy\windows-vps\_common.ps1',
    'deploy\windows-vps\start-office.ps1', 'deploy\windows-vps\stop-office.ps1', 'pixel-office\package.json',
    'pixel-office\dist\cli.js', 'pixel-office\dist\webview\index.html')

function Test-DuTep([string]$Dir, [switch]$DaCai) {
    foreach ($t in $TEP_CAN) { if (-not (Test-Path -LiteralPath (Join-Path $Dir $t) -PathType Leaf)) { return $false } }
    return (-not $DaCai) -or (Test-Path -LiteralPath (Join-Path $Dir 'pixel-office\node_modules\fastify') -PathType Container)
}

function Read-Json([string]$Path) {
    try { return Get-Content -LiteralPath $Path -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json } catch { return $null }
}

# Nơi VanPhongAI từng được cài, theo dữ liệu còn trên máy: sổ máy, lần chạy web gần nhất, lần cập nhật gần nhất, hồ sơ công ty.
function Get-ChoDaCai($Reg, [string]$HomeDir) {
    $ds = @([string](Get-SafeProp -Obj $Reg -Name 'engine_root' -Default ''))
    $ds += [string](Get-SafeProp -Obj (Read-Json (Join-Path $HomeDir 'pids.json')) -Name 'engine_root' -Default '')
    $ds += [string](Get-SafeProp -Obj (Read-Json (Join-Path $HomeDir 'state\cap-nhat.json')) -Name 'thu_muc_cai' -Default '')
    $cty = Get-SafeProp -Obj $Reg -Name 'companies' -Default $null
    if ($null -ne $cty) {
        foreach ($p in $cty.PSObject.Properties) {
            $ws = [string](Get-SafeProp -Obj $p.Value -Name 'workspace_path' -Default '')
            if ($ws) { $ds += [string](Get-SafeProp -Obj (Read-Json (Join-Path $ws 'company.json')) -Name 'engine_root' -Default '') }
        }
    }
    $sach = @()
    foreach ($d in $ds) {
        if ([string]::IsNullOrWhiteSpace($d) -or $d -notmatch '^[A-Za-z]:[\\/].') { continue }
        $d = [System.IO.Path]::GetFullPath($d.Trim()).TrimEnd('\')
        if (-not (Test-Path -LiteralPath (Join-Path $d '.git')) -and $sach -notcontains $d) { $sach += $d }
    }
    return , $sach
}

# Bản gần nhất máy từng chạy, để không cài nhầm gói cũ hơn khi thư mục cài đã mất.
function Get-BanGanNhat([string]$HomeDir) {
    $ds = @()
    $tt = Read-Json (Join-Path $HomeDir 'state\cap-nhat.json')
    if ([string](Get-SafeProp -Obj $tt -Name 'ket_qua' -Default '') -eq 'xong') { $ds += [string](Get-SafeProp -Obj $tt -Name 'ban_moi' -Default '') }
    $ds += @(Get-ChildItem -LiteralPath (Join-Path $HomeDir 'venv\Lib\site-packages') -Filter 'vn_ai_office-*.dist-info' -Directory -ErrorAction SilentlyContinue |
            ForEach-Object { $_.Name -replace '^vn_ai_office-|\.dist-info$', '' })
    $ds = @($ds | ForEach-Object { try { [version]$_ } catch {} } | Sort-Object -Descending)
    if ($ds.Count) { return $ds[0] }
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
    $choDaCai = Get-ChoDaCai $reg $AiOfficeHome
    if ($null -eq $reg -or $choDaCai.Count -eq 0) {
        Write-Host 'Máy này chưa cài Văn phòng AI. Nhấp đúp CAI-DAT-NHANH.cmd để cài.'
        Stop-Cua 1
    }
    $ThuMucCai = $choDaCai[0]
    $CaiLai = -not (Test-DuTep $ThuMucCai -DaCai)
    $banCai = Get-BanTrongThuMuc $ThuMucCai
    $banGanNhat = if ($CaiLai) { Get-BanGanNhat $AiOfficeHome } else { $banCai }
    $dungThuMucNay = -not (Test-Path -LiteralPath (Join-Path $thuMucNay '.git')) -and (Test-DuTep $thuMucNay)
    $laChinhNo = $thuMucNay.TrimEnd('\') -ieq $ThuMucCai
    if ($CaiLai) {
        $cty = Get-SafeProp -Obj $reg -Name 'companies' -Default $null
        $tenCty = @(if ($null -ne $cty) { $cty.PSObject.Properties | ForEach-Object { [string](Get-SafeProp -Obj $_.Value -Name 'display_name' -Default $_.Name) } })
        Write-Host ("Máy này đã cài Văn phòng AI ở {0}, nhưng thư mục đó {1}." -f $ThuMucCai, $(if (Test-Path -LiteralPath $ThuMucCai) { 'thiếu tệp' } else { 'đã bị xoá' }))
        Write-Host ("Dữ liệu công ty vẫn còn nguyên{0}. Đang cài lại phần mềm vào đúng chỗ cũ." -f $(if ($tenCty.Count) { ' (' + ($tenCty -join ', ') + ')' } else { '' }))
    }

    # Chọn bản mới: tệp hoặc thư mục kéo thả; thư mục vừa giải nén; gói .zip mới nhất tìm thấy; hộp chọn tệp.
    if ($Goi -and (Test-Path -LiteralPath $Goi -PathType Container)) {
        $ThuMucGoi = $Goi; $Goi = ''
        $con = Join-Path $ThuMucGoi (Split-Path -Leaf $ThuMucGoi)
        if ($null -eq (Get-BanTrongThuMuc $ThuMucGoi) -and $null -ne (Get-BanTrongThuMuc $con)) { $ThuMucGoi = $con }
    } elseif (-not $Goi -and $dungThuMucNay -and ($CaiLai -or -not $laChinhNo)) {
        $ThuMucGoi = $thuMucNay
    } elseif (-not $Goi) {
        $Goi = Find-GoiMoi $ThuMucCai $(if ($CaiLai) { $null } else { $banCai })
        if (-not $Goi) {
            if ($CaiLai) {
                Write-Host 'Chưa thấy gói VanPhongAI-v….zip ở Tải xuống, Màn hình nền.'
            } else {
                Write-Host ("Đang dùng bản {0}. Chưa thấy gói mới hơn ở Tải xuống, Màn hình nền." -f $banCai)
            }
            if ($KhongHoi) { exit $(if ($CaiLai) { 1 } else { 0 }) }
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
    if ($banMoi -eq $banCai -and -not $CaiLai) {
        Write-Host ("Máy đã ở bản {0}, không cần cập nhật." -f $banCai)
        Stop-Cua 0
    }
    if ($null -ne $banGanNhat -and $banMoi -lt $banGanNhat) {
        Write-Host ("Gói này là bản {0}, cũ hơn bản đang dùng {1}. Không đổi gì." -f $banMoi, $banGanNhat)
        if ($CaiLai) { Write-Host ("Tải gói bản {0} trở lên rồi nhấp đúp CAP-NHAT.cmd trong đó." -f $banGanNhat) }
        Stop-Cua 1
    }

    if (-not $CaiLai) { Write-Host ("  Đang dùng : {0}" -f $banCai) }
    Write-Host ("  Bản mới   : {0}  ({1})" -f $banMoi, $nguon)
    Write-Host ("  Cài vào   : {0}" -f $ThuMucCai)
    Write-Host '  Dữ liệu công ty, bot Telegram, truy cập từ xa được giữ nguyên. Web tạm ngừng khoảng 1 phút.'
    if (-not $CaiLai) { Write-Host '  Lỗi giữa chừng thì tự quay về bản đang dùng.' }
    if (-not $KhongHoi) {
        Write-Host '  Bắt đầu sau 5 giây. Chưa muốn làm bây giờ thì đóng cửa sổ này.'
        Start-Sleep -Seconds 5
    }

    # Gói .zip gửi qua Zalo hay thiếu tệp .sha256 đi kèm: giải nén (Windows tự kiểm lỗi tệp) rồi dùng như thư mục.
    $tam = ''
    if ($ThuMucGoi -and $ThuMucGoi.TrimEnd('\') -ieq $ThuMucCai) {
        # Gói mới được giải nén vào đúng chỗ cài cũ: chép ra ngoài làm nguồn, vì thư mục này sắp được thay.
        $tam = Join-Path ($ThuMucCai + '-cap-nhat') ('goi-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
        $dich = Join-Path $tam "VanPhongAI-v$banMoi"
        New-Item -ItemType Directory -Path $dich -Force | Out-Null
        $null = & robocopy.exe $ThuMucGoi $dich /E /XD node_modules .git /R:2 /W:1 /NFL /NDL /NJH /NJS /NP
        if ($LASTEXITCODE -ge 8) {
            Write-Host 'Không chép được gói ra chỗ tạm (ổ đĩa đầy?). Chưa đổi gì.'
            Stop-Cua 1
        }
        $ThuMucGoi = $dich
    }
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
    if ($CaiLai) { $ts += '-CaiLai' }
    $ma = 1
    try {
        if ($laQuanTri -or $BoQuaDichVu) {
            $p = Start-Process -FilePath 'powershell.exe' -ArgumentList ($ts -join ' ') -PassThru -NoNewWindow
        } else {
            Write-Host 'Windows sẽ hỏi quyền quản trị: bấm Yes.'
            $p = Start-Process -FilePath 'powershell.exe' -ArgumentList ($ts -join ' ') -Verb RunAs -PassThru
        }
        # Không dùng Start-Process -Wait: nó chờ cả tiến trình con, mà web vừa bật thì chạy mãi nên cửa sổ này sẽ treo.
        $null = $p.Handle
        $p.WaitForExit()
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
        if ($CaiLai) {
            Write-Host 'Chưa cài lại được phần mềm. Dữ liệu công ty còn nguyên. Kiểm mạng rồi nhấp đúp CAP-NHAT.cmd lần nữa.'
        } elseif ($ma -eq 2) {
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
    if ($CaiLai) { Write-Host ("  ĐÃ CÀI LẠI bản {0}. Công ty và bộ nhớ giữ nguyên." -f $banSau) }
    else { Write-Host ("  ĐÃ CẬP NHẬT: {0} -> {1}" -f $banCai, $banSau) }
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
if ($CaiLai) { $capNhat += '-CaiLai' }
$ErrorActionPreference = 'Continue'
& powershell.exe @capNhat
exit $LASTEXITCODE
