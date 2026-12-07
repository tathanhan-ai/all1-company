<#
.SYNOPSIS
  Bật / tắt / xem tự đăng nhập Windows để Claude Desktop tự chạy lại sau khi máy khởi động lại (docs/21, giai đoạn 4).

.DESCRIPTION
  Claude Desktop là ứng dụng có giao diện: chỉ chạy khi có người đăng nhập Windows. Sau khi VPS khởi động lại,
  nếu không ai đăng nhập thì Trực ban không vào ca được (web báo "Cần đăng nhập Remote Desktop 1 lần").
  Tự đăng nhập giải quyết việc này, đổi lại một rủi ro bảo mật:

    * Mật khẩu Windows được lưu dạng bí mật LSA "DefaultPassword" (không lưu chữ thường trong registry).
      Người có quyền quản trị trên máy vẫn đọc lại được bí mật này.
    * Ai mở được màn hình máy (console VPS, máy thật) là vào thẳng tài khoản, không cần mật khẩu.

  Chỉ bật khi chủ máy hiểu rủi ro và gõ đúng "đồng ý". Chủ máy tự gõ mật khẩu; script kiểm mật khẩu đúng rồi mới lưu.
  Cần PowerShell chạy bằng quyền quản trị (Run as Administrator) để bật hoặc tắt.

.PARAMETER Bat
  Bật tự đăng nhập cho tài khoản hiện tại (hoặc -TaiKhoan).

.PARAMETER Tat
  Tắt tự đăng nhập và xoá bí mật LSA "DefaultPassword".

.PARAMETER TrangThai
  Chỉ xem trạng thái (mặc định khi không truyền gì). Không đọc mật khẩu.

.PARAMETER DryRun
  Với -Bat / -Tat: in việc sẽ làm, không hỏi, không ghi gì.

.EXAMPLE
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\tu-dang-nhap.ps1 -TrangThai
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\tu-dang-nhap.ps1 -Bat
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\tu-dang-nhap.ps1 -Tat
#>
[CmdletBinding()]
param(
    [switch]$Bat,
    [switch]$Tat,
    [switch]$TrangThai,
    [string]$TaiKhoan = '',
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$WinlogonKey = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Winlogon'
$SecretName = 'DefaultPassword'
$ConsentWords = @('đồng ý', 'dong y')

if ($Bat -and $Tat) {
    Write-Host 'LỖI: chọn một trong -Bat hoặc -Tat.'
    exit 2
}

function Get-TrangThaiTuDangNhap {
    $props = Get-ItemProperty -LiteralPath $WinlogonKey -ErrorAction SilentlyContinue
    $bat = $false
    if ($props -and $props.PSObject.Properties['AutoAdminLogon']) { $bat = ([string]$props.AutoAdminLogon -eq '1') }
    $user = if ($props -and $props.PSObject.Properties['DefaultUserName']) { [string]$props.DefaultUserName } else { '' }
    $domain = if ($props -and $props.PSObject.Properties['DefaultDomainName']) { [string]$props.DefaultDomainName } else { '' }
    $plain = [bool]($props -and $props.PSObject.Properties['DefaultPassword'])
    [pscustomobject]@{ bat = $bat; tai_khoan = $user; mien = $domain; mat_khau_chu_thuong = $plain }
}

function Show-TrangThai {
    $t = Get-TrangThaiTuDangNhap
    if ($t.bat) {
        Write-Host ("Tự đăng nhập: ĐANG BẬT cho {0}\{1}." -f $t.mien, $t.tai_khoan)
    } else {
        Write-Host 'Tự đăng nhập: TẮT. Sau khi máy khởi động lại cần đăng nhập Remote Desktop 1 lần để Claude Desktop chạy.'
    }
    if ($t.mat_khau_chu_thuong) {
        Write-Host 'CẢNH BÁO: registry đang có mật khẩu dạng chữ thường (DefaultPassword). Chạy -Bat lại hoặc -Tat để xoá.'
    }
    return $t
}

function Test-LaQuanTri {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Initialize-LsaHelper {
    if ('VanPhongAi.LsaSecret' -as [type]) { return }
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

namespace VanPhongAi {
    public static class LsaSecret {
        [StructLayout(LayoutKind.Sequential)]
        private struct LSA_UNICODE_STRING { public ushort Length; public ushort MaximumLength; public IntPtr Buffer; }

        [StructLayout(LayoutKind.Sequential)]
        private struct LSA_OBJECT_ATTRIBUTES {
            public int Length; public IntPtr RootDirectory; public IntPtr ObjectName; public uint Attributes;
            public IntPtr SecurityDescriptor; public IntPtr SecurityQualityOfService;
        }

        [DllImport("advapi32.dll")]
        private static extern uint LsaOpenPolicy(IntPtr SystemName, ref LSA_OBJECT_ATTRIBUTES ObjectAttributes, uint DesiredAccess, out IntPtr PolicyHandle);
        [DllImport("advapi32.dll")]
        private static extern uint LsaStorePrivateData(IntPtr PolicyHandle, ref LSA_UNICODE_STRING KeyName, IntPtr PrivateData);
        [DllImport("advapi32.dll")]
        private static extern uint LsaNtStatusToWinError(uint Status);
        [DllImport("advapi32.dll")]
        private static extern uint LsaClose(IntPtr PolicyHandle);

        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        private static extern bool LogonUser(string user, string domain, IntPtr password, int logonType, int provider, out IntPtr token);
        [DllImport("kernel32.dll")]
        private static extern bool CloseHandle(IntPtr handle);

        private const uint POLICY_CREATE_SECRET = 0x20;
        private const uint POLICY_ALL_ACCESS = 0x000F0FFF;

        private static LSA_UNICODE_STRING Text(string value, out IntPtr buffer) {
            buffer = Marshal.StringToHGlobalUni(value);
            LSA_UNICODE_STRING s = new LSA_UNICODE_STRING();
            s.Buffer = buffer; s.Length = (ushort)(value.Length * 2); s.MaximumLength = (ushort)(value.Length * 2 + 2);
            return s;
        }

        // passwordUnicode: from Marshal.SecureStringToGlobalAllocUnicode; IntPtr.Zero deletes the secret.
        public static int Store(string keyName, IntPtr passwordUnicode, int passwordChars) {
            LSA_OBJECT_ATTRIBUTES attrs = new LSA_OBJECT_ATTRIBUTES();
            attrs.Length = Marshal.SizeOf(typeof(LSA_OBJECT_ATTRIBUTES));
            IntPtr policy;
            uint status = LsaOpenPolicy(IntPtr.Zero, ref attrs, POLICY_ALL_ACCESS | POLICY_CREATE_SECRET, out policy);
            if (status != 0) return (int)LsaNtStatusToWinError(status);
            IntPtr keyBuf; IntPtr dataStruct = IntPtr.Zero;
            LSA_UNICODE_STRING key = Text(keyName, out keyBuf);
            try {
                if (passwordUnicode != IntPtr.Zero) {
                    LSA_UNICODE_STRING data = new LSA_UNICODE_STRING();
                    data.Buffer = passwordUnicode; data.Length = (ushort)(passwordChars * 2); data.MaximumLength = (ushort)(passwordChars * 2);
                    dataStruct = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(LSA_UNICODE_STRING)));
                    Marshal.StructureToPtr(data, dataStruct, false);
                }
                status = LsaStorePrivateData(policy, ref key, dataStruct);
                if (status == 0xC0000034 && passwordUnicode == IntPtr.Zero) return 0; // nothing to delete
                return status == 0 ? 0 : (int)LsaNtStatusToWinError(status);
            } finally {
                if (dataStruct != IntPtr.Zero) Marshal.FreeHGlobal(dataStruct);
                Marshal.FreeHGlobal(keyBuf);
                LsaClose(policy);
            }
        }

        public static bool CheckPassword(string user, string domain, IntPtr passwordUnicode) {
            IntPtr token;
            bool ok = LogonUser(user, domain, passwordUnicode, 2 /* INTERACTIVE */, 0, out token);
            if (ok) CloseHandle(token);
            return ok;
        }
    }
}
'@
}

function Get-TaiKhoan {
    if (-not [string]::IsNullOrWhiteSpace($TaiKhoan)) {
        if ($TaiKhoan -match '^(?<d>[^\\]+)\\(?<u>.+)$') { return @($Matches['d'], $Matches['u']) }
        return @($env:COMPUTERNAME, $TaiKhoan)
    }
    $dom = if ($env:USERDOMAIN) { $env:USERDOMAIN } else { $env:COMPUTERNAME }
    return @($dom, $env:USERNAME)
}

function Remove-MatKhauChuThuong {
    $props = Get-ItemProperty -LiteralPath $WinlogonKey -ErrorAction SilentlyContinue
    if ($props -and $props.PSObject.Properties['DefaultPassword']) {
        Remove-ItemProperty -LiteralPath $WinlogonKey -Name 'DefaultPassword' -ErrorAction SilentlyContinue
    }
}

function Enable-TuDangNhap {
    $domain, $user = Get-TaiKhoan
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ hỏi chữ 'đồng ý', hỏi mật khẩu của {0}\{1}, kiểm mật khẩu, lưu bí mật LSA '{2}'," -f $domain, $user, $SecretName)
        Write-Host '          đặt AutoAdminLogon=1, DefaultUserName, DefaultDomainName và xoá DefaultPassword chữ thường (nếu có).'
        return 0
    }
    if (-not (Test-LaQuanTri)) {
        Write-Host 'LỖI: cần mở PowerShell bằng quyền quản trị (Run as Administrator) để bật tự đăng nhập.'
        return 3
    }
    Write-Host ''
    Write-Host '=== BẬT TỰ ĐĂNG NHẬP WINDOWS ==='
    Write-Host ("Tài khoản: {0}\{1}" -f $domain, $user)
    Write-Host 'Lợi ích : máy khởi động lại là tự vào Windows, Claude Desktop tự chạy, Trực ban tự vào ca.'
    Write-Host 'Rủi ro  : ai mở được màn hình máy (console VPS, máy thật) là vào thẳng tài khoản này.'
    Write-Host '          Mật khẩu lưu dạng bí mật LSA; người có quyền quản trị trên máy vẫn đọc lại được.'
    Write-Host 'Gỡ bất cứ lúc nào: tu-dang-nhap.ps1 -Tat'
    $ans = Read-Host 'Gõ đúng "đồng ý" để bật (gõ khác = huỷ)'
    $norm = ([string]$ans).Trim().ToLowerInvariant().Normalize([Text.NormalizationForm]::FormC)
    if ($ConsentWords -notcontains $norm) {
        Write-Host 'Đã huỷ. Không thay đổi gì.'
        return 1
    }
    $p1 = Read-Host -AsSecureString ("Mật khẩu Windows của {0}" -f $user)
    $p2 = Read-Host -AsSecureString 'Gõ lại mật khẩu'
    $b1 = [Runtime.InteropServices.Marshal]::SecureStringToGlobalAllocUnicode($p1)
    $b2 = [Runtime.InteropServices.Marshal]::SecureStringToGlobalAllocUnicode($p2)
    try {
        $same = ($p1.Length -eq $p2.Length)
        if ($same) {
            for ($i = 0; $i -lt $p1.Length * 2; $i++) {
                if ([Runtime.InteropServices.Marshal]::ReadByte($b1, $i) -ne [Runtime.InteropServices.Marshal]::ReadByte($b2, $i)) { $same = $false; break }
            }
        }
        if (-not $same -or $p1.Length -eq 0) {
            Write-Host 'Hai lần gõ không khớp (hoặc để trống). Không thay đổi gì.'
            return 1
        }
        Initialize-LsaHelper
        if (-not [VanPhongAi.LsaSecret]::CheckPassword($user, $domain, $b1)) {
            Write-Host 'Mật khẩu không đúng (Windows từ chối đăng nhập thử). Không thay đổi gì.'
            return 1
        }
        $rc = [VanPhongAi.LsaSecret]::Store($SecretName, $b1, $p1.Length)
        if ($rc -ne 0) {
            Write-Host ("LỖI: không lưu được bí mật LSA (mã Windows {0}). Không bật tự đăng nhập." -f $rc)
            return 4
        }
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeGlobalAllocUnicode($b1)
        [Runtime.InteropServices.Marshal]::ZeroFreeGlobalAllocUnicode($b2)
        $p1.Dispose(); $p2.Dispose()
    }
    Set-ItemProperty -LiteralPath $WinlogonKey -Name 'DefaultUserName' -Value $user -Type String
    Set-ItemProperty -LiteralPath $WinlogonKey -Name 'DefaultDomainName' -Value $domain -Type String
    Set-ItemProperty -LiteralPath $WinlogonKey -Name 'AutoAdminLogon' -Value '1' -Type String
    Remove-MatKhauChuThuong
    Write-Host '[OK] Đã bật tự đăng nhập. Lần khởi động lại tới máy tự vào Windows, Claude Desktop và Trực ban tự chạy lại.'
    return 0
}

function Disable-TuDangNhap {
    if ($DryRun) {
        Write-Host ("[DRY-RUN] Sẽ đặt AutoAdminLogon=0, xoá bí mật LSA '{0}' và DefaultPassword chữ thường (nếu có)." -f $SecretName)
        return 0
    }
    if (-not (Test-LaQuanTri)) {
        Write-Host 'LỖI: cần mở PowerShell bằng quyền quản trị (Run as Administrator) để tắt tự đăng nhập.'
        return 3
    }
    Set-ItemProperty -LiteralPath $WinlogonKey -Name 'AutoAdminLogon' -Value '0' -Type String
    Remove-MatKhauChuThuong
    Initialize-LsaHelper
    $rc = [VanPhongAi.LsaSecret]::Store($SecretName, [IntPtr]::Zero, 0)
    if ($rc -ne 0) {
        Write-Host ("CẢNH BÁO: đã tắt tự đăng nhập nhưng chưa xoá được bí mật LSA (mã Windows {0})." -f $rc)
        return 4
    }
    Write-Host '[OK] Đã tắt tự đăng nhập và xoá mật khẩu đã lưu.'
    return 0
}

if ($Bat) { exit (Enable-TuDangNhap) }
if ($Tat) { exit (Disable-TuDangNhap) }
$null = Show-TrangThai
exit 0
