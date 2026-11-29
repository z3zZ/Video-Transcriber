; Inno Setup script for the Video Transcriber Windows installer.
;
; Build (done by .github/workflows/installer.yml):
;   ISCC /DAppVersion=1.1.0 installer\video-transcriber.iss
;
; The installer copies the app into the user's profile (no admin rights needed), adds
; Start menu / desktop shortcuts and an uninstaller. Python packages and speech models are
; not bundled: start.bat sets those up on first launch, as it does for a manual install.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "Video Transcriber"
#define AppUrl "https://github.com/z3zZ/Video-Transcriber"

[Setup]
AppId={{B6E1F0C4-6C0B-4E0E-9B52-5E3C6C1D7A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppName}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases
DefaultDirName={localappdata}\Programs\{#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\LICENSE
SetupIconFile=..\transcriber\static\icon.ico
UninstallDisplayIcon={app}\transcriber\static\icon.ico
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=VideoTranscriber-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\transcriber\*"; DestDir: "{app}\transcriber"; Excludes: "__pycache__,*.pyc"; Flags: recursesubdirs ignoreversion
Source: "..\start.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\requirements-gpu.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pyproject.toml"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Started through cmd.exe in a minimised console window. Closing that window stops the app.
Name: "{autoprograms}\{#AppName}"; Filename: "{cmd}"; Parameters: "/c ""{app}\start.bat"""; WorkingDir: "{app}"; IconFilename: "{app}\transcriber\static\icon.ico"; Comment: "Turn videos into text transcripts, locally"; Flags: runminimized
Name: "{autodesktop}\{#AppName}"; Filename: "{cmd}"; Parameters: "/c ""{app}\start.bat"""; WorkingDir: "{app}"; IconFilename: "{app}\transcriber\static\icon.ico"; Comment: "Turn videos into text transcripts, locally"; Flags: runminimized; Tasks: desktopicon

[Run]
Filename: "{cmd}"; Parameters: "/c ""{app}\start.bat"""; WorkingDir: "{app}"; Description: "Start {#AppName} now (the first start downloads its components and takes a few minutes)"; Flags: postinstall nowait skipifsilent

[UninstallDelete]
; Created at runtime by start.bat / Python, so the uninstaller doesn't know about them.
Type: filesandordirs; Name: "{app}\.venv"
Type: filesandordirs; Name: "{app}\transcriber\__pycache__"

[Code]
const
  PythonCheck = '-c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"';

function Runs(const Command: String): Boolean;
var
  ResultCode: Integer;
begin
  Result := Exec(ExpandConstant('{cmd}'), '/c ' + Command, '', SW_HIDE, ewWaitUntilTerminated, ResultCode)
    and (ResultCode = 0);
end;

function PythonFound(): Boolean;
begin
  Result := Runs('py -3 ' + PythonCheck) or Runs('python ' + PythonCheck);
end;

// The app needs Python 3.10+. If it is missing, offer to install it with Windows Package
// Manager; otherwise send the user to python.org and stop.
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  if PythonFound() then
    exit;

  if MsgBox('{#AppName} needs Python 3.10 or newer, which was not found on this computer.' + #13#10#13#10 +
            'Install Python 3.13 now? It is downloaded from python.org using Windows Package Manager.',
            mbConfirmation, MB_YESNO) = IDYES then
  begin
    if Exec(ExpandConstant('{cmd}'),
            '/c winget install -e --id Python.Python.3.13 --scope user --silent ' +
            '--accept-package-agreements --accept-source-agreements',
            '', SW_SHOW, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) then
      exit;
    MsgBox('Python could not be installed automatically.' + #13#10#13#10 +
           'The Python download page will open. Install Python, ticking "Add python.exe to PATH", ' +
           'then run this setup again.', mbInformation, MB_OK);
  end;

  ShellExec('open', 'https://www.python.org/downloads/', '', '', SW_SHOWNORMAL, ewNoWait, ResultCode);
  Result := 'Python 3.10 or newer is required. Install it from python.org, then run this setup again.';
end;

// Transcripts and downloaded videos live in the app's data folder. Keep them unless the
// user says otherwise.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{app}\data')) then
    if MsgBox('Also delete your saved transcripts and downloaded videos?',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{app}\data'), True, True, True);
end;
