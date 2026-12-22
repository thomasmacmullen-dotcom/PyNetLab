; PyNetLab 1.0 Windows Installer RC5 - unsigned evaluation only.
; Define PayloadDir and InstallerOutputDir on the ISCC command line.
#ifndef PayloadDir
  #error PayloadDir is required
#endif
#ifndef InstallerOutputDir
  #error InstallerOutputDir is required
#endif

#ifndef RuntimeMinor
  #error RuntimeMinor is required
#endif
#ifndef RuntimeBuild
  #error RuntimeBuild is required
#endif
#ifndef RuntimeVersion
  #error RuntimeVersion is required
#endif

[Setup]
AppId={{8AE608DA-62C2-4F26-9F67-463F1DC34BE1}
AppName=PyNetLab 1.0 Installer RC5 (Controlled Evaluation)
AppVersion=1.0.0
AppPublisher=Thomas MacMullen
AppPublisherURL=https://github.com/thomasmacmullen-dotcom/PyNetLab
DefaultDirName={localappdata}\Programs\PyNetLab RC5 Controlled Evaluation
DefaultGroupName=PyNetLab RC5 Controlled Evaluation
DisableProgramGroupPage=no
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0
OutputDir={#InstallerOutputDir}
OutputBaseFilename=PyNetLab-1.0.0-Windows-x64-Installer-RC5-Controlled-Evaluation
SetupIconFile=..\assets\pynetlab.ico
UninstallDisplayIcon={app}\PyNetLab\PyNetLab.exe
InfoBeforeFile=INSTALLER_RC5_EVALUATION.txt
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
VersionInfoVersion=1.0.0.5
VersionInfoDescription=PyNetLab Windows Installer RC5 (Controlled Evaluation)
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
Name: "{group}\Uninstall PyNetLab RC5 Controlled Evaluation"; Filename: "{uninstallexe}"
Name: "{userdesktop}\PyNetLab RC5 Controlled Evaluation"; Filename: "{app}\PyNetLab\PyNetLab.exe"; WorkingDir: "{app}\PyNetLab"; Tasks: desktopicon

[Run]
Filename: "{app}\PyNetLab\PyNetLab.exe"; Description: "Launch PyNetLab"; Flags: nowait postinstall skipifsilent

[Code]
const
  RuntimeKey = 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';

function HasRuntimeFile(FileName: String): Boolean;
begin
  // In 64-bit install mode, the sys constant uses the native system directory.
  Result := FileExists(ExpandConstant('{sys}\') + FileName);
end;

function RuntimeReady: Boolean;
var
  Installed, Major, Minor, Build: Cardinal;
begin
  Result := False;
  if not RegQueryDWordValue(HKLM64, RuntimeKey, 'Installed', Installed) then exit;
  if Installed <> 1 then exit;
  if not RegQueryDWordValue(HKLM64, RuntimeKey, 'Major', Major) then exit;
  if not RegQueryDWordValue(HKLM64, RuntimeKey, 'Minor', Minor) then exit;
  if not RegQueryDWordValue(HKLM64, RuntimeKey, 'Bld', Build) then exit;
  if (Major <> 14) or (Minor < {#RuntimeMinor}) or ((Minor = {#RuntimeMinor}) and (Build < {#RuntimeBuild})) then exit;
  Result := HasRuntimeFile('msvcp140.dll') and
            HasRuntimeFile('msvcp140_1.dll') and
            HasRuntimeFile('msvcp140_2.dll') and
            HasRuntimeFile('vcruntime140.dll') and
            HasRuntimeFile('vcruntime140_1.dll');
end;

function InitializeSetup(): Boolean;
begin
  Result := RuntimeReady;
  if not Result then begin
    Log('RC5 prerequisite missing or outdated: Microsoft Visual C++ v14 x64 runtime ({#RuntimeVersion} or later).');
    SuppressibleMsgBox('PyNetLab requires the Microsoft Visual C++ v14 Redistributable (x64), version {#RuntimeVersion} or later.' + #13#10 +
      'Install or update it separately from Microsoft, then run PyNetLab Setup again. Contact your administrator if needed.' + #13#10 +
      'https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist',
      mbError, MB_OK, IDOK);
  end else
    Log('RC5 system MSVC prerequisite detected.');
end;
