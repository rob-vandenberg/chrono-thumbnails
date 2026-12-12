; --- Version ------------------------------------------------------------
; chrono-thumbnails.iss 3.1.147
; --- Version history ----------------------------------------------------
; v3.1.147: The computer's language is written to language.txt beside the program, the default language at the first start (D-037)
; v1.2.87: The file names use hyphens: chrono-thumbnails-<version>-amd64.deb, -x86_64.rpm and -x64-setup.exe (the master scripts); LICENSE also goes next to the program (the owner)
; v1.2.86: The application icon is art/chrono-thumbnails.svg (G-51): the packages install it and the Windows icon is made from it at every build
; v0.0.51: Initial: the Windows setup (Inno Setup 6), made by packaging\build_windows.ps1; installs ffmpeg and ffprobe
;          next to the program only when the computer has none on its PATH (D-021)
;
; packaging\build_windows.ps1 passes Version (from pyproject.toml), Source (the program folder Nuitka made) and Ffmpeg (the
; folder with ffmpeg.exe, ffprobe.exe and their LICENSE). The AppId must never change: Windows recognises updates and the
; uninstaller by it.

#ifndef Version
  #error Version is not given: run packaging\build_windows.ps1
#endif
#ifndef Source
  #error Source is not given: run packaging\build_windows.ps1
#endif
#ifndef Ffmpeg
  #error Ffmpeg is not given: run packaging\build_windows.ps1
#endif

[Setup]
AppId={{6C1E0B57-3F2A-4D8E-9B71-2E5A8C4D9F13}
AppName=Chrono Thumbnails
AppVersion={#Version}
AppVerName=Chrono Thumbnails {#Version}
AppPublisher=Rob Vandenberg
AppPublisherURL=https://github.com/rob-vandenberg/chrono-thumbnails
AppSupportURL=https://github.com/rob-vandenberg/chrono-thumbnails/issues
DefaultDirName={autopf}\Chrono Thumbnails
DefaultGroupName=Chrono Thumbnails
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
OutputBaseFilename=chrono-thumbnails-{#Version}-x64-setup
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\chrono-thumbnails.exe
UninstallDisplayName=Chrono Thumbnails
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
; Installs for all users (asks for administrator rights); the person may choose to install for themselves only.
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
; The licence of Chrono Thumbnails next to the program, as the Linux packages carry it (the owner, 8 December 2026).
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
; ffmpeg and ffprobe only when the computer has none: the program looks next to itself first, then on the PATH.
Source: "{#Ffmpeg}\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\LICENSE"; DestDir: "{app}\ffmpeg"; DestName: "LICENSE.txt"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\README.txt"; DestDir: "{app}\ffmpeg"; Flags: ignoreversion; Check: NoFfmpegOnPath

[UninstallDelete]
Type: files; Name: "{app}\language.txt"

[Icons]
Name: "{autoprograms}\Chrono Thumbnails"; Filename: "{app}\chrono-thumbnails.exe"
Name: "{autodesktop}\Chrono Thumbnails"; Filename: "{app}\chrono-thumbnails.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\chrono-thumbnails.exe"; Description: "{cm:LaunchProgram,Chrono Thumbnails}"; Flags: nowait postinstall skipifsilent
; After an update the setup runs silently and opens Chrono Thumbnails again (D-032)
Filename: "{app}\chrono-thumbnails.exe"; Flags: nowait runasoriginaluser; Check: WizardSilent

[Code]
{ True when a folder of the PATH (the machine's and the person's) holds the program. }
function OnPath(const Name: String): Boolean;
var
  Folders, Folder: String;
  Position: Integer;
begin
  Result := False;
  Folders := GetEnv('PATH') + ';';
  while (not Result) and (Length(Folders) > 0) do
  begin
    Position := Pos(';', Folders);
    Folder := Trim(Copy(Folders, 1, Position - 1));
    Delete(Folders, 1, Position);
    if (Folder <> '') and FileExists(AddBackslash(RemoveQuotes(Folder)) + Name) then
      Result := True;
  end;
end;

{ ffmpeg is installed along when either program is missing from the PATH. }
function NoFfmpegOnPath: Boolean;
begin
  Result := not (OnPath('ffmpeg.exe') and OnPath('ffprobe.exe'));
end;

{ The computer's language, as Windows names it (nl-NL, en-US), written beside the program when it is installed: Chrono Thumbnails
  takes it as its default language at its first start for each person (the application requirements 8.1.8, D-037). }
function GetUserDefaultUILanguage: Word;
  external 'GetUserDefaultUILanguage@kernel32.dll stdcall';
function LCIDToLocaleName(Locale: Cardinal; Name: String; Size: Integer; Flags: Cardinal): Integer;
  external 'LCIDToLocaleName@kernel32.dll stdcall';

procedure CurStepChanged(CurStep: TSetupStep);
var
  Name: String;
  Written: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    Name := StringOfChar(' ', 85);
    Written := LCIDToLocaleName(GetUserDefaultUILanguage, Name, 85, 0);
    if Written > 1 then
      SaveStringToFile(ExpandConstant('{app}\language.txt'), Copy(Name, 1, Written - 1), False);
  end;
end;
