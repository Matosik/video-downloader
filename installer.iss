; ── Inno Setup Script для YT Downloader ──────────────────────────────────────
; Компилируется через: ISCC.exe installer.iss
; Или запускается автоматически через build.bat

#define AppName      "YT Downloader"
#define AppVersion   "1.0.0"
#define AppPublisher "YT Downloader"
#define AppExeName   "YT Downloader.exe"
#define AppIcon      "assets\icon.ico"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
AllowNoIcons=yes
; Иконка установщика
SetupIconFile={#AppIcon}
; Файл установщика
OutputDir=Output
OutputBaseFilename=YTDownloader_Setup
; Сжатие
Compression=lzma2/ultra64
SolidCompression=yes
; Требует прав администратора
PrivilegesRequired=admin
; Мин. версия Windows
MinVersion=10.0
; Архитектура
ArchitecturesInstallIn64BitMode=x64compatible
; Добавляем в «Программы и компоненты»
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName={#AppName}
; Wizard
WizardStyle=modern
WizardResizable=yes

[Languages]
Name: "russian";    MessagesFile: "compiler:Languages\Russian.isl"
Name: "english";    MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon";    Description: "{cm:CreateDesktopIcon}";    GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startmenuicon";  Description: "Создать ярлык в меню Пуск"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
; Все файлы из папки dist, созданной PyInstaller
Source: "dist\YT Downloader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
; Меню Пуск
Name: "{group}\{#AppName}";        Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\Удалить {#AppName}"; Filename: "{uninstallexe}"
; Рабочий стол (если выбрано)
Name: "{autodesktop}\{#AppName}";  Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
; Запустить приложение после установки
Filename: "{app}\{#AppExeName}"; Description: "Запустить {#AppName}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Удаляем настройки при деинсталляции (опционально — закомментируйте если не нужно)
; Type: files; Name: "{userhome}\.ytdownloader_settings.json"
