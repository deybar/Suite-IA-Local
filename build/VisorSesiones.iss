#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif

[Setup]
AppId={{8D5357F0-A101-4E21-9A01-100000000005}
AppName=Visor Unificado de Sesiones (Suite IA Local)
AppVersion={#AppVersion}
AppPublisher=Suite IA Local (@deybar)
AppPublisherURL=https://deybar.github.io/Suite-IA-Local/
DefaultDirName={localappdata}\SuiteIALocal\apps\VisorSesiones
DefaultGroupName=Suite IA Local
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir={#OutputDir}
OutputBaseFilename=VisorSesiones-Setup-{#AppVersion}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Visor de Sesiones (Suite IA Local)"; Filename: "{app}\VisorSesiones.exe"
Name: "{group}\Desinstalar Visor de Sesiones"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Visor de Sesiones Suite IA"; Filename: "{app}\VisorSesiones.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VisorSesiones.exe"; Description: "Ejecutar Visor Unificado de Sesiones"; Flags: nowait postinstall skipifsilent
