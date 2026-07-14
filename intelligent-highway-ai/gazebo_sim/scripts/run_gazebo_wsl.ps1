$ErrorActionPreference = "Stop"

$projectWindows = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$wslStatus = & wsl.exe --status 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Error "WSL is not installed. Run 'wsl --install -d Ubuntu-24.04' in Administrator PowerShell, then restart Windows."
}

$projectLinux = (& wsl.exe wslpath -a $projectWindows).Trim()
if (-not $projectLinux) {
    Write-Error "Could not convert the project path for WSL."
}

& wsl.exe bash -lc "cd '$projectLinux' && chmod +x scripts/*.sh && ./scripts/run_gazebo.sh"
