; Inno Setup script (https://jrsoftware.org/isinfo.php): makes IPECS_Setup.exe from desktop\dist\IPECS.
; Build IPECS.exe first (build_desktop.bat), then open this file in Inno Setup and press Compile.
; The installer adds IPECS to the Start menu (and optionally the Desktop) and to "Installed apps" for uninstalling.
; Each user's data stays in %LOCALAPPDATA%\IPECS and is NOT removed on uninstall.

#define AppName "IPECS"
#define AppVersion "4.0"

[Setup]
AppId={{6E1F3B2A-9C1D-4F5E-8A77-1B2C3D4E5F60}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Universiti Malaysia Sabah - FYP
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
OutputDir=Output
OutputBaseFilename=IPECS_Setup
SetupIconFile=ipecs.ico
UninstallDisplayIcon={app}\IPECS.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a Desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "dist\IPECS\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\IPECS.exe"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\IPECS.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\IPECS.exe"; Description: "Open IPECS now"; Flags: nowait postinstall skipifsilent
