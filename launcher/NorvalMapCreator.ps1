# Norval Games Map Creator: interactive map picker (arrow keys, search, details), or create a new map from the template.
# Then opens Blender; the Norval Map Creator panel loads by itself (startup loader).
$ErrorActionPreference = 'Stop'
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path; $Repo = Split-Path -Parent $Here
$Config  = Get-Content (Join-Path $Repo 'config.json') -Raw | ConvertFrom-Json
$Blender = $Config.blender_exe
$Maps    = $Config.maps_dir
$Modele  = Join-Path $Repo 'template\Template_Map_Norval.blend'
New-Item -ItemType Directory -Force $Maps | Out-Null
$Host.UI.RawUI.WindowTitle = 'Norval Map Creator'

function Get-MapList {
    # existing maps: the maps folder plus extra maps from config.json; never backups
    $l = @(Get-ChildItem $Maps -Filter *.blend -File -ErrorAction SilentlyContinue)
    foreach ($e in @($Config.extra_maps)) { if ($e -and (Test-Path $e)) { $l += Get-Item $e } }
    @($l | Where-Object { $_.Name -notmatch '_avant_|autosave|\.blend\d' } | Sort-Object LastWriteTime -Descending)
}
function Format-Size($b) { if ($b -ge 1GB) { '{0:N2} GB' -f ($b / 1GB) } elseif ($b -ge 1MB) { '{0:N1} MB' -f ($b / 1MB) } else { '{0:N0} KB' -f ($b / 1KB) } }
function Open-Map($path) { Start-Process $Blender -ArgumentList ('"' + $path + '"') }
function Write-At($x, $y, $text, $fg = 'Gray', $bg = $null) {
    [Console]::Write("$([char]27)[$($y + 1);$($x + 1)H")
    $w = [Math]::Max(0, [Console]::WindowWidth - $x - 1)
    $t = if ($text.Length -gt $w) { $text.Substring(0, $w) } else { $text.PadRight($w) }
    if ($bg) { Write-Host $t -NoNewline -ForegroundColor $fg -BackgroundColor $bg } else { Write-Host $t -NoNewline -ForegroundColor $fg }
}
function New-MapPrompt {
    [Console]::CursorVisible = $true; [Console]::Write("$([char]27)[H$([char]27)[2J")
    Write-Host ''; Write-Host '   NEW MAP' -ForegroundColor Cyan; Write-Host '   from Template_Map_Norval' -ForegroundColor DarkGray; Write-Host ''
    if (-not (Test-Path $Modele)) { Write-Host "   Template not found: $Modele" -ForegroundColor Red; Start-Sleep 3; return }
    $name = ((Read-Host '   Map name (letters, digits, underscores)').Trim() -replace '[^\w\-]', '_').Trim('_')
    if (-not $name) { return }
    $target = Join-Path $Maps ($name + '.blend')
    if (Test-Path $target) { Write-Host "   A map named '$name' already exists." -ForegroundColor Red; Start-Sleep 2; return }
    Copy-Item $Modele $target
    Write-Host "   Map created: $target" -ForegroundColor Green; Start-Sleep 1
    Open-Map $target; exit
}

$sel = 0; $top = 0; $filtre = ''
[Console]::CursorVisible = $false
$ESC = [char]27; [Console]::Write("$ESC[?1049h")
try {
    while ($true) {
        $all = Get-MapList
        $maps = @($all | Where-Object { -not $filtre -or $_.BaseName -like "*$filtre*" })
        if ($sel -ge $maps.Count) { $sel = [Math]::Max(0, $maps.Count - 1) }
        $H = [Console]::WindowHeight; $W = [Console]::WindowWidth
        $listH = [Math]::Max(3, $H - 14)
        if ($sel -lt $top) { $top = $sel }; if ($sel -ge $top + $listH) { $top = $sel - $listH + 1 }
        [Console]::Write("$ESC[H$ESC[2J")
        Write-At 2 1 ('=' * ($W - 4)) 'DarkCyan'
        Write-At 3 2 'NORVAL MAP CREATOR' 'Cyan'
        Write-At ($W - 26) 2 'Blender' 'DarkGray'
        Write-At 2 3 ('=' * ($W - 4)) 'DarkCyan'
        Write-At 3 5 ("Search : " + $filtre + "_") 'White'
        Write-At ($W - 30) 5 ("{0} of {1} maps" -f $maps.Count, $all.Count) 'DarkGray'
        Write-At 2 6 ('-' * ($W - 4)) 'DarkGray'
        for ($r = 0; $r -lt $listH; $r++) {
            $i = $top + $r; $y = 7 + $r
            if ($i -ge $maps.Count) { Write-At 3 $y ''; continue }
            $m = $maps[$i]
            $ligne = ("  {0,-34} {1,10}   {2:yyyy-MM-dd HH:mm}" -f $m.BaseName, (Format-Size $m.Length), $m.LastWriteTime)
            if ($i -eq $sel) { Write-At 3 $y ('> ' + $ligne) 'Black' 'Cyan' } else { Write-At 3 $y ('  ' + $ligne) 'Gray' }
        }
        if (-not $maps.Count) { Write-At 5 7 '(no map matches the search)' 'DarkGray' }
        if ($maps.Count -gt $listH) { Write-At ($W - 14) (7 + $listH - 1) ("{0}-{1}" -f ($top + 1), [Math]::Min($top + $listH, $maps.Count)) 'DarkGray' }
        $yd = 7 + $listH + 1
        Write-At 2 $yd ('-' * ($W - 4)) 'DarkGray'
        if ($maps.Count) {
            $m = $maps[$sel]
            Write-At 3 ($yd + 1) ("Map      : " + $m.BaseName) 'White'
            Write-At 3 ($yd + 2) ("Path     : " + $m.FullName) 'DarkGray'
            Write-At 3 ($yd + 3) (("Size     : {0}     Modified : {1:yyyy-MM-dd HH:mm}" -f (Format-Size $m.Length), $m.LastWriteTime)) 'DarkGray'
        }
        Write-At 2 ($H - 2) ' [Up/Down] move   [Enter] open   [Type] search   [Backspace] erase   [Ctrl+N] new map   [Esc] quit ' 'Black' 'DarkGray'
        $k = [Console]::ReadKey($true)
        switch ($k.Key) {
            'UpArrow'   { if ($sel -gt 0) { $sel-- } }
            'DownArrow' { if ($sel -lt $maps.Count - 1) { $sel++ } }
            'PageUp'    { $sel = [Math]::Max(0, $sel - $listH) }
            'PageDown'  { $sel = [Math]::Min([Math]::Max(0, $maps.Count - 1), $sel + $listH) }
            'Home'      { $sel = 0 }
            'End'       { $sel = [Math]::Max(0, $maps.Count - 1) }
            'Escape'    { if ($filtre) { $filtre = '' } else { Clear-Host; exit } }
            'Backspace' { if ($filtre.Length) { $filtre = $filtre.Substring(0, $filtre.Length - 1); $sel = 0 } }
            'Enter'     { if ($maps.Count) { Clear-Host; Write-Host "`n   Opening $($maps[$sel].BaseName)..." -ForegroundColor Green; Open-Map $maps[$sel].FullName; exit } }
            default {
                if (($k.Modifiers -band [ConsoleModifiers]::Control) -and $k.Key -eq 'N') { New-MapPrompt; [Console]::CursorVisible = $false }
                elseif ($k.KeyChar -match '[\w\- ]') { $filtre += $k.KeyChar; $sel = 0 }
            }
        }
    }
} catch {
    [Console]::CursorVisible = $true; Clear-Host
    $log = Join-Path $env:TEMP 'norval_map_creator_error.txt'
    ($_ | Out-String) + $_.ScriptStackTrace | Out-File $log -Encoding UTF8
    Write-Host "
   ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "   Details saved to $log" -ForegroundColor DarkGray
    Read-Host '   Press Enter to close'
} finally { [Console]::CursorVisible = $true; [Console]::Write("$([char]27)[?1049l") }
