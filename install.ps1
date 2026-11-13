# --- Version ------------------------------------------------------------
# install.ps1 0.0.51
# --- Version history ----------------------------------------------------
# v0.0.51: The icon comes from src\chrono_thumbnails\ui\resources\icons\, part of the project (D-021)
# v0.0.36: Initial: makes the Start menu shortcut of Chrono Thumbnails on Windows with its icon
#
# Makes the Start menu shortcut of Chrono Thumbnails for the current user:
#   powershell -ExecutionPolicy Bypass -File install.ps1
# The shortcut starts .venv\Scripts\chrono-thumbnails.exe in this folder and uses
# src\chrono_thumbnails\ui\resources\icons\chrono-thumbnails.ico as its icon.
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Icon = Join-Path $Root "src\chrono_thumbnails\ui\resources\icons\chrono-thumbnails.ico"
$Program = Join-Path $Root ".venv\Scripts\chrono-thumbnails.exe"
$Link = Join-Path ([Environment]::GetFolderPath("Programs")) "Chrono Thumbnails.lnk"

if (-not (Test-Path -LiteralPath $Icon -PathType Leaf)) {
    Write-Error "The icon $Icon is missing; no shortcut made"
    exit 1
}
if (-not (Test-Path -LiteralPath $Program -PathType Leaf)) {
    Write-Error "Chrono Thumbnails is not installed in $Root\.venv; no shortcut made"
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
