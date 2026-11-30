# Start without requiring Python beforehand. Never opens credential files.
[CmdletBinding()]
param(
    [switch]$FunctionsOnly,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$AppArguments
)

$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$OutputEncoding = [Console]::OutputEncoding
$Root = Split-Path -Parent $PSScriptRoot
$PythonProbe = 'import sys,struct,venv,ensurepip; sys.exit(0 if (3,12)<=sys.version_info[:2]<=(3,13) and struct.calcsize(chr(80))==8 else 1)'

function Test-CompatiblePython([string]$Executable) {
    if (-not $Executable -or $Executable -match '\\Microsoft\\WindowsApps\\') { return $false }
    try {
        & $Executable -c $PythonProbe 1>$null 2>$null
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

function Find-CompatiblePython {
    $candidates = @((Join-Path $Root '.venv\Scripts\python.exe'))
    $managed = Join-Path $Root '.runtime\python'
    if (Test-Path -LiteralPath $managed) {
        $candidates += @(Get-ChildItem -LiteralPath $managed -Filter python.exe -Recurse -File | Select-Object -ExpandProperty FullName)
    }
    foreach ($name in @('python3.13', 'python3.12', 'python', 'python3')) {
        $command = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue
        if ($command) { $candidates += @($command | Select-Object -ExpandProperty Source) }
    }
    # Listing installed runtimes does not trigger the launcher's automatic install.
    $launcher = Get-Command py -CommandType Application -ErrorAction SilentlyContinue
    if ($launcher) {
        try {
            $listing = @(& $launcher.Source --list-paths 2>$null)
            foreach ($line in $listing) {
                if ($line -match '(?i)([A-Z]:\\.*python\.exe)\s*$') { $candidates += $Matches[1].Trim() }
            }
        } catch { }
    }
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-CompatiblePython $candidate) { return $candidate }
    }
    return $null
}

function Install-LocalPython {
    Write-Host 'Chưa có Python 3.12–3.13 phù hợp. Đang tải Python 3.13 riêng cho LimitLock…'
    $runtime = Join-Path $Root '.runtime'
    New-Item -ItemType Directory -Path $runtime -Force | Out-Null
    $env:UV_UNMANAGED_INSTALL = Join-Path $runtime 'uv'
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $runtime 'python'
    $env:UV_PYTHON_BIN_DIR = Join-Path $runtime 'bin'
    $env:UV_PYTHON_INSTALL_BIN = 'false'
    $env:UV_PYTHON_NO_REGISTRY = 'true'
    $env:UV_CACHE_DIR = Join-Path $runtime 'cache'
    $uv = Join-Path $env:UV_UNMANAGED_INSTALL 'uv.exe'
    if (-not (Test-Path -LiteralPath $uv)) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $installer = Join-Path $runtime 'install-uv.ps1'
        Invoke-WebRequest -Uri 'https://astral.sh/uv/install.ps1' -OutFile $installer -UseBasicParsing -TimeoutSec 120
        & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $installer | Out-Host
        if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $uv)) { throw 'runtime-install-failed' }
    }
    & $uv python install 3.13 --no-progress | Out-Host
    if ($LASTEXITCODE -ne 0) { throw 'python-download-failed' }
    $python = @(& $uv python find --managed-python --no-python-downloads 3.13)
    if ($LASTEXITCODE -ne 0 -or $python.Count -ne 1 -or -not (Test-CompatiblePython $python[0])) {
        throw 'python-check-failed'
    }
    return $python[0]
}

function Start-Application([string]$Python, [string[]]$Arguments) {
    & $Python (Join-Path $Root 'tools\bootstrap.py') @Arguments | Out-Host
    return $LASTEXITCODE
}

function Invoke-LimitLock([string[]]$Arguments) {
    try {
        Set-Location -LiteralPath $Root
        Write-Host '[1/3] Kiểm tra Python; nếu thiếu sẽ tự tải vào thư mục dự án.'
        $python = Find-CompatiblePython
        if (-not $python) { $python = Install-LocalPython }
        return Start-Application $python $Arguments
    } catch {
        Write-Host 'Không tải/khởi động được Python. Kiểm tra Internet và quyền ghi thư mục, rồi chạy lại run.bat. Có thể tự cài Python 3.13 từ python.org.'
        return 1
    }
}

if (-not $FunctionsOnly) { exit (Invoke-LimitLock $AppArguments) }
