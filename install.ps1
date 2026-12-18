# Norval Map Creator installer: writes config.json, installs the Blender startup loader, creates the desktop shortcut.
param(
    [string]$BlenderExe = '',
    [string]$MapsDir = '',
    [switch]$Bridge
)
$ErrorActionPreference = 'Stop'
$Repo = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $BlenderExe) {
    $found = Get-ChildItem 'C:\Program Files\Blender Foundation' -Recurse -Filter blender.exe -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | Select-Object -First 1
    $BlenderExe = if ($found) { $found.FullName } else { Read-Host 'Path to blender.exe' }
}
if (-not $MapsDir) { $MapsDir = Join-Path $Repo 'maps' }
New-Item -ItemType Directory -Force $MapsDir | Out-Null
$version = (Split-Path (Split-Path $BlenderExe -Parent) -Leaf) -replace '[^\d\.]', ''
$cfg = [ordered]@{ blender_exe = $BlenderExe; maps_dir = $MapsDir; extra_maps = @(); repo_dir = $Repo; bridge = [bool]$Bridge }
$cfg | ConvertTo-Json | Set-Content (Join-Path $Repo 'config.json') -Encoding UTF8
# Blender startup folder: the loader runs every time Blender starts
$startup = Join-Path $env:APPDATA "Blender Foundation\Blender\$version\scripts\startup"
New-Item -ItemType Directory -Force $startup | Out-Null
Copy-Item (Join-Path $Repo 'blender\norval_startup.py') (Join-Path $startup 'norval_startup.py') -Force
$cfg | ConvertTo-Json | Set-Content (Join-Path $startup 'norval_map_creator.json') -Encoding UTF8
# desktop shortcut
$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Norval Map Creator.lnk'
$w = New-Object -ComObject WScript.Shell; $s = $w.CreateShortcut($lnk)
$s.TargetPath = "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe"
$s.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $Repo 'launcher\NorvalMapCreator.ps1') + '"'
$s.WorkingDirectory = $Repo; $s.IconLocation = "$BlenderExe,0"; $s.Save()
Write-Host "Installed. Blender: $BlenderExe | maps: $MapsDir | startup loader: $startup | shortcut: $lnk" -ForegroundColor Green