from contextlib import ExitStack

from datetime import datetime

import json

from pathlib import Path

import re

import subprocess

import sys

import tarfile

import tempfile


import mr47be_deployment as deployment

import mr47be_engine as engine

import mr47be_i18n as i18n

import mr47be_lan as lan

import mr47be_plan as firmware

import mr47be_recovery as recovery

from mr47be_session import CancelledError

import mr47be_ssh_lan as ssh_lan

import mr47be_stock_web as stock_web

import mr47be_tui as tui

import mr47be_webui_image as webui_img


WEBUI_IMAGE_NAME = "mr47be-factory-webui.bin"

STOCK_UBI_NAME = "mr47be-stock.ubi"

SETTINGS_FILE = engine.ROOT / "terminal-settings.json"

DEFAULT_ROUTER_IP = "192.168.1.1"


def load_settings():

    try:

        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))

        if isinstance(data, dict):

            return data

    except (OSError, json.JSONDecodeError):

        pass

    return {}


def save_settings(data):

    try:

        SETTINGS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    except OSError:

        pass


def detect_openwrt_version(path):

    try:

        with tarfile.open(path, "r:") as archive:

            member = archive.getmember("sysupgrade-mercusys_mr47be-v2/kernel")

            with archive.extractfile(member) as fh:

                head = fh.read(2048)

        m = re.search(rb"Linux-([0-9]+\.[0-9]+\.[0-9]+)", head)

        if m:

            return f"Linux {m[1].decode('ascii')}"

    except Exception:

        pass

    return "mr47be-v2"


def detect_stock_ubi_version(path):

    try:

        with Path(path).open("rb") as fh:

            for _ in range(16):

                peb = fh.read(engine.PEB_SIZE)

                if len(peb) < 6144:

                    break

                if peb[:4] == b"UBI#" and peb[4096:4100] == b"\xd0\x0d\xfe\xed":

                    m = re.search(rb"Linux-([0-9]+\.[0-9]+\.[0-9]+)", peb[4096:8192])

                    if m:

                        return f"Linux {m[1].decode('ascii')}"

                    break

    except OSError:

        pass

    return firmware.BASE_LABEL


def phase_labels(lang):

    return i18n.phase_labels_for(lang)


def _open_folder_in_os(path):

    try:

        if sys.platform == "win32":

            subprocess.Popen(["explorer", "/select,", str(path)])

        elif sys.platform == "darwin":

            subprocess.Popen(["open", "-R", str(path)])

        else:

            subprocess.Popen(["xdg-open", str(Path(path).parent)])

    except OSError:

        pass


class UnifiedRouter:


    def __init__(self, mode_name, host, lan_session=None, uart_target=None, trace=None):

        self.mode_name = mode_name

        self.host = host

        self.lan_session = lan_session

        self.uart_target = uart_target

        self.trace = trace

        self.info = {}

        self.backup_folder = None

        if uart_target is not None:

            self.refresh_from_uart()


    @property

    def is_lan(self):

        return self.lan_session is not None


    @property

    def session(self):

        return self.lan_session if self.is_lan else self.uart_target.session


    def refresh_from_uart(self):

        t = self.uart_target

        self.info = {

            "board": "mercusys,mr47be-v2",

            "running": t.running_slot,

            "active": t.record["active"],

            "has_mr47be_sh": True,

            "kernel": "",

            "extra_slot": None,

            "extra_mounted": False,

            "slots": dict(t.record["slots"]),

            "details": {s: "" for s in engine.SLOTS},

            "hashes": dict(t.record["hashes"]),

        }

        if t.folder and (t.folder / "sha256sums").is_file():

            self.backup_folder = t.folder


    def refresh(self):

        if self.is_lan:

            self.info = self.lan_session.inspect_router()

        else:

            t = self.uart_target

            t.record["active"] = deployment.boot_selection(t.session)

            for slot, fields in engine.SLOTS.items():

                t.record["slots"][slot] = t.inspect_slot(fields[1], fields[0])

            self.refresh_from_uart()

        return self.info


    def take_backup(self, backup_dir):

        backup_dir.mkdir(parents=True, exist_ok=True)

        folder = Path(tempfile.mkdtemp(prefix="MR47BE-v2-", dir=backup_dir))

        if self.is_lan:

            hashes = {}

            for partition, (name, size) in engine.PARTITIONS.items():

                if self.trace:

                    self.trace.check_cancelled()

                dest = folder / f"{name}.bin"

                part_file = dest.with_suffix(".partial")

                expected = self.lan_session.read(f"sha256sum /dev/{partition} | awk '{{print $1}}'", timeout=300).strip()

                self.lan_session.download(f"/dev/{partition}", part_file, size=size, phase=f"backup:{name}")

                actual = engine.sha256(part_file)

                if actual != expected:

                    part_file.unlink(missing_ok=True)

                    raise RuntimeError(f"SHA-256 mismatch on {partition}.")

                part_file.rename(dest)

                hashes[dest.name] = expected

            (folder / "sha256sums").write_text(

                "".join(f"{digest}  {name}\n" for name, digest in hashes.items()),

                encoding="ascii",

            )

            slots = {}

            for slot, fields in engine.SLOTS.items():

                slots[slot] = engine.slot_contents(folder / fields[3])

            rec = {

                "active": self.info.get("active", "0"),

                "slots": slots,

                "hashes": hashes,

                "created": datetime.now().astimezone().isoformat(timespec="seconds"),

            }

            (folder / "backup.json").write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")

            self.info["hashes"] = hashes

            self.info["slots"] = slots

            self.backup_folder = folder

            return folder

        self.uart_target.folder = folder

        deployment.capture_slots(self.uart_target, save=True)

        self.refresh_from_uart()

        self.backup_folder = folder

        return folder


    def set_active(self, slot):

        if self.is_lan:

            self.lan_session.set_active_slot(slot)

        else:

            self.uart_target.set_active_slot(slot)

        self.info["active"] = slot


    def reboot(self):

        if self.is_lan:

            self.lan_session.reboot()

        else:

            engine.reboot_slot(self.uart_target.console, self.info.get("active", "0"))


class InstallerApp:


    def __init__(self, args, trace):

        self.args = args

        self.trace = trace

        self.settings = load_settings()

        lang = args.lang or self.settings.get("lang") or "ru"

        self.ui = tui.ConsoleTUI(trace=trace, lang=lang)

        self.backup_dir = args.backup_dir

        self._openwrt_ver = None


    def t(self, en, ru=None):

        return self.ui.t(en, ru)


    def tr(self, key, **kwargs):

        return self.ui.tr(key, **kwargs)


    def _labels(self):

        return phase_labels(self.ui.lang)


    def _save_pref(self, key, value):

        self.settings[key] = value

        save_settings(self.settings)


    def _openwrt_label(self):

        if self._openwrt_ver is None:

            p = engine.ROOT / engine.UPGRADE

            self._openwrt_ver = detect_openwrt_version(p) if p.is_file() else "N/A"

        return f"OpenWrt ({self._openwrt_ver})"


    def run(self):

        if not self.args.lang:

            if not self.choose_language():

                return 0

        while True:

            mode = self.choose_mode()

            if mode is None:

                return 0

            if mode == "lang":

                self.choose_language()

                continue

            if mode == "stock_web":

                self.flow_stock_webui()

            elif mode == "openwrt_upgrade":

                self.flow_openwrt_upgrade()

            elif mode == "openwrt_ssh":

                self.flow_openwrt_ssh()

            elif mode == "uart_eth":

                self.flow_uart_ethernet()

            elif mode == "uart_only":

                self.flow_uart_only()

            elif mode == "uboot_http":

                self.flow_uboot_http_recovery()


    def choose_language(self):

        opts = [(code, native) for code, native, _ in i18n.LANGUAGES]

        choice = self.ui.grid_menu(

            "MR47BE v2 · OpenWrt Installer · Language",

            opts,

            subtitle="Mercusys MR47BE v2 (IPQ5332)",

            cols=3,

            back_label=self.tr("exit"),

            default_key=self.ui.lang,

        )

        if choice is None:

            return False

        self.ui.lang = choice

        self._save_pref("lang", choice)

        return True


    def choose_mode(self):

        assets = [

            f"webui:{'OK' if (engine.ROOT / WEBUI_IMAGE_NAME).is_file() else '-'}",

            f"sysupgrade:{'OK' if (engine.ROOT / engine.UPGRADE).is_file() else '-'}",

            f"initramfs:{'OK' if (engine.ROOT / engine.INITRAMFS).is_file() else '-'}",

            f"stock:{'OK' if (engine.ROOT / STOCK_UBI_NAME).is_file() else '-'}",

        ]

        options = [

            ("stock_web", self.t("Mercusys Stock WebUI", "Стоковая панель Mercusys"), self.t("HTTP API · no UART", "HTTP API · без UART")),

            ("openwrt_upgrade", self.t("Upgrade OpenWrt", "Обновить OpenWrt (Upgrade)"), self.t("Keep all configs · SSH", "Сохранить конфиги · SSH")),

            ("openwrt_ssh", self.t("OpenWrt SSH", "OpenWrt (SSH)"), self.t("LAN · no UART", "LAN · без UART")),

            ("uart_eth", "UART + Ethernet", self.t("TFTP initramfs + SSH", "TFTP initramfs + SSH")),

            ("uart_only", self.t("UART only", "Только UART"), self.t("Serial fallback", "Без сети")),

            ("uboot_http", self.t("U-Boot HTTP Recovery", "Восстановление U-Boot HTTP"), self.t("Signed ZIP · Reset/UART", "Официальный ZIP · Reset/UART")),

        ]

        return self.ui.menu(

            self.t("Connection Mode", "Способ подключения"),

            options,

            subtitle="MR47BE v2  |  " + "  ".join(assets) + "  |  [L] Lang",

            back_label=self.t("Exit", "Выход"),

            extra_keys={"l": "lang"},

        )


    def flow_stock_webui(self):

        webui_path = self._resolve_webui_image()

        if webui_path is None:

            return


        router_ip = self.ui.ask_text(

            self.t("Mercusys Stock WebUI", "Стоковая панель Mercusys"),

            self.t("Router IP", "IP роутера"),

            default=self.settings.get("router_ip", DEFAULT_ROUTER_IP),

            info_lines=[f"  {self.t('Image', 'Образ')}: {webui_path.name} ({tui.format_bytes(webui_path.stat().st_size)})"],

        )

        if not router_ip:

            return

        self._save_pref("router_ip", router_ip)


        ok, img_info = self.ui.run_task(

            self.t("Image Verification", "Проверка образа"),

            lambda: webui_img.verify_webui_image(webui_path),

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if not isinstance(img_info, CancelledError):

                self.ui.pause(self.t("Invalid Image", "Ошибка образа"), [str(img_info)], kind="error")

            return


        client = stock_web.MercusysWebClient(host=router_ip, trace=self.trace)

        ok, probe = self.ui.run_task(

            self.t("Probing WebUI", "Подключение к панели"),

            lambda: (self.trace.activity("probe", limit=15), client.probe())[1],

            info_lines=[f"  {router_ip}"],

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if isinstance(probe, CancelledError):

                return

            choice = self.ui.menu(

                self.t("WebUI Unreachable", "Панель недоступна"),

                [

                    ("retry", self.t("Retry", "Повторить"), ""),

                    ("manual", self.t("Manual upload (browser)", "Ручная загрузка (браузер)"), webui_path.name),

                ],

                header_lines=["  " + self.ui.badge_warn(str(probe))],

                back_label=self.t("Back", "Назад"),

            )

            if choice == "retry":

                return self.flow_stock_webui()

            if choice == "manual":

                return self._manual_stock_webui_upload(router_ip, webui_path)

            return


        scheme = probe["scheme"].upper()

        while True:

            pwd = self.ui.ask_password(

                self.t("WebUI Authentication", "Авторизация"),

                self.t("Password", "Пароль"),

                info_lines=[f"  {scheme}://{router_ip}:{probe['port']}"],

                allow_empty=False,

            )

            if pwd is None:

                return


            ok, res = self.ui.run_task(

                self.t("Authenticating", "Авторизация"),

                lambda: (self.trace.activity("login", limit=20), client.login(pwd), client.get_firmware_info())[2],

                cancellable=True,

                phase_labels=self._labels(),

            )

            if ok:

                fw_info = res if isinstance(res, dict) else {}

                break

            if isinstance(res, CancelledError):

                return

            retry_choice = self.ui.menu(

                self.t("Authentication Failed", "Ошибка авторизации"),

                [

                    ("retry", self.t("Retry password", "Ввести пароль повторно"), ""),

                    ("manual", self.t("Manual upload (browser)", "Ручная загрузка (браузер)"), ""),

                ],

                header_lines=["  " + self.ui.badge_err(str(res))],

                back_label=self.t("Back", "Назад"),

            )

            if retry_choice == "retry":

                continue

            if retry_choice == "manual":

                return self._manual_stock_webui_upload(router_ip, webui_path)

            return


        hw_str = fw_info.get("hardware_version") or fw_info.get("model") or "MR47BE v2"

        fw_str = fw_info.get("firmware_version") or "-"

        confirmed = self.ui.confirm(

            self.t("Confirm Flash", "Подтверждение записи"),

            [

                f"  {self.t('Device', 'Устройство')}: {hw_str} ({scheme}://{router_ip})",

                f"  {self.t('Current', 'Текущая')}:    {fw_str}",

                f"  {self.t('Image', 'Образ')}:      {webui_path.name} ({tui.format_bytes(img_info['size'])})",

                f"  {self.t('Target', 'Назначение')}: {self.t('Inactive NAND slot (stock slot preserved)', 'Неактивный слот NAND (сток сохраняется)')}",

            ],

            danger=True,

            default_no=False,

        )

        if not confirmed:

            client.logout()

            return


        def do_upload_and_flash():

            self.trace.activity("webui-upload", total=webui_path.stat().st_size)

            client.upload_firmware(webui_path, progress_cb=lambda done, total: self.trace.advance("webui-upload", done))

            self.trace.activity("webui-flash", total=100)

            client.poll_upgrade(timeout=180, progress_cb=lambda pct, total: self.trace.advance("webui-flash", pct))


        ok, err = self.ui.run_task(

            self.t("Flashing OpenWrt", "Установка OpenWrt"),

            do_upload_and_flash,

            cancellable=False,

            phase_labels=self._labels(),

        )

        if not ok:

            fallback = self.ui.menu(

                self.t("Upload Failed", "Ошибка загрузки"),

                [("manual", self.t("Manual upload (browser)", "Ручная загрузка (браузер)"), "")],

                header_lines=["  " + self.ui.badge_err(str(err))],

                back_label=self.t("Back", "Назад"),

            )

            if fallback == "manual":

                return self._manual_stock_webui_upload(router_ip, webui_path)

            return


        self._wait_and_open_lan_ssh(router_ip, username="root", password="")


    def _manual_stock_webui_upload(self, router_ip, webui_path):

        _open_folder_in_os(webui_path)

        ready = self.ui.confirm(

            self.t("Manual WebUI Upload", "Ручная загрузка"),

            [

                f"  URL:  http://{router_ip} -> System -> Firmware Upgrade",

                f"  File: {webui_path}",

            ],

            default_no=False,

        )

        if not ready:

            return

        self._wait_and_open_lan_ssh(router_ip, username="root", password="")


    def _wait_and_open_lan_ssh(self, router_ip, username="root", password=""):

        info = [f"  192.168.1.1 / {router_ip} (SSH:22)"]

        ok, found_ip = self.ui.run_task(

            self.t("Waiting for OpenWrt", "Ожидание OpenWrt"),

            lambda: stock_web.wait_for_reboot_and_openwrt(

                router_ip, candidates=(DEFAULT_ROUTER_IP,), port=22, timeout=210, cancel_event=self.trace.cancel_event, trace=self.trace

            ),

            info_lines=info,

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok or not found_ip:

            self.ui.pause(

                self.t("Flash Complete", "Запись завершена"),

                [

                    self.t("OpenWrt LAN IP: 192.168.1.1 (root / empty password).", "OpenWrt LAN IP: 192.168.1.1 (root / пустой пароль)."),

                    self.t("Connect to a LAN port and use Mode [2] (OpenWrt SSH).", "Подключитесь к LAN-порту и выберите Режим [2] (OpenWrt SSH)."),

                ],

                kind="ok",

            )

            return

        self._connect_lan_ssh_and_manage(found_ip, username, password, prompt_backup=True)


    def _resolve_webui_image(self):

        default = engine.ROOT / WEBUI_IMAGE_NAME

        if default.is_file():

            return default

        ubi_candidates = list(engine.ROOT.glob("*factory*.ubi")) + list(Path.home().glob("Downloads/*factory*.ubi"))

        opts = [(f"ubi:{i}", f"{self.t('Build from', 'Собрать из')} {p.name}", str(p.parent)) for i, p in enumerate(ubi_candidates[:6])]

        opts.append(("pick", self.t("Select .bin / .ubi", "Указать путь к .bin / .ubi"), ""))

        choice = self.ui.menu(

            self.t("Transition Image Missing", f"Файл {WEBUI_IMAGE_NAME} не найден"),

            opts,

            back_label=self.t("Back", "Назад"),

        )

        if choice is None:

            return None

        if choice.startswith("ubi:"):

            src = ubi_candidates[int(choice.split(":")[1])]

            ok, res = self.ui.run_task(self.t("Building Image", "Сборка образа"), lambda: webui_img.build_webui_image(src, default), cancellable=False, phase_labels=self._labels())

            if not ok:

                self.ui.pause(self.t("Build Error", "Ошибка сборки"), [str(res)], kind="error")

                return None

            return default

        raw = self.ui.ask_text(self.t("Select Image", "Выбор файла"), self.t("Path", "Путь"))

        if not raw:

            return None

        p = Path(raw.strip().strip('"'))

        if not p.is_file():

            self.ui.pause(self.t("Not Found", "Файл не найден"), [str(p)], kind="error")

            return None

        if p.suffix.lower() == ".ubi":

            ok, res = self.ui.run_task(self.t("Building Image", "Сборка образа"), lambda: webui_img.build_webui_image(p, default), cancellable=False, phase_labels=self._labels())

            if not ok:

                self.ui.pause(self.t("Build Error", "Ошибка сборки"), [str(res)], kind="error")

                return None

            return default

        return p


    def _prompt_ssh_credentials(self, title):

        router_ip = self.ui.ask_text(

            title,

            self.t("IP address", "IP-адрес"),

            default=self.settings.get("router_ip", DEFAULT_ROUTER_IP),

        )

        if not router_ip:

            return None

        self._save_pref("router_ip", router_ip)


        username = self.ui.ask_text(

            title,

            self.t("Username", "Логин"),

            default=self.settings.get("ssh_user", "root"),

        )

        if not username:

            return None

        self._save_pref("ssh_user", username)


        password = self.ui.ask_password(

            title,

            self.t("Password", "Пароль"),

            info_lines=[f"  {username}@{router_ip}"],

            allow_empty=True,

        )

        if password is None:

            return None

        return router_ip, username, password


    def flow_openwrt_upgrade(self):

        creds = self._prompt_ssh_credentials(self.t("Upgrade OpenWrt", "Обновить OpenWrt (Upgrade)"))

        if not creds:

            return

        router_ip, username, password = creds


        def connect_and_inspect():

            self.trace.activity("ssh-connect", limit=25)

            sess = ssh_lan.LanSshSession(router_ip, username=username, password=password, trace=self.trace)

            router = UnifiedRouter("SSH", router_ip, lan_session=sess, trace=self.trace)

            try:

                router.refresh()

            except Exception:

                sess.close()

                raise

            return router


        ok, router = self.ui.run_task(

            self.t("Connecting", "Подключение"),

            connect_and_inspect,

            info_lines=[f"  {username}@{router_ip}"],

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if not isinstance(router, CancelledError):

                self.ui.pause(self.t("SSH Error", "Ошибка SSH"), [str(router)], kind="error")

            return


        try:

            self._action_upgrade_openwrt(router)

        finally:

            router.lan_session.close()


    def flow_openwrt_ssh(self):

        creds = self._prompt_ssh_credentials("OpenWrt (SSH)")

        if not creds:

            return

        router_ip, username, password = creds

        self._connect_lan_ssh_and_manage(router_ip, username, password, prompt_backup=False)


    def _connect_lan_ssh_and_manage(self, router_ip, username, password, prompt_backup=False):

        def connect_and_inspect():

            self.trace.activity("ssh-connect", limit=25)

            sess = ssh_lan.LanSshSession(router_ip, username=username, password=password, trace=self.trace)

            router = UnifiedRouter("SSH", router_ip, lan_session=sess, trace=self.trace)

            try:

                router.refresh()

            except Exception:

                sess.close()

                raise

            return router


        ok, router = self.ui.run_task(

            self.t("Connecting", "Подключение"),

            connect_and_inspect,

            info_lines=[f"  {username}@{router_ip}"],

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if not isinstance(router, CancelledError):

                self.ui.pause(self.t("SSH Error", "Ошибка SSH"), [str(router)], kind="error")

            return


        try:

            if prompt_backup:

                if self.ui.confirm(

                    self.t("Create NAND Backup?", "Создать резервную копию NAND?"),

                    ["  appsblenv, art, slot-a, slot-b, tp-data (SHA-256)"],

                    default_no=False,

                ):

                    self._action_backup(router)

            self.partition_manager(router)

        finally:

            router.lan_session.close()


    def _select_uart_port(self):

        try:

            _, list_ports = engine.serial_support()

            ports = sorted(list_ports.comports(), key=lambda p: p.device)

        except Exception as err:

            self.ui.pause(self.t("Serial Error", "Ошибка UART"), [str(err)], kind="error")

            return None


        saved = self.settings.get("port", "")

        if not ports:

            return self.ui.ask_text("UART", self.t("Port (e.g. COM3)", "Порт (например COM3)"), default=saved)


        opts = []

        default_idx = 0

        for idx, p in enumerate(ports):

            opts.append((p.device, p.device, p.description or ""))

            if p.device == saved:

                default_idx = idx

        opts.append(("__manual__", self.t("Manual input", "Ввести вручную"), ""))


        choice = self.ui.menu(

            self.t("UART Port", "Порт UART"),

            opts,

            subtitle="115200 8N1 · 3.3V TTL (TX/RX/GND)",

            back_label=self.t("Back", "Назад"),

            default_index=default_idx,

        )

        if choice is None:

            return None

        if choice == "__manual__":

            choice = self.ui.ask_text("UART", self.t("Port", "Порт"), default=saved)

        if choice:

            self._save_pref("port", choice)

        return choice


    def _select_ethernet_ips(self):

        adapters = lan.adapters()

        opts = []

        for idx, a in enumerate(adapters):

            ips = ", ".join(a.addresses) or self.t("no static IP -> 192.168.1.10/24", "нет IP -> 192.168.1.10/24")

            state = "UP" if a.up else "DOWN"

            opts.append((f"ad:{idx}", f"{a.name} [{state}]", ips))

        opts.append(("__manual__", self.t("Manual IP", "Ввести IP вручную"), ""))


        choice = self.ui.menu(

            self.t("Ethernet Interface", "Сетевой интерфейс"),

            opts,

            back_label=self.t("Back", "Назад"),

        )

        if choice is None:

            return None

        if choice.startswith("ad:"):

            adapter = adapters[int(choice.split(":")[1])]

            if adapter.addresses:

                server_ip = adapter.addresses[0].split("/")[0]

                router_ip = self._neighbor_ip(server_ip)

                return adapter, server_ip, router_ip

            return adapter, "192.168.1.10", "192.168.1.1"


        server_ip = self.ui.ask_text("Ethernet", self.t("PC IP (TFTP)", "IP ПК (TFTP)"), default=self.settings.get("server_ip", "192.168.1.10"))

        if not server_ip:

            return None

        router_ip = self.ui.ask_text("Ethernet", self.t("Router IP", "IP роутера"), default=self.settings.get("router_ip", "192.168.1.1"))

        if not router_ip:

            return None

        self._save_pref("server_ip", server_ip)

        self._save_pref("router_ip", router_ip)

        return None, server_ip, router_ip


    @staticmethod

    def _neighbor_ip(ip_str):

        parts = [int(x) for x in ip_str.split(".")]

        parts[3] = 2 if parts[3] == 1 else (parts[3] - 1 if parts[3] > 2 else 10)

        return ".".join(str(x) for x in parts)


    def flow_uart_ethernet(self):

        port = self._select_uart_port()

        if not port:

            return

        net = self._select_ethernet_ips()

        if not net:

            return

        adapter, server_ip, router_ip = net


        save_bak = self.ui.confirm(

            self.t("Backup on Connect?", "Снять резервную копию при подключении?"),

            [f"  UART: {port}  |  TFTP: {server_ip} <-> {router_ip}"],

            default_no=True,

        )


        run_args = type("Args", (), {

            "port": port, "server_ip": server_ip, "router_ip": router_ip,

            "backup_dir": self.backup_dir, "uart_only": False, "uart_bootstrap": False,

        })()


        with ExitStack() as stack:

            if adapter is not None and not adapter.addresses:

                try:

                    stack.enter_context(lan.temporary_address(adapter, f"{server_ip}/24"))

                except Exception as err:

                    self.ui.pause(self.t("Network Error", "Ошибка сети"), [str(err)], kind="warn")

                    return


            def open_uart_target():

                target = stack.enter_context(deployment.prepared_target(run_args, save=save_bak, trace=self.trace))

                return UnifiedRouter("UART+ETH", router_ip, uart_target=target, trace=self.trace)


            ok, router = self.ui.run_task(

                self.t("UART + Ethernet Boot", "Запуск initramfs (UART + Ethernet)"),

                open_uart_target,

                info_lines=[f"  {port} · {server_ip} -> {router_ip}", "  " + self.t("Power-cycle router now.", "Перезапустите питание роутера.")],

                cancellable=True,

                phase_labels=self._labels(),

            )

            if not ok:

                if not isinstance(router, CancelledError):

                    self.ui.pause(self.t("Connection Error", "Ошибка подключения"), [str(router)], kind="error")

                return

            self.partition_manager(router)


    def flow_uart_only(self):

        port = self._select_uart_port()

        if not port:

            return

        sub = self.ui.menu(

            self.t("UART Only", "Только UART"),

            [

                ("running", self.t("Running OpenWrt", "Запущенная OpenWrt"), self.t("Inactive slot update", "Запись неактивного слота")),

                ("bootstrap", self.t("U-Boot mw.l bootstrap", "Загрузка через U-Boot mw.l"), self.t("Slow (hours)", "Медленно (часы)")),

            ],

            back_label=self.t("Back", "Назад"),

        )

        if sub is None:

            return

        run_args = type("Args", (), {

            "port": port, "server_ip": "192.168.1.10", "router_ip": "192.168.1.1",

            "backup_dir": self.backup_dir, "uart_only": True, "uart_bootstrap": sub == "bootstrap",

        })()

        with ExitStack() as stack:

            def open_serial():

                target = stack.enter_context(deployment.prepared_target(run_args, save=False, trace=self.trace))

                return UnifiedRouter("UART", port, uart_target=target, trace=self.trace)


            ok, router = self.ui.run_task(

                "UART",

                open_serial,

                info_lines=[f"  {port}", "  " + self.t("Power-cycle router.", "Перезапустите питание роутера.")],

                cancellable=True,

                phase_labels=self._labels(),

            )

            if not ok:

                if not isinstance(router, CancelledError):

                    self.ui.pause(self.t("UART Error", "Ошибка UART"), [str(router)], kind="error")

                return

            self.partition_manager(router)


    def flow_uboot_http_recovery(self, existing_uart_console=None, force_reset_only=False, preselected_zip=None):

        zip_info = preselected_zip or self._choose_vendor_zip()

        if zip_info is None:

            return False


        if existing_uart_console is not None:

            entry_mode = "uart_existing"

        elif force_reset_only:

            entry_mode = "reset"

        else:

            entry_mode = self.ui.menu(

                self.t("U-Boot HTTP Entry", "Вход в U-Boot HTTP"),

                [

                    ("reset", self.t("Reset button (no UART)", "Кнопка Reset (без UART)"), self.t("Hold Reset at power-on", "Удерживать Reset при включении")),

                    ("uart", "UART", self.t("Auto U-Boot httpd", "Автоматический вход")),

                ],

                header_lines=[f"  {zip_info['path'].name} ({zip_info['version']})"],

                back_label=self.t("Back", "Назад"),

            )

            if entry_mode is None:

                return False


        uart_port = None

        if entry_mode == "uart":

            uart_port = self._select_uart_port()

            if not uart_port:

                return False


        source_ip = self._find_192_168_1_ip()

        temp_adapter = None

        if not source_ip:

            adapters = lan.adapters()

            if adapters:

                temp_adapter = adapters[0]

                source_ip = "192.168.1.10"


        lines = [

            f"  {self.t('File', 'Файл')}:    {zip_info['path'].name}",

            f"  {self.t('Version', 'Версия')}: {zip_info['version']}",

            f"  {self.t('Method', 'Способ')}: U-Boot HTTP ({entry_mode})",

        ]

        if zip_info.get("warning"):

            lines.append("  " + self.ui.badge_warn(f"[{zip_info['warning']}]"))

        if not self.ui.confirm(self.t("Confirm U-Boot Recovery", "Подтверждение прошивки"), lines, danger=True, default_no=False):

            return False


        with ExitStack() as stack:

            if temp_adapter is not None:

                try:

                    stack.enter_context(lan.temporary_address(temp_adapter, f"{source_ip}/24"))

                except Exception as err:

                    self.ui.pause(self.t("Network Error", "Ошибка сети"), [str(err), "IP: 192.168.1.10/24"], kind="warn")

                    return False


            workdir = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="mr47be-stockzip-")))

            bin_path = workdir / "stock.bin"


            def run_recovery():

                firmware.save_vendor_bin(zip_info["package"], bin_path)

                console = existing_uart_console

                if entry_mode == "uart":

                    serial_mod, _ = engine.serial_support()

                    sp = serial_mod.Serial(baudrate=115200, timeout=0.035, write_timeout=3)

                    sp.port, sp.dtr, sp.rts = uart_port, False, False

                    stack.enter_context(sp)

                    console = engine.Console(sp, self.trace.technical, self.trace)

                    console.wait_for_power_cycle(True)

                    console.send(f"setenv ipaddr {recovery.ADDRESS}")

                    console.wait(engine.BOOTLOADER_PROMPT, 8)

                    console.send("httpd")

                    rec = recovery.FactoryRecovery(console, source_ip, trace=self.trace)

                    rec.wait_for_recovery_page(timeout=45)

                elif entry_mode == "uart_existing":

                    rec = recovery.FactoryRecovery(console, source_ip, trace=self.trace)

                    rec.start()

                else:

                    rec = recovery.FactoryRecovery(None, source_ip, trace=self.trace)

                    rec.wait_for_recovery_page(timeout=180, cancel_event=self.trace.cancel_event)


                rec.install(bin_path)

                return rec.wait_for_stock_boot()


            info = [

                "  " + (

                    self.ui.badge_info(self.t("Power on router while holding Reset (~10s).", "Включите питание роутера с зажатой кнопкой Reset (~10 с)."))

                    if entry_mode == "reset"

                    else "U-Boot httpd -> 192.168.1.1"

                )

            ]

            ok, booted = self.ui.run_task(

                "U-Boot HTTP",

                run_recovery,

                info_lines=info,

                cancellable=(entry_mode == "reset"),

                phase_labels=self._labels(),

            )

            if not ok:

                if not isinstance(booted, CancelledError):

                    self.ui.pause(self.t("Recovery Error", "Ошибка прошивки"), [str(booted)], kind="error")

                return False


            self.ui.pause(self.t("Complete", "Готово"), [f"U-Boot: OK · http://{recovery.ADDRESS}"], kind="ok")

            return True


    @staticmethod

    def _find_192_168_1_ip():

        for a in lan.adapters():

            for cidr in a.addresses:

                ip = cidr.split("/")[0]

                if ip.startswith("192.168.1.") and ip != "192.168.1.1":

                    return ip

        return None


    def _format_slot_desc(self, router, slot_id):

        kind = router.info["slots"].get(slot_id, "empty")

        ver = router.info.get("details", {}).get(slot_id, "")

        if kind == "OpenWrt":

            return self.ui.badge_ok(f"OpenWrt ({ver})" if ver else "OpenWrt")

        if kind == "stock":

            return self.ui.badge_info(f"Mercusys Stock ({ver})" if ver else "Mercusys Stock")

        if kind == "extra":

            return self.ui.badge_warn(self.t("OpenWrt Storage (+52.75 MB)", "Хранилище OpenWrt (+52.75 МБ)"))

        return self.ui.badge_dim(self.t("Empty", "Пусто"))


    def _format_slot_flags(self, router, slot_id):

        parts = []

        if router.info.get("active") == slot_id:

            parts.append(self.ui.badge_ok("★ " + self.t("ACTIVE", "АКТИВНЫЙ")))

        if router.info.get("running") == slot_id:

            parts.append(self.ui.badge_info(self.t("[running]", "[запущен]")))

        return " ".join(parts)


    def partition_manager(self, router):

        while True:

            running = router.info.get("running")

            run_label = "RAM" if running is None else f"{self.t('Slot', 'Слот')} {engine.SLOTS[running][0]}"

            active = router.info.get("active", "0")

            active_label = engine.SLOTS[active][0]

            other = "1" if active == "0" else "0"

            other_label = engine.SLOTS[other][0]

            bak = self.ui.badge_ok(router.backup_folder.name) if router.backup_folder else self.ui.badge_dim("-")


            header_lines = [

                f"  {router.mode_name} ({router.host})  |  {self.t('Booted', 'Запущен')}: {run_label}  |  {self.t('Backup', 'Бэкап')}: {bak}",

                "",

            ]

            rows = []

            for slot_id, (label, mtd_dev, part_name, _) in engine.SLOTS.items():

                rows.append([

                    f" {label}",

                    f"{mtd_dev} ({part_name})",

                    "52.75 MB",

                    self._format_slot_desc(router, slot_id),

                    self._format_slot_flags(router, slot_id),

                ])

            header_lines.extend(

                self.ui.box(

                    [self.t("Slot", "Слот"), "MTD", self.t("Size", "Размер"), self.t("System", "Система"), self.t("Status", "Статус")],

                    rows,

                )

            )


            options = []

            if router.is_lan and running is not None:

                options.append(("upgrade", self.t("Upgrade OpenWrt (keep configs)", "Обновить OpenWrt (сохранить конфиги)"), "sysupgrade · " + self._openwrt_label()))

            options.extend([

                ("install_0", self.t("Install into Slot A", "Установить в слот A"), "mtd12 · 52.75 MB"),

                ("install_1", self.t("Install into Slot B", "Установить в слот B"), "mtd13 · 52.75 MB"),

                ("full_100", self.t("Allocate 100% to OpenWrt", "Отдать OpenWrt 100% памяти"), "+52.75 MB UBIFS (/mnt/extra)"),

                ("switch_active", self.tr("set_active_arrow", cur=active_label, nxt=other_label), "tp_boot_idx"),

                ("backup", self.t("Create backup", "Резервная копия"), "SHA-256"),

                ("reboot", self.tr("reboot_slot", label=active_label), ""),

            ])


            action = self.ui.menu(

                self.t("MR47BE v2 · Partition Manager", "MR47BE v2 · Разделы"),

                options,

                subtitle="[R] " + self.t("Refresh", "Обновить") + "  |  [L] Lang  |  [0] " + self.t("Disconnect", "Отключиться"),

                header_lines=header_lines,

                back_label=self.t("Back", "Назад"),

                extra_keys={"r": "refresh", "l": "lang"},

            )

            if action is None:

                return

            if action == "lang":

                self.choose_language()

            elif action == "refresh":

                self.ui.run_task(self.t("Refreshing", "Обновление"), router.refresh, cancellable=True, phase_labels=self._labels())

            elif action == "backup":

                self._action_backup(router)

            elif action == "switch_active":

                self._action_switch_active(router, other)

            elif action == "upgrade":

                if self._action_upgrade_openwrt(router):

                    return

            elif action == "install_0":

                self._action_install_slot(router, "0")

            elif action == "install_1":

                self._action_install_slot(router, "1")

            elif action == "full_100":

                self._action_openwrt_100_percent(router)

            elif action == "reboot":

                if self.ui.confirm(

                    self.t("Reboot", "Перезагрузка"),

                    [f"  {self.t('Boot slot', 'Слот загрузки')}: {active_label} ({router.info['slots'].get(active, 'empty')})"],

                    default_no=False,

                ):

                    self.ui.run_task(self.t("Rebooting", "Перезагрузка"), router.reboot, cancellable=False, phase_labels=self._labels())

                    self.ui.pause(self.t("Rebooting", "Перезагрузка"), [f"{self.t('Active slot', 'Активный слот')}: {active_label}"], kind="ok")

                    return


    def _action_backup(self, router):

        ok, folder = self.ui.run_task(

            self.t("NAND Backup", "Резервная копия"),

            lambda: router.take_backup(self.backup_dir),

            info_lines=[f"  {self.backup_dir}"],

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if not isinstance(folder, CancelledError):

                self.ui.pause(self.t("Backup Error", "Ошибка бэкапа"), [str(folder)], kind="error")

            return

        self.ui.pause(self.t("Backup Verified", "Бэкап проверен (SHA-256)"), [str(folder)], kind="ok")


    def _action_switch_active(self, router, target_slot):

        label = engine.SLOTS[target_slot][0]

        kind = router.info["slots"].get(target_slot, "empty")

        lines = [

            f"  tp_boot_idx: {router.info['active']} ({engine.SLOTS[router.info['active']][0]}) -> {target_slot} ({label})",

            f"  {self.t('Target slot', 'Целевой слот')}: {kind}",

        ]

        if kind not in ("OpenWrt", "stock"):

            lines.append("  " + self.ui.badge_warn(self.t("Target slot has no recognized bootable OS.", "В выбранном слоте нет распознанной ОС.")))

        if not self.ui.confirm(self.t("Set Active Slot", "Смена активного слота"), lines, danger=(kind not in ("OpenWrt", "stock")), default_no=False):

            return

        ok, err = self.ui.run_task(self.t("Updating tp_boot_idx", "Запись tp_boot_idx"), lambda: router.set_active(target_slot), cancellable=False, phase_labels=self._labels())

        if not ok:

            self.ui.pause(self.t("Error", "Ошибка"), [str(err)], kind="error")

            return

        self.ui.pause(self.t("Active Slot Updated", "Активный слот изменён"), [f"tp_boot_idx = {target_slot} ({self.t('Slot', 'Слот')} {label})"], kind="ok")


    def _action_upgrade_openwrt(self, router):

        running = router.info.get("running")

        if not router.is_lan or running is None:

            self.ui.pause(

                self.t("Upgrade OpenWrt", "Обновить OpenWrt (Upgrade)"),

                [self.t("Router must be booted from a NAND OpenWrt slot (not RAM initramfs).", "Роутер должен быть запущен из NAND-слота OpenWrt (не из ОЗУ initramfs).")],

                kind="warn",

            )

            return False


        label, mtd_dev, part_name, _ = engine.SLOTS[running]

        cur_ver = router.info.get("versions", {}).get(running, "")

        src_choice = self.ui.menu(

            self.t("Upgrade OpenWrt (keep configs)", "Обновить OpenWrt (сохранить конфиги)"),

            [

                ("openwrt", self._openwrt_label(), engine.UPGRADE),

                ("custom", self.t("Custom File", "Свой файл"), "sysupgrade .bin"),

            ],

            header_lines=[

                f"  {self.t('Slot', 'Слот')} {label} ({mtd_dev}): {cur_ver or 'OpenWrt'}",

                "  " + self.ui.badge_ok(self.t("Configs: preserve (/etc/config, /etc/sysupgrade.conf)", "Конфиги: сохранить (/etc/config, /etc/sysupgrade.conf)")),

            ],

            back_label=self.t("Back", "Назад"),

        )

        if src_choice is None:

            return False


        if src_choice == "openwrt":

            path = engine.ROOT / engine.UPGRADE

            if not path.is_file():

                self.ui.pause(self.t("Missing File", "Файл не найден"), [str(path)], kind="error")

                return False

        else:

            raw = self.ui.ask_text(self.t("Custom File", "Свой файл"), self.t("Path (.bin)", "Путь (.bin)"))

            if not raw:

                return False

            path = Path(raw.strip().strip('"'))

            if not path.is_file():

                self.ui.pause(self.t("Not Found", "Файл не найден"), [str(path)], kind="error")

                return False


        ok, image = self.ui.run_task(

            self.t("Verifying OpenWrt", "Проверка OpenWrt"),

            lambda: deployment.openwrt_image(path),

            cancellable=True,

            phase_labels=self._labels(),

        )

        if not ok:

            if not isinstance(image, CancelledError):

                self.ui.pause(self.t("Invalid Image", "Ошибка образа"), [str(image)], kind="error")

            return False


        lines = [

            f"  {self.t('Slot', 'Слот')}:    {label} ({mtd_dev}, {part_name})",

            f"  {self.t('File', 'Файл')}:    {image.path.name} ({tui.format_bytes(image.size)})",

            "  " + self.ui.badge_ok(self.t("Configs: preserve (/etc/config, /etc/sysupgrade.conf)", "Конфиги: сохранить (/etc/config, /etc/sysupgrade.conf)")),

        ]

        if not self.ui.confirm(self.t("Confirm Upgrade", "Подтверждение обновления"), lines, danger=True, default_no=False):

            return False


        ok, err = self.ui.run_task(

            self.tr("upgrading_slot", label=label),

            lambda: router.lan_session.flash_openwrt_running(image.path, running, preserve_config=True),

            cancellable=False,

            phase_labels=self._labels(),

        )

        if not ok:

            self.ui.pause(self.t("Sysupgrade Error", "Ошибка sysupgrade"), [str(err)], kind="error")

            return False


        self.ui.pause(

            self.t("Sysupgrade Started", "Обновление запущено"),

            [

                self.t("OpenWrt is upgrading with all configs preserved.", "OpenWrt обновляется с сохранением всех настроек."),

                self.t("Router will reboot automatically (~60s).", "Роутер перезагрузится автоматически (~60 с)."),

            ],

            kind="ok",

        )

        return True


    def _action_install_slot(self, router, slot_id):

        label = engine.SLOTS[slot_id][0]

        has_stock_ubi = (engine.ROOT / STOCK_UBI_NAME).is_file()

        stock_hint = self.t("Direct UBI / Official ZIP", "UBI (без Reset/UART) / ZIP") if has_stock_ubi else "ZIP (Reset/UART)"


        src_choice = self.ui.menu(

            self.tr("install_into_slot", label=label),

            [

                ("openwrt", self._openwrt_label(), engine.UPGRADE),

                ("stock", self.t("Original Firmware (Mercusys)", "Оригинальная прошивка"), stock_hint),

                ("backup", self.t("Backup", "Резервная копия"), ""),

                ("custom", self.t("Custom File", "Свой файл"), ".bin / .ubi"),

            ],

            header_lines=[f"  {self.t('Slot', 'Слот')} {label} ({engine.SLOTS[slot_id][1]}): {self._format_slot_desc(router, slot_id)}"],

            back_label=self.t("Back", "Назад"),

        )

        if src_choice is None:

            return


        image = None

        if src_choice == "openwrt":

            path = engine.ROOT / engine.UPGRADE

            if not path.is_file():

                self.ui.pause(self.t("Missing File", "Файл не найден"), [str(path)], kind="error")

                return

            ok, image = self.ui.run_task(self.t("Verifying OpenWrt", "Проверка OpenWrt"), lambda: deployment.openwrt_image(path), cancellable=True, phase_labels=self._labels())

            if not ok:

                self.ui.pause(self.t("Invalid Image", "Ошибка образа"), [str(image)], kind="error")

                return

        elif src_choice == "stock":

            chosen = self._choose_stock_source()

            if chosen is None:

                return

            if chosen["type"] == "zip":

                self.flow_uboot_http_recovery(

                    existing_uart_console=(None if router.is_lan else router.uart_target.console),

                    force_reset_only=router.is_lan,

                    preselected_zip=chosen,

                )

                return

            image = chosen["image"]

        elif src_choice == "backup":

            image = self._choose_backup_image(router)

            if image is None:

                return

        elif src_choice == "custom":

            raw = self.ui.ask_text(self.t("Custom File", "Свой файл"), self.t("Path (.bin / .ubi)", "Путь (.bin / .ubi)"))

            if not raw:

                return

            p = Path(raw.strip().strip('"'))

            if not p.is_file():

                self.ui.pause(self.t("Not Found", "Файл не найден"), [str(p)], kind="error")

                return

            ok, image = self.ui.run_task(self.t("Validating", "Проверка файла"), lambda: deployment.local_image(p), cancellable=True, phase_labels=self._labels())

            if not ok:

                self.ui.pause(self.t("Invalid File", "Некорректный файл"), [str(image)], kind="error")

                return


        activate = self.ui.confirm(

            self.tr("set_slot_active_q", label=label),

            [f"  {image.kind}: {image.path.name} ({tui.format_bytes(image.size)}) -> {self.t('Slot', 'Слот')} {label}"],

            default_no=False,

        )


        cur_active = engine.SLOTS[router.info["active"]][0]

        summary = [

            f"  {self.t('Slot', 'Слот')} {label}: {router.info['slots'].get(slot_id, 'empty')} -> {image.kind} ({image.path.name})",

            f"  {self.t('Active', 'Активный')}: {cur_active} -> {label if activate else cur_active}",

        ]

        if not self.ui.confirm(self.t("Confirm Write", "Подтверждение записи"), summary, danger=True, default_no=True):

            return


        self._execute_slot_flash(router, slot_id, image, activate=activate)


    def _choose_stock_source(self):

        stock_ubi = engine.ROOT / STOCK_UBI_NAME

        zips = self._scan_vendor_zips()


        opts = []

        if stock_ubi.is_file():

            ver = detect_stock_ubi_version(stock_ubi)

            opts.append((

                "ubi",

                f"[SSH] Mercusys {firmware.BASE_LABEL}",

                f"{ver} · {tui.format_bytes(stock_ubi.stat().st_size)}",

            ))

        for idx, item in enumerate(zips[:10]):

            tag = "[UART RISK · Reset/UART]" if item.get("warning") else "[Reset/UART]"

            opts.append((f"z:{idx}", f"{tag} {item['path'].name}", item["version"]))

        opts.append(("__manual__", self.t("Select .zip manually", "Указать путь к .zip"), "[Reset/UART]"))


        choice = self.ui.menu(

            self.t("Original Firmware (Mercusys)", "Оригинальная прошивка"),

            opts,

            back_label=self.t("Back", "Назад"),

        )

        if choice is None:

            return None

        if choice == "ubi":

            ok, img = self.ui.run_task(self.t("Verifying UBI", "Проверка UBI"), lambda: deployment.ubi_image(stock_ubi), cancellable=True, phase_labels=self._labels())

            if not ok:

                self.ui.pause(self.t("Invalid UBI", "Ошибка UBI"), [str(img)], kind="error")

                return None

            return {"type": "ubi", "image": img}

        if choice.startswith("z:"):

            item = dict(zips[int(choice.split(":")[1])])

            item["type"] = "zip"

            return item

        raw = self.ui.ask_text(self.t("Mercusys ZIP", "ZIP Mercusys"), self.t("Path", "Путь"))

        if not raw:

            return None

        p = Path(raw.strip().strip('"'))

        if not p.is_file():

            self.ui.pause(self.t("Not Found", "Файл не найден"), [str(p)], kind="error")

            return None

        ok, pkg = self.ui.run_task(self.t("Validating ZIP", "Проверка ZIP"), lambda: firmware.read_vendor_archive(p), cancellable=True, phase_labels=self._labels())

        if not ok:

            self.ui.pause(self.t("Invalid ZIP", "Некорректный ZIP"), [str(pkg)], kind="error")

            return None

        return {"type": "zip", "package": pkg, "path": p, "version": pkg.label, "warning": ("UART RISK" if pkg.risky else "")}


    def _execute_slot_flash(self, router, slot_id, image, activate=True):

        label = engine.SLOTS[slot_id][0]

        running = router.info.get("running")


        if router.is_lan:

            if running == slot_id:

                if image.kind != "OpenWrt":

                    self.ui.pause(

                        self.t("Slot In Use", "Слот занят"),

                        [self.t("Cannot write raw UBI to running slot over SSH. Write to inactive slot or use UART+ETH.", "Нельзя записать UBI в запущенный слот по SSH. Запишите в неактивный слот или используйте UART+ETH.")],

                        kind="warn",

                    )

                    return

                ok, err = self.ui.run_task(

                    self.tr("upgrading_slot", label=label),

                    lambda: router.lan_session.flash_openwrt_running(image.path, slot_id, preserve_config=False),

                    cancellable=False,

                    phase_labels=self._labels(),

                )

                if not ok:

                    self.ui.pause(self.t("Sysupgrade Error", "Ошибка sysupgrade"), [str(err)], kind="error")

                    return

                self.ui.pause(

                    self.t("Sysupgrade Started", "Обновление запущено"),

                    [self.t("Router is flashing and rebooting. Reconnect via Mode [2].", "Роутер прошивается и перезагружается. Подключитесь через Режим [2].")],

                    kind="ok",

                )

                return


            def write_inactive():

                if image.kind == "OpenWrt":

                    router.lan_session.flash_openwrt_inactive(image.path, slot_id, activate=activate)

                elif image.kind == "ubi":

                    router.lan_session.flash_raw_ubi_inactive(image.path, slot_id, activate=activate)

                elif image.kind == "stock":

                    with tempfile.TemporaryDirectory(prefix="mr47be-compact-") as td:

                        ubi_out = Path(td) / "stock.ubi"

                        self._compact_ubi_file(image.path, ubi_out)

                        router.lan_session.flash_raw_ubi_inactive(ubi_out, slot_id, activate=activate)

                router.refresh()


            ok, err = self.ui.run_task(

                self.tr("writing_slot", label=label),

                write_inactive,

                cancellable=False,

                phase_labels=self._labels(),

            )

            if not ok:

                self.ui.pause(self.t("Write Error", "Ошибка записи"), [str(err)], kind="error")

                return

            self.ui.pause(

                self.tr("slot_verified", label=label),

                [f"SHA-256: OK  |  {self.t('Active', 'Активный')}: {engine.SLOTS[router.info['active']][0]}"],

                kind="ok",

            )

            return


        def write_uart():

            if image.kind == "ubi":

                router.uart_target.flash_raw_ubi(slot_id, image.path, activate=activate)

            else:

                plan = deployment.Plan()

                plan.layout_checked = True

                plan.images[slot_id] = image

                router.uart_target.apply(plan)

                if not activate and router.info["active"] != slot_id:

                    router.uart_target.set_active_slot(router.info["active"])

            router.refresh()


        ok, err = self.ui.run_task(self.tr("writing_slot", label=label), write_uart, cancellable=False, phase_labels=self._labels())

        if not ok:

            self.ui.pause(self.t("Write Error", "Ошибка записи"), [str(err)], kind="error")

            return

        self.ui.pause(self.tr("slot_verified", label=label), ["SHA-256: OK"], kind="ok")


    @staticmethod

    def _compact_ubi_file(raw_dump_path, out_ubi_path):

        data = Path(raw_dump_path).read_bytes()

        blocks = [data[o:o + engine.PEB_SIZE] for o in range(0, len(data), engine.PEB_SIZE) if data[o:o + 4] == b"UBI#"]

        if not blocks:

            raise ValueError("No valid UBI blocks in backup file.")

        Path(out_ubi_path).write_bytes(b"".join(blocks))


    def _action_openwrt_100_percent(self, router):

        if not router.is_lan:

            self.ui.pause(

                self.t("OpenWrt SSH Required", "Требуется режим OpenWrt (SSH)"),

                [self.t("Boot into OpenWrt and connect via Mode [2].", "Загрузитесь в OpenWrt и подключитесь через Режим [2].")],

                kind="info",

            )

            return


        running = router.info.get("running")

        if running not in ("0", "1") or router.info["slots"].get(running) != "OpenWrt":

            self.ui.pause(self.t("Error", "Ошибка"), [self.t("Boot into NAND OpenWrt first.", "Требуется загрузка OpenWrt из NAND.")], kind="warn")

            return


        unused = "1" if running == "0" else "0"

        run_lbl = engine.SLOTS[running][0]

        unused_lbl = engine.SLOTS[unused][0]

        unused_mtd = engine.SLOTS[unused][1]


        summary = [

            f"  {self.t('Slot', 'Слот')} {run_lbl}: OpenWrt (52.75 MB)",

            f"  {self.t('Slot', 'Слот')} {unused_lbl} ({unused_mtd}): UBIFS /mnt/extra (+52.75 MB)",

            f"  {self.t('Current', 'Сейчас')}: {router.info['slots'].get(unused, 'empty')}",

        ]

        if not self.ui.confirm(self.t("Allocate 100% to OpenWrt", "Отдать OpenWrt 100% памяти"), summary, danger=True, default_no=True):

            return


        ok, out = self.ui.run_task(

            self.tr("formatting_slot", label=unused_lbl),

            lambda: (router.lan_session.configure_extra_storage(unused), router.refresh())[0],

            cancellable=False,

            phase_labels=self._labels(),

        )

        if not ok:

            self.ui.pause(self.t("Error", "Ошибка"), [str(out)], kind="error")

            return

        self.ui.pause(self.t("Complete", "Готово"), [f"{self.t('Slot', 'Слот')} {unused_lbl} -> /mnt/extra (+52.75 MB)"], kind="ok")


    def _choose_backup_image(self, router):

        if not self.backup_dir.is_dir():

            self.ui.pause(self.t("No Backups", "Нет бэкапов"), [str(self.backup_dir)], kind="warn")

            return None


        art_hash = router.info.get("hashes", {}).get("art.bin", "")


        def scan_backups():

            found = []

            for d in sorted(self.backup_dir.iterdir(), reverse=True):

                if not d.is_dir():

                    continue

                for slot_file in ("slot-a.bin", "slot-b.bin"):

                    p = d / slot_file

                    if not p.is_file():

                        continue

                    kind = engine.slot_contents(p)

                    if kind not in ("stock", "OpenWrt"):

                        continue

                    same_dev = False

                    bj = d / "backup.json"

                    if bj.is_file():

                        try:

                            meta = json.loads(bj.read_text(encoding="utf-8"))

                            same_dev = bool(art_hash and meta.get("hashes", {}).get("art.bin") == art_hash)

                        except Exception:

                            pass

                    ver = firmware.slot_version(p, kind) if kind == "stock" else "OpenWrt"

                    found.append((d.name, slot_file, p, kind, ver, same_dev))

            return found


        ok, items = self.ui.run_task(self.t("Scanning Backups", "Поиск бэкапов"), scan_backups, cancellable=True, phase_labels=self._labels())

        if not ok or not items:

            self.ui.pause(self.t("No Backups Found", "Бэкапы не найдены"), [str(self.backup_dir)], kind="warn")

            return None


        opts = []

        for idx, (dname, sfile, p, kind, ver, same_dev) in enumerate(items[:12]):

            tag = "[ART OK]" if same_dev else "[other]"

            opts.append((str(idx), f"{tag} {dname}/{sfile} ({kind})", ver))

        choice = self.ui.menu(self.t("Select Backup", "Выбор бэкапа"), opts, back_label=self.t("Back", "Назад"))

        if choice is None:

            return None

        _, _, path, kind, _, _ = items[int(choice)]

        ok, digest = self.ui.run_task("SHA-256", lambda: engine.sha256(path), cancellable=True, phase_labels=self._labels())

        if not ok:

            return None

        return deployment.Image(kind if kind == "stock" else "ubi", path, path.stat().st_size, digest)


    def _scan_vendor_zips(self):

        def scan():

            self.trace.activity("scan")

            candidates = []

            seen = set()

            for folder in (engine.ROOT, Path.home() / "Downloads", Path.home() / "Documents"):

                if not folder.is_dir():

                    continue

                for p in sorted(folder.glob("MR47BE*.zip")):

                    rp = p.resolve()

                    if rp in seen:

                        continue

                    seen.add(rp)

                    try:

                        pkg = firmware.read_vendor_archive(rp)

                        candidates.append({

                            "package": pkg,

                            "path": rp,

                            "version": pkg.label,

                            "warning": "UART RISK" if pkg.risky else "",

                        })

                    except Exception:

                        continue

            return candidates


        ok, found = self.ui.run_task(self.t("Scanning ZIPs", "Поиск ZIP"), scan, cancellable=True, phase_labels=self._labels())

        return found if ok else []


    def _choose_vendor_zip(self):

        found = self._scan_vendor_zips()

        opts = []

        for idx, item in enumerate(found[:10]):

            tag = "[UART RISK]" if item.get("warning") else "[OK]"

            opts.append((f"z:{idx}", f"{tag} {item['path'].name}", item["version"]))

        opts.append(("__manual__", self.t("Manual path", "Указать путь"), ""))


        choice = self.ui.menu(self.t("Official Mercusys ZIP", "Официальный ZIP Mercusys"), opts, back_label=self.t("Back", "Назад"))

        if choice is None:

            return None

        if choice.startswith("z:"):

            return found[int(choice.split(":")[1])]

        raw = self.ui.ask_text("Mercusys ZIP", self.t("Path", "Путь"))

        if not raw:

            return None

        p = Path(raw.strip().strip('"'))

        if not p.is_file():

            self.ui.pause(self.t("Not Found", "Файл не найден"), [str(p)], kind="error")

            return None

        ok, pkg = self.ui.run_task(self.t("Validating ZIP", "Проверка ZIP"), lambda: firmware.read_vendor_archive(p), cancellable=True, phase_labels=self._labels())

        if not ok:

            self.ui.pause(self.t("Invalid ZIP", "Некорректный ZIP"), [str(pkg)], kind="error")

            return None

        return {"package": pkg, "path": p, "version": pkg.label, "warning": ("UART RISK" if pkg.risky else "")}
