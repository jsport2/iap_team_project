#define MyAppName "Kanana Document Notes"
#define MyAppVersion "1.2.0"
#define MyAppPublisher "IAP Team Project"
#define MyAppExeName "KananaDocumentNotes.exe"

[Setup]
AppId={{F0D17B48-9D9D-4A5F-BA57-1267B3FD51AC}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\KananaDocumentNotes
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=KananaDocumentNotes-Setup
ArchiveExtraction=full
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
SetupIconFile=..\desktop\assets\kanana-notes.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
SetupLogging=yes

[Files]
Source: "..\dist\KananaDocumentNotes\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

#include "runtime-files.iss"

[Code]
procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  if MaxProgress > 0 then
    WizardForm.PageDescriptionLabel.Caption := 'Installing Kanana Document Notes  ' +
      IntToStr(Integer((Int64(CurProgress) * 100) div MaxProgress)) + '%';
end;

function LocalPart(Name: String): Boolean;
begin
  Result := FileExists(ExpandConstant('{src}\') + Name);
end;

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
