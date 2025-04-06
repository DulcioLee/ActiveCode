# Citrix Workspace Environment Audit Script
Write-Host "=== Citrix Workspace Audit ===" -ForegroundColor Cyan

# 1. Check if Citrix Workspace App is installed
$workspace = Get-WmiObject -Class Win32_Product | Where-Object { $_.Name -like "*Citrix Workspace*" }
if ($workspace) {
    Write-Host "✔ Citrix Workspace App Installed: $($workspace.Name) - $($workspace.Version)"
} else {
    Write-Host "✘ Citrix Workspace App not found." -ForegroundColor Yellow
}

# 2. Check for Citrix processes running
$citrixProcesses = Get-Process | Where-Object { $_.Name -like "wfcrun32" -or $_.Name -like "SelfService*" -or $_.Name -like "Receiver*" }
if ($citrixProcesses) {
    Write-Host "✔ Citrix Processes Running:"
    $citrixProcesses | ForEach-Object { Write-Host " - $($_.ProcessName) (PID: $($_.Id))" }
} else {
    Write-Host "✘ No Citrix-specific processes running."
}

# 3. Check for Citrix services
$citrixServices = Get-Service | Where-Object { $_.Name -like "*Citrix*" }
if ($citrixServices) {
    Write-Host "✔ Citrix Services:"
    $citrixServices | Format-Table DisplayName, Status, StartType -AutoSize
} else {
    Write-Host "✘ No Citrix services found."
}

# 4. Look for Citrix-related Group Policies
$registryPaths = @(
    "HKLM:\Software\Policies\Citrix",
    "HKCU:\Software\Policies\Citrix"
)

Write-Host "✔ Checking for Citrix Group Policies..."
foreach ($path in $registryPaths) {
    if (Test-Path $path) {
        Write-Host " - Found GPO settings at $path"
        Get-ItemProperty -Path $path | Format-List
    } else {
        Write-Host " - No GPO settings at $path"
    }
}

# 5. Check for Session Recording or VDA components
$vdaInstalled = Get-WmiObject -Class Win32_Product | Where-Object { $_.Name -match "Citrix.*(VDA|Session Recording)" }
if ($vdaInstalled) {
    Write-Host "⚠ VDA or Session Recording Component Detected:"
    $vdaInstalled | Format-Table Name, Version
} else {
    Write-Host "✔ No Citrix VDA or Session Recording detected."
}

Write-Host "`nAudit complete." -ForegroundColor Green
