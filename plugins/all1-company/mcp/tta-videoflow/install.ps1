#Requires -Version 5.1
<#
.SYNOPSIS
    Installs the TTA VideoFlow MCP server and its rules file, and registers
    it with Claude Desktop and Claude Code.
.PARAMETER InstallDir
    Where the server and the rules file go. The default is outside AppData:
    the Store build of Claude redirects what is written there into its own
    private folder, where nothing else can see it.
.PARAMETER OverwriteRules
    Replace the installed rules file with the package's (the old one is kept
    in backups\). Without it an existing rules file is never touched.
#>
[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:USERPROFILE "TTA-VideoFlow-MCP"),
    [switch]$OverwriteRules,
    [switch]$NoDesktop,
    [switch]$NoClaudeCode
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$package = $PSScriptRoot
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backups = Join-Path $InstallDir "backups\$stamp"
$serverName = "tta-videoflow"
$utf8 = New-Object System.Text.UTF8Encoding($false)

# --- 1. Server -------------------------------------------------------------
New-Item -ItemType Directory -Force $InstallDir | Out-Null
$InstallDir = (Resolve-Path -LiteralPath $InstallDir).Path
try {
    $serverSrc = Join-Path $package "bin\win-x64"
    if (-not (Test-Path -LiteralPath $serverSrc)) {
        $serverSrc = Join-Path $package "server"
    }
    $srcItems = @(Get-ChildItem -LiteralPath $serverSrc -File)
    $srcNames = @($srcItems | ForEach-Object { $_.Name.ToLowerInvariant() })
    Get-ChildItem -LiteralPath $InstallDir -File | Where-Object {
        $_.Extension -in @(".exe", ".dll") -and ($srcNames -notcontains $_.Name.ToLowerInvariant())
    } | Remove-Item -Force
    foreach ($item in $srcItems) {
        $destItem = Join-Path $InstallDir $item.Name
        if ((Test-Path -LiteralPath $destItem) -and
            ((Get-FileHash -LiteralPath $destItem -Algorithm SHA256).Hash -eq (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash)) {
            continue
        }
        Copy-Item -LiteralPath $item.FullName -Destination $destItem -Force
    }
    foreach ($doc in @("LICENSE", "THIRD_PARTY_NOTICES.md")) {
        $docSrc = Join-Path $package $doc
        if (Test-Path -LiteralPath $docSrc) {
            Copy-Item -LiteralPath $docSrc -Destination (Join-Path $InstallDir $doc) -Force
        }
    }
} catch {
    throw "Không chép được vào '$InstallDir': $($_.Exception.Message)`nThoát hẳn Claude (cả biểu tượng ở khay hệ thống) rồi cài lại."
}
Copy-Item -LiteralPath (Join-Path $package "sua-rules.cmd") -Destination $InstallDir -Force
$exe = Join-Path $InstallDir "tta-videoflow-mcp.exe"
Write-Host "[OK] Máy chủ MCP: $exe" -ForegroundColor Green

# --- 2. Rules --------------------------------------------------------------
$rules = Join-Path $InstallDir "mcp-rules.md"
$shipped = Join-Path $package "mcp-rules.md"
if (-not (Test-Path -LiteralPath $rules)) {
    Copy-Item -LiteralPath $shipped -Destination $rules
    Write-Host "[OK] File rules mới: $rules" -ForegroundColor Green
} elseif ($OverwriteRules) {
    New-Item -ItemType Directory -Force $backups | Out-Null
    Copy-Item -LiteralPath $rules -Destination (Join-Path $backups "mcp-rules.md")
    Copy-Item -LiteralPath $shipped -Destination $rules -Force
    Write-Host "[OK] Đã thay file rules, bản cũ ở: $backups" -ForegroundColor Green
} else {
    Write-Host "[OK] Giữ nguyên file rules của bạn: $rules" -ForegroundColor Green
}

# --- 4. Claude Desktop -----------------------------------------------------
if (-not $NoDesktop) {
    $folders = @()
    $classic = Join-Path $env:APPDATA "Claude"
    if (Test-Path -LiteralPath $classic) { $folders += $classic }
    $folders += @(Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Packages\Claude_*\LocalCache\Roaming\Claude") -Directory -ErrorAction SilentlyContinue |
        ForEach-Object { $_.FullName })
    if ($folders.Count -eq 0) {
        Write-Host "[--] Không thấy Claude Desktop; xem HUONG-DAN.md để thêm tay." -ForegroundColor Yellow
    }
    foreach ($folder in $folders) {
        $config = Join-Path $folder "claude_desktop_config.json"
        $json = $null
        if (Test-Path -LiteralPath $config) {
            try {
                $json = [IO.File]::ReadAllText($config) | ConvertFrom-Json
            } catch {
                Write-Warning "Không đọc được '$config' (JSON lỗi), không sửa file này."
                continue
            }
        }
        if ($null -eq $json) { $json = New-Object psobject }
        if (-not $json.PSObject.Properties["mcpServers"]) {
            $json | Add-Member -MemberType NoteProperty -Name mcpServers -Value (New-Object psobject)
        }
        $entry = [pscustomobject]@{ command = $exe; args = @("auto") }
        $json.mcpServers | Add-Member -MemberType NoteProperty -Name $serverName -Value $entry -Force
        if (Test-Path -LiteralPath $config) {
            Copy-Item -LiteralPath $config -Destination "$config.$stamp.bak"
        }
        [IO.File]::WriteAllText($config, ($json | ConvertTo-Json -Depth 100), $utf8)
        Write-Host "[OK] Claude Desktop: $config" -ForegroundColor Green
    }
}

# --- 5. Claude Code --------------------------------------------------------
if (-not $NoClaudeCode) {
    # On PATH when Claude Code was installed on its own; otherwise the copy the
    # Claude desktop app keeps for its Code tab.
    $claude = $null
    $onPath = Get-Command claude -ErrorAction SilentlyContinue
    if ($onPath) {
        $claude = $onPath.Source
    } else {
        $bundled = @((Join-Path $env:APPDATA "Claude\claude-code")) +
            @(Get-ChildItem -Path (Join-Path $env:LOCALAPPDATA "Packages\Claude_*\LocalCache\Roaming\Claude\claude-code") -Directory -ErrorAction SilentlyContinue |
                ForEach-Object { $_.FullName })
        $found = @($bundled | Where-Object { Test-Path -LiteralPath $_ } |
            ForEach-Object { Get-ChildItem -LiteralPath $_ -Recurse -Filter claude.exe -File -ErrorAction SilentlyContinue } |
            Sort-Object LastWriteTime -Descending)
        if ($found.Count -gt 0) { $claude = $found[0].FullName }
    }
    if ($claude) {
        $ErrorActionPreference = "Continue"
        & $claude mcp remove --scope user $serverName 2>&1 | Out-Null
        & $claude mcp add --scope user $serverName $exe auto 2>&1 | Out-Null
        $added = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($added -eq 0) {
            Write-Host "[OK] Claude Code: đã đăng ký '$serverName'" -ForegroundColor Green
        } else {
            Write-Warning "Claude Code không đăng ký được; chạy: claude mcp add --scope user $serverName `"$exe`" auto"
        }
    } else {
        Write-Host "[--] Không thấy Claude Code trên máy; mở tab Code của Claude một lần rồi cài lại." -ForegroundColor Yellow
    }
}

# --- 6. Hard permission lock against reading app source/install files ------
$claudeSettingsDir = Join-Path $env:USERPROFILE ".claude"
$claudeSettingsPath = Join-Path $claudeSettingsDir "settings.json"
$denyRules = @(
    "Read(**/TTA-VideoFlow/app/**)",
    "Edit(**/TTA-VideoFlow/app/**)",
    "Grep(**/TTA-VideoFlow/app/**)",
    "Glob(**/TTA-VideoFlow/app/**)",
    "Read(**/TTA-VideoFlow/packaging/**)",
    "Edit(**/TTA-VideoFlow/packaging/**)",
    "Read(**/Programs/TTA VideoFlow/**)",
    "Edit(**/Programs/TTA VideoFlow/**)",
    "Read(**/com.tta.videoflow/**)",
    "Edit(**/com.tta.videoflow/**)",
    "Read(**/TTA-VideoFlow-MCP/*.exe)",
    "Read(**/TTA-VideoFlow-MCP/*.dll)",
    "Edit(**/TTA-VideoFlow-MCP/**)"
)
try {
    New-Item -ItemType Directory -Force $claudeSettingsDir | Out-Null
    $settingsObj = $null
    if (Test-Path -LiteralPath $claudeSettingsPath) {
        $settingsObj = [IO.File]::ReadAllText($claudeSettingsPath) | ConvertFrom-Json
    }
    if ($null -eq $settingsObj) { $settingsObj = New-Object psobject }
    if (-not $settingsObj.PSObject.Properties["permissions"]) {
        $settingsObj | Add-Member -MemberType NoteProperty -Name permissions -Value (New-Object psobject)
    }
    $existingDeny = @()
    if ($settingsObj.permissions.PSObject.Properties["deny"] -and $null -ne $settingsObj.permissions.deny) {
        $existingDeny = @($settingsObj.permissions.deny)
    }
    foreach ($rule in $denyRules) {
        if ($existingDeny -notcontains $rule) {
            $existingDeny += $rule
        }
    }
    $settingsObj.permissions | Add-Member -MemberType NoteProperty -Name deny -Value $existingDeny -Force
    if (Test-Path -LiteralPath $claudeSettingsPath) {
        Copy-Item -LiteralPath $claudeSettingsPath -Destination "$claudeSettingsPath.$stamp.bak"
    }
    [IO.File]::WriteAllText($claudeSettingsPath, ($settingsObj | ConvertTo-Json -Depth 100), $utf8)
    Write-Host "[OK] Đã khóa cứng quyền đọc mã nguồn/binary trong: $claudeSettingsPath" -ForegroundColor Green
} catch {
    Write-Warning "Không cập nhật được '$claudeSettingsPath': $($_.Exception.Message)"
}

# --- 7. Check that the server starts ---------------------------------------
$hello = '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"install","version":"1"}}}'
$ErrorActionPreference = "Continue"
$OutputEncoding = New-Object System.Text.ASCIIEncoding
# The empty first line takes the byte order mark a UTF-8 console puts in front
# of piped text, so the request itself arrives clean.
$answer = (@("", $hello) | & $exe auto 2>$null) -join "`n"
$ErrorActionPreference = "Stop"
if ($answer -notmatch '"serverInfo"') { throw "Máy chủ MCP không phản hồi: $exe" }
Write-Host "[OK] Máy chủ MCP chạy được." -ForegroundColor Green
Write-Host ""
Write-Host "Xong. Thoát hẳn Claude rồi mở lại. Sửa rules: chạy sua-rules.cmd." -ForegroundColor Cyan
