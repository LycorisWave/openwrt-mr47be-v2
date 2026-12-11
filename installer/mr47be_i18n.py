LANGUAGES = [

    ("ru", "Русский", "Russian"),

    ("en", "English", "English"),

    ("uk", "Українська", "Ukrainian"),

    ("pl", "Polski", "Polish"),

    ("de", "Deutsch", "German"),

    ("fr", "Français", "French"),

    ("es", "Español", "Spanish"),

    ("it", "Italiano", "Italian"),

    ("pt", "Português", "Portuguese"),

    ("nl", "Nederlands", "Dutch"),

    ("cs", "Čeština", "Czech"),

    ("sk", "Slovenčina", "Slovak"),

    ("ro", "Română", "Romanian"),

    ("bg", "Български", "Bulgarian"),

    ("hu", "Magyar", "Hungarian"),

    ("el", "Ελληνικά", "Greek"),

    ("sv", "Svenska", "Swedish"),

    ("no", "Norsk", "Norwegian"),

    ("fi", "Suomi", "Finnish"),

    ("da", "Dansk", "Danish"),

    ("hr", "Hrvatski", "Croatian"),

    ("sr", "Српски", "Serbian"),

    ("tr", "Türkçe", "Turkish"),

    ("lt", "Lietuvių", "Lithuanian"),

    ("lv", "Latviešu", "Latvian"),

    ("et", "Eesti", "Estonian"),

    ("zh", "中文 (简体)", "Chinese"),

    ("ja", "日本語", "Japanese"),

]


LANG_CODES = {code for code, _, _ in LANGUAGES}


_EN = {


    "nav_footer": "↑/↓ Navigate · Enter Select · 1-9 Quick · Esc/0 Back",

    "grid_footer": "↑/↓/←/→ Navigate · Enter Select · Esc/0 Exit",

    "press_enter": "Press Enter to continue...",

    "select_prompt": "Select> ",

    "confirm": "Confirm",

    "cancel": "Cancel",

    "confirm_write_banner": "Confirm write operation:",

    "default_hint": "Default: {default} (Enter — accept, '0' — back)",

    "enter_hint": "Enter value ('0' — back)",

    "pwd_hint": "Type password and press Enter (Esc — back)",

    "pwd_hint_empty": "Type password and press Enter (Esc — back · Enter — empty)",

    "pwd_empty_err": "Password cannot be empty.",

    "ctrlc_cancel": "Ctrl+C Cancel",

    "write_no_poweroff": "Write in progress — do not power off",

    "cancel_blocked": "Flash write in progress — cancellation blocked for safety",

    "back": "Back",

    "exit": "Exit",

    "refresh": "Refresh",

    "disconnect": "Disconnect",

    "error": "Error",

    "complete": "Complete",

    "not_found": "Not Found",

    "invalid_file": "Invalid File",

    "invalid_image": "Invalid Image",

    "path": "Path",

    "retry": "Retry",


    "conn_mode": "Connection Mode",

    "mode_stock_web": "Mercusys Stock WebUI",

    "mode_stock_web_desc": "HTTP API · no UART",

    "mode_upgrade": "Upgrade OpenWrt",

    "mode_upgrade_desc": "Keep all configs · SSH",

    "upgrade_keep_cfg": "Upgrade OpenWrt (keep configs)",

    "confirm_upgrade": "Confirm Upgrade",

    "mode_openwrt_ssh": "OpenWrt (SSH)",

    "mode_openwrt_ssh_desc": "LAN · no UART",

    "mode_uart_eth": "UART + Ethernet",

    "mode_uart_eth_desc": "TFTP initramfs + SSH",

    "mode_uart_only": "UART only",

    "mode_uart_only_desc": "Serial fallback",

    "mode_uboot_http": "U-Boot HTTP Recovery",

    "mode_uboot_http_desc": "Signed ZIP · Reset/UART",


    "router_ip": "Router IP",

    "ip_address": "IP address",

    "pc_ip_tftp": "PC IP (TFTP)",

    "username": "Username",

    "password": "Password",

    "image": "Image",

    "device": "Device",

    "current": "Current",

    "target": "Target",

    "file": "File",

    "version": "Version",

    "method": "Method",

    "img_verify": "Image Verification",

    "probing_webui": "Probing WebUI",

    "webui_unreachable": "WebUI Unreachable",

    "manual_upload": "Manual upload (browser)",

    "webui_auth": "WebUI Authentication",

    "authenticating": "Authenticating",

    "auth_failed": "Authentication Failed",

    "retry_pwd": "Retry password",

    "confirm_flash": "Confirm Flash",

    "inactive_slot_preserved": "Inactive NAND slot (stock slot preserved)",

    "flashing_openwrt": "Flashing OpenWrt",

    "upload_failed": "Upload Failed",

    "manual_webui_title": "Manual WebUI Upload",

    "waiting_openwrt": "Waiting for OpenWrt",

    "flash_complete": "Flash Complete",

    "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / empty password).",

    "connect_lan_mode2": "Connect to a LAN port and use Mode [2] (OpenWrt SSH).",

    "transition_missing": "Transition Image Missing",

    "build_from": "Build from",

    "select_bin_ubi": "Select .bin / .ubi",

    "building_image": "Building Image",

    "build_error": "Build Error",

    "select_image": "Select Image",

    "connecting": "Connecting",

    "ssh_error": "SSH Error",

    "create_backup_q": "Create NAND Backup?",


    "serial_error": "Serial Error",

    "uart_error": "UART Error",

    "uart_port": "UART Port",

    "port_example": "Port (e.g. COM3)",

    "port": "Port",

    "manual_input": "Manual input",

    "manual_ip": "Manual IP",

    "manual_path": "Manual path",

    "eth_iface": "Ethernet Interface",

    "backup_on_connect_q": "Backup on Connect?",

    "network_error": "Network Error",

    "uart_eth_boot": "UART + Ethernet Boot",

    "power_cycle_now": "Power-cycle router now.",

    "power_cycle": "Power-cycle router.",

    "conn_error": "Connection Error",

    "running_openwrt": "Running OpenWrt",

    "inactive_slot_update": "Inactive slot update",

    "uboot_mwl": "U-Boot mw.l bootstrap",

    "slow_hours": "Slow (hours)",

    "uboot_entry": "U-Boot HTTP Entry",

    "reset_no_uart": "Reset button (no UART)",

    "hold_reset_desc": "Hold Reset at power-on",

    "auto_uboot_httpd": "Auto U-Boot httpd",

    "confirm_uboot_rec": "Confirm U-Boot Recovery",

    "hold_reset_poweron": "Power on router while holding Reset (~10s).",

    "recovery_error": "Recovery Error",


    "part_mgr": "MR47BE v2 · Partition Manager",

    "slot": "Slot",

    "size": "Size",

    "system": "System",

    "status": "Status",

    "booted": "Booted",

    "backup": "Backup",

    "active": "ACTIVE",

    "active_short": "Active",

    "running_tag": "[running]",

    "empty": "Empty",

    "extra_storage": "OpenWrt Storage (+52.75 MB)",

    "install_slot_a": "Install into Slot A",

    "install_slot_b": "Install into Slot B",

    "install_into_slot": "Install into Slot {label}",

    "alloc_100": "Allocate 100% to OpenWrt",

    "set_active_arrow": "Set active slot ({cur} -> {nxt})",

    "create_backup": "Create backup",

    "reboot_slot": "Reboot (Slot {label})",

    "refreshing": "Refreshing",

    "reboot": "Reboot",

    "rebooting": "Rebooting",

    "boot_slot": "Boot slot",

    "active_slot": "Active slot",

    "nand_backup": "NAND Backup",

    "backup_error": "Backup Error",

    "backup_verified": "Backup Verified (SHA-256)",

    "target_slot": "Target slot",

    "no_os_warn": "Target slot has no recognized bootable OS.",

    "set_active_slot": "Set Active Slot",

    "updating_boot_idx": "Updating tp_boot_idx",

    "active_slot_updated": "Active Slot Updated",

    "orig_firmware": "Original Firmware (Mercusys)",

    "direct_ubi_or_zip": "Direct UBI / Official ZIP",

    "custom_file": "Custom File",

    "path_bin_ubi": "Path (.bin / .ubi)",

    "missing_file": "Missing File",

    "verifying_openwrt": "Verifying OpenWrt",

    "validating": "Validating",

    "set_slot_active_q": "Set Slot {label} Active?",

    "confirm_write": "Confirm Write",

    "select_zip_manual": "Select .zip manually",

    "verifying_ubi": "Verifying UBI",

    "invalid_ubi": "Invalid UBI",

    "validating_zip": "Validating ZIP",

    "invalid_zip": "Invalid ZIP",

    "slot_in_use": "Slot In Use",

    "cannot_ubi_running": "Cannot write raw UBI to running slot over SSH. Write to inactive slot or use UART+ETH.",

    "upgrading_slot": "Upgrading Slot {label}",

    "sysupgrade_error": "Sysupgrade Error",

    "sysupgrade_started": "Sysupgrade Started",

    "sysupgrade_reboot_hint": "Router is flashing and rebooting. Reconnect via Mode [2].",

    "writing_slot": "Writing Slot {label}",

    "write_error": "Write Error",

    "slot_verified": "Slot {label} Verified",

    "ssh_required": "OpenWrt SSH Required",

    "boot_openwrt_mode2": "Boot into OpenWrt and connect via Mode [2].",

    "boot_nand_first": "Boot into NAND OpenWrt first.",

    "formatting_slot": "Formatting Slot {label}",

    "no_backups": "No Backups",

    "scanning_backups": "Scanning Backups",

    "no_backups_found": "No Backups Found",

    "select_backup": "Select Backup",

    "scanning_zips": "Scanning ZIPs",

    "official_zip": "Official Mercusys ZIP",


    "ph_prepare": "Preparing",

    "ph_probe": "Connecting",

    "ph_login": "Authenticating",

    "ph_webui-upload": "Uploading image",

    "ph_webui-flash": "Flashing",

    "ph_wait-reboot": "Rebooting",

    "ph_wait-openwrt": "Waiting for SSH",

    "ph_ssh-connect": "Connecting SSH",

    "ph_inspect": "Reading metadata",

    "ph_inspect-slot:A": "Reading Slot A",

    "ph_inspect-slot:B": "Reading Slot B",

    "ph_set-slot": "Updating boot slot",

    "ph_upload": "Uploading file",

    "ph_upload:A": "Uploading to Slot A",

    "ph_upload:B": "Uploading to Slot B",

    "ph_write:A": "Writing Slot A",

    "ph_write:B": "Writing Slot B",

    "ph_verify:A": "Verifying Slot A",

    "ph_verify:B": "Verifying Slot B",

    "ph_sysupgrade:A": "Upgrading Slot A",

    "ph_sysupgrade:B": "Upgrading Slot B",

    "ph_extra-storage:A": "Formatting Slot A",

    "ph_extra-storage:B": "Formatting Slot B",

    "ph_backup:appsblenv": "Dumping appsblenv (mtd8)",

    "ph_backup:art": "Dumping ART (mtd10)",

    "ph_backup:slot-a": "Dumping Slot A (mtd12)",

    "ph_backup:slot-b": "Dumping Slot B (mtd13)",

    "ph_backup:tp-data": "Dumping tp_data (mtd14)",

    "ph_power-cycle": "Waiting for U-Boot",

    "ph_ram-transfer": "Loading initramfs (TFTP)",

    "ph_ram-boot": "Booting initramfs",

    "ph_ssh": "Connecting SSH",

    "ph_nand-boot": "Booting NAND",

    "ph_recovery-page": "Waiting for U-Boot HTTP",

    "ph_recovery-upload": "Uploading to U-Boot",

    "ph_recovery-ack": "Awaiting U-Boot status",

    "ph_recovery-result": "Flashing in U-Boot",

    "ph_recovery-restart": "Restarting",

    "ph_recovery-reboot": "Waiting for boot",

    "ph_hash": "Computing checksums",

    "ph_scan": "Scanning files",

}


_TRANSLATIONS = {

    "en": _EN,

    "ru": {

        "nav_footer": "↑/↓ Навигация · Enter Выбор · 1-9 Быстро · Esc/0 Назад",

        "grid_footer": "↑/↓/←/→ Навигация · Enter Выбор · Esc/0 Выход",

        "press_enter": "Нажмите Enter для продолжения...",

        "select_prompt": "Выбор> ",

        "confirm": "Подтвердить",

        "cancel": "Отмена",

        "confirm_write_banner": "Подтвердите запись:",

        "default_hint": "По умолчанию: {default} (Enter — принять, '0' — назад)",

        "enter_hint": "Введите значение ('0' — назад)",

        "pwd_hint": "Введите пароль и нажмите Enter (Esc — назад)",

        "pwd_hint_empty": "Введите пароль и нажмите Enter (Esc — назад · Enter — пустой)",

        "pwd_empty_err": "Пароль не может быть пустым.",

        "ctrlc_cancel": "Ctrl+C Отмена",

        "write_no_poweroff": "Идёт запись — не отключайте питание",

        "cancel_blocked": "Идёт запись во флеш — отмена заблокирована ради безопасности",

        "back": "Назад",

        "exit": "Выход",

        "refresh": "Обновить",

        "disconnect": "Отключиться",

        "error": "Ошибка",

        "complete": "Готово",

        "not_found": "Файл не найден",

        "invalid_file": "Некорректный файл",

        "invalid_image": "Ошибка образа",

        "path": "Путь",

        "retry": "Повторить",

        "conn_mode": "Способ подключения",

        "mode_stock_web": "Стоковая панель Mercusys",

        "mode_stock_web_desc": "HTTP API · без UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)",

        "mode_openwrt_ssh_desc": "LAN · без UART",

        "mode_uart_eth": "UART + Ethernet",

        "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "Только UART",

        "mode_uart_only_desc": "Без сети",

        "mode_uboot_http": "Восстановление U-Boot HTTP",

        "mode_uboot_http_desc": "Официальный ZIP · Reset/UART",

        "router_ip": "IP роутера",

        "ip_address": "IP-адрес",

        "pc_ip_tftp": "IP ПК (TFTP)",

        "username": "Логин",

        "password": "Пароль",

        "image": "Образ",

        "device": "Устройство",

        "current": "Текущая",

        "target": "Назначение",

        "file": "Файл",

        "version": "Версия",

        "method": "Способ",

        "img_verify": "Проверка образа",

        "probing_webui": "Подключение к панели",

        "webui_unreachable": "Панель недоступна",

        "manual_upload": "Ручная загрузка (браузер)",

        "webui_auth": "Авторизация",

        "authenticating": "Авторизация",

        "auth_failed": "Ошибка авторизации",

        "retry_pwd": "Ввести пароль повторно",

        "confirm_flash": "Подтверждение записи",

        "inactive_slot_preserved": "Неактивный слот NAND (сток сохраняется)",

        "flashing_openwrt": "Установка OpenWrt",

        "upload_failed": "Ошибка загрузки",

        "manual_webui_title": "Ручная загрузка",

        "waiting_openwrt": "Ожидание OpenWrt",

        "flash_complete": "Запись завершена",

        "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / пустой пароль).",

        "connect_lan_mode2": "Подключитесь к LAN-порту и выберите Режим [2] (OpenWrt SSH).",

        "transition_missing": "Переходной образ не найден",

        "build_from": "Собрать из",

        "select_bin_ubi": "Указать путь к .bin / .ubi",

        "building_image": "Сборка образа",

        "build_error": "Ошибка сборки",

        "select_image": "Выбор файла",

        "connecting": "Подключение",

        "ssh_error": "Ошибка SSH",

        "create_backup_q": "Создать резервную копию NAND?",

        "serial_error": "Ошибка UART",

        "uart_error": "Ошибка UART",

        "uart_port": "Порт UART",

        "port_example": "Порт (например COM3)",

        "port": "Порт",

        "manual_input": "Ввести вручную",

        "manual_ip": "Ввести IP вручную",

        "manual_path": "Указать путь",

        "eth_iface": "Сетевой интерфейс",

        "backup_on_connect_q": "Снять резервную копию при подключении?",

        "network_error": "Ошибка сети",

        "uart_eth_boot": "Запуск initramfs (UART + Ethernet)",

        "power_cycle_now": "Перезапустите питание роутера.",

        "power_cycle": "Перезапустите питание роутера.",

        "conn_error": "Ошибка подключения",

        "running_openwrt": "Запущенная OpenWrt",

        "inactive_slot_update": "Запись неактивного слота",

        "uboot_mwl": "Загрузка через U-Boot mw.l",

        "slow_hours": "Медленно (часы)",

        "uboot_entry": "Вход в U-Boot HTTP",

        "reset_no_uart": "Кнопка Reset (без UART)",

        "hold_reset_desc": "Удерживать Reset при включении",

        "auto_uboot_httpd": "Автоматический вход",

        "confirm_uboot_rec": "Подтверждение прошивки",

        "hold_reset_poweron": "Включите питание роутера с зажатой кнопкой Reset (~10 с).",

        "recovery_error": "Ошибка прошивки",

        "part_mgr": "MR47BE v2 · Разделы",

        "slot": "Слот",

        "size": "Размер",

        "system": "Система",

        "status": "Статус",

        "booted": "Запущен",

        "backup": "Бэкап",

        "active": "АКТИВНЫЙ",

        "active_short": "Активный",

        "running_tag": "[запущен]",

        "empty": "Пусто",

        "extra_storage": "Хранилище OpenWrt (+52.75 МБ)",

        "install_slot_a": "Установить в слот A",

        "install_slot_b": "Установить в слот B",

        "install_into_slot": "Установить в слот {label}",

        "alloc_100": "Отдать OpenWrt 100% памяти",

        "set_active_arrow": "Сменить активный слот ({cur} -> {nxt})",

        "create_backup": "Резервная копия",

        "reboot_slot": "Перезагрузить (слот {label})",

        "refreshing": "Обновление",

        "reboot": "Перезагрузка",

        "rebooting": "Перезагрузка",

        "boot_slot": "Слот загрузки",

        "active_slot": "Активный слот",

        "nand_backup": "Резервная копия",

        "backup_error": "Ошибка бэкапа",

        "backup_verified": "Бэкап проверен (SHA-256)",

        "target_slot": "Целевой слот",

        "no_os_warn": "В выбранном слоте нет распознанной ОС.",

        "set_active_slot": "Смена активного слота",

        "updating_boot_idx": "Запись tp_boot_idx",

        "active_slot_updated": "Активный слот изменён",

        "orig_firmware": "Оригинальная прошивка",

        "direct_ubi_or_zip": "UBI (без Reset/UART) / ZIP",

        "custom_file": "Свой файл",

        "path_bin_ubi": "Путь (.bin / .ubi)",

        "missing_file": "Файл не найден",

        "verifying_openwrt": "Проверка OpenWrt",

        "validating": "Проверка файла",

        "set_slot_active_q": "Сделать слот {label} активным?",

        "confirm_write": "Подтверждение записи",

        "select_zip_manual": "Указать путь к .zip",

        "verifying_ubi": "Проверка UBI",

        "invalid_ubi": "Ошибка UBI",

        "validating_zip": "Проверка ZIP",

        "invalid_zip": "Некорректный ZIP",

        "slot_in_use": "Слот занят",

        "cannot_ubi_running": "Нельзя записать UBI в запущенный слот по SSH. Запишите в неактивный слот или используйте UART+ETH.",

        "upgrading_slot": "Обновление слота {label}",

        "sysupgrade_error": "Ошибка sysupgrade",

        "sysupgrade_started": "Обновление запущено",

        "sysupgrade_reboot_hint": "Роутер прошивается и перезагружается. Подключитесь через Режим [2].",

        "writing_slot": "Запись слота {label}",

        "write_error": "Ошибка записи",

        "slot_verified": "Слот {label} записан",

        "ssh_required": "Требуется режим OpenWrt (SSH)",

        "boot_openwrt_mode2": "Загрузитесь в OpenWrt и подключитесь через Режим [2].",

        "boot_nand_first": "Требуется загрузка OpenWrt из NAND.",

        "formatting_slot": "Форматирование слота {label}",

        "no_backups": "Нет бэкапов",

        "scanning_backups": "Поиск бэкапов",

        "no_backups_found": "Бэкапы не найдены",

        "select_backup": "Выбор бэкапа",

        "scanning_zips": "Поиск ZIP",

        "official_zip": "Официальный ZIP Mercusys",

        "ph_prepare": "Подготовка",

        "ph_probe": "Подключение",

        "ph_login": "Авторизация",

        "ph_webui-upload": "Передача образа",

        "ph_webui-flash": "Запись во флеш",

        "ph_wait-reboot": "Перезагрузка",

        "ph_wait-openwrt": "Ожидание SSH",

        "ph_ssh-connect": "Подключение SSH",

        "ph_inspect": "Чтение метаданных",

        "ph_inspect-slot:A": "Чтение слота A",

        "ph_inspect-slot:B": "Чтение слота B",

        "ph_set-slot": "Смена активного слота",

        "ph_upload": "Передача файла",

        "ph_upload:A": "Передача в слот A",

        "ph_upload:B": "Передача в слот B",

        "ph_write:A": "Запись слота A",

        "ph_write:B": "Запись слота B",

        "ph_verify:A": "Проверка слота A",

        "ph_verify:B": "Проверка слота B",

        "ph_sysupgrade:A": "Обновление слота A",

        "ph_sysupgrade:B": "Обновление слота B",

        "ph_extra-storage:A": "Форматирование слота A",

        "ph_extra-storage:B": "Форматирование слота B",

        "ph_backup:appsblenv": "Дамп appsblenv (mtd8)",

        "ph_backup:art": "Дамп ART (mtd10)",

        "ph_backup:slot-a": "Дамп слота A (mtd12)",

        "ph_backup:slot-b": "Дамп слота B (mtd13)",

        "ph_backup:tp-data": "Дамп tp_data (mtd14)",

        "ph_power-cycle": "Ожидание U-Boot",

        "ph_ram-transfer": "Загрузка initramfs (TFTP)",

        "ph_ram-boot": "Запуск initramfs",

        "ph_ssh": "Подключение SSH",

        "ph_nand-boot": "Загрузка из NAND",

        "ph_recovery-page": "Ожидание U-Boot HTTP",

        "ph_recovery-upload": "Передача образа в U-Boot",

        "ph_recovery-ack": "Ожидание ответа U-Boot",

        "ph_recovery-result": "Запись в U-Boot",

        "ph_recovery-restart": "Перезагрузка",

        "ph_recovery-reboot": "Ожидание запуска",

        "ph_hash": "Проверка контрольных сумм",

        "ph_scan": "Поиск файлов",

    },

}


_EXTRA_LANGS = {

    "uk": {

        "nav_footer": "↑/↓ Навігація · Enter Вибір · 1-9 Швидко · Esc/0 Назад",

        "grid_footer": "↑/↓/←/→ Навігація · Enter Вибір · Esc/0 Вихід",

        "press_enter": "Натисніть Enter для продовження...",

        "select_prompt": "Вибір> ",

        "confirm": "Підтвердити", "cancel": "Скасувати", "confirm_write_banner": "Підтвердьте запис:",

        "default_hint": "За замовчуванням: {default} (Enter — прийняти, '0' — назад)",

        "enter_hint": "Введіть значення ('0' — назад)",

        "pwd_hint": "Введіть пароль і натисніть Enter (Esc — назад)",

        "pwd_hint_empty": "Введіть пароль і натисніть Enter (Esc — назад · Enter — порожній)",

        "pwd_empty_err": "Пароль не може бути порожнім.",

        "ctrlc_cancel": "Ctrl+C Скасувати", "write_no_poweroff": "Триває запис — не вимикайте живлення",

        "cancel_blocked": "Триває запис у флеш — скасування заблоковано",

        "back": "Назад", "exit": "Вихід", "refresh": "Оновити", "disconnect": "Відключитись",

        "error": "Помилка", "complete": "Готово", "not_found": "Файл не знайдено",

        "invalid_file": "Некоректний файл", "invalid_image": "Помилка образу", "path": "Шлях", "retry": "Повторити",

        "conn_mode": "Спосіб підключення",

        "mode_stock_web": "Стокова панель Mercusys", "mode_stock_web_desc": "HTTP API · без UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · без UART",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "Тільки UART", "mode_uart_only_desc": "Без мережі",

        "mode_uboot_http": "Відновлення U-Boot HTTP", "mode_uboot_http_desc": "Офіційний ZIP · Reset/UART",

        "router_ip": "IP роутера", "ip_address": "IP-адреса", "pc_ip_tftp": "IP ПК (TFTP)",

        "username": "Логін", "password": "Пароль", "image": "Образ", "device": "Пристрій",

        "current": "Поточна", "target": "Призначення", "file": "Файл", "version": "Версія", "method": "Спосіб",

        "img_verify": "Перевірка образу", "probing_webui": "Підключення до панелі", "webui_unreachable": "Панель недоступна",

        "manual_upload": "Ручне завантаження (браузер)", "webui_auth": "Авторизація", "authenticating": "Авторизація",

        "auth_failed": "Помилка авторизації", "retry_pwd": "Ввести пароль ще раз", "confirm_flash": "Підтвердження запису",

        "inactive_slot_preserved": "Неактивний слот NAND (сток зберігається)", "flashing_openwrt": "Встановлення OpenWrt",

        "upload_failed": "Помилка завантаження", "manual_webui_title": "Ручне завантаження", "waiting_openwrt": "Очікування OpenWrt",

        "flash_complete": "Запис завершено", "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / порожній пароль).",

        "connect_lan_mode2": "Підключіться до LAN-порту та оберіть Режим [2] (OpenWrt SSH).",

        "transition_missing": "Перехідний образ не знайдено", "build_from": "Зібрати з", "select_bin_ubi": "Обрати .bin / .ubi",

        "building_image": "Збірка образу", "build_error": "Помилка збірки", "select_image": "Вибір файлу",

        "connecting": "Підключення", "ssh_error": "Помилка SSH", "create_backup_q": "Створити резервну копію NAND?",

        "serial_error": "Помилка UART", "uart_error": "Помилка UART", "uart_port": "Порт UART",

        "port_example": "Порт (напр. COM3)", "port": "Порт", "manual_input": "Ввести вручну",

        "manual_ip": "Ввести IP вручну", "manual_path": "Вказати шлях", "eth_iface": "Мережевий інтерфейс",

        "backup_on_connect_q": "Зробити резервну копію при підключенні?", "network_error": "Помилка мережі",

        "uart_eth_boot": "Запуск initramfs (UART + Ethernet)", "power_cycle_now": "Перезавантажте живлення роутера.",

        "power_cycle": "Перезавантажте живлення роутера.", "conn_error": "Помилка підключення",

        "running_openwrt": "Запущена OpenWrt", "inactive_slot_update": "Запис неактивного слота",

        "uboot_mwl": "Завантаження U-Boot mw.l", "slow_hours": "Повільно (години)",

        "uboot_entry": "Вхід у U-Boot HTTP", "reset_no_uart": "Кнопка Reset (без UART)",

        "hold_reset_desc": "Утримувати Reset при ввімкненні", "auto_uboot_httpd": "Автоматичний вхід",

        "confirm_uboot_rec": "Підтвердження прошивки", "hold_reset_poweron": "Увімкніть живлення роутера із затиснутою кнопкою Reset (~10 с).",

        "recovery_error": "Помилка прошивки",

        "part_mgr": "MR47BE v2 · Розділи", "slot": "Слот", "size": "Розмір", "system": "Система", "status": "Статус",

        "booted": "Запущено", "backup": "Бекап", "active": "АКТИВНИЙ", "active_short": "Активний",

        "running_tag": "[активна]", "empty": "Порожньо", "extra_storage": "Сховище OpenWrt (+52.75 МБ)",

        "install_slot_a": "Встановити у слот A", "install_slot_b": "Встановити у слот B",

        "install_into_slot": "Встановити у слот {label}", "alloc_100": "Віддати OpenWrt 100% пам'яті",

        "set_active_arrow": "Змінити активний слот ({cur} -> {nxt})", "create_backup": "Резервна копія",

        "reboot_slot": "Перезавантажити (слот {label})", "refreshing": "Оновлення", "reboot": "Перезавантаження",

        "rebooting": "Перезавантаження", "boot_slot": "Слот завантаження", "active_slot": "Активний слот",

        "nand_backup": "Резервна копія", "backup_error": "Помилка бекапу", "backup_verified": "Бекап перевірено (SHA-256)",

        "target_slot": "Цільовий слот", "no_os_warn": "У вибраному слоті немає розпізнаної ОС.",

        "set_active_slot": "Зміна активного слота", "updating_boot_idx": "Запис tp_boot_idx",

        "active_slot_updated": "Активний слот змінено", "orig_firmware": "Оригінальна прошивка",

        "direct_ubi_or_zip": "UBI (без Reset/UART) / ZIP", "custom_file": "Свій файл", "path_bin_ubi": "Шлях (.bin / .ubi)",

        "missing_file": "Файл не знайдено", "verifying_openwrt": "Перевірка OpenWrt", "validating": "Перевірка файлу",

        "set_slot_active_q": "Зробити слот {label} активним?", "confirm_write": "Підтвердження запису",

        "select_zip_manual": "Вказати шлях до .zip", "verifying_ubi": "Перевірка UBI", "invalid_ubi": "Помилка UBI",

        "validating_zip": "Перевірка ZIP", "invalid_zip": "Некоректний ZIP", "slot_in_use": "Слот зайнятий",

        "cannot_ubi_running": "Неможливо записати UBI в запущений слот через SSH. Запишіть у неактивний слот або через UART+ETH.",

        "upgrading_slot": "Оновлення слота {label}", "sysupgrade_error": "Помилка sysupgrade",

        "sysupgrade_started": "Оновлення запущено", "sysupgrade_reboot_hint": "Роутер прошивається і перезавантажується. Підключіться через Режим [2].",

        "writing_slot": "Запис слота {label}", "write_error": "Помилка запису", "slot_verified": "Слот {label} записано",

        "ssh_required": "Потрібен режим OpenWrt (SSH)", "boot_openwrt_mode2": "Завантажте OpenWrt та підключіться через Режим [2].",

        "boot_nand_first": "Спочатку завантажте OpenWrt із NAND.", "formatting_slot": "Форматування слота {label}",

        "no_backups": "Немає бекапів", "scanning_backups": "Пошук бекапів", "no_backups_found": "Бекапи не знайдено",

        "select_backup": "Вибір бекапу", "scanning_zips": "Пошук ZIP", "official_zip": "Офіційний ZIP Mercusys",

        "ph_prepare": "Підготовка", "ph_probe": "Підключення", "ph_login": "Авторизація",

        "ph_webui-upload": "Передача образу", "ph_webui-flash": "Запис у флеш", "ph_wait-reboot": "Перезавантаження",

        "ph_wait-openwrt": "Очікування SSH", "ph_ssh-connect": "Підключення SSH", "ph_inspect": "Читання метаданих",

        "ph_inspect-slot:A": "Читання слота A", "ph_inspect-slot:B": "Читання слота B", "ph_set-slot": "Зміна активного слота",

        "ph_upload": "Передача файлу", "ph_upload:A": "Передача в слот A", "ph_upload:B": "Передача в слот B",

        "ph_write:A": "Запис слота A", "ph_write:B": "Запис слота B", "ph_verify:A": "Перевірка слота A", "ph_verify:B": "Перевірка слота B",

        "ph_sysupgrade:A": "Оновлення слота A", "ph_sysupgrade:B": "Оновлення слота B",

        "ph_extra-storage:A": "Форматування слота A", "ph_extra-storage:B": "Форматування слота B",

        "ph_hash": "Перевірка контрольних сум", "ph_scan": "Пошук файлів",

    },

    "pl": {

        "nav_footer": "↑/↓ Nawigacja · Enter Wybór · 1-9 Szybko · Esc/0 Wstecz",

        "grid_footer": "↑/↓/←/→ Nawigacja · Enter Wybór · Esc/0 Wyjście",

        "press_enter": "Naciśnij Enter, aby kontynuować...",

        "select_prompt": "Wybór> ", "confirm": "Potwierdź", "cancel": "Anuluj", "confirm_write_banner": "Potwierdź zapis:",

        "default_hint": "Domyślnie: {default} (Enter — akceptuj, '0' — wstecz)", "enter_hint": "Wprowadź wartość ('0' — wstecz)",

        "pwd_hint": "Wpisz hasło i naciśnij Enter (Esc — wstecz)", "pwd_hint_empty": "Wpisz hasło i naciśnij Enter (Esc — wstecz · Enter — puste)",

        "pwd_empty_err": "Hasło nie może być puste.", "ctrlc_cancel": "Ctrl+C Anuluj",

        "write_no_poweroff": "Trwa zapis — nie wyłączaj zasilania", "cancel_blocked": "Zapis pamięci flash — anulowanie zablokowane",

        "back": "Wstecz", "exit": "Wyjście", "refresh": "Odśwież", "disconnect": "Rozłącz",

        "error": "Błąd", "complete": "Gotowe", "not_found": "Nie znaleziono", "invalid_file": "Nieprawidłowy plik",

        "invalid_image": "Nieprawidłowy obraz", "path": "Ścieżka", "retry": "Ponów",

        "conn_mode": "Tryb połączenia",

        "mode_stock_web": "Panel fabryczny Mercusys", "mode_stock_web_desc": "HTTP API · bez UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · bez UART",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "Tylko UART", "mode_uart_only_desc": "Tryb szeregowy",

        "mode_uboot_http": "Odzyskiwanie U-Boot HTTP", "mode_uboot_http_desc": "Oficjalny ZIP · Reset/UART",

        "router_ip": "IP routera", "ip_address": "Adres IP", "pc_ip_tftp": "IP PC (TFTP)",

        "username": "Użytkownik", "password": "Hasło", "image": "Obraz", "device": "Urządzenie",

        "current": "Obecna", "target": "Cel", "file": "Plik", "version": "Wersja", "method": "Metoda",

        "img_verify": "Weryfikacja obrazu", "probing_webui": "Łączenie z panelem", "webui_unreachable": "Panel niedostępny",

        "manual_upload": "Ręczne wgranie (przeglądarka)", "webui_auth": "Uwierzytelnianie", "authenticating": "Logowanie",

        "auth_failed": "Błąd logowania", "retry_pwd": "Wpisz hasło ponownie", "confirm_flash": "Potwierdzenie zapisu",

        "inactive_slot_preserved": "Nieaktywny slot NAND (oryginał zachowany)", "flashing_openwrt": "Instalacja OpenWrt",

        "upload_failed": "Błąd wysyłania", "manual_webui_title": "Ręczne wgrywanie", "waiting_openwrt": "Oczekiwanie na OpenWrt",

        "flash_complete": "Zapis zakończony", "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / puste hasło).",

        "connect_lan_mode2": "Podłącz się do portu LAN i użyj Trybu [2] (OpenWrt SSH).",

        "part_mgr": "MR47BE v2 · Partycje", "slot": "Slot", "size": "Rozmiar", "system": "System", "status": "Status",

        "booted": "Uruchomiony", "backup": "Kopia zapasowa", "active": "AKTYWNY", "active_short": "Aktywny",

        "running_tag": "[działa]", "empty": "Pusty", "extra_storage": "Pamięć OpenWrt (+52.75 MB)",

        "install_slot_a": "Zainstaluj w slocie A", "install_slot_b": "Zainstaluj w slocie B",

        "install_into_slot": "Zainstaluj w slocie {label}", "alloc_100": "Przydziel 100% pamięci OpenWrt",

        "set_active_arrow": "Zmień aktywny slot ({cur} -> {nxt})", "create_backup": "Utwórz kopię zapasową",

        "reboot_slot": "Uruchom ponownie (slot {label})", "refreshing": "Odświeżanie", "reboot": "Restart", "rebooting": "Restartowanie",

        "boot_slot": "Slot rozruchowy", "active_slot": "Aktywny slot", "nand_backup": "Kopia NAND",

        "backup_error": "Błąd kopii", "backup_verified": "Kopia zweryfikowana (SHA-256)", "target_slot": "Slot docelowy",

        "no_os_warn": "Brak rozpoznanego systemu w wybranym slocie.", "set_active_slot": "Zmiana aktywnego slotu",

        "updating_boot_idx": "Zapis tp_boot_idx", "active_slot_updated": "Zmieniono aktywny slot",

        "orig_firmware": "Oryginalne oprogramowanie", "direct_ubi_or_zip": "Bezpośredni UBI / Oficjalny ZIP",

        "custom_file": "Własny plik", "path_bin_ubi": "Ścieżka (.bin / .ubi)",

        "set_slot_active_q": "Ustawić slot {label} jako aktywny?", "confirm_write": "Potwierdź zapis",

        "writing_slot": "Zapis slotu {label}", "write_error": "Błąd zapisu", "slot_verified": "Slot {label} zapisany",

        "hold_reset_poweron": "Włącz router trzymając przycisk Reset (~10 s).", "power_cycle_now": "Zrestartuj zasilanie routera.",

        "ph_prepare": "Przygotowanie", "ph_probe": "Łączenie", "ph_login": "Logowanie", "ph_webui-upload": "Wysyłanie obrazu",

        "ph_webui-flash": "Zapis flash", "ph_wait-reboot": "Restart", "ph_wait-openwrt": "Oczekiwanie na SSH",

        "ph_ssh-connect": "Łączenie SSH", "ph_inspect": "Odczyt metadanych", "ph_hash": "Sumy kontrolne", "ph_scan": "Skanowanie plików",

    },

    "de": {

        "nav_footer": "↑/↓ Navigation · Enter Auswahl · 1-9 Direkt · Esc/0 Zurück",

        "grid_footer": "↑/↓/←/→ Navigation · Enter Auswahl · Esc/0 Beenden",

        "press_enter": "Enter drücken zum Fortfahren...", "select_prompt": "Auswahl> ",

        "confirm": "Bestätigen", "cancel": "Abbrechen", "confirm_write_banner": "Schreibvorgang bestätigen:",

        "default_hint": "Standard: {default} (Enter — übernehmen, '0' — zurück)", "enter_hint": "Wert eingeben ('0' — zurück)",

        "pwd_hint": "Passwort eingeben und Enter drücken (Esc — zurück)",

        "pwd_hint_empty": "Passwort eingeben und Enter drücken (Esc — zurück · Enter — leer)",

        "pwd_empty_err": "Passwort darf nicht leer sein.", "ctrlc_cancel": "Ctrl+C Abbrechen",

        "write_no_poweroff": "Schreibvorgang läuft — Strom nicht trennen", "cancel_blocked": "Flash-Schreibvorgang aktiv — Abbruch gesperrt",

        "back": "Zurück", "exit": "Beenden", "refresh": "Aktualisieren", "disconnect": "Trennen",

        "error": "Fehler", "complete": "Abgeschlossen", "not_found": "Nicht gefunden", "invalid_file": "Ungültige Datei",

        "invalid_image": "Ungültiges Image", "path": "Pfad", "retry": "Wiederholen",

        "conn_mode": "Verbindungsmodus",

        "mode_stock_web": "Mercusys Web-Oberfläche", "mode_stock_web_desc": "HTTP API · ohne UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · ohne UART",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "Nur UART", "mode_uart_only_desc": "Seriell ohne Netzwerk",

        "mode_uboot_http": "U-Boot HTTP-Wiederherstellung", "mode_uboot_http_desc": "Offizielle ZIP · Reset/UART",

        "router_ip": "Router-IP", "ip_address": "IP-Adresse", "pc_ip_tftp": "PC-IP (TFTP)",

        "username": "Benutzername", "password": "Passwort", "image": "Image", "device": "Gerät",

        "current": "Aktuell", "target": "Ziel", "file": "Datei", "version": "Version", "method": "Methode",

        "img_verify": "Image-Prüfung", "probing_webui": "Verbinde mit WebUI", "webui_unreachable": "WebUI nicht erreichbar",

        "manual_upload": "Manueller Upload (Browser)", "webui_auth": "Anmeldung", "authenticating": "Anmeldung läuft",

        "auth_failed": "Anmeldung fehlgeschlagen", "retry_pwd": "Passwort erneut eingeben", "confirm_flash": "Schreiben bestätigen",

        "inactive_slot_preserved": "Inaktiver NAND-Slot (Original bleibt erhalten)", "flashing_openwrt": "Installiere OpenWrt",

        "waiting_openwrt": "Warte auf OpenWrt", "flash_complete": "Installation abgeschlossen",

        "openwrt_lan_hint": "OpenWrt LAN-IP: 192.168.1.1 (root / leeres Passwort).",

        "connect_lan_mode2": "Mit LAN-Port verbinden und Modus [2] (OpenWrt SSH) wählen.",

        "part_mgr": "MR47BE v2 · Partitionen", "slot": "Slot", "size": "Größe", "system": "System", "status": "Status",

        "booted": "Gestartet", "backup": "Backup", "active": "AKTIV", "active_short": "Aktiv",

        "running_tag": "[läuft]", "empty": "Leer", "extra_storage": "OpenWrt-Speicher (+52.75 MB)",

        "install_slot_a": "In Slot A installieren", "install_slot_b": "In Slot B installieren",

        "install_into_slot": "In Slot {label} installieren", "alloc_100": "100% Speicher für OpenWrt",

        "set_active_arrow": "Aktiven Slot wechseln ({cur} -> {nxt})", "create_backup": "Backup erstellen",

        "reboot_slot": "Neustart (Slot {label})", "refreshing": "Aktualisiere", "reboot": "Neustart", "rebooting": "Neustart läuft",

        "boot_slot": "Boot-Slot", "active_slot": "Aktiver Slot", "nand_backup": "NAND-Backup",

        "backup_error": "Backup-Fehler", "backup_verified": "Backup geprüft (SHA-256)", "target_slot": "Ziel-Slot",

        "no_os_warn": "Kein bootfähiges System im Ziel-Slot erkannt.", "set_active_slot": "Aktiven Slot setzen",

        "orig_firmware": "Original-Firmware (Mercusys)", "direct_ubi_or_zip": "Direktes UBI / Offizielle ZIP",

        "custom_file": "Eigene Datei", "path_bin_ubi": "Pfad (.bin / .ubi)",

        "set_slot_active_q": "Slot {label} als aktiv setzen?", "confirm_write": "Schreibvorgang bestätigen",

        "writing_slot": "Schreibe Slot {label}", "write_error": "Schreibfehler", "slot_verified": "Slot {label} geschrieben",

        "hold_reset_poweron": "Router mit gedrückter Reset-Taste einschalten (~10 s).", "power_cycle_now": "Router jetzt neu starten (Strom aus/ein).",

        "ph_prepare": "Vorbereitung", "ph_probe": "Verbinde", "ph_login": "Anmeldung", "ph_webui-upload": "Lade Image hoch",

        "ph_webui-flash": "Schreibe Flash", "ph_wait-reboot": "Neustart", "ph_wait-openwrt": "Warte auf SSH",

        "ph_ssh-connect": "SSH-Verbindung", "ph_inspect": "Lese Metadaten", "ph_hash": "Prüfsummen", "ph_scan": "Dateisuche",

    },

    "fr": {

        "nav_footer": "↑/↓ Naviguer · Entrée Valider · 1-9 Rapide · Échap/0 Retour",

        "grid_footer": "↑/↓/←/→ Naviguer · Entrée Valider · Échap/0 Quitter",

        "press_enter": "Appuyez sur Entrée pour continuer...", "select_prompt": "Choix> ",

        "confirm": "Confirmer", "cancel": "Annuler", "confirm_write_banner": "Confirmer l'écriture :",

        "default_hint": "Par défaut : {default} (Entrée — accepter, '0' — retour)", "enter_hint": "Saisir une valeur ('0' — retour)",

        "pwd_hint": "Saisissez le mot de passe et validez (Échap — retour)",

        "pwd_hint_empty": "Saisissez le mot de passe (Échap — retour · Entrée — vide)",

        "pwd_empty_err": "Le mot de passe ne peut pas être vide.", "ctrlc_cancel": "Ctrl+C Annuler",

        "write_no_poweroff": "Écriture en cours — ne coupez pas l'alimentation", "cancel_blocked": "Écriture flash en cours — annulation bloquée",

        "back": "Retour", "exit": "Quitter", "refresh": "Actualiser", "disconnect": "Déconnecter",

        "error": "Erreur", "complete": "Terminé", "not_found": "Introuvable", "invalid_file": "Fichier invalide",

        "invalid_image": "Image invalide", "path": "Chemin", "retry": "Réessayer",

        "conn_mode": "Mode de connexion",

        "mode_stock_web": "Interface web Mercusys", "mode_stock_web_desc": "API HTTP · sans UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · sans UART",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "UART uniquement", "mode_uart_only_desc": "Série sans réseau",

        "mode_uboot_http": "Récupération U-Boot HTTP", "mode_uboot_http_desc": "ZIP officiel · Reset/UART",

        "router_ip": "IP du routeur", "ip_address": "Adresse IP", "pc_ip_tftp": "IP du PC (TFTP)",

        "username": "Utilisateur", "password": "Mot de passe", "image": "Image", "device": "Appareil",

        "current": "Actuelle", "target": "Cible", "file": "Fichier", "version": "Version", "method": "Méthode",

        "part_mgr": "MR47BE v2 · Partitions", "slot": "Slot", "size": "Taille", "system": "Système", "status": "Statut",

        "booted": "Démarré", "backup": "Sauvegarde", "active": "ACTIF", "active_short": "Actif",

        "running_tag": "[actif]", "empty": "Vide", "extra_storage": "Stockage OpenWrt (+52.75 Mo)",

        "install_slot_a": "Installer dans le slot A", "install_slot_b": "Installer dans le slot B",

        "install_into_slot": "Installer dans le slot {label}", "alloc_100": "Allouer 100% à OpenWrt",

        "set_active_arrow": "Changer le slot actif ({cur} -> {nxt})", "create_backup": "Créer une sauvegarde",

        "reboot_slot": "Redémarrer (slot {label})", "reboot": "Redémarrer", "rebooting": "Redémarrage",

        "orig_firmware": "Firmware d'origine (Mercusys)", "custom_file": "Fichier personnalisé",

        "set_slot_active_q": "Activer le slot {label} ?", "confirm_write": "Confirmer l'écriture",

        "writing_slot": "Écriture du slot {label}", "slot_verified": "Slot {label} vérifié",

        "hold_reset_poweron": "Allumez le routeur en maintenant Reset (~10 s).", "power_cycle_now": "Redémarrez l'alimentation du routeur.",

        "ph_prepare": "Préparation", "ph_probe": "Connexion", "ph_login": "Authentification", "ph_webui-upload": "Envoi de l'image",

        "ph_webui-flash": "Écriture flash", "ph_wait-reboot": "Redémarrage", "ph_wait-openwrt": "Attente SSH",

        "ph_ssh-connect": "Connexion SSH", "ph_inspect": "Lecture métadonnées", "ph_hash": "Sommes de contrôle",

    },

    "es": {

        "nav_footer": "↑/↓ Navegar · Enter Seleccionar · 1-9 Rápido · Esc/0 Atrás",

        "grid_footer": "↑/↓/←/→ Navegar · Enter Seleccionar · Esc/0 Salir",

        "press_enter": "Pulse Enter para continuar...", "select_prompt": "Opción> ",

        "confirm": "Confirmar", "cancel": "Cancelar", "confirm_write_banner": "Confirmar escritura:",

        "default_hint": "Por defecto: {default} (Enter — aceptar, '0' — atrás)", "enter_hint": "Introduzca valor ('0' — atrás)",

        "pwd_hint": "Escriba la contraseña y pulse Enter (Esc — atrás)", "pwd_empty_err": "La contraseña no puede estar vacía.",

        "ctrlc_cancel": "Ctrl+C Cancelar", "write_no_poweroff": "Escribiendo — no desconecte la alimentación",

        "cancel_blocked": "Escritura flash en curso — cancelación bloqueada",

        "back": "Atrás", "exit": "Salir", "refresh": "Actualizar", "disconnect": "Desconectar",

        "error": "Error", "complete": "Completado", "not_found": "No encontrado", "path": "Ruta", "retry": "Reintentar",

        "conn_mode": "Modo de conexión",

        "mode_stock_web": "Panel web Mercusys", "mode_stock_web_desc": "API HTTP · sin UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · sin UART",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "Solo UART", "mode_uart_only_desc": "Puerto serie",

        "mode_uboot_http": "Recuperación U-Boot HTTP", "mode_uboot_http_desc": "ZIP oficial · Reset/UART",

        "router_ip": "IP del router", "ip_address": "Dirección IP", "username": "Usuario", "password": "Contraseña",

        "part_mgr": "MR47BE v2 · Particiones", "slot": "Ranura", "size": "Tamaño", "system": "Sistema", "status": "Estado",

        "booted": "Iniciado", "backup": "Respaldo", "active": "ACTIVA", "active_short": "Activa",

        "running_tag": "[en uso]", "empty": "Vacía", "extra_storage": "Almacenamiento OpenWrt (+52.75 MB)",

        "install_slot_a": "Instalar en ranura A", "install_slot_b": "Instalar en ranura B",

        "install_into_slot": "Instalar en ranura {label}", "alloc_100": "Asignar 100% a OpenWrt",

        "set_active_arrow": "Cambiar ranura activa ({cur} -> {nxt})", "create_backup": "Crear respaldo",

        "reboot_slot": "Reiniciar (ranura {label})", "reboot": "Reiniciar", "rebooting": "Reiniciando",

        "orig_firmware": "Firmware original (Mercusys)", "custom_file": "Archivo propio",

        "set_slot_active_q": "¿Activar la ranura {label}?", "confirm_write": "Confirmar escritura",

        "writing_slot": "Escribiendo ranura {label}", "slot_verified": "Ranura {label} verificada",

        "hold_reset_poweron": "Encienda el router manteniendo Reset (~10 s).", "power_cycle_now": "Reinicie la alimentación del router.",

    },

    "it": {

        "nav_footer": "↑/↓ Naviga · Invio Seleziona · 1-9 Rapido · Esc/0 Indietro",

        "grid_footer": "↑/↓/←/→ Naviga · Invio Seleziona · Esc/0 Esci",

        "press_enter": "Premi Invio per continuare...", "select_prompt": "Scelta> ",

        "confirm": "Conferma", "cancel": "Annulla", "confirm_write_banner": "Conferma scrittura:",

        "back": "Indietro", "exit": "Esci", "refresh": "Aggiorna", "disconnect": "Disconnetti",

        "error": "Errore", "complete": "Completato", "not_found": "Non trovato", "path": "Percorso", "retry": "Riprova",

        "write_no_poweroff": "Scrittura in corso — non scollegare l'alimentazione",

        "conn_mode": "Modalità di connessione",

        "mode_stock_web": "Pannello web Mercusys", "mode_stock_web_desc": "HTTP API · senza UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · senza UART",

        "mode_uart_only": "Solo UART", "mode_uboot_http": "Ripristino U-Boot HTTP",

        "router_ip": "IP router", "ip_address": "Indirizzo IP", "username": "Utente", "password": "Password",

        "part_mgr": "MR47BE v2 · Partizioni", "slot": "Slot", "size": "Dimensione", "system": "Sistema", "status": "Stato",

        "booted": "Avviato", "backup": "Backup", "active": "ATTIVO", "active_short": "Attivo",

        "running_tag": "[in uso]", "empty": "Vuoto", "extra_storage": "Archivio OpenWrt (+52.75 MB)",

        "install_slot_a": "Installa nello slot A", "install_slot_b": "Installa nello slot B",

        "install_into_slot": "Installa nello slot {label}", "alloc_100": "Assegna 100% a OpenWrt",

        "set_active_arrow": "Cambia slot attivo ({cur} -> {nxt})", "create_backup": "Crea backup",

        "reboot_slot": "Riavvia (slot {label})", "reboot": "Riavvia", "rebooting": "Riavvio",

        "orig_firmware": "Firmware originale (Mercusys)", "custom_file": "File personalizzato",

        "set_slot_active_q": "Impostare lo slot {label} come attivo?", "confirm_write": "Conferma scrittura",

        "hold_reset_poweron": "Accendi il router tenendo premuto Reset (~10 s).", "power_cycle_now": "Riavvia l'alimentazione del router.",

    },

    "pt": {

        "nav_footer": "↑/↓ Navegar · Enter Selecionar · 1-9 Rápido · Esc/0 Voltar",

        "grid_footer": "↑/↓/←/→ Navegar · Enter Selecionar · Esc/0 Sair",

        "press_enter": "Pressione Enter para continuar...", "select_prompt": "Escolha> ",

        "confirm": "Confirmar", "cancel": "Cancelar", "confirm_write_banner": "Confirmar gravação:",

        "back": "Voltar", "exit": "Sair", "refresh": "Atualizar", "disconnect": "Desconectar",

        "error": "Erro", "complete": "Concluído", "not_found": "Não encontrado", "path": "Caminho", "retry": "Tentar novamente",

        "write_no_poweroff": "Gravando — não desligue a energia",

        "conn_mode": "Modo de conexão",

        "mode_stock_web": "Painel web Mercusys", "mode_stock_web_desc": "HTTP API · sem UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · sem UART",

        "mode_uart_only": "Apenas UART", "mode_uboot_http": "Recuperação U-Boot HTTP",

        "router_ip": "IP do roteador", "ip_address": "Endereço IP", "username": "Usuário", "password": "Senha",

        "part_mgr": "MR47BE v2 · Partições", "slot": "Slot", "size": "Tamanho", "system": "Sistema", "status": "Status",

        "booted": "Iniciado", "backup": "Backup", "active": "ATIVO", "active_short": "Ativo",

        "running_tag": "[ativo]", "empty": "Vazio", "extra_storage": "Armazenamento OpenWrt (+52.75 MB)",

        "install_slot_a": "Instalar no slot A", "install_slot_b": "Instalar no slot B",

        "install_into_slot": "Instalar no slot {label}", "alloc_100": "Alocar 100% para OpenWrt",

        "set_active_arrow": "Alterar slot ativo ({cur} -> {nxt})", "create_backup": "Criar backup",

        "reboot_slot": "Reiniciar (slot {label})", "reboot": "Reiniciar", "rebooting": "Reiniciando",

        "orig_firmware": "Firmware original (Mercusys)", "custom_file": "Arquivo personalizado",

        "set_slot_active_q": "Definir slot {label} como ativo?", "confirm_write": "Confirmar gravação",

    },

    "nl": {

        "nav_footer": "↑/↓ Navigeren · Enter Selecteren · 1-9 Snel · Esc/0 Terug",

        "grid_footer": "↑/↓/←/→ Navigeren · Enter Selecteren · Esc/0 Afsluiten",

        "press_enter": "Druk op Enter om door te gaan...", "confirm": "Bevestigen", "cancel": "Annuleren",

        "back": "Terug", "exit": "Afsluiten", "refresh": "Vernieuwen", "disconnect": "Verbreken",

        "error": "Fout", "complete": "Voltooid", "path": "Pad", "retry": "Opnieuw",

        "write_no_poweroff": "Schrijven bezig — schakel de stroom niet uit",

        "conn_mode": "Verbindingsmodus", "mode_stock_web": "Mercusys WebUI", "mode_stock_web_desc": "HTTP API · zonder UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · zonder UART",

        "mode_uart_only": "Alleen UART", "mode_uboot_http": "U-Boot HTTP-herstel",

        "router_ip": "Router-IP", "ip_address": "IP-adres", "username": "Gebruikersnaam", "password": "Wachtwoord",

        "part_mgr": "MR47BE v2 · Partities", "slot": "Slot", "size": "Grootte", "system": "Systeem", "status": "Status",

        "active": "ACTIEF", "empty": "Leeg", "install_slot_a": "Installeren in slot A", "install_slot_b": "Installeren in slot B",

        "install_into_slot": "Installeren in slot {label}", "alloc_100": "100% toewijzen aan OpenWrt",

        "set_active_arrow": "Actieve slot wijzigen ({cur} -> {nxt})", "create_backup": "Back-up maken",

        "reboot_slot": "Herstarten (slot {label})", "orig_firmware": "Originele firmware (Mercusys)", "custom_file": "Eigen bestand",

    },

    "cs": {

        "nav_footer": "↑/↓ Navigace · Enter Výběr · 1-9 Rychle · Esc/0 Zpět",

        "grid_footer": "↑/↓/←/→ Navigace · Enter Výběr · Esc/0 Konec",

        "press_enter": "Pokračujte stisknutím Enter...", "confirm": "Potvrdit", "cancel": "Zrušit",

        "back": "Zpět", "exit": "Konec", "refresh": "Obnovit", "disconnect": "Odpojit",

        "error": "Chyba", "complete": "Hotovo", "path": "Cesta", "retry": "Znovu",

        "write_no_poweroff": "Probíhá zápis — nevypínejte napájení",

        "conn_mode": "Režim připojení", "mode_stock_web": "Webové rozhraní Mercusys", "mode_stock_web_desc": "HTTP API · bez UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · bez UART",

        "mode_uart_only": "Pouze UART", "mode_uboot_http": "Obnovení U-Boot HTTP",

        "router_ip": "IP routeru", "ip_address": "IP adresa", "username": "Uživatel", "password": "Heslo",

        "part_mgr": "MR47BE v2 · Oddíly", "slot": "Slot", "size": "Velikost", "system": "Systém", "status": "Stav",

        "active": "AKTIVNÍ", "empty": "Prázdný", "install_slot_a": "Instalovat do slotu A", "install_slot_b": "Instalovat do slotu B",

        "install_into_slot": "Instalovat do slotu {label}", "alloc_100": "Přidělit 100 % pro OpenWrt",

        "set_active_arrow": "Změnit aktivní slot ({cur} -> {nxt})", "create_backup": "Vytvořit zálohu",

        "reboot_slot": "Restartovat (slot {label})", "orig_firmware": "Původní firmware (Mercusys)", "custom_file": "Vlastní soubor",

    },

    "sk": {

        "nav_footer": "↑/↓ Navigácia · Enter Výber · 1-9 Rýchlo · Esc/0 Späť",

        "grid_footer": "↑/↓/←/→ Navigácia · Enter Výber · Esc/0 Koniec",

        "press_enter": "Pokračujte stlačením Enter...", "confirm": "Potvrdiť", "cancel": "Zrušiť",

        "back": "Späť", "exit": "Koniec", "refresh": "Obnoviť", "disconnect": "Odpojiť",

        "error": "Chyba", "complete": "Hotovo", "path": "Cesta", "retry": "Znova",

        "write_no_poweroff": "Prebieha zápis — nevypínajte napájanie",

        "conn_mode": "Režim pripojenia", "mode_stock_web": "Webové rozhranie Mercusys", "mode_stock_web_desc": "HTTP API · bez UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · bez UART",

        "mode_uart_only": "Iba UART", "mode_uboot_http": "Obnova U-Boot HTTP",

        "router_ip": "IP routera", "username": "Používateľ", "password": "Heslo",

        "part_mgr": "MR47BE v2 · Oddiely", "slot": "Slot", "size": "Veľkosť", "system": "Systém", "status": "Stav",

        "active": "AKTÍVNY", "empty": "Prázdny", "install_slot_a": "Inštalovať do slotu A", "install_slot_b": "Inštalovať do slotu B",

        "install_into_slot": "Inštalovať do slotu {label}", "alloc_100": "Prideliť 100 % pre OpenWrt",

        "set_active_arrow": "Zmeniť aktívny slot ({cur} -> {nxt})", "create_backup": "Vytvoriť zálohu",

        "reboot_slot": "Reštartovať (slot {label})", "orig_firmware": "Pôvodný firmvér (Mercusys)", "custom_file": "Vlastný súbor",

    },

    "ro": {

        "nav_footer": "↑/↓ Navigare · Enter Selectare · 1-9 Rapid · Esc/0 Înapoi",

        "grid_footer": "↑/↓/←/→ Navigare · Enter Selectare · Esc/0 Ieșire",

        "press_enter": "Apăsați Enter pentru a continua...", "confirm": "Confirmare", "cancel": "Anulare",

        "back": "Înapoi", "exit": "Ieșire", "refresh": "Reîmprospătare", "disconnect": "Deconectare",

        "error": "Eroare", "complete": "Finalizat", "path": "Cale", "retry": "Reîncearcă",

        "write_no_poweroff": "Scriere în curs — nu opriți alimentarea",

        "conn_mode": "Mod conectare", "mode_stock_web": "Interfață web Mercusys", "mode_stock_web_desc": "HTTP API · fără UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · fără UART",

        "mode_uart_only": "Doar UART", "mode_uboot_http": "Recuperare U-Boot HTTP",

        "router_ip": "IP router", "username": "Utilizator", "password": "Parolă",

        "part_mgr": "MR47BE v2 · Partiții", "slot": "Slot", "size": "Dimensiune", "system": "Sistem", "status": "Stare",

        "active": "ACTIV", "empty": "Gol", "install_slot_a": "Instalare în slotul A", "install_slot_b": "Instalare în slotul B",

        "install_into_slot": "Instalare în slotul {label}", "alloc_100": "Alocă 100% pentru OpenWrt",

        "set_active_arrow": "Schimbă slotul activ ({cur} -> {nxt})", "create_backup": "Creează backup",

        "reboot_slot": "Repornire (slot {label})", "orig_firmware": "Firmware original (Mercusys)", "custom_file": "Fișier propriu",

    },

    "bg": {

        "nav_footer": "↑/↓ Навигация · Enter Избор · 1-9 Бързо · Esc/0 Назад",

        "grid_footer": "↑/↓/←/→ Навигация · Enter Избор · Esc/0 Изход",

        "press_enter": "Натиснете Enter за продължаване...", "confirm": "Потвърди", "cancel": "Отказ",

        "back": "Назад", "exit": "Изход", "refresh": "Обнови", "disconnect": "Прекъсни",

        "error": "Грешка", "complete": "Готово", "path": "Път", "retry": "Опитай отново",

        "write_no_poweroff": "Записване — не изключвайте захранването",

        "conn_mode": "Режим на свързване", "mode_stock_web": "Уеб панел Mercusys", "mode_stock_web_desc": "HTTP API · без UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · без UART",

        "mode_uart_only": "Само UART", "mode_uboot_http": "Възстановяване U-Boot HTTP",

        "router_ip": "IP на рутера", "username": "Потребител", "password": "Парола",

        "part_mgr": "MR47BE v2 · Дялове", "slot": "Слот", "size": "Размер", "system": "Система", "status": "Статус",

        "active": "АКТИВЕН", "empty": "Празен", "install_slot_a": "Инсталирай в слот A", "install_slot_b": "Инсталирай в слот B",

        "install_into_slot": "Инсталирай в слот {label}", "alloc_100": "Отдели 100% за OpenWrt",

        "set_active_arrow": "Смени активния слот ({cur} -> {nxt})", "create_backup": "Резервно копие",

        "reboot_slot": "Рестартирай (слот {label})", "orig_firmware": "Оригинален фърмуер (Mercusys)", "custom_file": "Собствен файл",

    },

    "hu": {

        "nav_footer": "↑/↓ Navigáció · Enter Kiválasztás · 1-9 Gyors · Esc/0 Vissza",

        "grid_footer": "↑/↓/←/→ Navigáció · Enter Kiválasztás · Esc/0 Kilépés",

        "press_enter": "Nyomja meg az Enter gombot...", "confirm": "Megerősítés", "cancel": "Mégse",

        "back": "Vissza", "exit": "Kilépés", "refresh": "Frissítés", "disconnect": "Leválasztás",

        "error": "Hiba", "complete": "Kész", "path": "Elérési út", "retry": "Újra",

        "write_no_poweroff": "Írás folyamatban — ne kapcsolja ki",

        "conn_mode": "Csatlakozási mód", "mode_stock_web": "Mercusys webes felület", "mode_stock_web_desc": "HTTP API · UART nélkül",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · UART nélkül",

        "mode_uart_only": "Csak UART", "mode_uboot_http": "U-Boot HTTP helyreállítás",

        "router_ip": "Router IP", "username": "Felhasználó", "password": "Jelszó",

        "part_mgr": "MR47BE v2 · Partíciók", "slot": "Slot", "size": "Méret", "system": "Rendszer", "status": "Állapot",

        "active": "AKTÍV", "empty": "Üres", "install_slot_a": "Telepítés az A slotba", "install_slot_b": "Telepítés a B slotba",

        "install_into_slot": "Telepítés a(z) {label} slotba", "alloc_100": "100% tárhely az OpenWrt-nek",

        "set_active_arrow": "Aktív slot váltása ({cur} -> {nxt})", "create_backup": "Biztonsági mentés",

        "reboot_slot": "Újraindítás ({label} slot)", "orig_firmware": "Eredeti firmware (Mercusys)", "custom_file": "Saját fájl",

    },

    "el": {

        "nav_footer": "↑/↓ Πλοήγηση · Enter Επιλογή · 1-9 Γρήγορα · Esc/0 Πίσω",

        "grid_footer": "↑/↓/←/→ Πλοήγηση · Enter Επιλογή · Esc/0 Έξοδος",

        "press_enter": "Πατήστε Enter για συνέχεια...", "confirm": "Επιβεβαίωση", "cancel": "Ακύρωση",

        "back": "Πίσω", "exit": "Έξοδος", "refresh": "Ανανέωση", "disconnect": "Αποσύνδεση",

        "error": "Σφάλμα", "complete": "Ολοκληρώθηκε", "path": "Διαδρομή", "retry": "Επανάληψη",

        "write_no_poweroff": "Εγγραφή σε εξέλιξη — μην κλείσετε το ρεύμα",

        "conn_mode": "Τρόπος σύνδεσης", "mode_stock_web": "Πάνελ Mercusys", "mode_stock_web_desc": "HTTP API · χωρίς UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · χωρίς UART",

        "mode_uart_only": "Μόνο UART", "mode_uboot_http": "Επαναφορά U-Boot HTTP",

        "router_ip": "IP δρομολογητή", "username": "Χρήστης", "password": "Κωδικός",

        "part_mgr": "MR47BE v2 · Κατατμήσεις", "slot": "Υποδοχή", "size": "Μέγεθος", "system": "Σύστημα", "status": "Κατάσταση",

        "active": "ΕΝΕΡΓΟ", "empty": "Κενό", "install_slot_a": "Εγκατάσταση στο Slot A", "install_slot_b": "Εγκατάσταση στο Slot B",

        "install_into_slot": "Εγκατάσταση στο Slot {label}", "alloc_100": "Δέσμευση 100% για OpenWrt",

        "set_active_arrow": "Αλλαγή ενεργού slot ({cur} -> {nxt})", "create_backup": "Αντίγραφο ασφαλείας",

        "reboot_slot": "Επανεκκίνηση (Slot {label})", "orig_firmware": "Αρχικό firmware (Mercusys)", "custom_file": "Προσαρμοσμένο αρχείο",

    },

    "sv": {

        "nav_footer": "↑/↓ Navigera · Enter Välj · 1-9 Snabbval · Esc/0 Tillbaka",

        "grid_footer": "↑/↓/←/→ Navigera · Enter Välj · Esc/0 Avsluta",

        "press_enter": "Tryck Enter för att fortsätta...", "confirm": "Bekräfta", "cancel": "Avbryt",

        "back": "Tillbaka", "exit": "Avsluta", "refresh": "Uppdatera", "disconnect": "Koppla från",

        "error": "Fel", "complete": "Klar", "path": "Sökväg", "retry": "Försök igen",

        "write_no_poweroff": "Skrivning pågår — stäng inte av strömmen",

        "conn_mode": "Anslutningsläge", "mode_stock_web": "Mercusys webbgränssnitt", "mode_stock_web_desc": "HTTP API · utan UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · utan UART",

        "mode_uart_only": "Endast UART", "mode_uboot_http": "U-Boot HTTP-återställning",

        "router_ip": "Router-IP", "username": "Användare", "password": "Lösenord",

        "part_mgr": "MR47BE v2 · Partitioner", "slot": "Plats", "size": "Storlek", "system": "System", "status": "Status",

        "active": "AKTIV", "empty": "Tom", "install_slot_a": "Installera i plats A", "install_slot_b": "Installera i plats B",

        "install_into_slot": "Installera i plats {label}", "alloc_100": "Tilldela 100% till OpenWrt",

        "set_active_arrow": "Byt aktiv plats ({cur} -> {nxt})", "create_backup": "Skapa säkerhetskopia",

        "reboot_slot": "Starta om (plats {label})", "orig_firmware": "Originalfirmware (Mercusys)", "custom_file": "Egen fil",

    },

    "no": {

        "nav_footer": "↑/↓ Naviger · Enter Velg · 1-9 Hurtig · Esc/0 Tilbake",

        "grid_footer": "↑/↓/←/→ Naviger · Enter Velg · Esc/0 Avslutt",

        "press_enter": "Trykk Enter for å fortsette...", "confirm": "Bekreft", "cancel": "Avbryt",

        "back": "Tilbake", "exit": "Avslutt", "refresh": "Oppdater", "disconnect": "Koble fra",

        "error": "Feil", "complete": "Fullført", "path": "Sti", "retry": "Prøv igjen",

        "write_no_poweroff": "Skriving pågår — ikke slå av strømmen",

        "conn_mode": "Tilkoblingsmodus", "mode_stock_web": "Mercusys nettpanel", "mode_stock_web_desc": "HTTP API · uten UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · uten UART",

        "mode_uart_only": "Kun UART", "mode_uboot_http": "U-Boot HTTP-gjenoppretting",

        "router_ip": "Ruter-IP", "username": "Bruker", "password": "Passord",

        "part_mgr": "MR47BE v2 · Partisjoner", "slot": "Spor", "size": "Størrelse", "system": "System", "status": "Status",

        "active": "AKTIV", "empty": "Tom", "install_slot_a": "Installer i spor A", "install_slot_b": "Installer i spor B",

        "install_into_slot": "Installer i spor {label}", "alloc_100": "Tildel 100% til OpenWrt",

        "set_active_arrow": "Bytt aktivt spor ({cur} -> {nxt})", "create_backup": "Opprett sikkerhetskopi",

        "reboot_slot": "Start på nytt (spor {label})", "orig_firmware": "Original fastvare (Mercusys)", "custom_file": "Egen fil",

    },

    "fi": {

        "nav_footer": "↑/↓ Liiku · Enter Valitse · 1-9 Pika · Esc/0 Takaisin",

        "grid_footer": "↑/↓/←/→ Liiku · Enter Valitse · Esc/0 Poistu",

        "press_enter": "Jatka painamalla Enter...", "confirm": "Vahvista", "cancel": "Peruuta",

        "back": "Takaisin", "exit": "Poistu", "refresh": "Päivitä", "disconnect": "Katkaise",

        "error": "Virhe", "complete": "Valmis", "path": "Polku", "retry": "Yritä uudelleen",

        "write_no_poweroff": "Kirjoitus käynnissä — älä katkaise virtaa",

        "conn_mode": "Yhteystila", "mode_stock_web": "Mercusys-hallintapaneeli", "mode_stock_web_desc": "HTTP API · ilman UARTia",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · ilman UARTia",

        "mode_uart_only": "Vain UART", "mode_uboot_http": "U-Boot HTTP-palautus",

        "router_ip": "Reitittimen IP", "username": "Käyttäjä", "password": "Salasana",

        "part_mgr": "MR47BE v2 · Osiot", "slot": "Paikka", "size": "Koko", "system": "Järjestelmä", "status": "Tila",

        "active": "AKTIIVINEN", "empty": "Tyhjä", "install_slot_a": "Asenna paikkaan A", "install_slot_b": "Asenna paikkaan B",

        "install_into_slot": "Asenna paikkaan {label}", "alloc_100": "Varaa 100% OpenWrt:lle",

        "set_active_arrow": "Vaihda aktiivinen paikka ({cur} -> {nxt})", "create_backup": "Luo varmuuskopio",

        "reboot_slot": "Käynnistä uudelleen (paikka {label})", "orig_firmware": "Alkuperäinen laiteohjelmisto", "custom_file": "Oma tiedosto",

    },

    "da": {

        "nav_footer": "↑/↓ Naviger · Enter Vælg · 1-9 Hurtig · Esc/0 Tilbage",

        "grid_footer": "↑/↓/←/→ Naviger · Enter Vælg · Esc/0 Afslut",

        "press_enter": "Tryk Enter for at fortsætte...", "confirm": "Bekræft", "cancel": "Annuller",

        "back": "Tilbage", "exit": "Afslut", "refresh": "Opdater", "disconnect": "Afbryd",

        "error": "Fejl", "complete": "Færdig", "path": "Sti", "retry": "Prøv igen",

        "write_no_poweroff": "Skriver — sluk ikke strømmen",

        "conn_mode": "Forbindelsestilstand", "mode_stock_web": "Mercusys webpanel", "mode_stock_web_desc": "HTTP API · uden UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · uden UART",

        "mode_uart_only": "Kun UART", "mode_uboot_http": "U-Boot HTTP-gendannelse",

        "router_ip": "Router-IP", "username": "Bruger", "password": "Adgangskode",

        "part_mgr": "MR47BE v2 · Partitioner", "slot": "Slot", "size": "Størrelse", "system": "System", "status": "Status",

        "active": "AKTIV", "empty": "Tom", "install_slot_a": "Installer i slot A", "install_slot_b": "Installer i slot B",

        "install_into_slot": "Installer i slot {label}", "alloc_100": "Tildel 100% til OpenWrt",

        "set_active_arrow": "Skift aktivt slot ({cur} -> {nxt})", "create_backup": "Opret sikkerhedskopi",

        "reboot_slot": "Genstart (slot {label})", "orig_firmware": "Original firmware (Mercusys)", "custom_file": "Egen fil",

    },

    "hr": {

        "nav_footer": "↑/↓ Navigacija · Enter Odabir · 1-9 Brzo · Esc/0 Natrag",

        "grid_footer": "↑/↓/←/→ Navigacija · Enter Odabir · Esc/0 Izlaz",

        "press_enter": "Pritisnite Enter za nastavak...", "confirm": "Potvrdi", "cancel": "Odustani",

        "back": "Natrag", "exit": "Izlaz", "refresh": "Osvježi", "disconnect": "Odspoji",

        "error": "Greška", "complete": "Gotovo", "path": "Putanja", "retry": "Ponovi",

        "write_no_poweroff": "Zapisivanje u tijeku — ne isključujte napajanje",

        "conn_mode": "Način povezivanja", "mode_stock_web": "Mercusys web sučelje", "mode_stock_web_desc": "HTTP API · bez UART-a",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · bez UART-a",

        "mode_uart_only": "Samo UART", "mode_uboot_http": "U-Boot HTTP oporavak",

        "router_ip": "IP usmjerivača", "username": "Korisnik", "password": "Lozinka",

        "part_mgr": "MR47BE v2 · Particije", "slot": "Utor", "size": "Veličina", "system": "Sustav", "status": "Status",

        "active": "AKTIVAN", "empty": "Prazno", "install_slot_a": "Instaliraj u utor A", "install_slot_b": "Instaliraj u utor B",

        "install_into_slot": "Instaliraj u utor {label}", "alloc_100": "Dodijeli 100% OpenWrt-u",

        "set_active_arrow": "Promijeni aktivni utor ({cur} -> {nxt})", "create_backup": "Izradi sigurnosnu kopiju",

        "reboot_slot": "Ponovno pokreni (utor {label})", "orig_firmware": "Originalni firmware (Mercusys)", "custom_file": "Vlastita datoteka",

    },

    "sr": {

        "nav_footer": "↑/↓ Навигација · Enter Избор · 1-9 Брзо · Esc/0 Назад",

        "grid_footer": "↑/↓/←/→ Навигација · Enter Избор · Esc/0 Излаз",

        "press_enter": "Притисните Enter за наставак...", "confirm": "Потврди", "cancel": "Откажи",

        "back": "Назад", "exit": "Излаз", "refresh": "Освежи", "disconnect": "Прекини везу",

        "error": "Грешка", "complete": "Готово", "path": "Путања", "retry": "Поново",

        "write_no_poweroff": "Упис у току — не искључујте напајање",

        "conn_mode": "Начин повезивања", "mode_stock_web": "Mercusys веб панел", "mode_stock_web_desc": "HTTP API · без UART-а",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · без UART-а",

        "mode_uart_only": "Само UART", "mode_uboot_http": "U-Boot HTTP опоравак",

        "router_ip": "IP рутера", "username": "Корисник", "password": "Лозинка",

        "part_mgr": "MR47BE v2 · Партиције", "slot": "Слот", "size": "Величина", "system": "Систем", "status": "Статус",

        "active": "АКТИВАН", "empty": "Празно", "install_slot_a": "Инсталирај у слот A", "install_slot_b": "Инсталирај у слот B",

        "install_into_slot": "Инсталирај у слот {label}", "alloc_100": "Додели 100% за OpenWrt",

        "set_active_arrow": "Промени активни слот ({cur} -> {nxt})", "create_backup": "Направи резервну копију",

        "reboot_slot": "Рестартуј (слот {label})", "orig_firmware": "Оригинални фирмвер (Mercusys)", "custom_file": "Сопствена датотека",

    },

    "tr": {

        "nav_footer": "↑/↓ Gezin · Enter Seç · 1-9 Hızlı · Esc/0 Geri",

        "grid_footer": "↑/↓/←/→ Gezin · Enter Seç · Esc/0 Çıkış",

        "press_enter": "Devam etmek için Enter'a basın...", "confirm": "Onayla", "cancel": "İptal",

        "back": "Geri", "exit": "Çıkış", "refresh": "Yenile", "disconnect": "Bağlantıyı kes",

        "error": "Hata", "complete": "Tamamlandı", "path": "Yol", "retry": "Tekrar dene",

        "write_no_poweroff": "Yazılıyor — gücü kesmeyin",

        "conn_mode": "Bağlantı Modu", "mode_stock_web": "Mercusys Web Arayüzü", "mode_stock_web_desc": "HTTP API · UART olmadan",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · UART olmadan",

        "mode_uart_only": "Yalnızca UART", "mode_uboot_http": "U-Boot HTTP Kurtarma",

        "router_ip": "Yönlendirici IP", "username": "Kullanıcı", "password": "Parola",

        "part_mgr": "MR47BE v2 · Bölümler", "slot": "Yuva", "size": "Boyut", "system": "Sistem", "status": "Durum",

        "active": "AKTİF", "empty": "Boş", "install_slot_a": "Yuva A'ya kur", "install_slot_b": "Yuva B'ye kur",

        "install_into_slot": "Yuva {label} kurulumu", "alloc_100": "OpenWrt için %100 bellek ayır",

        "set_active_arrow": "Aktif yuvayı değiştir ({cur} -> {nxt})", "create_backup": "Yedek oluştur",

        "reboot_slot": "Yeniden başlat (Yuva {label})", "orig_firmware": "Orijinal yazılım (Mercusys)", "custom_file": "Özel dosya",

    },

    "lt": {

        "nav_footer": "↑/↓ Naršyti · Enter Pasirinkti · 1-9 Greitai · Esc/0 Atgal",

        "grid_footer": "↑/↓/←/→ Naršyti · Enter Pasirinkti · Esc/0 Išeiti",

        "press_enter": "Paspauskite Enter norėdami tęsti...", "confirm": "Patvirtinti", "cancel": "Atšaukti",

        "back": "Atgal", "exit": "Išeiti", "refresh": "Atnaujinti", "disconnect": "Atsijungti",

        "error": "Klaida", "complete": "Baigta", "path": "Kelias", "retry": "Bandyti dar",

        "write_no_poweroff": "Rašoma — neišjunkite maitinimo",

        "conn_mode": "Prisijungimo režimas", "mode_stock_web": "Mercusys žiniatinklio skydelis", "mode_stock_web_desc": "HTTP API · be UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · be UART",

        "mode_uart_only": "Tik UART", "mode_uboot_http": "U-Boot HTTP atkūrimas",

        "router_ip": "Maršrutizatoriaus IP", "username": "Vartotojas", "password": "Slaptažodis",

        "part_mgr": "MR47BE v2 · Skirsniai", "slot": "Lizdas", "size": "Dydis", "system": "Sistema", "status": "Būsena",

        "active": "AKTYVUS", "empty": "Tuščia", "install_slot_a": "Įdiegti į lizdą A", "install_slot_b": "Įdiegti į lizdą B",

        "install_into_slot": "Įdiegti į lizdą {label}", "alloc_100": "Skirti 100% OpenWrt",

        "set_active_arrow": "Keisti aktyvų lizdą ({cur} -> {nxt})", "create_backup": "Sukurti atsarginę kopiją",

        "reboot_slot": "Perkrauti (lizdas {label})", "orig_firmware": "Originali programinė įranga", "custom_file": "Savas failas",

    },

    "lv": {

        "nav_footer": "↑/↓ Pārvietoties · Enter Izvēlēties · 1-9 Ātri · Esc/0 Atpakaļ",

        "grid_footer": "↑/↓/←/→ Pārvietoties · Enter Izvēlēties · Esc/0 Iziet",

        "press_enter": "Nospiediet Enter, lai turpinātu...", "confirm": "Apstiprināt", "cancel": "Atcelt",

        "back": "Atpakaļ", "exit": "Iziet", "refresh": "Atsvaidzināt", "disconnect": "Atvienoties",

        "error": "Kļūda", "complete": "Pabeigts", "path": "Ceļš", "retry": "Mēģināt vēlreiz",

        "write_no_poweroff": "Notiek rakstīšana — neatslēdziet barošanu",

        "conn_mode": "Savienojuma režīms", "mode_stock_web": "Mercusys tīmekļa panelis", "mode_stock_web_desc": "HTTP API · bez UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · bez UART",

        "mode_uart_only": "Tikai UART", "mode_uboot_http": "U-Boot HTTP atjaunošana",

        "router_ip": "Maršrutētāja IP", "username": "Lietotājs", "password": "Parole",

        "part_mgr": "MR47BE v2 · Nodalījumi", "slot": "Slots", "size": "Izmērs", "system": "Sistēma", "status": "Statuss",

        "active": "AKTĪVS", "empty": "Tukšs", "install_slot_a": "Instalēt slotā A", "install_slot_b": "Instalēt slotā B",

        "install_into_slot": "Instalēt slotā {label}", "alloc_100": "Piešķirt 100% OpenWrt",

        "set_active_arrow": "Mainīt aktīvo slotu ({cur} -> {nxt})", "create_backup": "Izveidot rezerves kopiju",

        "reboot_slot": "Pārstartēt (slots {label})", "orig_firmware": "Oriģinālā programmaparatūra", "custom_file": "Savs fails",

    },

    "et": {

        "nav_footer": "↑/↓ Liigu · Enter Vali · 1-9 Kiirvalik · Esc/0 Tagasi",

        "grid_footer": "↑/↓/←/→ Liigu · Enter Vali · Esc/0 Välju",

        "press_enter": "Jätkamiseks vajutage Enter...", "confirm": "Kinnita", "cancel": "Tühista",

        "back": "Tagasi", "exit": "Välju", "refresh": "Värskenda", "disconnect": "Katkesta",

        "error": "Viga", "complete": "Valmis", "path": "Tee", "retry": "Proovi uuesti",

        "write_no_poweroff": "Kirjutamine käib — ära lülita toidet välja",

        "conn_mode": "Ühendusrežiim", "mode_stock_web": "Mercusys veebiliides", "mode_stock_web_desc": "HTTP API · ilma UARTita",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · ilma UARTita",

        "mode_uart_only": "Ainult UART", "mode_uboot_http": "U-Boot HTTP taastamine",

        "router_ip": "Ruuteri IP", "username": "Kasutaja", "password": "Parool",

        "part_mgr": "MR47BE v2 · Partitsioonid", "slot": "Pesa", "size": "Suurus", "system": "Süsteem", "status": "Olek",

        "active": "AKTIIVNE", "empty": "Tühi", "install_slot_a": "Paigalda pessa A", "install_slot_b": "Paigalda pessa B",

        "install_into_slot": "Paigalda pessa {label}", "alloc_100": "Eralda 100% OpenWrt-le",

        "set_active_arrow": "Vaheta aktiivne pesa ({cur} -> {nxt})", "create_backup": "Loo varukoopia",

        "reboot_slot": "Taaskäivita (pesa {label})", "orig_firmware": "Originaaltarkvara (Mercusys)", "custom_file": "Oma fail",

    },

    "zh": {

        "nav_footer": "↑/↓ 移动 · Enter 确认 · 1-9 快捷 · Esc/0 返回",

        "grid_footer": "↑/↓/←/→ 移动 · Enter 确认 · Esc/0 退出",

        "press_enter": "按 Enter 键继续...", "select_prompt": "选择> ",

        "confirm": "确认", "cancel": "取消", "confirm_write_banner": "确认写入操作：",

        "default_hint": "默认: {default} (Enter 接受，'0' 返回)", "enter_hint": "输入值 ('0' 返回)",

        "pwd_hint": "输入密码并按 Enter (Esc 返回)", "pwd_hint_empty": "输入密码并按 Enter (Esc 返回 · Enter 空密码)",

        "pwd_empty_err": "密码不能为空。", "ctrlc_cancel": "Ctrl+C 取消",

        "write_no_poweroff": "正在写入 — 请勿断电", "cancel_blocked": "正在写入闪存 — 为安全已禁用取消",

        "back": "返回", "exit": "退出", "refresh": "刷新", "disconnect": "断开连接",

        "error": "错误", "complete": "完成", "not_found": "未找到文件", "invalid_file": "无效文件",

        "invalid_image": "无效镜像", "path": "路径", "retry": "重试",

        "conn_mode": "连接方式",

        "mode_stock_web": "Mercusys 原厂 Web 面板", "mode_stock_web_desc": "HTTP API · 无需 UART",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · 无需 UART",

        "mode_uart_eth": "UART + 以太网", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "仅 UART", "mode_uart_only_desc": "串口模式",

        "mode_uboot_http": "U-Boot HTTP 恢复", "mode_uboot_http_desc": "官方 ZIP · Reset/UART",

        "router_ip": "路由器 IP", "ip_address": "IP 地址", "pc_ip_tftp": "本机 IP (TFTP)",

        "username": "用户名", "password": "密码", "image": "镜像", "device": "设备",

        "current": "当前", "target": "目标", "file": "文件", "version": "版本", "method": "方式",

        "img_verify": "镜像校验", "probing_webui": "连接 Web 面板", "webui_unreachable": "无法访问 Web 面板",

        "manual_upload": "手动上传 (浏览器)", "webui_auth": "身份验证", "authenticating": "正在登录",

        "auth_failed": "验证失败", "retry_pwd": "重新输入密码", "confirm_flash": "确认刷入",

        "inactive_slot_preserved": "写入非活动 NAND 分区 (保留原厂分区)", "flashing_openwrt": "刷入 OpenWrt",

        "upload_failed": "上传失败", "manual_webui_title": "手动上传", "waiting_openwrt": "等待 OpenWrt 启动",

        "flash_complete": "刷入完成", "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / 空密码)。",

        "connect_lan_mode2": "请连接 LAN 口并选择模式 [2] (OpenWrt SSH)。",

        "connecting": "正在连接", "ssh_error": "SSH 错误", "create_backup_q": "创建 NAND 备份？",

        "part_mgr": "MR47BE v2 · 分区管理", "slot": "分区", "size": "大小", "system": "系统", "status": "状态",

        "booted": "当前启动", "backup": "备份", "active": "活动", "active_short": "活动",

        "running_tag": "[运行中]", "empty": "空", "extra_storage": "OpenWrt 扩展存储 (+52.75 MB)",

        "install_slot_a": "安装到分区 A", "install_slot_b": "安装到分区 B",

        "install_into_slot": "安装到分区 {label}", "alloc_100": "为 OpenWrt 分配 100% 闪存",

        "set_active_arrow": "切换活动分区 ({cur} -> {nxt})", "create_backup": "创建备份",

        "reboot_slot": "重启 (分区 {label})", "refreshing": "正在刷新", "reboot": "重启", "rebooting": "正在重启",

        "boot_slot": "启动分区", "active_slot": "活动分区", "nand_backup": "NAND 备份",

        "backup_error": "备份失败", "backup_verified": "备份已校验 (SHA-256)", "target_slot": "目标分区",

        "no_os_warn": "目标分区未检测到可启动系统。", "set_active_slot": "切换活动分区",

        "updating_boot_idx": "写入 tp_boot_idx", "active_slot_updated": "活动分区已更新",

        "orig_firmware": "原厂固件 (Mercusys)", "direct_ubi_or_zip": "直刷 UBI / 官方 ZIP",

        "custom_file": "自定义文件", "path_bin_ubi": "路径 (.bin / .ubi)",

        "set_slot_active_q": "将分区 {label} 设为活动启动分区？", "confirm_write": "确认写入",

        "writing_slot": "正在写入分区 {label}", "write_error": "写入失败", "slot_verified": "分区 {label} 已校验",

        "hold_reset_poweron": "按住 Reset 键接通路由器电源 (~10 秒)。", "power_cycle_now": "请重新插拔路由器电源。",

        "ph_prepare": "准备中", "ph_probe": "连接中", "ph_login": "认证中", "ph_webui-upload": "上传镜像",

        "ph_webui-flash": "写入闪存", "ph_wait-reboot": "等待重启", "ph_wait-openwrt": "等待 SSH",

        "ph_ssh-connect": "SSH 连接", "ph_inspect": "读取元数据", "ph_hash": "校验哈希", "ph_scan": "扫描文件",

    },

    "ja": {

        "nav_footer": "↑/↓ 移動 · Enter 決定 · 1-9 直接選択 · Esc/0 戻る",

        "grid_footer": "↑/↓/←/→ 移動 · Enter 決定 · Esc/0 終了",

        "press_enter": "Enter キーで続行...", "select_prompt": "選択> ",

        "confirm": "確認", "cancel": "キャンセル", "confirm_write_banner": "書き込みを実行しますか：",

        "default_hint": "既定値: {default} (Enter で確定、'0' で戻る)", "enter_hint": "値を入力 ('0' で戻る)",

        "pwd_hint": "パスワードを入力して Enter (Esc で戻る)", "pwd_hint_empty": "パスワード入力 (Esc 戻る · Enter 空)",

        "pwd_empty_err": "パスワードは空にできません。", "ctrlc_cancel": "Ctrl+C キャンセル",

        "write_no_poweroff": "書き込み中 — 電源を切らないでください", "cancel_blocked": "フラッシュ書き込み中 — 中断は無効化されています",

        "back": "戻る", "exit": "終了", "refresh": "更新", "disconnect": "切断",

        "error": "エラー", "complete": "完了", "not_found": "見つかりません", "invalid_file": "無効なファイル",

        "invalid_image": "無効なイメージ", "path": "パス", "retry": "再試行",

        "conn_mode": "接続モード",

        "mode_stock_web": "Mercusys 純正 WebUI", "mode_stock_web_desc": "HTTP API · UART 不要",

        "mode_openwrt_ssh": "OpenWrt (SSH)", "mode_openwrt_ssh_desc": "LAN · UART 不要",

        "mode_uart_eth": "UART + Ethernet", "mode_uart_eth_desc": "TFTP initramfs + SSH",

        "mode_uart_only": "UART のみ", "mode_uart_only_desc": "シリアル専用",

        "mode_uboot_http": "U-Boot HTTP リカバリ", "mode_uboot_http_desc": "公式 ZIP · Reset/UART",

        "router_ip": "ルーター IP", "ip_address": "IP アドレス", "pc_ip_tftp": "PC IP (TFTP)",

        "username": "ユーザー名", "password": "パスワード", "image": "イメージ", "device": "デバイス",

        "current": "現在", "target": "対象", "file": "ファイル", "version": "バージョン", "method": "方式",

        "img_verify": "イメージ検証", "probing_webui": "WebUI へ接続中", "webui_unreachable": "WebUI に接続できません",

        "manual_upload": "手動アップロード (ブラウザ)", "webui_auth": "認証", "authenticating": "ログイン中",

        "auth_failed": "認証に失敗しました", "retry_pwd": "パスワード再入力", "confirm_flash": "書き込み確認",

        "inactive_slot_preserved": "非アクティブ NAND スロット (純正保持)", "flashing_openwrt": "OpenWrt 書き込み",

        "upload_failed": "送信エラー", "manual_webui_title": "手動アップロード", "waiting_openwrt": "OpenWrt 起動待機",

        "flash_complete": "書き込み完了", "openwrt_lan_hint": "OpenWrt LAN IP: 192.168.1.1 (root / 空パスワード)。",

        "connect_lan_mode2": "LAN ポートに接続し、モード [2] (OpenWrt SSH) を選択してください。",

        "connecting": "接続中", "ssh_error": "SSH エラー", "create_backup_q": "NAND バックアップを作成しますか？",

        "part_mgr": "MR47BE v2 · パーティション管理", "slot": "スロット", "size": "サイズ", "system": "システム", "status": "状態",

        "booted": "起動中", "backup": "バックアップ", "active": "アクティブ", "active_short": "アクティブ",

        "running_tag": "[稼働中]", "empty": "空き", "extra_storage": "OpenWrt 拡張領域 (+52.75 MB)",

        "install_slot_a": "スロット A にインストール", "install_slot_b": "スロット B にインストール",

        "install_into_slot": "スロット {label} にインストール", "alloc_100": "OpenWrt に 100% 割り当て",

        "set_active_arrow": "起動スロット切替 ({cur} -> {nxt})", "create_backup": "バックアップ作成",

        "reboot_slot": "再起動 (スロット {label})", "refreshing": "更新中", "reboot": "再起動", "rebooting": "再起動中",

        "boot_slot": "起動スロット", "active_slot": "アクティブスロット", "nand_backup": "NAND バックアップ",

        "backup_error": "バックアップ失敗", "backup_verified": "バックアップ検証済み (SHA-256)", "target_slot": "対象スロット",

        "no_os_warn": "対象スロットに起動可能な OS が見つかりません。", "set_active_slot": "アクティブスロット変更",

        "updating_boot_idx": "tp_boot_idx 更新中", "active_slot_updated": "アクティブスロットを更新しました",

        "orig_firmware": "純正ファームウェア (Mercusys)", "direct_ubi_or_zip": "直接 UBI / 公式 ZIP",

        "custom_file": "カスタムファイル", "path_bin_ubi": "パス (.bin / .ubi)",

        "set_slot_active_q": "スロット {label} を起動スロットに設定しますか？", "confirm_write": "書き込み確認",

        "writing_slot": "スロット {label} 書き込み中", "write_error": "書き込みエラー", "slot_verified": "スロット {label} 検証完了",

        "hold_reset_poweron": "Reset ボタンを押しながら電源を入れてください (~10秒)。", "power_cycle_now": "ルーターの電源を入れ直してください。",

        "ph_prepare": "準備中", "ph_probe": "接続中", "ph_login": "認証中", "ph_webui-upload": "イメージ送信",

        "ph_webui-flash": "フラッシュ書込", "ph_wait-reboot": "再起動中", "ph_wait-openwrt": "SSH 待機",

        "ph_ssh-connect": "SSH 接続", "ph_inspect": "メタデータ読込", "ph_hash": "ハッシュ計算", "ph_scan": "ファイル検索",

    },

}


_TRANSLATIONS.update(_EXTRA_LANGS)


_UPGRADE_I18N = {

    "ru": ("Обновить OpenWrt (Upgrade)", "Сохранить конфиги · SSH", "Обновить OpenWrt (сохранить конфиги)", "Подтверждение обновления"),

    "uk": ("Оновити OpenWrt (Upgrade)", "Зберегти конфіги · SSH", "Оновити OpenWrt (зберегти конфіги)", "Підтвердження оновлення"),

    "pl": ("Aktualizuj OpenWrt (Upgrade)", "Zachowaj konfigurację · SSH", "Aktualizuj OpenWrt (zachowaj konfigurację)", "Potwierdź aktualizację"),

    "de": ("OpenWrt aktualisieren (Upgrade)", "Konfiguration behalten · SSH", "OpenWrt aktualisieren (Konfig. behalten)", "Aktualisierung bestätigen"),

    "fr": ("Mettre à jour OpenWrt (Upgrade)", "Garder les configs · SSH", "Mettre à jour OpenWrt (garder configs)", "Confirmer la mise à jour"),

    "es": ("Actualizar OpenWrt (Upgrade)", "Conservar configs · SSH", "Actualizar OpenWrt (conservar configs)", "Confirmar actualización"),

    "it": ("Aggiorna OpenWrt (Upgrade)", "Mantieni configurazioni · SSH", "Aggiorna OpenWrt (mantieni config.)", "Conferma aggiornamento"),

    "pt": ("Atualizar OpenWrt (Upgrade)", "Manter configurações · SSH", "Atualizar OpenWrt (manter configs)", "Confirmar atualização"),

    "nl": ("OpenWrt upgraden (Upgrade)", "Configuratie behouden · SSH", "OpenWrt upgraden (config. behouden)", "Upgrade bevestigen"),

    "cs": ("Aktualizovat OpenWrt (Upgrade)", "Zachovat konfiguraci · SSH", "Aktualizovat OpenWrt (zachovat konf.)", "Potvrdit aktualizaci"),

    "sk": ("Aktualizovať OpenWrt (Upgrade)", "Zachovať konfiguráciu · SSH", "Aktualizovať OpenWrt (zachovať konf.)", "Potvrdiť aktualizáciu"),

    "ro": ("Actualizare OpenWrt (Upgrade)", "Păstrează setările · SSH", "Actualizare OpenWrt (păstrează setările)", "Confirmă actualizarea"),

    "bg": ("Обновяване на OpenWrt (Upgrade)", "Запази настройките · SSH", "Обновяване на OpenWrt (запази настройките)", "Потвърди обновяването"),

    "hu": ("OpenWrt frissítése (Upgrade)", "Konfiguráció megőrzése · SSH", "OpenWrt frissítése (konfig. megőrzése)", "Frissítés megerősítése"),

    "el": ("Αναβάθμιση OpenWrt (Upgrade)", "Διατήρηση ρυθμίσεων · SSH", "Αναβάθμιση OpenWrt (διατήρηση ρυθμίσεων)", "Επιβεβαίωση αναβάθμισης"),

    "sv": ("Uppgradera OpenWrt (Upgrade)", "Behåll konfiguration · SSH", "Uppgradera OpenWrt (behåll konf.)", "Bekräfta uppgradering"),

    "no": ("Oppgrader OpenWrt (Upgrade)", "Behold konfigurasjon · SSH", "Oppgrader OpenWrt (behold konf.)", "Bekreft oppgradering"),

    "fi": ("Päivitä OpenWrt (Upgrade)", "Säilytä asetukset · SSH", "Päivitä OpenWrt (säilytä asetukset)", "Vahvista päivitys"),

    "da": ("Opgrader OpenWrt (Upgrade)", "Behold konfiguration · SSH", "Opgrader OpenWrt (behold konf.)", "Bekræft opgradering"),

    "hr": ("Nadogradi OpenWrt (Upgrade)", "Zadrži postavke · SSH", "Nadogradi OpenWrt (zadrži postavke)", "Potvrdi nadogradnju"),

    "sr": ("Надогради OpenWrt (Upgrade)", "Сачувај подешавања · SSH", "Надогради OpenWrt (сачувај подешавања)", "Потврди надоградњу"),

    "tr": ("OpenWrt Yükselt (Upgrade)", "Ayarları koru · SSH", "OpenWrt Yükselt (ayarları koru)", "Yükseltmeyi onayla"),

    "lt": ("Atnaujinti OpenWrt (Upgrade)", "Išsaugoti nustatymus · SSH", "Atnaujinti OpenWrt (išsaugoti nustatymus)", "Patvirtinti atnaujinimą"),

    "lv": ("Atjaunināt OpenWrt (Upgrade)", "Saglabāt iestatījumus · SSH", "Atjaunināt OpenWrt (saglabāt iestatījumus)", "Apstiprināt atjaunināšanu"),

    "et": ("Uuenda OpenWrt (Upgrade)", "Säilita seaded · SSH", "Uuenda OpenWrt (säilita seaded)", "Kinnita uuendamine"),

    "zh": ("升级 OpenWrt (Upgrade)", "保留全部配置 · SSH", "升级 OpenWrt (保留配置)", "确认升级"),

    "ja": ("OpenWrt アップグレード (Upgrade)", "設定を保持 · SSH", "OpenWrt アップグレード (設定保持)", "アップグレード確認"),

}

for _lc, (_t1, _t2, _t3, _t4) in _UPGRADE_I18N.items():

    if _lc in _TRANSLATIONS:

        _TRANSLATIONS[_lc].update({

            "mode_upgrade": _t1,

            "mode_upgrade_desc": _t2,

            "upgrade_keep_cfg": _t3,

            "confirm_upgrade": _t4,

        })


_EN_TO_KEY = {v: k for k, v in _EN.items() if "{" not in v}


def tr(lang, key, **kwargs):

    table = _TRANSLATIONS.get(lang) or _EN

    text = table.get(key)

    if text is None:

        text = _EN.get(key, key)

    return text.format(**kwargs) if kwargs else text


def translate_pair(lang, en, ru=None):

    if lang == "ru" and ru is not None:

        return ru

    if lang == "en":

        return en

    key = _EN_TO_KEY.get(en)

    if key:

        return tr(lang, key)

    return en


def phase_labels_for(lang):

    out = {}

    for k in _EN:

        if k.startswith("ph_"):

            out[k[3:]] = tr(lang, k)

    return out
