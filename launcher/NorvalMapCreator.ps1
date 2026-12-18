# Norval Map Creator: pick the map to work on, or create a new one from the template.
# Then opens Blender with the Norval Map Creator panel (and the bridge if enabled).
$ErrorActionPreference = 'Stop'
$Here   = Split-Path -Parent $MyInvocation.MyCommand.Path
$Repo   = Split-Path -Parent $Here
$Config = Get-Content (Join-Path $Repo 'config.json') -Raw | ConvertFrom-Json
$Blender = $Config.blender_exe
$Maps    = $Config.maps_dir
$Template = Join-Path $Repo 'template\Template_Map_Norval.blend'
New-Item -ItemType Directory -Force $Maps | Out-Null
$Host.UI.RawUI.WindowTitle = 'Norval Map Creator'

function Get-Maps {
    # existing maps in the maps folder (and extra folders from config); never backups
    $all = @(Get-ChildItem $Maps -Filter *.blend -File -ErrorAction SilentlyContinue)
    foreach ($extra in @($Config.extra_maps)) { if ($extra -and (Test-Path $extra)) { $all += Get-Item $extra } }
    $all | Where-Object { $_.Name -notmatch '_avant_|_backup|autosave|\.blend\d' } | Sort-Object LastWriteTime -Descending
}
function Open-Map($path) { Start-Process $Blender -ArgumentList ('"' + $path + '"') }

while ($true) {
    Clear-Host
    Write-Host ''
    Write-Host '  ==============================================================' -ForegroundColor DarkCyan
    Write-Host '   NORVAL MAP CREATOR' -ForegroundColor Cyan
    Write-Host '   Blender' -ForegroundColor DarkGray
    Write-Host '  ==============================================================' -ForegroundColor DarkCyan
    Write-Host ''
    Write-Host '   MAPS' -ForegroundColor White
    $maps = @(Get-Maps)
    if (-not $maps.Count) { Write-Host '   (no map yet)' -ForegroundColor DarkGray }
    for ($i = 0; $i -lt $maps.Count; $i++) {
        $c = $maps[$i]
        $taille = if ($c.Length -ge 1GB) { '{0:N2} GB' -f ($c.Length / 1GB) } elseif ($c.Length -ge 1MB) { '{0:N1} MB' -f ($c.Length / 1MB) } else { '{0:N0} KB' -f ($c.Length / 1KB) }
        Write-Host ("  {0,2}  " -f ($i + 1)) -NoNewline -ForegroundColor Black -BackgroundColor Yellow
        Write-Host ("  {0}" -f $c.BaseName) -ForegroundColor White
        Write-Host ("       Path     : {0}" -f $c.FullName) -ForegroundColor DarkGray
        Write-Host ("       Size     : {0,-12} Modified : {1:yyyy-MM-dd HH:mm}" -f $taille, $c.LastWriteTime) -ForegroundColor DarkGray
        Write-Host ''
    }
    Write-Host ''
    Write-Host '   N. ' -NoNewline -ForegroundColor Green; Write-Host 'New map (from template)'
    Write-Host '   Q. ' -NoNewline -ForegroundColor Red;   Write-Host 'Quit'
    Write-Host ''
    $choice = (Read-Host '  Your choice').Trim()
    if ($choice -match '^[qQ]$') { exit }
    if ($choice -match '^[nN]$') {
        $name = ((Read-Host '  New map name (letters, digits, underscores)').Trim() -replace '[^\w\-]', '_').Trim('_')
        if (-not $name) { continue }
        $target = Join-Path $Maps ($name + '.blend')
        if (Test-Path $target) { Write-Host "  A map named '$name' already exists: pick it from the list." -ForegroundColor Red; Start-Sleep 3; continue }
        Copy-Item $Template $target
        Write-Host "  Map created: $target" -ForegroundColor Green
        Open-Map $target; exit
    }
    $n = 0
    if ([int]::TryParse($choice, [ref]$n) -and $n -ge 1 -and $n -le $maps.Count) {
        Write-Host "  Opening $($maps[$n - 1].BaseName)..." -ForegroundColor Green
        Open-Map $maps[$n - 1].FullName; exit
    }
    Write-Host '  Unknown choice.' -ForegroundColor Red; Start-Sleep 1
}