[Setup]
AppId=YP.Soluciones.VideoConverter
AppName=YP Video Converter
AppVersion=1.5
AppPublisher=YP Soluciones Tecnologicas
AppPublisherURL=https://yp-soluciones.com/
DefaultDirName={localappdata}\Programs\YP Video Converter
DefaultGroupName=YP Video Converter
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=instalador
OutputBaseFilename=YP_Video_Converter_Setup
SetupIconFile=assets\yp_logo.ico
UninstallDisplayIcon={app}\YP_Video_Converter.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
[Tasks]
Name: "desktopicon"; Description: "Crear un acceso directo en el escritorio"; GroupDescription: "Accesos directos adicionales:"
[Files]
Source: "dist\YP_Video_Converter.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\ffprobe.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\FFmpeg_*.txt"; DestDir: "{app}\Licencias"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\YP Video Converter"; Filename: "{app}\YP_Video_Converter.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\YP Video Converter"; Filename: "{app}\YP_Video_Converter.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\YP_Video_Converter.exe"; Description: "Abrir YP Video Converter"; Flags: nowait postinstall skipifsilent
