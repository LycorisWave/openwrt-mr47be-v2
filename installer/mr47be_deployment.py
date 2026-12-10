from contextlib import contextmanager

from dataclasses import dataclass

from decimal import Decimal

import json

from pathlib import Path

import re

import tarfile

import tempfile


import mr47be_engine as engine

from mr47be_serial_install import SerialFiles

from mr47be_uboot_uart import BootloaderSerial


SLOT_BYTES = 0x34C0000

LAYOUT = ". /lib/functions.sh; . /lib/upgrade/mr47be.sh; "


def parse_slot_size(value):

    match = re.fullmatch(r"([0-9]{1,6}(?:[.,][0-9]{1,6})?)\s*(%|kb|kib|кб|киб)?", value.strip().casefold())

    if not match:

        raise ValueError("Invalid slot size.")

    amount = Decimal(match[1].replace(",", "."))

    size = int(amount * (SLOT_BYTES * 2) / 100) if match[2] == "%" else int(amount * 1024)

    if not 1024 <= size <= SLOT_BYTES * 2:

        raise ValueError("Slot size is outside the system NAND.")

    return size


@dataclass(frozen=True)

class Image:

    kind: str

    path: Path

    size: int

    digest: str = ""


def openwrt_image(path):

    if path.stat().st_size > 50331648 + 1048576:

        raise ValueError("The image exceeds the MR47BE v2 sysupgrade size limit.")

    with tarfile.open(path, "r:") as archive:

        profile = "sysupgrade-mercusys_mr47be-v2"

        kernel = archive.getmember(profile + "/kernel")

        root = archive.getmember(profile + "/root")

        control = archive.getmember(profile + "/CONTROL")

        if not (kernel.isfile() and root.isfile() and control.isfile() and control.size):

            raise ValueError("Invalid OpenWrt sysupgrade members.")

        with archive.extractfile(kernel) as fit, archive.extractfile(root) as fs:

            if fit.read(4) != b"\xd0\x0d\xfe\xed" or fs.read(4) != b"hsqs":

                raise ValueError("Expected a FIT kernel and a SquashFS root filesystem.")

        if not 0 < kernel.size <= 6242304 or not 0 < root.size or kernel.size + root.size > 50331648:

            raise ValueError("The image exceeds the limit checked by the MR47BE boot flow.")

    return Image("OpenWrt", path, kernel.size + root.size, engine.sha256(path))


def ubi_image(path):

    path = Path(path)

    size = path.stat().st_size

    if size < 4096 or size > SLOT_BYTES:

        raise ValueError("UBI image size is outside MR47BE v2 slot bounds.")

    with path.open("rb") as fh:

        if fh.read(4) != b"UBI#":

            raise ValueError("File does not start with UBI# magic.")

    return Image("ubi", path, size, engine.sha256(path))


def local_image(path):

    path = Path(path)

    try:

        return openwrt_image(path)

    except (tarfile.TarError, KeyError, ValueError):

        pass

    try:

        return ubi_image(path)

    except ValueError as error:

        raise ValueError("Select an OpenWrt MR47BE v2 sysupgrade (.bin), raw UBI (.ubi), or a verified factory backup.") from error


def boot_selection(session):

    output = session.read(LAYOUT + 'mr47be_check_layout && slot=$(mr47be_get_slot) && printf "MR47BE_SELECTION:%s\\n" "$slot"')

    match = re.search(r"(?m)^MR47BE_SELECTION:([01])\r?$", output)

    if not match:

        raise RuntimeError("The boot selection could not be verified.")

    return match[1]


class Plan:

    def __init__(self):

        self.sizes = {slot: SLOT_BYTES for slot in engine.SLOTS}

        self.images = {}

        self.erase = set()

        self.layout_reviewed = False

        self.layout_checked = False

        self.one_system = False


    def problems(self, current, running=None, recovery_slot=None):

        if self.one_system or any(size != SLOT_BYTES for size in self.sizes.values()):

            return ["layout"]

        if not self.layout_checked:

            return ["unchecked"]

        if not self.images and not self.erase:

            return ["empty"]

        if any(image.kind == "vendor" for image in self.images.values()):

            return ["vendor"]

        if any(image.size > self.sizes[slot] for slot, image in self.images.items()):

            return ["image-size"]

        erased = self.erase - self.images.keys()

        remaining = ({slot for slot, kind in current.items() if kind in ("OpenWrt", "stock")} | self.images.keys()) - erased

        if not remaining:

            return ["fallback"]

        if running is not None:

            if set(self.images) != ({"0", "1"} - {running}) or erased or any(image.kind != "OpenWrt" for image in self.images.values()):

                return ["uart"]

        if self.images:

            known = {slot for slot, kind in current.items() if kind in ("OpenWrt", "stock")}

            if not known and recovery_slot in self.images:

                return []

            if not known or (len(self.images) == 1 and not (known - self.images.keys())):

                return ["fallback"]

        return []


class Target:

    def __init__(self, console, session, args, folder, backend, record, running_slot=None):

        self.console, self.session, self.args = console, session, args

        self.folder, self.backend = folder, backend

        self.record, self.running_slot = record, running_slot

        self.commit_started = False


    def verify_current_layout(self):

        if boot_selection(self.session) != self.record["active"]:

            raise RuntimeError("The active slot changed. Inspect the router and build a new plan.")


    def set_active_slot(self, slot):

        if slot not in ("0", "1"):

            raise ValueError(f"Invalid slot: {slot}")

        self.verify_current_layout()

        self.session.read(LAYOUT + f"mr47be_check_layout && mr47be_set_slot {slot}")

        if boot_selection(self.session) != slot:

            raise RuntimeError(f"Failed to verify active slot {slot}.")

        self.record["active"] = slot

        self.commit_started = True


    def flash_raw_ubi(self, slot, ubi_path, activate=False):

        label, partition, part, _ = engine.SLOTS[slot]

        fallback = "1" if slot == "0" else "0"

        self.verify_current_layout()

        self.session.upload(ubi_path, "/tmp/mr47be-custom.ubi")

        self.console.activity(f"write:{label}", 300)

        self.commit_started = True

        self.session.read(

            LAYOUT + f"mr47be_check_layout && mr47be_set_slot {fallback} && "

            f". /lib/upgrade/nand.sh && nand_detach_ubi {part} && "

            f"ubiformat /dev/{partition} -y -f /tmp/mr47be-custom.ubi && rm -f /tmp/mr47be-custom.ubi && sync"

        )

        if activate:

            self.session.read(LAYOUT + f"mr47be_set_slot {slot}")

            self.record["active"] = slot


    @property

    def recovery_slot(self):

        if self.args.uart_only and self.running_slot is None:

            return "1" if self.record["active"] == "0" else "0"

        return None


    def digest(self, partition, session=None):

        raw = (session or self.session).read(f"sha256sum /dev/{partition}")

        match = re.search(r"(?m)^([a-f0-9]{64})[ \t]", raw)

        if not match:

            raise RuntimeError(f"Checksum missing for {partition}.")

        return match[1]


    def inspect_slot(self, partition, label):


        self.console.activity(f"nand-read:{label}", 300)

        output = self.session.read(

            f"(umask 077; f=$(mktemp) || exit 1; trap 'rm -f \"$f\"' EXIT; "

            f"dd if=/dev/{partition} of=\"$f\" bs=131072 2>/dev/null || exit 1; "

            "export LC_ALL=C; a=0; b=0; grep -aqF mercusys_mr47be-v2 \"$f\" && a=1; "

            "grep -aqF ipq5332-mixx \"$f\" && grep -aqF Linux-5. \"$f\" && b=1; "

            "printf 'MR47BE_TYPE:%s%s\\n' \"$a\" \"$b\")"

        )

        match = re.search(r"(?m)^MR47BE_TYPE:([01]{2})\s*$", output)

        return {"10": "OpenWrt", "01": "stock"}.get(match[1], "unrecognized") if match else "unrecognized"


    def enter_serial_ram(self):

        boot_output = self.console.wait_for_power_cycle(True)

        BootloaderSerial(self.console).boot(engine.ROOT / engine.INITRAMFS, boot_output)

        return SerialFiles(self.console)


    def reopen_ram(self, verified_slot, temp):

        if not self.args.uart_only:

            return engine.reopen_installer(self.console, LAYOUT, self.args, verified_slot, temp)

        session = self.enter_serial_ram()

        if boot_selection(session) != verified_slot:

            raise RuntimeError("The boot selection changed. The other slot was not touched.")

        stage = temp / "next-slot"

        stage.mkdir()

        return stage, session


    def apply(self, plan):

        self.verify_current_layout()

        if plan.problems(self.record["slots"], self.running_slot, self.recovery_slot):

            raise RuntimeError("The selected plan cannot be applied to this router.")


        for image in plan.images.values():

            if image.kind == "OpenWrt":

                if openwrt_image(image.path) != image:

                    raise RuntimeError("The selected OpenWrt image changed. Review the plan again.")

            elif image.kind == "stock":

                checked = engine.find_stock_backup(image.path.parent.parent, self.record["hashes"]["art.bin"], image.path.parent)

                if checked != image.path or engine.sha256(checked) != image.digest:

                    raise RuntimeError("The factory backup failed preflight verification.")

        if self.running_slot is not None:

            slot, image = next(iter(plan.images.items()))

            self.session.prepare_openwrt(image.path)

            self.commit_started = True

            self.session.flash_openwrt(slot, self.running_slot)

            return

        active = self.record["active"]

        erased = plan.erase - plan.images.keys()

        steps = sorted(plan.images, key=lambda item: (self.record["slots"][item] in ("OpenWrt", "stock"), item == active))

        session, temp = self.session, self.backend

        staged = None

        for image in dict.fromkeys(plan.images[slot] for slot in steps):

            if image.kind == "OpenWrt":

                session.upload(image.path, f"/tmp/{engine.UPGRADE}")

                print(session.read(f"sysupgrade -T /tmp/{engine.UPGRADE}"), flush=True)

                staged = image

        self.commit_started = True

        for index, slot in enumerate(steps):

            image = plan.images[slot]

            fallback = "1" if slot == "0" else "0"

            if index:

                temp, session = self.reopen_ram(steps[index - 1], temp)

                staged = None

            if image.kind == "stock":

                checked = engine.find_stock_backup(image.path.parent.parent, self.record["hashes"]["art.bin"], image.path.parent)

                if checked != image.path:

                    raise RuntimeError("The selected factory backup no longer matches the device.")

                session.read(LAYOUT + f"mr47be_check_layout && mr47be_set_slot {fallback}")

                engine.restore_and_boot_stock(self.console, session, LAYOUT, slot, image.path, temp)

            else:

                other = engine.SLOTS[fallback][1]

                digest = self.digest(other, session)

                if image != staged:

                    session.upload(image.path, f"/tmp/{engine.UPGRADE}")

                    print(session.read(f"sysupgrade -T /tmp/{engine.UPGRADE}"), flush=True)

                try:

                    if self.args.uart_only:

                        session.flash_openwrt(slot)

                        if self.digest(other, session) != digest:

                            raise RuntimeError(f"The checksum of slot {engine.SLOTS[fallback][0]} changed.")

                    else:

                        engine.install_openwrt(self.console, session, slot, fallback, digest)

                except engine.OpenWrtBootError as error:

                    if self.record["slots"][fallback] in ("OpenWrt", "stock") or (index and fallback == steps[index - 1]):

                        if self.args.uart_only:

                            self.enter_serial_ram()

                        else:

                            with engine.Tftp(self.args.server_ip, self.args.router_ip, trace=self.console.trace):

                                self.console.load_ram(self.args.server_ip, self.args.router_ip)

                            self.console.check_ram()

                        self.console.shell(LAYOUT + f"mr47be_check_layout && mr47be_set_slot {fallback}")

                        engine.reboot_slot(self.console, fallback)

                        raise RuntimeError(f"Installation stopped. The router booted slot {engine.SLOTS[fallback][0]}.") from error

                    raise

        if erased:

            if steps:

                temp, session = self.reopen_ram(steps[-1], temp)

            chosen = steps[-1] if steps else active

            if chosen in erased or (not steps and self.record["slots"][chosen] not in ("OpenWrt", "stock")):

                alternate = "1" if chosen == "0" else "0"

                if alternate in erased or self.record["slots"][alternate] not in ("OpenWrt", "stock"):

                    raise RuntimeError("There is no recognized boot slot to leave active.")

                chosen = alternate

                self.console.shell(LAYOUT + f"mr47be_check_layout && mr47be_set_slot {chosen}")

                engine.reboot_slot(self.console, chosen)

                temp, session = self.reopen_ram(chosen, temp)

            for slot in sorted(erased):

                label, partition, part, _ = engine.SLOTS[slot]

                self.console.activity(f"write:{label}", 300)

                session.read(LAYOUT + f"mr47be_check_layout && test \"$(mr47be_get_slot)\" = {chosen} && "

                             f". /lib/upgrade/nand.sh && nand_detach_ubi {part} && ubiformat /dev/{partition} -y && sync")

            engine.reboot_slot(self.console, chosen)


def capture_slots(target, save):

    folder = target.folder

    session = target.session

    serial = target.args.uart_only

    if save and not serial:

        target.record["hashes"] = engine.backup(session, folder)

        for slot, fields in engine.SLOTS.items():

            target.record["slots"][slot] = engine.slot_contents(folder / fields[3])

    else:

        if save:

            for partition, (name, size) in engine.PARTITIONS.items():

                path = folder / f"{name}.bin"

                partial = path.with_suffix(".partial")

                expected = target.digest(partition)

                session.download(f"/dev/{partition}", partial, size, f"backup:{name}")

                if engine.sha256(partial) != expected:

                    raise RuntimeError(f"Backup verification failed for {partition}.")

                partial.rename(path)

                target.record["hashes"][path.name] = expected

            for slot, fields in engine.SLOTS.items():

                target.record["slots"][slot] = engine.slot_contents(folder / fields[3])

            (folder / "sha256sums").write_text("".join(f"{digest}  {name}\n" for name, digest in target.record["hashes"].items()), encoding="ascii")

        else:

            target.record["hashes"]["art.bin"] = target.digest("mtd10")

            for slot, fields in engine.SLOTS.items():

                target.record["slots"][slot] = target.inspect_slot(fields[1], fields[0])

    if save:

        (folder / "backup.json").write_text(json.dumps(target.record, indent=2) + "\n", encoding="utf-8")


@contextmanager

def prepared_target(args, save, trace):

    engine.check_images(False)

    serial, _ = engine.serial_support()

    port = serial.Serial(baudrate=115200, timeout=0.035, write_timeout=3)

    port.port, port.dtr, port.rts = args.port, False, False

    with tempfile.TemporaryDirectory(prefix="mr47be-session-") as temporary, port:

        backend = Path(temporary)

        console = engine.Console(port, trace.technical, trace)

        running_slot = None

        if args.uart_only:

            boot_output = console.wait_for_power_cycle(args.uart_bootstrap)

            if args.uart_bootstrap:

                BootloaderSerial(console).boot(engine.ROOT / engine.INITRAMFS, boot_output)

                session = SerialFiles(console)

            else:

                session = SerialFiles(console)

                marker = session.read("for arg in $(cat /proc/cmdline); do case \"$arg\" in ubi.mtd=rootfs|ubi.mtd=rootfs_1) "

                                      "printf 'MR47BE_RUNNING:%s\\n' \"${arg#ubi.mtd=}\" ;; esac; done")

                match = re.search(r"(?m)^MR47BE_RUNNING:(rootfs(?:_1)?)\s*$", marker)

                if not match:

                    raise RuntimeError("UART update requires running OpenWrt from a recognized NAND slot.")

                running_slot = "1" if match[1] == "rootfs_1" else "0"

        else:

            with engine.Tftp(args.server_ip, args.router_ip, trace=trace):

                console.wait_for_power_cycle(True)

                console.load_ram(args.server_ip, args.router_ip, at_prompt=True)

            console.check_ram()

            session = engine.Ssh(args.router_ip, backend, console, args.router_ip)

        active = boot_selection(session)

        if running_slot is not None and active != running_slot:

            raise RuntimeError("Boot selection or NAND layout could not be verified.")

        args.backup_dir.mkdir(parents=True, exist_ok=True)

        folder = Path(tempfile.mkdtemp(prefix="MR47BE-v2-", dir=args.backup_dir)) if save else backend

        record = {"active": active, "slots": {}, "hashes": {}}

        target = Target(console, session, args, folder, backend, record, running_slot)

        try:

            capture_slots(target, save)

            if running_slot is not None and record["slots"][running_slot] != "OpenWrt":

                raise RuntimeError("The running UART-only fallback slot could not be identified as OpenWrt.")

            yield target

        finally:

            if running_slot is None and not target.commit_started:

                if not args.uart_only:

                    try:

                        console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys", 4)

                    except (RuntimeError, OSError):

                        pass

                if record["slots"].get(active) in ("OpenWrt", "stock"):

                    engine.reboot_slot(console, active)
