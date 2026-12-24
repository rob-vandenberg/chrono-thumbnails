# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg

# --- Version ------------------------------------------------------------
# windows_ffmpeg.ps1 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

# Puts ffmpeg and ffprobe of this computer, with their terms, in the folder given: the setup installs them on a computer that has none.
param([Parameter(Mandatory)][string]$Folder)
$ErrorActionPreference = 'Stop'
$Command = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
if (-not $Command) { Write-Output 'ffmpeg was not found on the PATH of this computer.'; exit 1 }
$File = Get-Item $Command.Source
if ($File.Target) { $File = Get-Item @($File.Target)[0] }  # winget puts a link on the PATH
$Bin = $File.DirectoryName
if (-not (Test-Path "$Bin\ffprobe.exe")) { Write-Output "ffprobe.exe is not next to $($File.FullName)."; exit 1 }
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
Copy-Item "$Bin\ffmpeg.exe", "$Bin\ffprobe.exe" $Folder
$About = Split-Path -Parent $Bin
foreach ($Name in 'LICENSE', 'README.txt') {
    if (Test-Path "$About\$Name") { Copy-Item "$About\$Name" $Folder }
    else { Set-Content "$Folder\$Name" 'ffmpeg is free software under the GNU GPL; its source: https://ffmpeg.org/download.html' }
}
Write-Output 'ffmpeg is ready for the setup.'
exit 0
