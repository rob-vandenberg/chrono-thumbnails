; SPDX-License-Identifier: AGPL-3.0-only
;
; Chrono Thumbnails, a program that makes thumbnail sheets of video files.
; Copyright (C) 2026 Rob Vandenberg
;
; --- Version ------------------------------------------------------------
; chrono-thumbnails.iss 4.0.162
;
; --- Version history ----------------------------------------------------
; v4.0.162: Initial release
;
; What the Windows setup holds. Everything it needs is handed to it by build.bat, so no path of any machine is
; written down here.

#ifndef ChronoVersion
  #error Run this through build.bat, which works out the version
#endif
#ifndef Ffmpeg
  #error Run this through build.bat, which finds ffmpeg
#endif
#ifndef RuntimeInstaller
  #error Run this through build.bat, which finds the C++ runtime
#endif

; The version of the compiler's own runtime library, read when the setup is made, so the setup knows what "older"
; means on the machine it installs on.
#define RuntimeMajor 0
#define RuntimeMinor 0
#define RuntimeRevision 0
#define RuntimeBuild 0
#define RuntimeVersion ParseVersion(RuntimeLibrary, RuntimeMajor, RuntimeMinor, RuntimeRevision, RuntimeBuild)
#if RuntimeVersion == ""
  #error The version of the C++ runtime library cannot be read
#endif

[Setup]
; The same as the Python version's, and never changed: Windows knows an update and the uninstaller by it.
AppId={{6C1E0B57-3F2A-4D8E-9B71-2E5A8C4D9F13}
AppName=Chrono Thumbnails
AppVersion={#ChronoVersion}
AppVerName=Chrono Thumbnails {#ChronoVersion}
AppPublisher=Rob Vandenberg
AppPublisherURL=https://github.com/rob-vandenberg/chrono-thumbnails
AppSupportURL=https://github.com/rob-vandenberg/chrono-thumbnails/issues
VersionInfoVersion={#ChronoVersion}
DefaultDirName={autopf}\Chrono Thumbnails
DefaultGroupName=Chrono Thumbnails
DisableProgramGroupPage=yes
LicenseFile={#ProjectRoot}\LICENSE
OutputDir={#OutDir}
OutputBaseFilename=chrono-thumbnails-{#ChronoVersion}-x64-setup
SetupIconFile={#IconFile}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
UninstallDisplayIcon={app}\chrono-thumbnails.exe
UninstallDisplayName=Chrono Thumbnails
; All users or just me: Inno's own page asks.
PrivilegesRequiredOverridesAllowed=dialog
; A running Chrono Thumbnails is closed before its files are replaced.
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; The parts of the Python version (up to 3.1.161) in the same folder. Its older copy of Microsoft's C++ runtime above all:
; Windows would load that one instead of the system's, and this program would crash as it starts.
Type: filesandordirs; Name: "{app}\PySide6"
Type: filesandordirs; Name: "{app}\shiboken6"
Type: files; Name: "{app}\*.pyd"
Type: files; Name: "{app}\python3*.dll"
Type: files; Name: "{app}\pyside6*.dll"
Type: files; Name: "{app}\shiboken6*.dll"
Type: files; Name: "{app}\libffi-8.dll"
Type: files; Name: "{app}\libcrypto-3.dll"
Type: files; Name: "{app}\libssl-3.dll"
Type: files; Name: "{app}\msvcp140*.dll"
Type: files; Name: "{app}\vcruntime140*.dll"
Type: files; Name: "{app}\qt6pdf.dll"
Type: filesandordirs; Name: "{app}\chrono_thumbnails"

[UninstallDelete]
Type: files; Name: "{app}\language.txt"

[Files]
; The program and everything windeployqt put beside it, the licences among it. Not its copy of Microsoft's runtime
; installer: that one is below.
Source: "{#Staging}\*"; DestDir: "{app}"; Excludes: "vc_redist.x64.exe"; Flags: ignoreversion recursesubdirs createallsubdirs
; ffmpeg and ffprobe only when the computer has none: the program looks next to itself first, then on the PATH.
Source: "{#Ffmpeg}\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\LICENSE"; DestDir: "{app}\ffmpeg"; DestName: "LICENSE.txt"; Flags: ignoreversion; Check: NoFfmpegOnPath
Source: "{#Ffmpeg}\README.txt"; DestDir: "{app}\ffmpeg"; Flags: ignoreversion; Check: NoFfmpegOnPath
; Microsoft's own installer of the C++ runtime, run by the code below only where it is needed.
Source: "{#RuntimeInstaller}"; DestName: "vc_redist.x64.exe"; Flags: dontcopy

[Icons]
Name: "{autoprograms}\Chrono Thumbnails"; Filename: "{app}\chrono-thumbnails.exe"
Name: "{autodesktop}\Chrono Thumbnails"; Filename: "{app}\chrono-thumbnails.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\chrono-thumbnails.exe"; Description: "{cm:LaunchProgram,Chrono Thumbnails}"; Flags: nowait postinstall skipifsilent
; After an update the setup runs silently and opens Chrono Thumbnails again (D-032)
Filename: "{app}\chrono-thumbnails.exe"; Flags: nowait runasoriginaluser; Check: WizardSilent

[Code]
// The program needs Microsoft's C++ runtime of the version it was built with, or a newer one; against an older one
// it crashes as it starts, without a word. So the setup looks at the runtime's libraries in the system folder and,
// where one is missing or older, runs Microsoft's installer silently.

var
  ARestartIsNeeded: Boolean;

// Microsoft's installer ends with 3010 or 1641 when the runtime is in use: Windows must restart.
function NeedRestart(): Boolean;
begin
  Result := ARestartIsNeeded;
end;

function TheVersionOf(const Name: String; var Major, Minor, Revision, Build: Cardinal): Boolean;
var
  High, Low: Cardinal;
begin
  Result := GetVersionNumbers(ExpandConstant('{sys}\') + Name, High, Low);
  if Result then
  begin
    Major := High shr 16;
    Minor := High and $FFFF;
    Revision := Low shr 16;
    Build := Low and $FFFF;
  end;
end;

function OlderThanNeeded(Major, Minor, Revision, Build: Cardinal): Boolean;
begin
  if Major <> {#RuntimeMajor} then
    Result := Major < {#RuntimeMajor}
  else if Minor <> {#RuntimeMinor} then
    Result := Minor < {#RuntimeMinor}
  else if Revision <> {#RuntimeRevision} then
    Result := Revision < {#RuntimeRevision}
  else
    Result := Build < {#RuntimeBuild};
end;

function MissingOrOlder(const Name: String): Boolean;
var
  Major, Minor, Revision, Build: Cardinal;
begin
  if not TheVersionOf(Name, Major, Minor, Revision, Build) then
    Result := True
  else
    Result := OlderThanNeeded(Major, Minor, Revision, Build);
end;

function TheRuntimeIsMissingOrOlder: Boolean;
begin
  Result := MissingOrOlder('msvcp140.dll') or MissingOrOlder('vcruntime140.dll')
            or MissingOrOlder('vcruntime140_1.dll');
end;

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

procedure WriteLanguage;
var
  Name: String;
  Written: Integer;
begin
  Name := StringOfChar(' ', 85);
  Written := LCIDToLocaleName(GetUserDefaultUILanguage, Name, 85, 0);
  if Written > 1 then
    SaveStringToFile(ExpandConstant('{app}\language.txt'), Copy(Name, 1, Written - 1), False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Installer: String;
  Ran: Boolean;
  ExitCode: Integer;
begin
  if CurStep <> ssPostInstall then
    exit;
  WriteLanguage;
  if not TheRuntimeIsMissingOrOlder then
  begin
    Log('The C++ runtime on this machine is {#RuntimeVersion} or newer: nothing to install.');
    exit;
  end;

  Log('The C++ runtime on this machine is missing or older than {#RuntimeVersion}: installing it.');
  WizardForm.StatusLabel.Caption := 'Installing Microsoft''s C++ runtime...';
  ExtractTemporaryFile('vc_redist.x64.exe');
  Installer := ExpandConstant('{tmp}\vc_redist.x64.exe');

  // The runtime belongs to the whole machine, so its installer needs an administrator.
  if IsAdmin then
    Ran := Exec(Installer, '/install /quiet /norestart', '', SW_HIDE, ewWaitUntilTerminated, ExitCode)
  else
    Ran := ShellExec('runas', Installer, '/install /quiet /norestart', '', SW_HIDE, ewWaitUntilTerminated, ExitCode);
  Log(Format('The C++ runtime installer ran: %d, with %d.', [Ord(Ran), ExitCode]));
  if Ran and ((ExitCode = 3010) or (ExitCode = 1641)) then
  begin
    ARestartIsNeeded := True;
    exit;
  end;

  // What counts is what the machine holds afterwards.
  if TheRuntimeIsMissingOrOlder then
  begin
    Log('The C++ runtime is still missing or older after its installer ran.');
    if not WizardSilent then
      MsgBox('Microsoft''s C++ runtime could not be installed, and Chrono Thumbnails needs it to start.' + #13#10#13#10
             + 'Install the "Microsoft Visual C++ Redistributable" (x64) from Microsoft, then start Chrono Thumbnails.',
             mbError, MB_OK);
  end;
end;
