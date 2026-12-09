# --- Version ------------------------------------------------------------
# build_windows.ps1 2.0.121
# --- Version history ----------------------------------------------------
# v2.0.121: Qt's own translations go into the program folder, so its own buttons come in the chosen language too (D-033)
# v1.2.87: The file names use hyphens: chrono-thumbnails-<version>-amd64.deb, -x86_64.rpm and -x64-setup.exe (the master scripts)
# v1.2.86: The application icon is art/chrono-thumbnails.svg (G-51): the packages install it and the Windows icon is made from it at every build
# v0.0.51: Initial: the Windows program folder and setup.exe (D-021)
#
# Builds dist\chrono-thumbnails-<version>-x64-setup.exe: Nuitka makes the program folder (Python, Qt and the program;
# nothing needs to be installed by the user), Inno Setup makes the setup with a Start menu entry and an uninstaller. The
# ffmpeg and ffprobe the setup carries are the ones of this computer (found on its PATH), with their LICENSE and README.
# Run in PowerShell: powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
# Needs Python 3.14 (the py launcher), Inno Setup 6 and ffmpeg. See packaging\PACKAGING.md.
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Version = (Select-String -Path "$Root\pyproject.toml" -Pattern '^version = "(.*)"').Matches[0].Groups[1].Value
$Build = "$Root\build\windows"
$Venv = "$Build\venv"

$FfmpegCommand = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
if (-not $FfmpegCommand) { throw "ffmpeg was not found on the PATH of this computer" }
$FfmpegFile = Get-Item $FfmpegCommand.Source
if ($FfmpegFile.Target) { $FfmpegFile = Get-Item @($FfmpegFile.Target)[0] }  # winget puts a link on the PATH (Target: PowerShell 5.1 and 7)
$FfmpegBin = $FfmpegFile.DirectoryName
$FfmpegHome = Split-Path -Parent $FfmpegBin
if (-not (Test-Path "$FfmpegBin\ffprobe.exe")) { throw "ffprobe.exe is not next to $($FfmpegFile.FullName)" }

if (Test-Path $Build) { Remove-Item -Recurse -Force $Build }
New-Item -ItemType Directory -Force -Path $Build, "$Build\ffmpeg", "$Root\dist" | Out-Null
Copy-Item "$FfmpegBin\ffmpeg.exe", "$FfmpegBin\ffprobe.exe" "$Build\ffmpeg"
foreach ($Name in "LICENSE", "README.txt") {
    if (Test-Path "$FfmpegHome\$Name") { Copy-Item "$FfmpegHome\$Name" "$Build\ffmpeg" }
    else { Set-Content "$Build\ffmpeg\$Name" "ffmpeg is free software under the GNU GPL; its source: https://ffmpeg.org/download.html" }
}

py -3.14 -m venv $Venv
& "$Venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
# Nuitka 4.3 corrupts compiled inner functions with PySide6 and Python 3.14 (startup crash, Nuitka issue 4081); 4.2.2 is
# the last good version. Move on to a newer one only after checking that the issue is fixed.
& "$Venv\Scripts\python.exe" -m pip install --quiet $Root nuitka==4.2.2 ordered-set zstandard
if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
# The application icon is art\chrono-thumbnails.svg (G-51): the Windows icon is made from it here, at every build.
$Icon = "$Build\chrono-thumbnails.ico"
$env:QT_QPA_PLATFORM = "offscreen"
& "$Venv\Scripts\python.exe" "$Root\packaging\make_windows_icon.py" "$Root\art\chrono-thumbnails.svg" $Icon
Remove-Item Env:QT_QPA_PLATFORM
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $Icon)) { throw "the Windows icon could not be made from art\chrono-thumbnails.svg" }

& "$Venv\Scripts\python.exe" -m nuitka `
    --mode=standalone `
    --assume-yes-for-downloads `
    --enable-plugin=pyside6 `
    --include-qt-plugins=sensible `
    --include-package=chrono_thumbnails `
    --include-package-data=chrono_thumbnails `
    --include-data-files="$Venv\Lib\site-packages\PySide6\translations\qtbase_*.qm=PySide6\translations\" `
    --include-distribution-metadata=chrono-thumbnails `
    --windows-console-mode=disable `
    --windows-icon-from-ico="$Icon" `
    --product-name="Chrono Thumbnails" `
    --company-name="Chrono Thumbnails" `
    --file-description="Chrono Thumbnails video thumbnail sheets" `
    --product-version=$Version `
    --file-version=$Version `
    --output-dir=$Build `
    --output-filename=chrono-thumbnails.exe `
    "$Root\packaging\chrono_thumbnails_main.py"
if ($LASTEXITCODE -ne 0) { throw "Nuitka failed" }
# Nuitka names the folder after the script; the setup expects chrono-thumbnails.dist.
Rename-Item "$Build\chrono_thumbnails_main.dist" "chrono-thumbnails.dist"

$Iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { throw "Inno Setup 6 (ISCC.exe) was not found" }
& $Iscc "/DVersion=$Version" "/DIconFile=$Icon" "/DSource=$Build\chrono-thumbnails.dist" "/DFfmpeg=$Build\ffmpeg" "/O$Root\dist" "$Root\packaging\chrono-thumbnails.iss"
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed" }
Write-Host "Built: $Root\dist\chrono-thumbnails-${Version}-x64-setup.exe"
