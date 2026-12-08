# --- Version ------------------------------------------------------------
# install.ps1 1.2.86
# --- Version history ----------------------------------------------------
# v1.2.86: The icon is made from art\chrono-thumbnails.svg, the application icon (G-51), into build\
# v0.0.51: The icon comes from src\chrono_thumbnails\ui\resources\icons\, part of the project (D-021)
# v0.0.36: Initial: makes the Start menu shortcut of Chrono Thumbnails on Windows with its icon
#
# Makes the Start menu shortcut of Chrono Thumbnails for the current user:
#   powershell -ExecutionPolicy Bypass -File install.ps1
# The shortcut starts .venv\Scripts\chrono-thumbnails.exe in this folder; its icon, build\chrono-thumbnails.ico, is
# made here from art\chrono-thumbnails.svg with packaging\make_windows_icon.py.
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Icon = Join-Path $Root "build\chrono-thumbnails.ico"
$Program = Join-Path $Root ".venv\Scripts\chrono-thumbnails.exe"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Link = Join-Path ([Environment]::GetFolderPath("Programs")) "Chrono Thumbnails.lnk"

if (-not (Test-Path -LiteralPath $Program -PathType Leaf)) {
    Write-Error "Chrono Thumbnails is not installed in $Root\.venv; no shortcut made"
    exit 1
}
New-Item -ItemType Directory -Force -Path (Join-Path $Root "build") | Out-Null
$env:QT_QPA_PLATFORM = "offscreen"
& $Python (Join-Path $Root "packaging\make_windows_icon.py") (Join-Path $Root "art\chrono-thumbnails.svg") $Icon
Remove-Item Env:QT_QPA_PLATFORM
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $Icon -PathType Leaf)) {
    Write-Error "The icon could not be made from art\chrono-thumbnails.svg; no shortcut made"
    exit 1
}

$Shell = New-Object -ComObject WScript.Shell
$Shortcut = $Shell.CreateShortcut($Link)
$Shortcut.TargetPath = $Program
$Shortcut.WorkingDirectory = $Root
$Shortcut.IconLocation = "$Icon,0"
$Shortcut.Description = "Thumbnail sheets of whole folders of videos"
$Shortcut.Save()
Write-Output "Start menu shortcut made: $Link"
