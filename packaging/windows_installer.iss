; PyNetLab 1.0 Windows Installer RC2 - unsigned evaluation only.
; Define PayloadDir and InstallerOutputDir on the ISCC command line.
#ifndef PayloadDir
  #error PayloadDir is required
#endif
#ifndef InstallerOutputDir
  #error InstallerOutputDir is required
#endif

[Setup]
AppId={{7DE1A41E-9B72-45BB-B4E5-50C228AF2269}
AppName=PyNetLab 1.0 Installer RC2 (Evaluation)
AppVersion=1.0.0
AppPublisher=Thomas MacMullen
AppPublisherURL=https://github.com/thomasmacmullen-dotcom/PyNetLab
DefaultDirName={localappdata}\Programs\PyNetLab RC2 Evaluation
DefaultGroupName=PyNetLab RC2 Evaluation
DisableProgramGroupPage=no
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
OutputDir={#InstallerOutputDir}
OutputBaseFilename=PyNetLab-1.0.0-Windows-x64-Installer-RC2-Evaluation
SetupIconFile=..\assets\pynetlab.ico
UninstallDisplayIcon={app}\PyNetLab\PyNetLab.exe
InfoBeforeFile=INSTALLER_EVALUATION.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.0.0.2
VersionInfoDescription=PyNetLab Windows Installer RC2 (Evaluation)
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
Name: "{group}\Uninstall PyNetLab RC2 Evaluation"; Filename: "{uninstallexe}"
Name: "{userdesktop}\PyNetLab RC2 Evaluation"; Filename: "{app}\PyNetLab\PyNetLab.exe"; WorkingDir: "{app}\PyNetLab"; Tasks: desktopicon

[Run]
Filename: "{app}\PyNetLab\PyNetLab.exe"; Description: "Launch PyNetLab"; Flags: nowait postinstall skipifsilent
