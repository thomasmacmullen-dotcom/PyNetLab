; PyNetLab 1.0 Windows Installer RC1 - unsigned evaluation only.
; Define PayloadDir and InstallerOutputDir on the ISCC command line.
#ifndef PayloadDir
  #error PayloadDir is required
#endif
#ifndef InstallerOutputDir
  #error InstallerOutputDir is required
#endif

[Setup]
AppId={{9E5677A8-C3C7-4C1E-9C67-49DDA77C4B01}
AppName=PyNetLab 1.0 Installer RC1 (Evaluation)
AppVersion=1.0.0
AppPublisher=Thomas MacMullen
AppPublisherURL=https://github.com/thomasmacmullen-dotcom/PyNetLab
DefaultDirName={localappdata}\Programs\PyNetLab Evaluation
DefaultGroupName=PyNetLab Evaluation
DisableProgramGroupPage=no
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
OutputDir={#InstallerOutputDir}
OutputBaseFilename=PyNetLab-1.0.0-Windows-x64-Installer-RC1-Evaluation
SetupIconFile=..\assets\pynetlab.ico
UninstallDisplayIcon={app}\PyNetLab\PyNetLab.exe
InfoBeforeFile=INSTALLER_EVALUATION.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.0.0.1
VersionInfoDescription=PyNetLab Windows Installer RC1 (Evaluation)
VersionInfoCompany=Thomas MacMullen
VersionInfoProductName=PyNetLab
VersionInfoProductVersion=1.0.0
ChangesAssociations=no
CloseApplications=no
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PyNetLab"; Filename: "{app}\PyNetLab\PyNetLab.exe"; WorkingDir: "{app}\PyNetLab"
Name: "{group}\Uninstall PyNetLab Evaluation"; Filename: "{uninstallexe}"
Name: "{userdesktop}\PyNetLab Evaluation"; Filename: "{app}\PyNetLab\PyNetLab.exe"; WorkingDir: "{app}\PyNetLab"; Tasks: desktopicon

[Run]
Filename: "{app}\PyNetLab\PyNetLab.exe"; Description: "Launch PyNetLab"; Flags: nowait postinstall skipifsilent
