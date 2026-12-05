; The Windows installer for the player build (Inno Setup 6). Built by .github/workflows/release.yml:
;   set ARCADE_VERSION=1.0.0
;   iscc player\windows\ai-arcade.iss
; It wraps dist\AI Arcade (made by player/build.py). No administrator rights are needed: it installs for this
; user only, in %LOCALAPPDATA%\Programs\AI Arcade. The player's data and settings live in %LOCALAPPDATA%\AI Arcade,
; which the installer never touches, so an update or a reinstall keeps them.
#define AppVersion GetEnv("ARCADE_VERSION")
#if AppVersion == ""
  #define AppVersion "0.0.0"
#endif

[Setup]
; The same AppId in every version: a new installer updates the old installation instead of adding a second one.
AppId={{8F3C2A51-6B7E-4D2A-9C41-5E0F7A1B2C3D}
AppName=AI Arcade
AppVersion={#AppVersion}
AppPublisher=AI Arcade student project
DefaultDirName={localappdata}\Programs\AI Arcade
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=AI-Arcade-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
UninstallDisplayName=AI Arcade
UninstallDisplayIcon={app}\runtime\pythonw.exe

[InstallDelete]
; An update first removes the old program files (never the player's data), so no old library is left behind.
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\libs"
Type: filesandordirs; Name: "{app}\app"

[Files]
Source: "..\..\dist\AI Arcade\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Tasks]
Name: "desktopicon"; Description: "Put a shortcut on the desktop"; Flags: unchecked

[Icons]
; pythonw.exe: the launcher opens its own window, without a black console window.
Name: "{userprograms}\AI Arcade"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\app\player\launcher.py"""; WorkingDir: "{app}"; Comment: "Play AI Arcade"
Name: "{userdesktop}\AI Arcade"; Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\app\player\launcher.py"""; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\runtime\pythonw.exe"; Parameters: """{app}\app\player\launcher.py"""; Description: "Open AI Arcade now"; Flags: nowait postinstall skipifsilent
