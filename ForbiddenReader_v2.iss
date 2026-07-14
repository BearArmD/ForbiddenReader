; ============================================================================
;  ForbiddenReader_Setup.iss  --  v2
;  Forbidden Cheese Development
;
;  WHAT CHANGED FROM v1:
;    - Full piper folder bundled (wildcard) -- fixes missing DLL error
;    - All source paths updated to ForbiddenReader-v2 folder
;    - Installer always overwrites config.ini (replacesameversion flag)
;    - Welcome_From_FCDC.wav bundled for v2 splash audio (VLC-free)
;
;  BUILD ORDER:
;    1. Run PyInstaller (see Step 1 below)
;    2. Copy dist\ForbiddenReader.exe into ForbiddenReader-v2\ folder
;    3. Open this .iss in Inno Setup, press F9
;    4. Installer lands in ForbiddenReader-v2\Output\
; ============================================================================


[Setup]
AppName=ForbiddenReader
AppVersion=2.0
AppVerName=ForbiddenReader 2.0
AppPublisher=Forbidden Cheese Development
AppPublisherURL=https://sites.google.com/view/forbidden-cheese
DefaultDirName={localappdata}\ForbiddenReader
DefaultGroupName=ForbiddenReader
OutputDir=Output
OutputBaseFilename=ForbiddenReader_Setup_v2
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern
WizardResizable=no
MinVersion=6.2


[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"


[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: checkedonce


[Files]

; ── Main executable ──────────────────────────────────────────────────────────
; STEP 1: Build this first, then copy to the v2 folder:
;   python -m PyInstaller --onefile --windowed --name ForbiddenReader "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader.py"
;   Copy-Item "C:\Users\b3ar\dist\ForbiddenReader.exe" "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader.exe"
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\dist\ForbiddenReader.exe"; DestDir: "{app}"; Flags: ignoreversion

; ── Brand assets ─────────────────────────────────────────────────────────────
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbiddenReader.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\ForbidLogo2.png"; DestDir: "{app}"; Flags: ignoreversion
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\SplashVideo.mp4"; DestDir: "{app}"; Flags: ignoreversion
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\SplashSound.wav"; DestDir: "{app}"; Flags: ignoreversion

; ── Piper TTS -- entire folder, everything bundled ───────────────────────────
; This single wildcard line grabs:
;   piper.exe, all DLLs, all .onnx voices, all .onnx.json configs,
;   espeak-ng-data\ folder and its contents, pkgconfig\, everything.
; No more missing DLL errors.
Source: "D:\Forbid_Files\Forbidden_Reader--Origins\ForbiddenReader-v2\piper\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs


[Icons]
Name: "{group}\ForbiddenReader"; Filename: "{app}\ForbiddenReader.exe"; IconFilename: "{app}\ForbiddenReader.ico"
Name: "{group}\Uninstall ForbiddenReader"; Filename: "{uninstallexe}"
Name: "{userdesktop}\ForbiddenReader"; Filename: "{app}\ForbiddenReader.exe"; Tasks: desktopicon; IconFilename: "{app}\ForbiddenReader.ico"

[Run]
Filename: "{app}\ForbiddenReader.exe"; Description: "Launch ForbiddenReader now"; Flags: nowait postinstall skipifsilent


[Code]

procedure WriteConfig();
var
  ConfigPath : string;
  AppDir     : string;
  Lines      : TStringList;
begin
  AppDir     := ExpandConstant('{app}');
  ConfigPath := AppDir + '\config.ini';

  Lines := TStringList.Create;
  try
    Lines.Add('[paths]');
    Lines.Add('piper_exe = '   + AppDir + '\piper.exe');
    Lines.Add('voice_model = ' + AppDir + '\en_GB-northern_english_male-medium.onnx');
    Lines.Add('logo_path = '   + AppDir + '\ForbidLogo2.png');
    Lines.Add('splash_video = ' + AppDir + '\SplashVideo.mp4');
    Lines.Add('splash_wav = '   + AppDir + '\SplashSound.wav');
    Lines.SaveToFile(ConfigPath);
  finally
    Lines.Free;
  end;
end;


procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    WriteConfig();
end;


function InitializeSetup(): Boolean;
begin
  Result := True;
end;
