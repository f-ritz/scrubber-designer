[Setup]
AppId=FritzWolfram.ScrubberDesigner
AppName=Scrubber Designer
AppPublisher=Fritz Wolfram
AppVersion={#ScrubVersion}
DefaultDirName={localappdata}\Programs\Scrubber Designer
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputBaseFilename=Scrubber-Setup-x64
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\ScrubberDesigner.exe
[Files]
Source: "dist\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{userprograms}\Scrubber Designer"; Filename: "{app}\ScrubberDesigner.exe"
[Run]
Filename: "{app}\ScrubberDesigner.exe"; Description: "Launch Scrubber Designer"; Flags: postinstall nowait skipifsilent
