$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Installer script revision: v0.9.12
$SetupVersion = 'v0.9.12'
# Shows a setup window (folder, shortcuts, versions, progress, log) in the Windows display language. Without a desktop
# (CI) or with OCM_SETUP_NOGUI=1 it runs in the console. Environment: OCM_SETUP_DIR, OCM_SETUP_QUIET (update: no
# questions), OCM_SETUP_ZIP, OCM_SETUP_TAG, OCM_SETUP_COMMIT + OCM_SETUP_BRANCH, OCM_SETUP_NO_SHORTCUTS,
# OCM_SETUP_NO_LAUNCH, OCM_SETUP_NOGUI, OCM_SETUP_LANG (en, ko, ja, zh, es, fr, ru, de instead of the Windows language).
# For tests only: OCM_SETUP_PYTHON (a Python with tkinter to use instead of 3.15), OCM_SETUP_SNAPSHOT (PNG prefix).
$SetupLog = Join-Path $env:TEMP 'ESYS_OpenLauncher_Free-Setup.log'

# ------------------------------------------------------------------ texts (one column per language)
$Langs = @('en', 'ko', 'ja', 'zh', 'es', 'fr', 'ru', 'de')
$Texts = @{
    TitleInstall = @('ESYS_OpenLauncher_Free Setup', 'ESYS_OpenLauncher_Free 설치', 'ESYS_OpenLauncher_Free セットアップ', 'ESYS_OpenLauncher_Free 安装', 'Instalación de ESYS_OpenLauncher_Free', "Installation d'ESYS_OpenLauncher_Free", 'Установка ESYS_OpenLauncher_Free', 'ESYS_OpenLauncher_Free installieren')
    TitleUpdate = @('ESYS_OpenLauncher_Free Update', 'ESYS_OpenLauncher_Free 업데이트', 'ESYS_OpenLauncher_Free アップデート', 'ESYS_OpenLauncher_Free 更新', 'Actualización de ESYS_OpenLauncher_Free', "Mise à jour d'ESYS_OpenLauncher_Free", 'Обновление ESYS_OpenLauncher_Free', 'ESYS_OpenLauncher_Free aktualisieren')
    Intro = @('Free, open-source launcher for BMW E-Sys. Setup downloads and installs the latest version.', 'BMW E-Sys용 무료 오픈 소스 런처입니다. 최신 버전을 받아 설치합니다.', 'BMW E-Sys 用の無料オープンソース ランチャーです。最新版をダウンロードしてインストールします。', '适用于 BMW E-Sys 的免费开源启动器。安装程序会下载并安装最新版本。', 'Lanzador gratuito y de código abierto para BMW E-Sys. El instalador descarga e instala la última versión.', 'Lanceur gratuit et open source pour BMW E-Sys. L''installation télécharge et installe la dernière version.', 'Бесплатный лаунчер с открытым исходным кодом для BMW E-Sys. Установщик загружает и устанавливает последнюю версию.', 'Kostenloser Open-Source-Launcher für BMW E-Sys. Setup lädt die neueste Version herunter und installiert sie.')
    IntroUpdate = @('Installing the new version. Your workspace and settings are kept.', '새 버전을 받아 설치하고 있습니다. 작업 폴더와 설정은 그대로 유지됩니다.', '新しいバージョンをインストールしています。作業フォルダーと設定はそのまま残ります。', '正在安装新版本。工作文件夹和设置将保留。', 'Instalando la nueva versión. Se conservan tu carpeta de trabajo y tus ajustes.', 'Installation de la nouvelle version. Votre dossier de travail et vos réglages sont conservés.', 'Устанавливается новая версия. Рабочая папка и настройки сохраняются.', 'Die neue Version wird installiert. Arbeitsordner und Einstellungen bleiben erhalten.')
    Folder = @('Install folder', '설치 폴더', 'インストール先フォルダー', '安装文件夹', 'Carpeta de instalación', "Dossier d'installation", 'Папка установки', 'Installationsordner')
    Browse = @('Browse...', '찾아보기...', '参照...', '浏览...', 'Examinar...', 'Parcourir...', 'Обзор...', 'Durchsuchen...')
    PickFolder = @('Choose the folder to install ESYS_OpenLauncher_Free in', 'ESYS_OpenLauncher_Free를 설치할 폴더를 선택하세요', 'ESYS_OpenLauncher_Free をインストールするフォルダーを選択してください', '选择 ESYS_OpenLauncher_Free 的安装文件夹', 'Elige la carpeta donde instalar ESYS_OpenLauncher_Free', "Choisissez le dossier d'installation d'ESYS_OpenLauncher_Free", 'Выберите папку для установки ESYS_OpenLauncher_Free', 'Ordner für ESYS_OpenLauncher_Free auswählen')
    Shortcuts = @('Create Desktop and Start menu shortcuts', '바탕 화면과 시작 메뉴에 바로가기 만들기', 'デスクトップとスタート メニューにショートカットを作成', '在桌面和开始菜单创建快捷方式', 'Crear accesos directos en el escritorio y el menú Inicio', 'Créer des raccourcis sur le Bureau et dans le menu Démarrer', 'Создать ярлыки на рабочем столе и в меню «Пуск»', 'Verknüpfungen auf dem Desktop und im Startmenü erstellen')
    Launch = @('Start the launcher when setup is done', '설치가 끝나면 런처 실행', 'セットアップ完了後にランチャーを起動', '安装完成后启动启动器', 'Abrir el lanzador al terminar', "Lancer le lanceur à la fin de l'installation", 'Запустить лаунчер после установки', 'Launcher nach der Installation starten')
    Install = @('Install', '설치', 'インストール', '安装', 'Instalar', 'Installer', 'Установить', 'Installieren')
    Cancel = @('Cancel', '취소', 'キャンセル', '取消', 'Cancelar', 'Annuler', 'Отмена', 'Abbrechen')
    Close = @('Close', '닫기', '閉じる', '关闭', 'Cerrar', 'Fermer', 'Закрыть', 'Schließen')
    OpenLog = @('Open log', '로그 열기', 'ログを開く', '打开日志', 'Abrir registro', 'Ouvrir le journal', 'Открыть журнал', 'Protokoll öffnen')
    Ready = @('Check the install folder, then press Install.', '설치 폴더를 확인한 뒤 [설치]를 누르세요.', 'インストール先を確認して [インストール] を押してください。', '确认安装文件夹后点击“安装”。', 'Comprueba la carpeta de instalación y pulsa Instalar.', "Vérifiez le dossier d'installation, puis cliquez sur Installer.", 'Проверьте папку установки и нажмите «Установить».', 'Installationsordner prüfen und dann auf Installieren klicken.')
    Done = @('Setup is complete.', '설치가 완료되었습니다.', 'セットアップが完了しました。', '安装完成。', 'La instalación ha terminado.', "L'installation est terminée.", 'Установка завершена.', 'Die Installation ist abgeschlossen.')
    DoneUpdate = @('The update is complete.', '업데이트가 완료되었습니다.', 'アップデートが完了しました。', '更新完成。', 'La actualización ha terminado.', 'La mise à jour est terminée.', 'Обновление завершено.', 'Das Update ist abgeschlossen.')
    Starting = @('Starting the launcher...', '런처를 실행합니다...', 'ランチャーを起動しています...', '正在启动启动器...', 'Abriendo el lanzador...', 'Démarrage du lanceur...', 'Запуск лаунчера...', 'Launcher wird gestartet...')
    Failed = @('Setup failed', '설치하지 못했습니다', 'セットアップに失敗しました', '安装失败', 'La instalación ha fallado', "L'installation a échoué", 'Сбой установки', 'Installation fehlgeschlagen')
    CancelAsk = @('Cancel setup?', '설치를 취소할까요?', 'セットアップをキャンセルしますか?', '要取消安装吗？', '¿Cancelar la instalación?', "Annuler l'installation ?", 'Отменить установку?', 'Installation abbrechen?')
    CannotCancel = @("Files are being replaced right now, so setup can't be cancelled. Please wait a moment.", '지금은 파일을 교체하는 중이라 취소할 수 없습니다. 잠시만 기다려 주세요.', '現在ファイルを置き換えているため、キャンセルできません。しばらくお待ちください。', '正在替换文件，无法取消。请稍候。', 'Se están reemplazando archivos y no se puede cancelar ahora. Espera un momento.', "Des fichiers sont en cours de remplacement : impossible d'annuler maintenant. Patientez un instant.", 'Сейчас заменяются файлы, отменить установку нельзя. Подождите немного.', 'Gerade werden Dateien ersetzt, Abbrechen ist nicht möglich. Bitte kurz warten.')
    Cancelled = @('Setup was cancelled.', '설치를 취소했습니다.', 'セットアップをキャンセルしました。', '已取消安装。', 'Se canceló la instalación.', "L'installation a été annulée.", 'Установка отменена.', 'Die Installation wurde abgebrochen.')
    Downloaded = @('Downloading... {0:N1} MB', '다운로드 중... {0:N1} MB', 'ダウンロード中... {0:N1} MB', '正在下载... {0:N1} MB', 'Descargando... {0:N1} MB', 'Téléchargement... {0:N1} Mo', 'Загрузка... {0:N1} МБ', 'Download... {0:N1} MB')
    NeedFolder = @('Enter an install folder.', '설치 폴더를 입력하세요.', 'インストール先フォルダーを入力してください。', '请输入安装文件夹。', 'Indica una carpeta de instalación.', "Indiquez un dossier d'installation.", 'Укажите папку установки.', 'Bitte einen Installationsordner angeben.')
    VerInstalled = @('Current: {0}', '현재 버전: {0}', '現在のバージョン: {0}', '当前版本: {0}', 'Actual: {0}', 'Actuelle : {0}', 'Текущая: {0}', 'Aktuell: {0}')
    VerNew = @('New: {0}', '새 버전: {0}', '新しいバージョン: {0}', '新版本: {0}', 'Nueva: {0}', 'Nouvelle : {0}', 'Новая: {0}', 'Neu: {0}')
    VerNone = @('none', '없음', 'なし', '无', 'ninguna', 'aucune', 'нет', 'keine')
    VerPending = @('checking...', '확인 중...', '確認中...', '检查中...', 'comprobando...', 'vérification...', 'проверка...', 'wird geprüft...')
    LogHeader = @('ESYS_OpenLauncher_Free setup {0}', 'ESYS_OpenLauncher_Free 설치 프로그램 {0}', 'ESYS_OpenLauncher_Free セットアップ {0}', 'ESYS_OpenLauncher_Free 安装程序 {0}', 'Instalador de ESYS_OpenLauncher_Free {0}', "Programme d'installation d'ESYS_OpenLauncher_Free {0}", 'Установщик ESYS_OpenLauncher_Free {0}', 'ESYS_OpenLauncher_Free Setup {0}')
    LogRepo = @('Repository: {0}', '저장소: {0}', 'リポジトリ: {0}', '仓库: {0}', 'Repositorio: {0}', 'Dépôt : {0}', 'Репозиторий: {0}', 'Repository: {0}')
    LogFolder = @('Install folder: {0}', '설치 폴더: {0}', 'インストール先: {0}', '安装文件夹: {0}', 'Carpeta de instalación: {0}', "Dossier d'installation : {0}", 'Папка установки: {0}', 'Installationsordner: {0}')
    ErrGit = @('This folder is a git clone. Update it with git pull there.', 'Git으로 복제한 폴더입니다. 해당 폴더에서는 git pull로 업데이트하세요.', 'Git でクローンしたフォルダーです。そのフォルダーでは git pull で更新してください。', '这是 Git 克隆的文件夹。请在该文件夹中使用 git pull 更新。', 'Esta carpeta es un clon de git. Actualízala con git pull.', 'Ce dossier est un clone git. Mettez-le à jour avec git pull.', 'Эта папка — клон git. Обновляйте её командой git pull.', 'Dieser Ordner ist ein Git-Klon. Bitte dort mit git pull aktualisieren.')
    NewFolder = @('The folder contains other files, so a new install folder was chosen: {0}', '기존 폴더에 다른 파일이 있어 새 설치 폴더를 선택했습니다: {0}', '既存のフォルダーに他のファイルがあるため、新しいインストール先を選びました: {0}', '该文件夹中已有其他文件，已改用新的安装文件夹: {0}', 'La carpeta contiene otros archivos; se eligió una nueva carpeta: {0}', "Le dossier contient d'autres fichiers ; un nouveau dossier a été choisi : {0}", 'В папке есть другие файлы, выбрана новая папка: {0}', 'Der Ordner enthält andere Dateien, daher wurde ein neuer Ordner gewählt: {0}')
    PyCheck = @('Checking Python 3.15...', 'Python 3.15 확인 중...', 'Python 3.15 を確認しています...', '正在检查 Python 3.15...', 'Comprobando Python 3.15...', 'Vérification de Python 3.15...', 'Проверка Python 3.15...', 'Python 3.15 wird geprüft...')
    PyFound = @('Python: {0}')
    PyInstalling = @('Python 3.15 was not found. Installing it automatically...', 'Python 3.15이 없어 자동으로 설치합니다...', 'Python 3.15 が見つからないため、自動でインストールします...', '未找到 Python 3.15，正在自动安装...', 'No se encontró Python 3.15. Instalándolo automáticamente...', 'Python 3.15 introuvable. Installation automatique...', 'Python 3.15 не найден. Устанавливается автоматически...', 'Python 3.15 nicht gefunden. Wird automatisch installiert...')
    PyManager = @('Installing with the Python install manager (py install 3.15)...', 'Python 설치 관리자로 설치합니다 (py install 3.15)...', 'Python インストール マネージャーでインストールします (py install 3.15)...', '使用 Python 安装管理器安装 (py install 3.15)...', 'Instalando con el gestor de instalación de Python (py install 3.15)...', "Installation avec le gestionnaire d'installation Python (py install 3.15)...", 'Установка через менеджер установки Python (py install 3.15)...', 'Installation mit dem Python-Installationsmanager (py install 3.15)...')
    PyManagerFail = @('The Python install manager did not provide Python 3.15 (exit code {0}).', 'Python 설치 관리자로 Python 3.15를 설치하지 못했습니다 (종료 코드 {0}).', 'Python インストール マネージャーで Python 3.15 を用意できませんでした (終了コード {0})。', 'Python 安装管理器未能安装 Python 3.15（退出代码 {0}）。', 'El gestor de instalación de Python no instaló Python 3.15 (código {0}).', "Le gestionnaire d'installation Python n'a pas installé Python 3.15 (code {0}).", 'Менеджер установки Python не установил Python 3.15 (код {0}).', 'Der Python-Installationsmanager hat Python 3.15 nicht installiert (Code {0}).')
    PyDownload = @('Downloading the official Python 3.15.3 installer from python.org...', 'python.org에서 공식 Python 3.15.3 설치 파일을 받는 중...', 'python.org から公式 Python 3.15.3 インストーラーをダウンロードしています...', '正在从 python.org 下载官方 Python 3.15.3 安装程序...', 'Descargando el instalador oficial de Python 3.15.3 desde python.org...', "Téléchargement du programme d'installation officiel de Python 3.15.3 depuis python.org...", 'Загрузка официального установщика Python 3.15.3 с python.org...', 'Offizielles Python-3.15.3-Installationsprogramm wird von python.org geladen...')
    PyRun = @('Installing Python 3.15.3...', 'Python 3.15.3 설치 중...', 'Python 3.15.3 をインストールしています...', '正在安装 Python 3.15.3...', 'Instalando Python 3.15.3...', 'Installation de Python 3.15.3...', 'Установка Python 3.15.3...', 'Python 3.15.3 wird installiert...')
    ErrPyIncomplete = @('The Python 3.15.3 installer download is incomplete.', 'Python 3.15.3 설치 파일을 끝까지 받지 못했습니다.', 'Python 3.15.3 インストーラーのダウンロードが完了していません。', 'Python 3.15.3 安装程序下载不完整。', 'La descarga del instalador de Python 3.15.3 está incompleta.', "Le téléchargement du programme d'installation de Python 3.15.3 est incomplet.", 'Установщик Python 3.15.3 загружен не полностью.', 'Der Download des Python-3.15.3-Installationsprogramms ist unvollständig.')
    ErrPyExit = @('The Python 3.15.3 installer returned exit code {0}.', 'Python 3.15.3 설치 프로그램이 종료 코드 {0}를 반환했습니다.', 'Python 3.15.3 インストーラーが終了コード {0} を返しました。', 'Python 3.15.3 安装程序返回退出代码 {0}。', 'El instalador de Python 3.15.3 devolvió el código {0}.', "Le programme d'installation de Python 3.15.3 a renvoyé le code {0}.", 'Установщик Python 3.15.3 вернул код {0}.', 'Das Python-3.15.3-Installationsprogramm meldete Code {0}.')
    ErrPyAuto = @('Python 3.15 could not be installed automatically: {0}', 'Python 3.15을 자동으로 설치하지 못했습니다: {0}', 'Python 3.15 を自動でインストールできませんでした: {0}', '无法自动安装 Python 3.15: {0}', 'No se pudo instalar Python 3.15 automáticamente: {0}', "Impossible d'installer Python 3.15 automatiquement : {0}", 'Не удалось автоматически установить Python 3.15: {0}', 'Python 3.15 konnte nicht automatisch installiert werden: {0}')
    ErrPyRequired = @('Python 3.15 with tkinter is required, but it could not be found.', 'tkinter가 포함된 Python 3.15가 필요하지만 찾지 못했습니다.', 'tkinter を含む Python 3.15 が必要ですが、見つかりませんでした。', '需要带 tkinter 的 Python 3.15，但未找到。', 'Se necesita Python 3.15 con tkinter, pero no se encontró.', 'Python 3.15 avec tkinter est requis, mais il est introuvable.', 'Нужен Python 3.15 с tkinter, но он не найден.', 'Python 3.15 mit tkinter wird benötigt, wurde aber nicht gefunden.')
    ApiLimit = @('The update server''s request limit for this network is used up for now: downloading another way.', '이 네트워크의 업데이트 서버 요청 한도가 소진되어 다른 방법으로 다운로드합니다.', 'このネットワークの更新サーバーの要求上限に達したため、別の方法でダウンロードします。', '此网络的更新服务器请求限额已用完，改用其他方式下载。', 'Se agotó el límite de solicitudes del servidor de actualizaciones para esta red: se descarga de otra forma.', 'La limite de requêtes du serveur de mise à jour est atteinte pour ce réseau : téléchargement par un autre moyen.', 'Лимит запросов к серверу обновлений для этой сети исчерпан: загрузка другим способом.', 'Das Anfragelimit des Update-Servers für dieses Netzwerk ist aufgebraucht: Download auf anderem Weg.')
    GhCheck = @('Checking for the latest version...', '최신 버전 확인 중...', '最新バージョンを確認しています...', '正在检查最新版本...', 'Buscando la última versión...', 'Recherche de la dernière version...', 'Проверка последней версии...', 'Neueste Version wird geprüft...')
    Err401 = @('The update server refused the request (authentication error). Try again later.', '업데이트 서버가 인증 오류로 요청을 거부했습니다. 잠시 후 다시 시도하세요.', '更新サーバーが認証エラーで要求を拒否しました。しばらくしてから再試行してください。', '更新服务器因身份验证错误拒绝了请求。请稍后重试。', 'El servidor de actualizaciones rechazó la solicitud (error de autenticación). Inténtalo más tarde.', 'Le serveur de mise à jour a refusé la requête (erreur d''authentification). Réessayez plus tard.', 'Сервер обновлений отклонил запрос (ошибка аутентификации). Повторите попытку позже.', 'Der Update-Server hat die Anfrage abgelehnt (Authentifizierungsfehler). Bitte später erneut versuchen.')
    Err403 = @('Access to the update server is limited right now. Try again later or check the network connection.', '업데이트 서버 접근이 제한되었습니다. 잠시 후 다시 시도하거나 네트워크 연결을 확인하세요.', '更新サーバーへのアクセスが制限されています。しばらくしてから再試行するか、ネットワーク接続を確認してください。', '更新服务器访问受限。请稍后重试或检查网络连接。', 'El acceso al servidor de actualizaciones está limitado. Inténtalo más tarde o revisa la conexión de red.', 'L''accès au serveur de mise à jour est limité. Réessayez plus tard ou vérifiez la connexion réseau.', 'Доступ к серверу обновлений ограничен. Повторите позже или проверьте подключение к сети.', 'Der Zugriff auf den Update-Server ist begrenzt. Später erneut versuchen oder Netzwerkverbindung prüfen.')
    Err404 = @('The repository was not found. Check the repository address.', '저장소를 찾을 수 없습니다. 저장소 주소를 확인하세요.', 'リポジトリが見つかりません。リポジトリのアドレスを確認してください。', '找不到仓库。请检查仓库地址。', 'No se encontró el repositorio. Comprueba la dirección.', 'Dépôt introuvable. Vérifiez son adresse.', 'Репозиторий не найден. Проверьте адрес.', 'Repository nicht gefunden. Bitte Adresse prüfen.')
    ErrRepo = @('Could not reach the update server. Check the network connection. {0}', '업데이트 서버에 연결하지 못했습니다. 네트워크 연결을 확인하세요. {0}', '更新サーバーに接続できませんでした。ネットワーク接続を確認してください。{0}', '无法连接更新服务器。请检查网络连接。{0}', 'No se pudo conectar con el servidor de actualizaciones. Revisa la conexión de red. {0}', 'Impossible de joindre le serveur de mise à jour. Vérifiez la connexion réseau. {0}', 'Не удалось подключиться к серверу обновлений. Проверьте подключение к сети. {0}', 'Update-Server nicht erreichbar. Bitte Netzwerkverbindung prüfen. {0}')
    UseZip = @('Using the given ZIP file.', '지정한 ZIP 파일을 사용합니다.', '指定された ZIP ファイルを使用します。', '使用指定的 ZIP 文件。', 'Usando el archivo ZIP indicado.', 'Utilisation du fichier ZIP indiqué.', 'Используется указанный ZIP-файл.', 'Die angegebene ZIP-Datei wird verwendet.')
    ErrBranch = @('This update branch is not allowed.', '허용되지 않은 업데이트 브랜치입니다.', '許可されていない更新ブランチです。', '不允许的更新分支。', 'Esta rama de actualización no está permitida.', "Cette branche de mise à jour n'est pas autorisée.", 'Эта ветка обновления не разрешена.', 'Dieser Update-Branch ist nicht erlaubt.')
    ErrSha = @('The version ID is not valid.', '버전 ID 형식이 올바르지 않습니다.', 'バージョン ID が正しくありません。', '版本 ID 无效。', 'El ID de versión no es válido.', 'L''identifiant de version n''est pas valide.', 'Недопустимый идентификатор версии.', 'Die Versions-ID ist ungültig.')
    DlCommit = @('Downloading version {0}...', '버전 {0} 다운로드 중...', 'バージョン {0} をダウンロードしています...', '正在下载版本 {0}...', 'Descargando la versión {0}...', 'Téléchargement de la version {0}...', 'Загрузка версии {0}...', 'Version {0} wird heruntergeladen...')
    ErrTag = @('This version tag is not supported: {0}', '지원하지 않는 버전 태그입니다: {0}', 'サポートされていないバージョン タグです: {0}', '不支持的版本标签: {0}', 'Etiqueta de versión no compatible: {0}', 'Étiquette de version non prise en charge : {0}', 'Неподдерживаемый тег версии: {0}', 'Nicht unterstütztes Versions-Tag: {0}')
    DlTag = @('Downloading version {0}...', '{0} 버전을 다운로드합니다...', 'バージョン {0} をダウンロードしています...', '正在下载版本 {0}...', 'Descargando la versión {0}...', 'Téléchargement de la version {0}...', 'Загрузка версии {0}...', 'Version {0} wird heruntergeladen...')
    ErrTagAccess = @('Could not reach this version. Check the internet connection. {0}', '이 버전에 접근할 수 없습니다. 인터넷 연결을 확인하세요. {0}', 'このバージョンにアクセスできません。インターネット接続を確認してください。{0}', '无法获取此版本。请检查网络连接。{0}', 'No se pudo acceder a esta versión. Revisa la conexión a internet. {0}', 'Impossible d''accéder à cette version. Vérifiez la connexion internet. {0}', 'Не удалось получить эту версию. Проверьте подключение к интернету. {0}', 'Diese Version ist nicht erreichbar. Internetverbindung prüfen. {0}')
    DlMain = @('Downloading the latest version...', '최신 버전을 받는 중...', '最新版をダウンロードしています...', '正在下载最新版本...', 'Descargando la última versión...', 'Téléchargement de la dernière version...', 'Загрузка последней версии...', 'Neueste Version wird heruntergeladen...')
    ErrMain = @('Could not reach the latest version. {0}', '최신 버전에 접근할 수 없습니다. {0}', '最新版にアクセスできません。{0}', '无法获取最新版本。{0}', 'No se pudo acceder a la última versión. {0}', 'Impossible d''accéder à la dernière version. {0}', 'Не удалось получить последнюю версию. {0}', 'Neueste Version nicht erreichbar. {0}')
    ErrMainSha = @('Could not read the latest version.', '최신 버전 정보를 확인하지 못했습니다.', '最新バージョンを確認できませんでした。', '无法读取最新版本。', 'No se pudo leer la última versión.', 'Impossible de lire la dernière version.', 'Не удалось прочитать последнюю версию.', 'Die neueste Version konnte nicht gelesen werden.')
    ErrSmall = @('The downloaded ZIP is too small.', '받은 ZIP 파일이 너무 작습니다.', 'ダウンロードした ZIP が小さすぎます。', '下载的 ZIP 太小。', 'El ZIP descargado es demasiado pequeño.', 'Le ZIP téléchargé est trop petit.', 'Загруженный ZIP-архив слишком мал.', 'Das heruntergeladene ZIP ist zu klein.')
    DlDone = @('Download complete ({0:N1} MB)', '다운로드 완료 ({0:N1} MB)', 'ダウンロード完了 ({0:N1} MB)', '下载完成 ({0:N1} MB)', 'Descarga completa ({0:N1} MB)', 'Téléchargement terminé ({0:N1} Mo)', 'Загрузка завершена ({0:N1} МБ)', 'Download abgeschlossen ({0:N1} MB)')
    Extract = @('Extracting...', '압축을 푸는 중...', '展開しています...', '正在解压...', 'Descomprimiendo...', 'Extraction...', 'Распаковка...', 'Wird entpackt...')
    ErrMissingFile = @('{0} was not found in the downloaded ZIP.', '다운로드한 ZIP에서 {0}을(를) 찾지 못했습니다.', 'ダウンロードした ZIP に {0} が見つかりません。', '下载的 ZIP 中找不到 {0}。', 'No se encontró {0} en el ZIP descargado.', '{0} est introuvable dans le ZIP téléchargé.', 'В загруженном ZIP нет {0}.', '{0} wurde im heruntergeladenen ZIP nicht gefunden.')
    Updating = @('Updating to {0}... (workspace and config.json are kept)', '{0}(으)로 업데이트 중... (workspace와 config.json은 유지됩니다)', '{0} に更新しています... (workspace と config.json は保持されます)', '正在更新到 {0}...（保留 workspace 和 config.json）', 'Actualizando a {0}... (se conservan workspace y config.json)', 'Mise à jour vers {0}... (workspace et config.json sont conservés)', 'Обновление до {0}... (workspace и config.json сохраняются)', 'Update auf {0}... (workspace und config.json bleiben erhalten)')
    Installing = @('Installing {0}...', '{0} 설치 중...', '{0} をインストールしています...', '正在安装 {0}...', 'Instalando {0}...', 'Installation de {0}...', 'Установка {0}...', '{0} wird installiert...')
    CopyInstaller = @('Installer file updated in the install folder: {0}', '설치 폴더의 설치 파일 업데이트: {0}', 'インストール先のセットアップ ファイルを更新: {0}', '已更新安装文件夹中的安装文件: {0}', 'Archivo de instalación actualizado en la carpeta: {0}', "Fichier d'installation mis à jour dans le dossier : {0}", 'Файл установки обновлён в папке: {0}', 'Setup-Datei im Installationsordner aktualisiert: {0}')
    SkipInstaller = @('Installer file not found, skipped: {0}', '설치 파일을 찾을 수 없어 건너뜁니다: {0}', 'セットアップ ファイルが見つからないためスキップ: {0}', '找不到安装文件，已跳过: {0}', 'No se encontró el archivo de instalación, se omite: {0}', "Fichier d'installation introuvable, ignoré : {0}", 'Файл установки не найден, пропущен: {0}', 'Setup-Datei nicht gefunden, übersprungen: {0}')
    Stamp = @('Install/update date: {0}', '설치/업데이트 날짜: {0}', 'インストール/更新日: {0}', '安装/更新日期: {0}', 'Fecha de instalación/actualización: {0}', "Date d'installation/mise à jour : {0}", 'Дата установки/обновления: {0}', 'Installations-/Updatedatum: {0}')
    Icon = @('Creating the ESYS icon...', 'ESYS 아이콘 생성 중...', 'ESYS アイコンを作成しています...', '正在创建 ESYS 图标...', 'Creando el icono de ESYS...', "Création de l'icône ESYS...", 'Создание значка ESYS...', 'ESYS-Symbol wird erstellt...')
    IconFail = @('The icon could not be created; the launcher creates it when it starts.', '아이콘을 만들지 못했습니다. 런처를 실행할 때 다시 만듭니다.', 'アイコンを作成できませんでした。ランチャー起動時に再作成します。', '无法创建图标，启动器启动时会重新创建。', 'No se pudo crear el icono; el lanzador lo creará al iniciarse.', "Impossible de créer l'icône ; le lanceur la créera au démarrage.", 'Не удалось создать значок; лаунчер создаст его при запуске.', 'Symbol konnte nicht erstellt werden; der Launcher erstellt es beim Start.')
    ShortcutsMade = @('Desktop and Start menu shortcuts created.', '바탕 화면과 시작 메뉴 바로가기를 만들었습니다.', 'デスクトップとスタート メニューのショートカットを作成しました。', '已创建桌面和开始菜单快捷方式。', 'Se crearon los accesos directos del escritorio y del menú Inicio.', 'Raccourcis créés sur le Bureau et dans le menu Démarrer.', 'Ярлыки на рабочем столе и в меню «Пуск» созданы.', 'Verknüpfungen auf dem Desktop und im Startmenü erstellt.')
    DoneLog = @('Installed: ESYS_OpenLauncher_Free {0}', '설치 완료: ESYS_OpenLauncher_Free {0}', 'インストール完了: ESYS_OpenLauncher_Free {0}', '安装完成: ESYS_OpenLauncher_Free {0}', 'Instalado: ESYS_OpenLauncher_Free {0}', 'Installé : ESYS_OpenLauncher_Free {0}', 'Установлено: ESYS_OpenLauncher_Free {0}', 'Installiert: ESYS_OpenLauncher_Free {0}')
    Location = @('Location: {0}', '설치 위치: {0}', 'インストール先: {0}', '安装位置: {0}', 'Ubicación: {0}', 'Emplacement : {0}', 'Расположение: {0}', 'Speicherort: {0}')
    ErrPrefix = @('[Error]', '[오류]', '[エラー]', '[错误]', '[Error]', '[Erreur]', '[Ошибка]', '[Fehler]')
    LogFile = @('Log file: {0}', '로그 파일: {0}', 'ログ ファイル: {0}', '日志文件: {0}', 'Archivo de registro: {0}', 'Fichier journal : {0}', 'Файл журнала: {0}', 'Protokolldatei: {0}')
    LogStartFail = @('Could not start the setup log: {0}', '설치 로그를 시작하지 못했습니다: {0}', 'セットアップ ログを開始できませんでした: {0}', '无法启动安装日志: {0}', 'No se pudo iniciar el registro de instalación: {0}', "Impossible de démarrer le journal d'installation : {0}", 'Не удалось начать журнал установки: {0}', 'Setup-Protokoll konnte nicht gestartet werden: {0}')
    AskLaunch = @('Start the launcher now? (y/n)', '지금 런처를 실행할까요? (y/n)', '今すぐランチャーを起動しますか? (y/n)', '现在启动启动器吗？(y/n)', '¿Abrir el lanzador ahora? (y/n)', 'Lancer le lanceur maintenant ? (y/n)', 'Запустить лаунчер сейчас? (y/n)', 'Launcher jetzt starten? (y/n)')
}

# The Windows display language picks the column; any other language shows English. Ask Windows itself: in a console
# switched to UTF-8 (chcp 65001, as the setup BAT does) PowerShell's CurrentUICulture falls back to English.
$LangCode = $env:OCM_SETUP_LANG
if (-not $LangCode) {
    try {
        Add-Type -Namespace OcmSetup -Name UiLang -MemberDefinition '[DllImport("kernel32.dll")] public static extern ushort GetUserDefaultUILanguage();'
        $LangCode = [Globalization.CultureInfo]::GetCultureInfo([int][OcmSetup.UiLang]::GetUserDefaultUILanguage()).TwoLetterISOLanguageName
    } catch { $LangCode = $null }
}
if (-not $LangCode) {
    try { $LangCode = [Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName } catch { $LangCode = 'en' }
}
$LangIdx = [Array]::IndexOf($Langs, ([string]$LangCode).ToLowerInvariant())
if ($LangIdx -lt 0) { $LangIdx = 0 }
function L([string]$key) {
    $row = $Texts[$key]
    if ($row.Count -gt $LangIdx -and $row[$LangIdx]) { return $row[$LangIdx] }
    return $row[0]
}

$TranscriptStarted = $false
# When launched by the BAT wrapper, stdout/stderr are redirected to the log
# from the very first step. Avoid opening the same file with Start-Transcript.
if ($env:OCM_SETUP_LOG_CAPTURE -ne '1') {
    try {
        Start-Transcript -Path $SetupLog -Append -Force | Out-Null
        $TranscriptStarted = $true
    } catch {
        Write-Warning ((L 'LogStartFail') -f $_.Exception.Message)
    }
}
trap {
    Write-Host ""
    Write-Host ("$(L 'ErrPrefix') $($_.Exception.Message)") -ForegroundColor Red
    Write-Host ((L 'LogFile') -f $SetupLog) -ForegroundColor Yellow
    if ($TranscriptStarted) {
        try { Stop-Transcript | Out-Null } catch { }
        $TranscriptStarted = $false
    }
    exit 1
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
try {
    [Console]::InputEncoding = $utf8
    [Console]::OutputEncoding = $utf8
} catch { }
$OutputEncoding = $utf8
$Repo = 'roadray/ESYS_OpenLauncher_Free'
$RepoUrl = 'https://github.com/roadray/ESYS_OpenLauncher_Free'
$ApiUrl = 'https://api.github.com/repos/roadray/ESYS_OpenLauncher_Free'
# GitHub's REST API answers 60 anonymous requests an hour per internet address, and an office network shares one.
# When it refuses (rate limit), or with OCM_SETUP_NO_API=1, setup uses GitHub's git and download hosts instead,
# which have no such limit: the commit of a branch or tag from the repository's git refs, the source zip from codeload.
$GitUrl = 'https://github.com/roadray/ESYS_OpenLauncher_Free.git'
$ZipUrl = 'https://codeload.github.com/roadray/ESYS_OpenLauncher_Free/zip/'
$script:NoApi = $env:OCM_SETUP_NO_API -eq '1'
$Quiet = $env:OCM_SETUP_QUIET -eq '1'
$Keep = @('workspace', 'config.json', '.installed_at')
# Not needed to run the launcher (development, docs pictures, build/release scripts): not copied into the install.
# Must match SKIP in installer/build_release.py. An upgrade removes them from older installs (everything but $Keep is
# replaced). docs\EXAMPLE_edits.tsv and docs\BC_EDITOR.md stay: the BimmerCode Backup Editor uses them.
$SkipInstall = @('tests', '.github', 'installer', 'CONTRIBUTING.md', '.gitignore', '.gitattributes')
$SkipInstallPaths = @('docs\images', 'docs\make_coverage_chart.py', 'assets\openlauncher.gif', 'assets\kofi-16.png',
                      'assets\make_icon.py')
$default = if ($env:OCM_SETUP_DIR) { $env:OCM_SETUP_DIR } else { Join-Path $env:LOCALAPPDATA 'ESYS_OpenLauncher_Free' }

# ------------------------------------------------------------------ window or console
$Gui = $false
if ($env:OCM_SETUP_NOGUI -ne '1' -and $env:GITHUB_ACTIONS -ne 'true' -and $env:CI -ne 'true' -and
    [Environment]::UserInteractive) {
    try {
        Add-Type -AssemblyName System.Windows.Forms, System.Drawing
        $Gui = $true
    } catch { $Gui = $false }
}
$script:Form = $null
$script:CancelRequested = $false
$script:NoCancel = $false
$script:Installing = $false
$script:VerLabel = $null
$script:InstalledVersion = $null
$script:NewVersion = $null

# Keep the window responsive between (and during) the long steps, and stop at the next step after Cancel.
function Pump {
    if (-not $script:Form) { return }
    if ($script:BarBusy) { Show-Bar }
    [System.Windows.Forms.Application]::DoEvents()
    if ($script:CancelRequested -and -not $script:NoCancel) { throw (L 'Cancelled') }
}
# The launcher's colors (ocm/ui_theme.py, "blue")
function Rgb([string]$hex) { return [System.Drawing.ColorTranslator]::FromHtml($hex) }
$script:Col = @{}
if ($Gui) {
    $script:Col = @{ bg = (Rgb '#0f1218'); card = (Rgb '#141a24'); card2 = (Rgb '#1c2330'); border = (Rgb '#263042')
                     text = (Rgb '#eef2f8'); muted = (Rgb '#a3adbc'); faint = (Rgb '#697586'); accent = (Rgb '#2f7bff')
                     accentHi = (Rgb '#4d8dff'); ok = (Rgb '#39c98a'); bad = (Rgb '#ff6b76'); log = (Rgb '#0b0e14') }
}
$script:BarValue = 0
$script:BarBusy = $false
$script:BarTick = 0
# The bar: a track with a fill. Busy (a download): a short segment runs along the track, moved by Pump.
function Show-Bar {
    if (-not $script:Form) { return }
    $w = $script:BarTrack.ClientSize.Width
    if ($script:BarBusy) {
        $seg = [int]($w * 0.22)
        $script:BarTick = ($script:BarTick + [int](6 * $script:Scale)) % ($w + $seg)
        $script:BarFill.SetBounds($script:BarTick - $seg, 0, $seg, $script:BarTrack.ClientSize.Height)
    } else {
        $script:BarFill.SetBounds(0, 0, [int]($w * $script:BarValue / 100), $script:BarTrack.ClientSize.Height)
    }
}
function Set-BarBusy([bool]$busy) {
    $script:BarBusy = $busy
    $script:BarTick = 0
    Show-Bar
}
function Set-Progress([int]$pct) {
    if (-not $script:Form) { return }
    $script:BarBusy = $false
    $script:BarValue = [Math]::Max(0, [Math]::Min(100, $pct))
    $script:Pct.Text = "$($script:BarValue)%"
    Show-Bar
    Pump
}
# The end of a run: the top line, the bar and the percentage turn green (done) or red (failed).
function Set-Outcome([bool]$ok) {
    if (-not $script:Form) { return }
    $c = if ($ok) { $script:Col.ok } else { $script:Col.bad }
    $script:BarBusy = $false
    if ($ok) { $script:BarValue = 100; $script:Pct.Text = [string][char]0x2713 } else { $script:Pct.Text = '!' }
    $script:Pct.ForeColor = $c
    $script:TopLine.BackColor = $c
    $script:BarFill.BackColor = $c
    Show-Bar
}

# The version line: this setup, the version in the install folder and the version being installed.
function Get-InstalledVersion([string]$dir) {
    try {
        if (-not $dir) { return $null }
        $vf = Join-Path $dir 'VERSION'
        if (Test-Path -LiteralPath $vf -PathType Leaf) {
            $v = (Get-Content -LiteralPath $vf -Raw).Trim()
            if ($v) { return $v }
        }
        if (Test-Path -LiteralPath (Join-Path $dir 'openlauncher.py')) { return '?' }
    } catch { }
    return $null
}
function Format-VersionLine {
    $installed = if ($script:InstalledVersion) { $script:InstalledVersion } else { L 'VerNone' }
    $new = if ($script:NewVersion) { $script:NewVersion } else { L 'VerPending' }
    # installed -> new only: the installer's own version is in the window title
    return ((L 'VerInstalled') -f $installed) + '   →   ' + ((L 'VerNew') -f $new)
}
function Update-VersionLine {
    if ($script:VerLabel) { $script:VerLabel.Text = Format-VersionLine }
}

function Say($t, $c = 'Gray') {
    Write-Host $t -ForegroundColor $c
    if ($script:Form) {
        $line = ([string]$t).Trim()
        if ($line) {
            $script:LogBox.AppendText($line + "`r`n")
            $script:Status.Text = ($line -split "`n")[0]
            $script:Status.ForeColor = if ($c -in @('Red')) { $script:Col.bad }
                                       elseif ($c -in @('Green')) { $script:Col.ok }
                                       else { $script:Col.text }
        }
        Pump
    }
}
function Ask($q, $default) {
    if ($Quiet -or $Gui) { return $default }
    $a = Read-Host "$q [$default]"
    if ([string]::IsNullOrWhiteSpace($a)) { return $default }
    return $a.Trim()
}
function Fail($t) { Say "`n$(L 'ErrPrefix') $t" 'Red'; throw $t }

# Download a file. In the window it runs in the background so the window keeps drawing and shows the size so far.
function Save-Url([string]$Url, [string]$OutFile, $Headers) {
    if (-not $script:Form) {
        if ($Headers) { Invoke-WebRequest -Uri $Url -Headers $Headers -OutFile $OutFile -UseBasicParsing }
        else { Invoke-WebRequest -Uri $Url -OutFile $OutFile -UseBasicParsing }
        return
    }
    $wc = New-Object System.Net.WebClient
    if ($Headers) { foreach ($k in $Headers.Keys) { $wc.Headers[$k] = $Headers[$k] } }
    $task = $wc.DownloadFileTaskAsync([Uri]$Url, $OutFile)
    Set-BarBusy $true
    try {
        while (-not $task.IsCompleted) {
            try {
                if (Test-Path -LiteralPath $OutFile) {
                    $mb = (Get-Item -LiteralPath $OutFile).Length / 1MB
                    $script:Status.Text = (L 'Downloaded') -f $mb
                }
            } catch { }
            if ($script:CancelRequested) { $wc.CancelAsync() }
            Pump
            Start-Sleep -Milliseconds 80
        }
        if ($task.IsFaulted) { throw $task.Exception.GetBaseException() }
        if ($task.IsCanceled) { throw (L 'Cancelled') }
    } finally {
        $wc.Dispose()
        Set-BarBusy $false
    }
}

# Wait for a process without freezing the window.
function Wait-ProcessUI($Process) {
    while (-not $Process.HasExited) {
        Pump
        Start-Sleep -Milliseconds 100
    }
    $Process.WaitForExit()
}

function Get-GitHubHeaders {
    # Repository is public: use anonymous GitHub API access.
    # This avoids expired local gh tokens or credential helpers breaking setup.
    return @{
        'User-Agent' = 'ESYS_OpenLauncher_Free-Setup'
        'Accept' = 'application/vnd.github+json'
        'X-GitHub-Api-Version' = '2022-11-28'
    }
}

# The commit a ref points at ('refs/heads/main', 'refs/tags/v0.8.7'), read from the repository's git refs (the
# smart-HTTP ref list git itself reads, no API). An annotated tag gives the commit it points at.
function Get-RefSha([string]$Ref) {
    $w = Invoke-WebRequest -Uri "$GitUrl/info/refs?service=git-upload-pack" -UseBasicParsing -TimeoutSec 30 `
        -Headers @{ 'User-Agent' = 'ESYS_OpenLauncher_Free-Setup' }
    $c = $w.Content
    if ($c -is [byte[]]) { $c = [Text.Encoding]::ASCII.GetString($c) }
    $refs = @{}
    foreach ($m in [regex]::Matches([string]$c, '([0-9a-f]{40}) (refs/[^\s\x00]+)')) { $refs[$m.Groups[2].Value] = $m.Groups[1].Value }
    $sha = if ($refs.ContainsKey("$Ref^{}")) { $refs["$Ref^{}"] } else { $refs[$Ref] }
    if (-not $sha) { throw "$Ref was not found on GitHub" }
    return $sha
}
# True when GitHub's REST API refused because the hourly limit is used up (403 / 429).
function Test-ApiLimit($err) {
    try {
        $resp = $err.Exception.Response
        $code = [int]$resp.StatusCode
        if ($code -eq 429) { return $true }
        if ($code -ne 403) { return $false }
        $left = $null
        try { $left = $resp.Headers['X-RateLimit-Remaining'] } catch { }
        if (-not $left) { try { $left = ($resp.Headers.GetValues('X-RateLimit-Remaining') | Select-Object -First 1) } catch { } }
        if ("$left" -eq '0') { return $true }
        return ("$($err.Exception.Message) $($err.ErrorDetails.Message)" -match 'rate limit')
    } catch { return $false }
}
function Use-NoApi {
    if (-not $script:NoApi) { $script:NoApi = $true; Say (L 'ApiLimit') 'Yellow' }
}
# The source zip of a commit: the API's zipball, or codeload when the API can't be used.
function Save-Source([string]$Sha, [string]$OutFile, $Headers) {
    if (-not $script:NoApi) {
        try { Save-Url "$ApiUrl/zipball/$Sha" $OutFile $Headers; return }
        catch { if (-not (Test-ApiLimit $_)) { throw }; Use-NoApi }
    }
    Save-Url "$ZipUrl$Sha" $OutFile @{ 'User-Agent' = 'ESYS_OpenLauncher_Free-Setup' }
}

function Test-Python315 {
    param([string]$Exe)
    if (-not $Exe -or -not (Test-Path -LiteralPath $Exe)) { return $false }
    try {
        $probe = 'import sys, tkinter; print(sys.version_info[0]); print(sys.version_info[1]); print(sys.executable)'
        $output = @(& $Exe -c $probe 2>&1)
        if ($LASTEXITCODE -ne 0 -or $output.Count -lt 3) { return $false }
        if ($env:OCM_SETUP_PYTHON -and $Exe -eq $env:OCM_SETUP_PYTHON) { return ([int]$output[0] -eq 3) }
        return ([int]$output[0] -eq 3 -and [int]$output[1] -eq 15)
    } catch { return $false }
}

function Find-Python315 {
    if ($env:OCM_SETUP_PYTHON -and (Test-Python315 -Exe $env:OCM_SETUP_PYTHON)) { return $env:OCM_SETUP_PYTHON }
    $candidates = New-Object System.Collections.Generic.List[string]

    # Read registered runtimes, then validate each executable directly.
    $pyLauncher = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $pyLauncher) { $pyLauncher = Get-Command py -ErrorAction SilentlyContinue }
    if ($pyLauncher) {
        try {
            $listed = @(& $pyLauncher.Source -0p 2>$null)
            foreach ($line in $listed) {
                if ($line -match '(?i)([A-Z]:\\.*?python\.exe)\s*$') {
                    $candidatePath = $Matches[1].Trim()
                    if ((Test-Path -LiteralPath $candidatePath) -and -not $candidates.Contains($candidatePath)) {
                        $candidates.Add($candidatePath)
                    }
                }
            }
        } catch { }
    }

    # Standard per-user installation path and matching versioned directories.
    $pythonRoot = Join-Path $env:LOCALAPPDATA 'Programs\Python'
    $standard = Join-Path $pythonRoot 'Python315\python.exe'
    if (-not $candidates.Contains($standard)) { $candidates.Add($standard) }
    if (Test-Path -LiteralPath $pythonRoot) {
        Get-ChildItem -LiteralPath $pythonRoot -Directory -Filter 'Python315*' -ErrorAction SilentlyContinue | ForEach-Object {
            $candidate = Join-Path $_.FullName 'python.exe'
            if (-not $candidates.Contains($candidate)) { $candidates.Add($candidate) }
        }
    }

    foreach ($candidate in $candidates) {
        Pump
        if (Test-Python315 -Exe $candidate) { return $candidate }
    }
    return $null
}

function Refresh-PythonEnvironment {
    # winget may update PATH/registrations; refresh this PowerShell process.
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = @($machinePath, $userPath) -join ';'
}

function Install-Python315 {
    Say (L 'PyInstalling') 'Yellow'
    $installManager = Get-Command py.exe -ErrorAction SilentlyContinue
    if (-not $installManager) { $installManager = Get-Command py -ErrorAction SilentlyContinue }

    if ($installManager) {
        Say (L 'PyManager')
        if ($script:Form) {
            $p = Start-Process -FilePath $installManager.Source -ArgumentList @('install', '3.15') -WindowStyle Hidden -PassThru
            Wait-ProcessUI $p
            $managerExit = $p.ExitCode
        } else {
            & $installManager.Source install 3.15
            $managerExit = $LASTEXITCODE
        }
        if ($managerExit -eq 0) {
            Start-Sleep -Seconds 2
            $found = Find-Python315
            if ($found) { return $found }
        }
        Say ((L 'PyManagerFail') -f $managerExit) 'Yellow'
    }

    # Fallback to the official python.org 64-bit installer, not a third-party
    # package source. The installer is downloaded to TEMP and verified by exit.
    $installer = Join-Path $env:TEMP 'python-3.15.3-amd64.exe'
    $installerUrl = 'https://www.python.org/ftp/python/3.15.3/python-3.15.3-amd64.exe'
    Say (L 'PyDownload')
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        Save-Url $installerUrl $installer $null
        if (-not (Test-Path -LiteralPath $installer) -or (Get-Item -LiteralPath $installer).Length -lt 10MB) {
            Fail (L 'ErrPyIncomplete')
        }
        Say (L 'PyRun')
        $process = Start-Process -FilePath $installer -ArgumentList @('/quiet','InstallAllUsers=0','PrependPath=1','Include_launcher=1','Include_tcltk=1','Include_test=0') -PassThru
        Wait-ProcessUI $process
        if ($process.ExitCode -ne 0) { Fail ((L 'ErrPyExit') -f $process.ExitCode) }
        Refresh-PythonEnvironment
        Start-Sleep -Seconds 3
        $found = Find-Python315
        if ($found) { return $found }
    } catch {
        Fail ((L 'ErrPyAuto') -f $_.Exception.Message)
    } finally {
        Remove-Item -LiteralPath $installer -Force -ErrorAction SilentlyContinue
    }
    Fail (L 'ErrPyRequired')
}

# ------------------------------------------------------------------ the installation itself
# Returns @{ Dir; Version; Pyw }. Throws on any error (the window shows it, the console trap logs it).
function Invoke-Setup([string]$dir, [bool]$MakeShortcuts) {
    Say ((L 'LogHeader') -f $SetupVersion) 'Cyan'
    Write-Host ((L 'LogRepo') -f $RepoUrl)      # log file only: the window doesn't name the host
    Say ((L 'LogFolder') -f $dir)
    Set-Progress 3
    if (Test-Path (Join-Path $dir '.git')) { Fail (L 'ErrGit') }

    # Recognize an existing launcher installation even if one of its main files
    # was removed or damaged. This allows repair/upgrade without rejecting it.
    $upgradeMarkers = @('openlauncher.py', 'launcher_start.py', '.installed_at', '.source_commit')
    $upgrade = $false
    foreach ($marker in $upgradeMarkers) {
        if (Test-Path -LiteralPath (Join-Path $dir $marker)) { $upgrade = $true; break }
    }

    # Never overwrite an unrelated non-empty directory. If the default path is
    # occupied by unrelated files, automatically choose a clean sibling folder.
    if ((Test-Path -LiteralPath $dir -PathType Container) -and -not $upgrade -and
        (Get-ChildItem -LiteralPath $dir -Force | Select-Object -First 1)) {
        $baseDir = $dir
        $suffix = 2
        do {
            $dir = "$baseDir-$suffix"
            $suffix++
        } while (Test-Path -LiteralPath $dir)
        Say ((L 'NewFolder') -f $dir) 'Yellow'
    }
    $script:InstalledVersion = Get-InstalledVersion $dir
    if (-not $script:NewVersion -and $env:OCM_SETUP_TAG) { $script:NewVersion = $env:OCM_SETUP_TAG }
    Update-VersionLine
    Say (Format-VersionLine)

    # Python 3.12/winget fallback removed. This installer requires Python 3.15 only.
    Say (L 'PyCheck')
    $py = Find-Python315
    if (-not $py) {
        $py = Install-Python315
    }
    if (-not $py -or -not (Test-Python315 -Exe $py)) {
        Fail (L 'ErrPyRequired')
    }

    $pyw = Join-Path (Split-Path $py) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $pyw)) { $pyw = $py }
    Say ((L 'PyFound') -f $py)
    Set-Progress 15

    $tmp = Join-Path $env:TEMP ("esys-openlauncher-setup-" + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $tmp | Out-Null
    try {
        $zip = Join-Path $tmp 'source.zip'
        $tag = $env:OCM_SETUP_TAG
        $sourceCommit = $env:OCM_SETUP_COMMIT
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $GitHubHeaders = Get-GitHubHeaders

        if (-not $env:OCM_SETUP_ZIP) {
            Say (L 'GhCheck')
            if ($script:NoApi) {
                Say (L 'ApiLimit') 'Yellow'
                try { $null = Get-RefSha 'refs/heads/main' } catch { Fail ((L 'ErrRepo') -f $_.Exception.Message) }
            } else { try {
                $null = Invoke-RestMethod -Uri $ApiUrl -Headers $GitHubHeaders -UseBasicParsing
            } catch {
                $statusCode = 0
                try { $statusCode = [int]$_.Exception.Response.StatusCode } catch { }
                if (Test-ApiLimit $_) {
                    Use-NoApi
                    try { $null = Get-RefSha 'refs/heads/main' } catch { Fail ((L 'ErrRepo') -f $_.Exception.Message) }
                } elseif ($statusCode -eq 401) {
                    Fail (L 'Err401')
                } elseif ($statusCode -eq 403) {
                    Fail (L 'Err403')
                } elseif ($statusCode -eq 404) {
                    Fail (L 'Err404')
                } else {
                    Fail ((L 'ErrRepo') -f $_.Exception.Message)
                }
            } }
        }
        Set-Progress 20

        if ($env:OCM_SETUP_ZIP) {
            Say (L 'UseZip')
            Copy-Item $env:OCM_SETUP_ZIP $zip
        } elseif ($sourceCommit) {
            if ($env:OCM_SETUP_BRANCH -notin @('main', 'v0-testing')) { Fail (L 'ErrBranch') }
            if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail (L 'ErrSha') }
            Say ((L 'DlCommit') -f $sourceCommit.Substring(0, 8))
            Save-Source $sourceCommit $zip $GitHubHeaders
            if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail (L 'ErrSmall') }
        } elseif ($tag) {
            if ($tag -notmatch '^v0\.\d+\.\d+(-[0-9A-Za-z]+(\.[0-9A-Za-z]+)*)?$') {
                Fail ((L 'ErrTag') -f $tag)
            }
            Say ((L 'DlTag') -f $tag)
            if (-not $script:NoApi) {
                try {
                    $tagResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/$tag" -Headers $GitHubHeaders -UseBasicParsing
                    $sourceCommit = $tagResponse.sha
                } catch {
                    if (-not (Test-ApiLimit $_)) { Fail ((L 'ErrTagAccess') -f $_.Exception.Message) }
                    Use-NoApi
                }
            }
            if ($script:NoApi) {
                try { $sourceCommit = Get-RefSha "refs/tags/$tag" } catch { Fail ((L 'ErrTagAccess') -f $_.Exception.Message) }
            }
            if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail ((L 'ErrTagAccess') -f $tag) }
            Save-Source $sourceCommit $zip $GitHubHeaders
            if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail (L 'ErrSmall') }
        } else {
            Say (L 'DlMain')
            if (-not $script:NoApi) {
                try {
                    $commitResponse = Invoke-RestMethod -Uri "$ApiUrl/commits/main" -Headers $GitHubHeaders -UseBasicParsing
                    $sourceCommit = $commitResponse.sha
                } catch {
                    if (-not (Test-ApiLimit $_)) { Fail ((L 'ErrMain') -f $_.Exception.Message) }
                    Use-NoApi
                }
            }
            if ($script:NoApi) {
                try { $sourceCommit = Get-RefSha 'refs/heads/main' } catch { Fail ((L 'ErrMain') -f $_.Exception.Message) }
            }
            if ($sourceCommit -notmatch '^[0-9a-fA-F]{40}$') { Fail (L 'ErrMainSha') }
            Save-Source $sourceCommit $zip $GitHubHeaders
            if ((Get-Item -LiteralPath $zip).Length -lt 1024) { Fail (L 'ErrSmall') }
        }
        Say ((L 'DlDone') -f ((Get-Item -LiteralPath $zip).Length / 1MB))
        Set-Progress 60

        Say (L 'Extract')
        $extract = Join-Path $tmp 'extract'
        New-Item -ItemType Directory -Path $extract | Out-Null
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [System.IO.Compression.ZipFile]::ExtractToDirectory($zip, $extract)
        $entry = Get-ChildItem $extract -Filter 'openlauncher.py' -Recurse -File | Select-Object -First 1
        if (-not $entry) { Fail ((L 'ErrMissingFile') -f 'openlauncher.py') }
        if (-not (Test-Path (Join-Path $entry.Directory.FullName 'launcher_start.py'))) {
            Fail ((L 'ErrMissingFile') -f 'launcher_start.py')
        }
        $new = $entry.Directory.FullName
        $version = if (Test-Path (Join-Path $new 'VERSION')) { (Get-Content (Join-Path $new 'VERSION') -Raw).Trim() } else { $SetupVersion }
        $script:NewVersion = $version
        Update-VersionLine
        Set-Progress 70

        # From here on files are replaced: a cancel now would leave a half-updated folder.
        if ($upgrade) {
            Say ((L 'Updating') -f $version) 'Yellow'
            $script:NoCancel = $true
            Get-ChildItem $dir -Force | Where-Object { $Keep -notcontains $_.Name } | Remove-Item -Recurse -Force
        } else {
            Say ((L 'Installing') -f $version) 'Yellow'
            $script:NoCancel = $true
            New-Item -ItemType Directory $dir -Force | Out-Null
        }
        Set-Progress 75
        Get-ChildItem $new -Force | Where-Object { $Keep -notcontains $_.Name -and $SkipInstall -notcontains $_.Name } | ForEach-Object {
            Copy-Item -LiteralPath $_.FullName -Destination $dir -Recurse -Force
            Pump
        }
        foreach ($skip in $SkipInstallPaths) {
            $skipPath = Join-Path $dir $skip
            if (Test-Path -LiteralPath $skipPath) { Remove-Item -LiteralPath $skipPath -Recurse -Force }
        }
        Set-Progress 88
        # Also place the current installer scripts in the launcher install root for easy access.
        $installerSource = Join-Path $new 'installer'
        foreach ($installerName in @('ESYS_OpenLauncher_Free-Setup.ps1', 'ESYS_OpenLauncher_Free-Setup.bat')) {
            $installerFile = Join-Path $installerSource $installerName
            if (Test-Path -LiteralPath $installerFile -PathType Leaf) {
                Copy-Item -LiteralPath $installerFile -Destination (Join-Path $dir $installerName) -Force
                Say ((L 'CopyInstaller') -f $installerName)
            } else {
                Say ((L 'SkipInstaller') -f $installerName) 'Yellow'
            }
        }
        # Refresh the installation timestamp on every successful install or launcher update.
        # This is displayed on the launcher's Home > Updates card.
        $installStamp = Join-Path $dir '.installed_at'
        $installDateUtc = [DateTime]::UtcNow
        $installDateUtc.ToString('o', [Globalization.CultureInfo]::InvariantCulture) |
            Set-Content -LiteralPath $installStamp -Encoding ASCII
        Say ((L 'Stamp') -f $installDateUtc.ToLocalTime().ToString('yyyy-MM-dd'))
        if ($sourceCommit -and $sourceCommit -match '^[0-9a-fA-F]{40}$') {
            Set-Content -LiteralPath (Join-Path $dir '.source_commit') -Value $sourceCommit.ToLowerInvariant() -Encoding ASCII
        }
        Get-ChildItem $dir -Recurse -File | Unblock-File -ErrorAction SilentlyContinue
        $iconScript = Join-Path $dir 'assets\make_icon.py'
        if (Test-Path $iconScript) {
            Say (L 'Icon')
            & $py $iconScript
            if ($LASTEXITCODE -ne 0) { Say (L 'IconFail') 'Yellow' }
        }
        Set-Progress 94
    } finally {
        Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
    }

    if ($MakeShortcuts) {
        $shell = New-Object -ComObject WScript.Shell
        $places = @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('Programs'))
        foreach ($place in $places) {
            if (-not (Test-Path $place)) { New-Item -ItemType Directory $place -Force | Out-Null }
            $lnk = $shell.CreateShortcut((Join-Path $place 'ESYS_OpenLauncher_Free.lnk'))
            $lnk.TargetPath = $pyw
            $lnk.Arguments = '"' + (Join-Path $dir 'launcher_start.py') + '"'
            $lnk.WorkingDirectory = $dir
            $ico = Join-Path $dir 'assets\openlauncher.ico'
            if (Test-Path $ico) { $lnk.IconLocation = $ico }
            $lnk.Description = 'ESYS_OpenLauncher_Free - ESYS Edition'
            $lnk.Save()
        }
        Say (L 'ShortcutsMade')
    }
    Set-Progress 100
    Say ((L 'DoneLog') -f $version) 'Green'
    Say ((L 'Location') -f $dir)
    return @{ Dir = $dir; Version = $version; Pyw = $pyw }
}

function Start-Launcher($result) {
    Start-Process -FilePath $result.Pyw -ArgumentList ('"' + (Join-Path $result.Dir 'launcher_start.py') + '"') -WorkingDirectory $result.Dir
}

# ------------------------------------------------------------------ the setup window
function Save-Snapshot([string]$suffix) {
    if (-not $env:OCM_SETUP_SNAPSHOT -or -not $script:Form) { return }
    try {
        $bmp = New-Object System.Drawing.Bitmap($script:Form.Width, $script:Form.Height)
        $script:Form.DrawToBitmap($bmp, (New-Object System.Drawing.Rectangle(0, 0, $script:Form.Width, $script:Form.Height)))
        $bmp.Save($env:OCM_SETUP_SNAPSHOT + $suffix + '.png', [System.Drawing.Imaging.ImageFormat]::Png)
        $bmp.Dispose()
    } catch { }
}

function P($x, $y) { return New-Object System.Drawing.Point([int]($x * $script:Scale), [int]($y * $script:Scale)) }
function Z($w, $h) { return New-Object System.Drawing.Size([int]($w * $script:Scale), [int]($h * $script:Scale)) }

# A font for the window's language (CJK scripts read best in their own UI font), else Segoe UI.
function Get-UiFontName {
    $wanted = switch ($Langs[$LangIdx]) {
        'ko' { @('Malgun Gothic') }
        'ja' { @('Yu Gothic UI', 'Meiryo UI', 'MS UI Gothic') }
        'zh' { @('Microsoft YaHei UI', 'Microsoft YaHei', 'SimSun') }
        default { @('Segoe UI') }
    }
    foreach ($name in $wanted) {
        try {
            $f = New-Object System.Drawing.Font($name, 9)
            $ok = $f.Name -eq $name
            $f.Dispose()
            if ($ok) { return $name }
        } catch { }
    }
    return [System.Drawing.SystemFonts]::MessageBoxFont.Name
}

# The console this setup was started from (the BAT's) is not needed while the window is open: hide it.
function Hide-ConsoleWindow {
    try {
        Add-Type -Namespace OcmSetup -Name Con -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow(); [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);'
        $h = [OcmSetup.Con]::GetConsoleWindow()
        if ($h -ne [IntPtr]::Zero) { [void][OcmSetup.Con]::ShowWindow($h, 0) }
    } catch { }
}

function Show-SetupWindow {
    Hide-ConsoleWindow
    try {
        Add-Type -Namespace OcmSetup -Name Dpi -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
        [OcmSetup.Dpi]::SetProcessDPIAware() | Out-Null
    } catch { }
    [System.Windows.Forms.Application]::EnableVisualStyles()
    # Positions below are for 100 % (96 DPI); scale them for this screen. Fonts in points scale by themselves.
    $script:Scale = 1.0
    try {
        $g = [System.Drawing.Graphics]::FromHwnd([IntPtr]::Zero)
        $script:Scale = [Math]::Max(1.0, $g.DpiX / 96.0)
        $g.Dispose()
    } catch { }
    $update = $Quiet
    $fontName = Get-UiFontName
    $font = New-Object System.Drawing.Font($fontName, 9)
    $form = New-Object System.Windows.Forms.Form
    $heading = if ($update) { L 'TitleUpdate' } else { L 'TitleInstall' }
    $form.Text = "$heading $SetupVersion"
    $form.AutoScaleMode = 'None'
    $form.Font = $font
    $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false
    $form.StartPosition = 'CenterScreen'
    $H = if ($update) { 410 } else { 510 }
    $form.ClientSize = (Z 640 $H)
    # not $C: PowerShell names ignore case, and the run's foreach ($c in ...) would replace it
    $Pal = $script:Col
    $form.BackColor = $Pal.bg
    $form.ForeColor = $Pal.text
    try {
        $iconPath = Join-Path $default 'assets\openlauncher.ico'
        if (Test-Path -LiteralPath $iconPath) { $form.Icon = New-Object System.Drawing.Icon($iconPath) }
    } catch { }
    # a dark title bar, like the launcher's (Windows 10 2004 and later; older Windows keep their own)
    $form.Add_HandleCreated({
        try {
            Add-Type -Namespace OcmSetup -Name Dwm -MemberDefinition '[DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(IntPtr h, int a, ref int v, int s);'
            $on = 1
            if ([OcmSetup.Dwm]::DwmSetWindowAttribute($this.Handle, 20, [ref]$on, 4) -ne 0) {
                [void][OcmSetup.Dwm]::DwmSetWindowAttribute($this.Handle, 19, [ref]$on, 4)
            }
        } catch { }
    })
    function New-FlatButton([string]$text, [bool]$primary) {
        $b = New-Object System.Windows.Forms.Button
        $b.Text = $text
        $b.FlatStyle = 'Flat'
        $b.UseVisualStyleBackColor = $false
        $b.Cursor = [System.Windows.Forms.Cursors]::Hand
        if ($primary) {
            $b.BackColor = $Pal.accent; $b.ForeColor = [System.Drawing.Color]::White
            $b.FlatAppearance.BorderColor = $Pal.accent
            $b.FlatAppearance.MouseOverBackColor = $Pal.accentHi
            $b.Font = New-Object System.Drawing.Font($fontName, 9, [System.Drawing.FontStyle]::Bold)
        } else {
            $b.BackColor = $Pal.card2; $b.ForeColor = $Pal.muted
            $b.FlatAppearance.BorderColor = $Pal.border
            $b.FlatAppearance.MouseOverBackColor = $Pal.border
        }
        return $b
    }

    # the header card: a blue line on top, the E tile, the title, the intro, the versions and the percentage
    $topLine = New-Object System.Windows.Forms.Panel
    $topLine.BackColor = $Pal.accent
    $topLine.Location = (P 16 14)
    $topLine.Size = (Z 608 3)
    $form.Controls.Add($topLine)
    $head = New-Object System.Windows.Forms.Panel
    $head.BackColor = $Pal.card
    $head.Location = (P 16 17)
    $head.Size = (Z 608 96)
    $form.Controls.Add($head)
    $tile = New-Object System.Windows.Forms.Label
    $tile.Text = 'E'
    $tile.TextAlign = 'MiddleCenter'
    $tile.BackColor = $Pal.card2
    $tile.ForeColor = $Pal.accentHi
    $tile.Font = New-Object System.Drawing.Font('Segoe UI', 24, [System.Drawing.FontStyle]::Bold)
    $tile.Location = (P 14 18)
    $tile.Size = (Z 58 58)
    $head.Controls.Add($tile)
    $title = New-Object System.Windows.Forms.Label
    $title.Text = $heading
    $title.ForeColor = $Pal.text
    $title.Font = New-Object System.Drawing.Font($fontName, 14, [System.Drawing.FontStyle]::Bold)
    $title.Location = (P 86 12)
    $title.Size = (Z 400 30)
    $title.AutoEllipsis = $true
    $head.Controls.Add($title)
    $intro = New-Object System.Windows.Forms.Label
    $intro.Text = if ($update) { L 'IntroUpdate' } else { L 'Intro' }
    $intro.ForeColor = $Pal.muted
    $intro.Location = (P 88 42)
    $intro.Size = (Z 506 30)
    $head.Controls.Add($intro)
    $verLabel = New-Object System.Windows.Forms.Label
    $verLabel.ForeColor = $Pal.accentHi
    $verLabel.Font = New-Object System.Drawing.Font($fontName, 9, [System.Drawing.FontStyle]::Bold)
    $verLabel.Location = (P 88 72)
    $verLabel.Size = (Z 506 20)
    $verLabel.AutoEllipsis = $true
    $head.Controls.Add($verLabel)
    $pct = New-Object System.Windows.Forms.Label
    $pct.Text = ''
    $pct.TextAlign = 'TopRight'
    $pct.ForeColor = $Pal.accentHi
    $pct.Font = New-Object System.Drawing.Font('Segoe UI', 17, [System.Drawing.FontStyle]::Bold)
    $pct.Location = (P 488 8)
    $pct.Size = (Z 108 34)
    $head.Controls.Add($pct)
    $pct.BringToFront()
    $script:VerLabel = $verLabel
    $script:InstalledVersion = Get-InstalledVersion $default
    $script:NewVersion = $env:OCM_SETUP_TAG
    Update-VersionLine

    $y = 128
    $folderBox = $null; $shortcutBox = $null; $launchBox = $null; $browse = $null
    if (-not $update) {
        $folderLabel = New-Object System.Windows.Forms.Label
        $folderLabel.Text = L 'Folder'
        $folderLabel.ForeColor = $Pal.muted
        $folderLabel.Font = New-Object System.Drawing.Font($fontName, 9, [System.Drawing.FontStyle]::Bold)
        $folderLabel.Location = (P 16 $y)
        $folderLabel.AutoSize = $true
        $form.Controls.Add($folderLabel)
        $folderBox = New-Object System.Windows.Forms.TextBox
        $folderBox.Text = $default
        $folderBox.BorderStyle = 'FixedSingle'
        $folderBox.BackColor = $Pal.card2
        $folderBox.ForeColor = $Pal.text
        $folderBox.Location = (P 16 ($y + 24))
        $folderBox.Size = (Z 470 26)
        $folderBox.Add_TextChanged({
            $script:InstalledVersion = Get-InstalledVersion $folderBox.Text.Trim()
            Update-VersionLine
        })
        $form.Controls.Add($folderBox)
        $browse = New-FlatButton (L 'Browse') $false
        $browse.Location = (P 494 ($y + 22))
        $browse.Size = (Z 130 29)
        $browse.Add_Click({
            $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
            $dlg.Description = L 'PickFolder'
            $dlg.ShowNewFolderButton = $true
            $parent = Split-Path -Parent $folderBox.Text
            if ($parent -and (Test-Path -LiteralPath $parent)) { $dlg.SelectedPath = $parent }
            if ($dlg.ShowDialog($form) -eq 'OK') {
                # a chosen parent folder gets its own ESYS_OpenLauncher_Free subfolder, like the default
                $picked = $dlg.SelectedPath
                if ((Split-Path -Leaf $picked) -ne 'ESYS_OpenLauncher_Free') { $picked = Join-Path $picked 'ESYS_OpenLauncher_Free' }
                $folderBox.Text = $picked
            }
        })
        $form.Controls.Add($browse)
        $shortcutBox = New-Object System.Windows.Forms.CheckBox
        $shortcutBox.Text = L 'Shortcuts'
        $shortcutBox.ForeColor = $Pal.text
        $shortcutBox.FlatStyle = 'Flat'
        $shortcutBox.Checked = $env:OCM_SETUP_NO_SHORTCUTS -ne '1'
        $shortcutBox.Location = (P 18 ($y + 62))
        $shortcutBox.AutoSize = $true
        $form.Controls.Add($shortcutBox)
        $launchBox = New-Object System.Windows.Forms.CheckBox
        $launchBox.Text = L 'Launch'
        $launchBox.ForeColor = $Pal.text
        $launchBox.FlatStyle = 'Flat'
        $launchBox.Checked = $env:OCM_SETUP_NO_LAUNCH -ne '1'
        $launchBox.Location = (P 18 ($y + 88))
        $launchBox.AutoSize = $true
        $form.Controls.Add($launchBox)
        $y += 124
    }

    # the bar: a thin track and its fill (Set-Progress, Set-BarBusy, Set-Outcome)
    $barTrack = New-Object System.Windows.Forms.Panel
    $barTrack.BackColor = $Pal.card2
    $barTrack.Location = (P 16 $y)
    $barTrack.Size = (Z 608 6)
    $form.Controls.Add($barTrack)
    $barFill = New-Object System.Windows.Forms.Panel
    $barFill.BackColor = $Pal.accent
    $barFill.SetBounds(0, 0, 0, $barTrack.ClientSize.Height)
    $barTrack.Controls.Add($barFill)
    $status = New-Object System.Windows.Forms.Label
    $status.Text = if ($update) { '' } else { L 'Ready' }
    $status.ForeColor = $Pal.text
    $status.Location = (P 16 ($y + 14))
    $status.Size = (Z 608 22)
    $status.AutoEllipsis = $true
    $form.Controls.Add($status)
    $logBox = New-Object System.Windows.Forms.TextBox
    $logBox.Multiline = $true
    $logBox.ReadOnly = $true
    $logBox.ScrollBars = 'Vertical'
    $logBox.BorderStyle = 'FixedSingle'
    $logBox.BackColor = $Pal.log
    $logBox.ForeColor = $Pal.muted
    # Consolas has no CJK glyphs: Korean, Japanese and Chinese logs use the window's font
    $logFont = if ($Langs[$LangIdx] -in @('ko', 'ja', 'zh')) { $fontName } else { 'Consolas' }
    $logBox.Font = New-Object System.Drawing.Font($logFont, 8.5)
    $logBox.Location = (P 16 ($y + 42))
    $logBox.Size = (Z 608 ($H - $y - 42 - 58))
    $form.Controls.Add($logBox)

    $btnY = $H - 44
    $openLog = New-FlatButton (L 'OpenLog') $false
    $openLog.Location = (P 16 $btnY)
    $openLog.Size = (Z 140 30)
    $openLog.Visible = $false
    $openLog.Add_Click({ if (Test-Path -LiteralPath $SetupLog) { Start-Process notepad.exe -ArgumentList ('"' + $SetupLog + '"') } })
    $form.Controls.Add($openLog)
    $install = New-FlatButton (L 'Install') $true
    $install.Location = (P 356 $btnY)
    $install.Size = (Z 130 30)
    $install.Visible = -not $update
    $form.Controls.Add($install)
    $close = New-FlatButton (L 'Cancel') $false
    $close.Location = (P 494 $btnY)
    $close.Size = (Z 130 30)
    $close.Add_Click({ $form.Close() })
    $form.Controls.Add($close)
    $form.AcceptButton = $install

    $script:Form = $form; $script:BarTrack = $barTrack; $script:BarFill = $barFill; $script:Pct = $pct
    $script:TopLine = $topLine; $script:Status = $status; $script:LogBox = $logBox
    $script:Failed = $false; $script:Result = $null

    $form.Add_FormClosing({
        param($sender, $e)
        if (-not $script:Installing) { return }
        $e.Cancel = $true
        if ($script:NoCancel) {
            [System.Windows.Forms.MessageBox]::Show($form, (L 'CannotCancel'), $form.Text, 'OK', 'Information') | Out-Null
        } elseif ([System.Windows.Forms.MessageBox]::Show($form, (L 'CancelAsk'), $form.Text, 'YesNo', 'Question') -eq 'Yes') {
            $script:CancelRequested = $true
        }
    })

    $run = {
        if ($folderBox -and -not $folderBox.Text.Trim()) {
            [System.Windows.Forms.MessageBox]::Show($form, (L 'NeedFolder'), $form.Text, 'OK', 'Warning') | Out-Null
            return
        }
        $script:Installing = $true
        $script:CancelRequested = $false
        $script:NoCancel = $false
        foreach ($c in @($folderBox, $browse, $shortcutBox, $launchBox, $install)) { if ($c) { $c.Enabled = $false } }
        $openLog.Visible = $false
        $logBox.Clear()
        $status.ForeColor = $Pal.text
        $topLine.BackColor = $Pal.accent; $barFill.BackColor = $Pal.accent; $pct.ForeColor = $Pal.accentHi
        $makeShortcuts = if ($shortcutBox) { $shortcutBox.Checked } else { $env:OCM_SETUP_NO_SHORTCUTS -ne '1' }
        $launch = if ($launchBox) { $launchBox.Checked } else { $env:OCM_SETUP_NO_LAUNCH -ne '1' }
        $target = if ($folderBox) { $folderBox.Text.Trim() } else { $default }
        try {
            $script:Result = Invoke-Setup ([IO.Path]::GetFullPath($target)) $makeShortcuts
            $script:Failed = $false
            $status.Text = if ($update) { L 'DoneUpdate' } else { L 'Done' }
            $status.ForeColor = $Pal.ok
            Set-Outcome $true
            Save-Snapshot '-2'
            if ($launch) {
                $status.Text = $status.Text + ' ' + (L 'Starting')
                Pump
                Start-Launcher $script:Result
                $script:Installing = $false
                $script:CloseTimer = New-Object System.Windows.Forms.Timer
                $script:CloseTimer.Interval = 1500
                $script:CloseTimer.Add_Tick({ $this.Stop(); $script:Form.Close() })
                $script:CloseTimer.Start()
            } elseif ($env:OCM_SETUP_SNAPSHOT) {
                $script:Installing = $false
                $form.Close()                   # test hook
            }
        } catch {
            $script:Failed = $true
            $msg = $_.Exception.Message
            Write-Host "$(L 'ErrPrefix') $msg" -ForegroundColor Red
            $logBox.AppendText("[" + (L 'Failed') + "] " + $msg + "`r`n")
            $status.Text = (L 'Failed') + ': ' + $msg
            $status.ForeColor = $Pal.bad
            Set-Outcome $false
            $openLog.Visible = $true
            Save-Snapshot '-2'
            if ($env:OCM_SETUP_SNAPSHOT) { $script:Installing = $false; $form.Close() }
            # nothing was replaced yet: the user can fix the folder and try again
            if (-not $script:NoCancel) {
                foreach ($c in @($folderBox, $browse, $shortcutBox, $launchBox, $install)) { if ($c) { $c.Enabled = $true } }
            }
        } finally {
            $script:Installing = $false
            $close.Text = L 'Close'
            $close.Enabled = $true
            if (-not $script:Failed) {           # done: Close becomes the main button
                $close.BackColor = $Pal.accent; $close.ForeColor = [System.Drawing.Color]::White
                $close.FlatAppearance.BorderColor = $Pal.accent; $close.FlatAppearance.MouseOverBackColor = $Pal.accentHi
            }
        }
    }
    $install.Add_Click($run)
    $form.Add_Shown({
        $form.Activate()
        if ($folderBox) { $folderBox.Select($folderBox.Text.Length, 0) }   # no highlighted path
        Save-Snapshot '-1'
        if ($update) {
            # an update starts by itself; a short delay lets the window draw first
            $script:StartTimer = New-Object System.Windows.Forms.Timer
            $script:StartTimer.Interval = 200
            $script:StartTimer.Add_Tick({ $this.Stop(); & $run })
            $script:StartTimer.Start()
        } elseif ($env:OCM_SETUP_SNAPSHOT) {
            $form.Close()                       # test hook: picture of the start page only
        }
    })
    [void]$form.ShowDialog()
    $script:Form = $null
    return (-not $script:Failed)
}

# ------------------------------------------------------------------ run
if ($Gui) {
    $ok = Show-SetupWindow
    if ($TranscriptStarted) {
        Stop-Transcript | Out-Null
        $TranscriptStarted = $false
    }
    if (-not $ok) { exit 1 }
    exit 0
}

$dir = [IO.Path]::GetFullPath((Ask (L 'Folder') $default))
$result = Invoke-Setup $dir ($env:OCM_SETUP_NO_SHORTCUTS -ne '1')
if ($env:OCM_SETUP_NO_LAUNCH -ne '1' -and ((Ask (L 'AskLaunch') 'y') -match '^[yY]')) {
    Start-Launcher $result
}
if ($TranscriptStarted) {
    Stop-Transcript | Out-Null
    $TranscriptStarted = $false
}
