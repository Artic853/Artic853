$ErrorActionPreference = "Stop"
$logPath = "C:\Users\shrey\OneDrive\Documents\New project\intelligent-highway-ai\gazebo_sim\wsl_enable.log"
Start-Transcript -Path $logPath -Force

try {
    Write-Host "Enabling Windows Subsystem for Linux..." -ForegroundColor Cyan
    & dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
    if ($LASTEXITCODE -notin @(0, 3010)) {
        throw "Failed to enable Windows Subsystem for Linux. DISM exit code: $LASTEXITCODE"
    }

    Write-Host "Enabling Virtual Machine Platform..." -ForegroundColor Cyan
    & dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
    if ($LASTEXITCODE -notin @(0, 3010)) {
        throw "Failed to enable Virtual Machine Platform. DISM exit code: $LASTEXITCODE"
    }

    @("Microsoft-Windows-Subsystem-Linux", "VirtualMachinePlatform") |
        ForEach-Object { Get-WindowsOptionalFeature -Online -FeatureName $_ } |
        Select-Object FeatureName, State |
        Format-Table -AutoSize

    Write-Host ""
    Write-Host "Windows features are enabled." -ForegroundColor Green
    Write-Host "Restart Windows, then run: wsl --install -d Ubuntu-24.04" -ForegroundColor Yellow
}
finally {
    Stop-Transcript
}
