#!/usr/bin/env python3
import argparse

from contextlib import nullcontext

import hashlib

import ipaddress

import json

from pathlib import Path

import re

import shutil

import socket

import struct

import subprocess

import sys

import tempfile

import threading

import time


ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent

INITRAMFS = "mr47be-initramfs.itb"

UPGRADE = "mr47be-sysupgrade.bin"

UBOOT = rb"IPQ5332# *$"

SHELL = rb"^root@OpenWrt:[^\r\n]*# *$"

BOOTLOADER_START = rb"(?:\A|[\r\n]+)(?:U-Boot [0-9]+\.[0-9]+|Hit any key to stop autoboot)"

BOOTLOADER_PROMPT = rb"(?:\A|[\r\n]+)IPQ5332# *(?=\r|\n|\Z)"

NAND_BOOT_START = rb"(?:\A|[\r\n]+)(?:Starting kernel \.\.\.|\[ *0\.0+\] (?:Booting Linux|Linux version))"

PEB_SIZE = 0x20000

SLOTS = {

    "0": ("A", "mtd12", "rootfs", "slot-a.bin"),

    "1": ("B", "mtd13", "rootfs_1", "slot-b.bin"),

}

ACTIONS = {

    "preview": "Preview device, slots, backups and image validation",

    "install-a": "Clean-install OpenWrt to slot A",

    "install-b": "Clean-install OpenWrt to slot B",

    "clean": "Replace both system slots with OpenWrt",

    "stock": "Return to stock",

    "update": "Update an installed OpenWrt slot via UART",

    "stock-a": "Restore factory backup to slot A",

    "stock-b": "Restore factory backup to slot B",

    "stock-both": "Return both system slots to stock",

    "boot-a": "Boot the firmware already installed in slot A",

    "boot-b": "Boot the firmware already installed in slot B",

}

STOCK_ACTIONS = ("stock", "stock-a", "stock-b", "stock-both")

BOOT_ACTIONS = {"boot-a": "0", "boot-b": "1"}


class WriteCancelled(RuntimeError):

    pass


class ConsoleCommandError(RuntimeError):

    def __init__(self, status, log_name):

        super().__init__(f"Router command returned status {status}. See {log_name}.")

        self.status = status


class ConsoleUnavailable(RuntimeError):

    pass


class PowerCycleError(RuntimeError):

    def __init__(self, reason):

        self.reason = reason

        super().__init__(f"UART power-cycle detection: {reason}.")


class RamInstallerNotReady(RuntimeError):

    def __init__(self, reason, log_name, slot=None):

        self.reason, self.slot = reason, slot

        detail = f"The router is running from flash slot {slot}. " if slot else ""

        super().__init__(f"{detail}The RAM installer was not verified. Start it from the restart option. See {log_name}.")


PARTITIONS = {

    "mtd8": ("appsblenv", 0x80000),

    "mtd10": ("art", 0x200000),

    "mtd12": ("slot-a", 0x34C0000),

    "mtd13": ("slot-b", 0x34C0000),

    "mtd14": ("tp-data", 0xA00000),

}


def sha256(path):

    digest = hashlib.sha256()

    with path.open("rb") as stream:

        for data in iter(lambda: stream.read(1024 * 1024), b""):

            digest.update(data)

    return digest.hexdigest()


def check_images(stock):

    checksums = json.loads((ROOT / "images.json").read_text(encoding="utf-8"))

    for name in (INITRAMFS,) if stock else (INITRAMFS, UPGRADE):

        if sha256(ROOT / name) != checksums[name]:

            raise RuntimeError(f"SHA-256 mismatch: {name}")


def ssh_tool(name):

    filename = name + (".exe" if sys.platform == "win32" else "")

    bundled = ROOT / "tools" / filename

    return str(bundled) if bundled.is_file() else shutil.which(name)


def ubi_blocks(path):

    with path.open("rb") as stream:

        for block in iter(lambda: stream.read(PEB_SIZE), b""):

            if len(block) != PEB_SIZE:

                raise RuntimeError("The NAND backup ends in an incomplete eraseblock.")

            if block[:4] != b"UBI#":

                continue

            vid, data = struct.unpack_from(">II", block, 16)

            if (vid, data) != (2048, 4096):

                raise RuntimeError("Unexpected UBI geometry in the NAND backup.")

            if block[vid:vid + 4] == b"UBI!":

                volume, index = struct.unpack_from(">II", block, vid + 8)

                sequence = struct.unpack_from(">Q", block, vid + 40)[0]

                yield block, volume, index, sequence

            elif block[vid:] == b"\xff" * (PEB_SIZE - vid):

                yield block, None, None, 0

            else:

                raise RuntimeError("Invalid UBI volume header in the NAND backup.")


def slot_contents(path):

    fit = stock_kernel = stock_board = openwrt_board = False

    for block, volume, index, _ in ubi_blocks(path):

        if volume != 0:

            continue

        if index == 0 and block[4096:4100] == b"\xd0\x0d\xfe\xed":

            fit = True

        stock_kernel |= b"Linux-5." in block

        stock_board |= b"ipq5332-mixx" in block

        openwrt_board |= b"mercusys_mr47be-v2" in block

    if fit and stock_kernel and stock_board:

        return "stock"

    if fit and openwrt_board:

        return "OpenWrt"

    return "unrecognized"


def stock_volume_hashes(path, compact):

    volumes = {0: {}, 1: {}}

    with compact.open("xb") as output:

        for block, volume, index, sequence in ubi_blocks(path):

            if volume is None:

                continue

            output.write(block)

            if volume in volumes and volumes[volume].get(index, (-1, b""))[0] < sequence:

                volumes[volume][index] = sequence, block[4096:]


    def payload(volume):

        blocks = volumes[volume]

        if not blocks or set(blocks) != set(range(len(blocks))):

            raise RuntimeError("Stock backup is missing UBI logical eraseblocks.")

        return b"".join(blocks[index][1] for index in range(len(blocks)))


    kernel, root = payload(0), payload(1)

    if kernel[:4] != b"\xd0\x0d\xfe\xed" or root[:4] != b"hsqs":

        raise RuntimeError("Stock backup does not have the expected FIT and SquashFS.")

    lengths = [struct.unpack_from(">I", kernel, 4)[0], struct.unpack_from("<Q", root, 40)[0]]

    for size, data in zip(lengths, (kernel, root)):

        if not 0 < size <= len(data):

            raise RuntimeError("Stock backup has an invalid image length.")

    return [(size, hashlib.sha256(data[:size]).hexdigest()) for size, data in zip(lengths, (kernel, root))]


class Tftp:


    def __init__(self, server_ip, router_ip, listen_port=69, trace=None):

        self.server_ip, self.router_ip = server_ip, router_ip

        self.trace = trace

        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:

            self.socket.bind(("", listen_port))

        except OSError:

            try:

                self.socket.bind((server_ip, listen_port))

            except OSError:

                self.socket.close()

                raise

        self.socket.settimeout(0.5)

        self.done = threading.Event()

        self.thread = threading.Thread(target=self.listen, daemon=True)


    def __enter__(self):

        self.thread.start()

        return self


    def __exit__(self, *exc):

        self.done.set()

        self.thread.join(3)

        self.socket.close()


    def listen(self):

        request = b"\x00\x01" + INITRAMFS.encode() + b"\x00octet\x00"

        while not self.done.is_set():

            try:

                data, peer = self.socket.recvfrom(1024)

            except socket.timeout:

                continue

            if peer[0] == self.router_ip and data.lower().startswith(request):

                if self.trace:

                    self.trace.output.write(f"\n[TFTP] RRQ from {peer[0]}:{peer[1]}\n")

                self.transfer(peer)


    def transfer(self, peer):

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as transfer, (ROOT / INITRAMFS).open("rb") as image:

            transfer.bind(("", 0))

            block = 1

            accepted = 0

            while not self.done.is_set():

                payload = image.read(512)

                packet = struct.pack("!HH", 3, block) + payload

                ack = struct.pack("!HH", 4, block)

                acknowledged = False

                for _ in range(5):

                    transfer.sendto(packet, peer)

                    deadline = time.monotonic() + 1.5

                    while (remaining := deadline - time.monotonic()) > 0 and not self.done.is_set():

                        transfer.settimeout(remaining)

                        try:

                            reply, sender = transfer.recvfrom(1024)

                        except socket.timeout:

                            break

                        if sender == peer and reply == ack:

                            acknowledged = True

                            break

                    if acknowledged:

                        break

                else:

                    return

                accepted += len(payload)

                if self.trace:

                    self.trace.advance("ram-transfer", accepted)

                if len(payload) < 512:

                    return

                block = (block + 1) & 0xFFFF


class Console:

    def __init__(self, port, log, trace=None):

        self.port = port

        self.log = log

        self.pending = bytearray()

        self.trace = trace

        self.log_name = "operation.log" if trace else "uart.log"


    def activity(self, phase, limit=None, total=0, file=None):

        if self.trace:

            self.trace.activity(phase, limit, total, file)


    def send(self, command):

        self.port.write(command.encode("ascii") + b"\n")


    def collect(self, log_output=True):

        chunk = self.port.read(self.port.in_waiting or 1)

        if chunk:

            if log_output:

                self.log.write(chunk)

            self.pending.extend(chunk)

            if len(self.pending) > 1024 * 1024:

                del self.pending[:-65536]


    def wait(self, pattern, seconds, spaces=False, log_output=True):

        end = time.monotonic() + seconds

        data = self.pending

        last_key = 0

        boot_prompt_probe = None

        while time.monotonic() < end:

            if self.trace and hasattr(self.trace, "check_cancelled"):

                self.trace.check_cancelled()

            found = re.search(pattern, data, flags=re.MULTILINE)

            if found:

                consumed = bytes(data[:found.end()])

                del data[:found.end()]

                return consumed

            now = time.monotonic()

            if spaces and now - last_key >= 0.045:

                self.port.write(b" ")

                last_key = now

            if spaces and boot_prompt_probe is None and b"Hit any key to stop autoboot" in data:

                boot_prompt_probe = now + 3

            if boot_prompt_probe and now >= boot_prompt_probe:

                self.port.write(b"\x15 \n")

                boot_prompt_probe = 0

            self.collect(log_output)

        raise TimeoutError(f"Expected console output did not arrive. See {self.log_name}.")


    def shell(self, command, seconds=15, log_output=True):

        self.port.reset_input_buffer()

        self.pending.clear()

        self.send(command + "; r=$?; printf '\\nMR47BE_RESULT:%s\\n' \"$r\"")

        output = self.wait(rb"(?m)^MR47BE_RESULT:(\d+)\r?$", seconds, log_output=log_output)

        status = re.search(rb"(?m)^MR47BE_RESULT:(\d+)\r?$", output)

        code = int(status[1])

        if code:

            raise ConsoleCommandError(code, self.log_name)

        return output[:status.start()].decode("utf-8", errors="replace")


    def enter_uboot(self):

        self.activity("reboot", 180)

        self.port.write(b"\x15 \n")

        try:

            output = self.wait(UBOOT + rb"|" + SHELL, 2)

        except TimeoutError:

            print("Switch the router off for five seconds and reconnect power. Leave Reset alone.", flush=True)

        else:

            if re.search(UBOOT, output, flags=re.MULTILINE):

                return

            self.send("reboot -f")

        self.wait(rb"IPQ5332#", 180, spaces=True)


    def wait_for_power_cycle(self, stop_at_uboot):

        self.pending.clear()

        self.port.reset_input_buffer()

        self.activity("manual-power", 300)

        if self.trace:

            self.trace.output.write("\n[UART] Listening for a fresh power cycle.\n")

        return self.wait_for_boot_start(stop_at_uboot, 300)


    def reboot_into_uboot(self):

        self.pending.clear()

        self.port.reset_input_buffer()

        self.activity("soft-reboot", 90)

        if self.trace:

            self.trace.output.write("\n[UART] Sending reboot -f to the running OpenWrt shell.\n")

        self.send("reboot -f")

        return self.wait_for_boot_start(True, 90)


    def wait_for_boot_start(self, stop_at_uboot, seconds):

        try:


            first = self.wait(BOOTLOADER_START + rb"|" + BOOTLOADER_PROMPT + rb"|" + NAND_BOOT_START, seconds)

        except TimeoutError as error:

            raise PowerCycleError("unrecognized" if self.pending else "silent") from error

        if stop_at_uboot:

            if re.search(BOOTLOADER_PROMPT, first):

                return first

            if re.search(NAND_BOOT_START, first):

                raise PowerCycleError("missed")

            self.activity("uboot-prompt", 25)

            try:

                status = self.wait(BOOTLOADER_PROMPT + rb"|" + NAND_BOOT_START, 25, spaces=True)

            except TimeoutError as error:

                raise PowerCycleError("no-prompt") from error

            if re.search(NAND_BOOT_START, status):

                raise PowerCycleError("missed")

            return first + status

        else:

            if re.search(BOOTLOADER_PROMPT, first):

                raise PowerCycleError("stopped")

            self.activity("nand-boot", 180)

            try:

                self.wait(rb"procd: - init -", 180)

            except TimeoutError as error:

                raise PowerCycleError("no-openwrt") from error

            self.activate_shell()


    def load_ram(self, server_ip, router_ip, at_prompt=False):

        if not at_prompt:

            self.enter_uboot()

        self.port.write(b"\x15")

        self.send(f"setenv ipaddr {router_ip}; setenv serverip {server_ip}")

        self.wait(UBOOT, 8)

        for attempt in range(3):

            self.activity("ram-transfer", 100, (ROOT / INITRAMFS).stat().st_size)

            self.send(f"tftpboot 0x46000000 {INITRAMFS}")

            output = self.wait(rb"(?ms)tftpboot 0x46000000[^\n]*\n.*?IPQ5332# *$", 100)

            count = re.search(rb"Bytes transferred\s*=\s*(\d+)", output)

            if count and int(count[1]) == (ROOT / INITRAMFS).stat().st_size:

                break

            print(f"TFTP attempt {attempt + 1} failed. Check the Ethernet link.", flush=True)

            time.sleep(3)

        else:

            raise RuntimeError("The complete initramfs did not arrive. The router is still in U-Boot.")

        self.send("bootm 0x46000000")

        self.activity("ram-boot", 150)

        self.wait(rb"procd: - init -", 150)

        time.sleep(12)

        self.activate_shell()


    def activate_shell(self):

        for _ in range(5):

            self.send("")

            try:

                self.wait(SHELL, 6)

            except TimeoutError:

                continue

            break

        else:

            raise ConsoleUnavailable(f"The OpenWrt console did not open. See {self.log_name}.")


    def check_ram(self):

        try:

            self.shell("grep -q '^tmpfs / tmpfs ' /proc/mounts")

        except ConsoleCommandError as error:

            if error.status != 1:

                raise

            slot = None

            try:

                output = self.shell(

                    "awk '$2==\"/\" {print \"MR47BE_ROOT:\", $3}' /proc/mounts; "

                    "for arg in $(cat /proc/cmdline); do case \"$arg\" in ubi.mtd=rootfs|ubi.mtd=rootfs_1) "

                    "printf 'MR47BE_BOOT:%s\\n' \"${arg#ubi.mtd=}\" ;; esac; done"

                )

                partition = re.search(r"(?m)^MR47BE_BOOT:(rootfs(?:_1)?)\s*$", output)

                if partition and re.search(r"(?m)^MR47BE_ROOT:\s+(?:overlay|squashfs|ubifs)\s*$", output):

                    slot = "B" if partition[1] == "rootfs_1" else "A"

            except (TimeoutError, ConsoleCommandError):

                pass

            raise RamInstallerNotReady("root", self.log_name, slot) from error

        try:

            self.shell(". /lib/upgrade/mr47be.sh && type mr47be_target_slot >/dev/null && type mr47be_write_slot >/dev/null")

        except ConsoleCommandError as error:

            raise RamInstallerNotReady("image", self.log_name) from error


class Ssh:

    def __init__(self, host, temp, console, router_ip):

        self.host = host

        self.trace = console.trace

        self.diagnostic = self.trace.technical if self.trace else None

        self.key = temp / "identity"

        self.known = temp / "known_hosts"

        subprocess.run([ssh_tool("ssh-keygen"), "-q", "-t", "ed25519", "-N", "", "-C", "mr47be-installer", "-f", str(self.key)],

                       stdout=self.diagnostic, stderr=self.diagnostic, check=True)

        public = self.key.with_suffix(".pub").read_text(encoding="ascii").strip()

        console.shell("uci set dhcp.lan.ignore=1 && uci commit dhcp && /etc/init.d/dnsmasq restart")

        console.shell(f"ip -4 addr flush dev br-lan scope global && ip -4 addr add {router_ip}/24 dev br-lan")

        console.shell("mkdir -p /etc/dropbear && chmod 700 /etc/dropbear")

        console.shell(f"umask 077; printf '%s\\n' 'no-port-forwarding,no-agent-forwarding,no-pty {public}' >> /etc/dropbear/authorized_keys")

        output = console.shell("dropbearkey -y -f /etc/dropbear/dropbear_ed25519_host_key | grep '^ssh-ed25519 '")

        match = re.search(r"(?m)^ssh-ed25519 [0-9A-Za-z+/=]+", output)

        if not match:

            raise RuntimeError("Could not verify the OpenWrt SSH host key over UART.")

        self.known.write_text(f"{host} {match[0]}\n", encoding="ascii")

        client_config = temp / "ssh_config"

        client_config.touch()

        self.options = [

            "-F", str(client_config), "-i", str(self.key), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",

            "-o", "StrictHostKeyChecking=yes", "-o", f"UserKnownHostsFile={self.known}",

            "-o", "ConnectTimeout=5",

        ]

        for _ in range(8):

            result = subprocess.run(self.command("true"), capture_output=True)

            if self.diagnostic:

                self.diagnostic.write(result.stdout + result.stderr)

            if result.returncode == 0:

                return

            time.sleep(2)

        raise RuntimeError("The RAM image booted, but the verified SSH session could not be opened.")


    def command(self, remote):

        return [ssh_tool("ssh"), *self.options, f"root@{self.host}", remote]


    def read(self, remote):

        if not self.trace:

            return subprocess.check_output(self.command(remote), text=True, timeout=300).strip()

        self.diagnostic.write(f"\n[SSH] {remote}\n".encode())

        result = subprocess.run(self.command(remote), stdout=subprocess.PIPE, stderr=self.diagnostic, timeout=300)

        self.diagnostic.write(result.stdout)

        result.check_returncode()

        return result.stdout.decode("utf-8", errors="replace").strip()


    def copy_upgrade(self):

        self.upload(ROOT / UPGRADE, f"/tmp/{UPGRADE}")


    def upload(self, path, remote):

        if self.trace:

            self.trace.activity("upload", 180)

            self.diagnostic.write(f"\n[SCP] {path.name} ({path.stat().st_size} bytes) → {remote}\n".encode())

        subprocess.run([ssh_tool("scp"), "-S", ssh_tool("ssh"), "-O", *self.options, str(path), f"root@{self.host}:{remote}"],

                       stdout=self.diagnostic, stderr=self.diagnostic, check=True, timeout=180)

        if self.read(f"sha256sum {remote}").split()[0] != sha256(path):

            raise RuntimeError("Uploaded data does not match the local file.")


    def preserve_config(self, slot):

        _, partition, part, _ = SLOTS[slot]

        self.read(

            "set -e; . /lib/functions.sh; . /lib/upgrade/nand.sh; "

            f"part={part}; num={partition[3:]}; "

            "work=$(mktemp -d /tmp/mr47be-preserve.XXXXXX); "

            "trap 'umount \"$work\" 2>/dev/null || true; ubidetach -m \"$num\" 2>/dev/null || true; rmdir \"$work\"' EXIT; "

            "ubiattach -m \"$num\" >/dev/null; ubi=$(nand_find_ubi \"$part\"); "

            "vol=$(nand_find_volume \"$ubi\" rootfs_data); test -n \"$vol\"; "

            "mount -t ubifs -o ro \"/dev/$vol\" \"$work\"; "

            "test -d \"$work/upper/etc/config\"; "

            "tar -czf /tmp/mr47be-firstboot.tgz -C \"$work/upper\" etc/config"

        )


def backup(session, folder):

    hashes = {}

    for partition, (name, size) in PARTITIONS.items():

        path = folder / f"{name}.bin"

        partial = path.with_suffix(".partial")

        staged = f"/tmp/mr47be-{partition}.bin"

        try:

            if session.trace:

                session.trace.activity(f"nand-read:{name}", 300)

            expected = session.read(

                f"umask 077; dd if=/dev/{partition} of={staged} bs=131072 2>/dev/null && sha256sum {staged}"

            ).split()[0]

            if session.trace:

                session.trace.activity(f"backup:{name}", 120, total=size, file=partial)

            with partial.open("xb") as stream:

                subprocess.run(session.command(f"cat {staged}"), stdout=stream, stderr=session.diagnostic, check=True, timeout=120)

        finally:

            session.read(f"rm -f {staged}")

        if partial.stat().st_size != size or sha256(partial) != expected:

            raise RuntimeError(f"Backup verification failed for {partition}.")

        partial.rename(path)

        hashes[path.name] = expected

        print(f"Verified backup: {name}", flush=True)

    (folder / "sha256sums").write_text("".join(f"{digest}  {name}\n" for name, digest in hashes.items()), encoding="ascii")

    return hashes


def boot_stock(console, prefix, slot, stock_hash=None):

    _, partition, part, _ = SLOTS[slot]

    if stock_hash:

        output = console.shell(f"sha256sum /dev/{partition}", 300)

        if not re.search(r"(?m)^" + stock_hash + rf"\s+/dev/{partition}", output):

            raise RuntimeError("The stock slot no longer matches the verified backup.")

    console.shell(prefix + f"mr47be_check_layout && mr47be_set_slot {slot}")

    reboot_slot(console, slot)


def wait_for_boot(console, slot, seconds=240):

    part = SLOTS[slot][2]

    console.activity("nand-boot", seconds)

    console.wait(rb"Kernel command line:[^\r\n]*\bubi\.mtd=" + part.encode() + rb"(?:\s|$)", seconds)


def reboot_slot(console, slot):

    console.send("reboot -f")

    wait_for_boot(console, slot)


def boot_existing_slot(console, prefix, record, target, confirm, auto_confirm=False):

    label = SLOTS[target][0]

    current = record["active"]

    kind = record["slots"][target]

    if kind not in ("OpenWrt", "stock"):

        raise RuntimeError(f"Slot {label} has no recognized firmware. Boot selection was not changed.")

    print(f"Boot slot {label}: {kind}. Neither system partition will be overwritten.", flush=True)

    token = f"BOOT {label}"

    if not auto_confirm and confirm(f"Type {token} to proceed: ").strip() != token:

        console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys")

        print("Boot selection was not changed. The RAM installer is still running.", flush=True)

        return {"active": current, "changed": {}, "ram_ready": True}

    if target != current:

        console.shell(prefix + f"mr47be_check_layout && mr47be_set_slot {target} && test \"$(mr47be_get_slot)\" = {target}")

    reboot_slot(console, target)

    print(f"Verified kernel boot from installed slot {label}.", flush=True)

    return {"active": target, "changed": {}}


def find_stock_backup(base, art_hash, selected=None):

    folders = [selected] if selected else sorted(

        base.glob("MR47BE-v2-*"), key=lambda item: item.stat().st_mtime, reverse=True

    )

    for folder in folders:

        record = folder / "backup.json"

        if not record.is_file():

            continue

        try:

            data = json.loads(record.read_text(encoding="utf-8"))

        except (OSError, ValueError):

            continue

        if data.get("hashes", {}).get("art.bin") != art_hash:

            continue

        for slot in ("1", "0"):

            path = folder / SLOTS[slot][3]

            if slot == "1" and not path.is_file():

                path = folder / "slot-b-stock.bin"

            expected = data["hashes"].get(path.name)

            if expected and data.get("slots", {}).get(slot) == "stock" and path.is_file() and sha256(path) == expected:

                return path

    if selected:

        raise RuntimeError(f"No matching verified stock backup in {selected}.")

    raise RuntimeError("No matching verified stock backup. Select its parent folder with --backup-dir.")


def restore_stock(session, path, temp, slot):

    _, partition, part, _ = SLOTS[slot]

    compact = temp / "stock.ubi"

    hashes = stock_volume_hashes(path, compact)

    session.upload(compact, "/tmp/mr47be-stock.ubi")


    setup = (

        "set -e; set -o pipefail; . /lib/functions.sh; . /lib/upgrade/nand.sh; . /lib/upgrade/mr47be.sh; "

        f"mr47be_check_layout; nand_detach_ubi {part}; ubiformat /dev/{partition} -y -f /tmp/mr47be-stock.ubi; "

        f"ubiattach -m {partition[3:]}; ubi=$(nand_find_ubi {part}); test -n \"$ubi\"; "

    )

    for (size, digest), volume in zip(hashes, ("kernel", "ubi_rootfs")):

        setup += (

            f"vol=$(nand_find_volume \"$ubi\" {volume}); test -n \"$vol\"; "

            f"head -c {size} \"/dev/$vol\" | sha256sum | grep -q '^{digest} '; "

        )

    if session.trace:

        session.trace.activity(f"write:{SLOTS[slot][0]}", 300)

    session.read(setup + f"nand_detach_ubi {part}; sync")


def options():

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("--port", help="Specify COM3 or /dev/ttyUSB0 to skip UART selection.")

    parser.add_argument("--server-ip", help="IPv4 address of the PC's Ethernet interface.")

    parser.add_argument("--router-ip", help="Temporary router IP, on the same /24 as the PC.")

    parser.add_argument("--backup-dir", default=str(ROOT / "backups"), type=Path)

    parser.add_argument("--action", choices=ACTIONS, help="Skip the interactive action menu.")

    parser.add_argument("--stock-backup", type=Path, help="Select a verified backup folder for stock-a, stock-b or stock-both.")

    parser.add_argument("--check", action="store_true", help="Verify images and make backups without writing to NAND.")

    parser.add_argument("--reuse-ram", action="store_true", help="Use an already running MR47BE installer initramfs.")

    parser.add_argument("--stock", action="store_true", help="Boot an existing stock slot or restore stock to B.")

    parser.add_argument("--yes", action="store_true", help="Authorize the selected NAND operation without a prompt.")

    args = parser.parse_args()

    if args.check:

        args.action = "preview"

    if args.stock:

        args.action = "stock"

    if args.stock_backup and args.action not in ("stock-a", "stock-b", "stock-both"):

        parser.error("--stock-backup requires --action stock-a, stock-b or stock-both.")

    if not args.router_ip:

        if args.yes or not sys.stdin.isatty():

            parser.error("Provide --router-ip for the RAM installer.")

        args.router_ip = input("Temporary IPv4 for the RAM installer: ").strip()

    validate_options(args, parser.error)

    return args


def validate_options(args, error):

    try:

        router = ipaddress.IPv4Address(args.router_ip)

    except ValueError:

        error("Provide a valid temporary IPv4 address for the RAM installer.")

    if not args.server_ip:

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:

            route.connect((args.router_ip, 69))

            args.server_ip = route.getsockname()[0]

    pc = ipaddress.IPv4Address(args.server_ip)

    if pc == router or pc not in ipaddress.IPv4Network(f"{router}/24", strict=False):

        error("Use --server-ip and --router-ip on the same /24 Ethernet subnet.")

    for binary in ("ssh", "ssh-keygen", "scp"):

        if not ssh_tool(binary):

            error(f"Install the OpenSSH client: {binary} is missing.")


def menu(items, prompt, default=None):

    for index, (_, label) in enumerate(items, start=1):

        print(f"  {index}. {label}", flush=True)

    while True:

        answer = input(prompt).strip()

        if not answer and default is not None:

            return items[default][0]

        if answer.isascii() and answer.isdecimal() and 1 <= int(answer) <= len(items):

            return items[int(answer) - 1][0]

        print("Enter one of the numbers above.", flush=True)


def target_for(action, active, slots):

    if action in ("install-a", "install-b", "clean"):

        return {"install-a": "0", "install-b": "1", "clean": "both"}[action]

    if action == "update":

        for slot in (active, str(1 - int(active))):

            if slots[slot] == "OpenWrt":

                return slot

        raise RuntimeError("No OpenWrt slot was detected. Select a clean installation.")

    return None


def return_to_stock(console, session, prefix, onboard, record, backup_dir, temp):

    for slot in ("1", "0"):

        if slot in onboard and record["slots"][slot] == "stock":

            boot_stock(console, prefix, slot, record["hashes"][SLOTS[slot][3]])

            print(f"Verified stock kernel boot from slot {SLOTS[slot][0]}.", flush=True)

            return

    image = find_stock_backup(backup_dir, record["hashes"]["art.bin"])

    restore_and_boot_stock(console, session, prefix, "1", image, temp)


def restore_and_boot_stock(console, session, prefix, slot, image, temp):

    label = SLOTS[slot][0]

    print(f"Restoring verified stock backup {image} to slot {label}.", flush=True)

    restore_stock(session, image, temp, slot)

    boot_stock(console, prefix, slot)

    print(f"Verified stock kernel boot from restored slot {label}.", flush=True)


def stock_plan(action, active, slots, replace=False):

    if action in ("stock-a", "stock-b"):

        return [("0" if action == "stock-a" else "1", True)]

    other = "1" if active == "0" else "0"

    if replace:

        return [(other, True), (active, True)]

    if slots[active] == "stock":

        return [(active, False)] + ([(other, True)] if slots[other] != "stock" else [])

    return [(other, slots[other] != "stock"), (active, True)]


def apply_stock_plan(plan, console, session, prefix, args, image, record, temp):

    changed = {}

    for index, (slot, write) in enumerate(plan):

        if index:

            verified_slot = plan[index - 1][0]

            temp, session = reopen_installer(console, prefix, args, verified_slot, temp)

        if write:

            restore_and_boot_stock(console, session, prefix, slot, image, temp)

            changed[slot] = {"kind": "stock", "source": image}

        else:

            boot_stock(console, prefix, slot, record["hashes"][SLOTS[slot][3]])

            print(f"Verified stock kernel boot from slot {SLOTS[slot][0]}.", flush=True)

    return {"active": plan[-1][0], "changed": changed}


def reopen_installer(console, prefix, args, verified_slot, temp):

    print(f"Slot {SLOTS[verified_slot][0]} booted. Reloading the RAM installer before changing the other slot.", flush=True)

    with Tftp(args.server_ip, args.router_ip, trace=console.trace):

        console.load_ram(args.server_ip, args.router_ip)

    console.check_ram()

    stage = temp / "second-slot"

    stage.mkdir()

    session = Ssh(args.router_ip, stage, console, args.router_ip)

    if session.read(prefix + "mr47be_check_layout && mr47be_get_slot") != verified_slot:

        raise RuntimeError("Boot selection changed after verification. The other slot was not touched.")

    return stage, session


def prepare_openwrt(session):

    session.copy_upgrade()

    print(session.read(f"sysupgrade -T /tmp/{UPGRADE}"), flush=True)


class OpenWrtBootError(RuntimeError):

    pass


def install_openwrt(console, session, target, fallback, fallback_hash, preserve=False):

    session.read(f"printf '%s\\n' {target} > /tmp/mr47be-target-slot")

    expected = f"MR47BE_SLOT_{target}_VERIFIED".encode()

    print(f"Writing slot {SLOTS[target][0]}. Leave power and cables connected.", flush=True)

    console.activity(f"write:{SLOTS[target][0]}", 360)

    diagnostic = session.diagnostic if session.trace else subprocess.DEVNULL

    config = "-f /tmp/mr47be-firstboot.tgz" if preserve else "-n"

    with subprocess.Popen(session.command(f"sysupgrade {config} /tmp/{UPGRADE}"), stdout=diagnostic, stderr=diagnostic) as writer:

        try:

            outcome = console.wait(expected + rb"|sysupgrade failed", 360)

        finally:

            if writer.poll() is None:

                writer.terminate()

    if expected not in outcome:

        wait_for_boot(console, fallback, 200)

        raise RuntimeError("OpenWrt write failed verification. The router booted the other slot.")

    label, partition, _, _ = SLOTS[target]

    try:

        wait_for_boot(console, target, 200)

        console.wait(rb"procd: - init -", 120)

        time.sleep(12)

        console.activate_shell()

        console.shell(f"test \"$(cat /sys/class/ubi/ubi0/mtd_num)\" = {partition[3:]} && grep -q ' /rom squashfs ' /proc/mounts")

    except (TimeoutError, RuntimeError) as error:

        raise OpenWrtBootError(f"Slot {label} did not complete boot verification.") from error

    other_label, other_partition, _, _ = SLOTS[fallback]

    result = console.shell(f"sha256sum /dev/{other_partition}", 300)

    if not re.search(r"(?m)^" + re.escape(fallback_hash) + rf"\s+/dev/{other_partition}", result):

        raise RuntimeError(f"OpenWrt booted, but slot {other_label}'s backup checksum could not be confirmed.")

    print(f"OpenWrt booted from NAND slot {label}. Slot {other_label} checksum is unchanged.", flush=True)

    metadata = console.shell("sed -n '/^DISTRIB_RELEASE=/p; /^DISTRIB_REVISION=/p' /etc/openwrt_release 2>/dev/null || true")

    parts = re.findall(r"(?m)^DISTRIB_(?:RELEASE|REVISION)='([A-Za-z0-9._+\-]+)'", metadata)

    return " ".join(parts) or None


def openwrt_steps(target, active):

    if target == "both":

        return ["1" if active == "0" else "0", active]

    return [target]


def apply_openwrt_plan(console, session, prefix, args, record, temp, target):

    steps = openwrt_steps(target, record["active"])

    changed = {}

    for index, slot in enumerate(steps):

        fallback = "1" if slot == "0" else "0"

        _, partition, _, filename = SLOTS[fallback]

        if index:

            _, session = reopen_installer(console, prefix, args, fallback, temp)

            fallback_hash = session.read(f"sha256sum /dev/{partition}").split()[0]

            prepare_openwrt(session)

        else:

            fallback_hash = record["hashes"][filename]

        if args.action == "update":

            session.preserve_config(slot)

        try:

            version = install_openwrt(console, session, slot, fallback, fallback_hash, preserve=args.action == "update")

        except OpenWrtBootError as error:

            print(f"{error} Reloading RAM to return to the untouched slot {SLOTS[fallback][0]}.", flush=True)

            with Tftp(args.server_ip, args.router_ip, trace=console.trace):

                console.load_ram(args.server_ip, args.router_ip)

            console.check_ram()

            console.shell(prefix + f"mr47be_check_layout && mr47be_set_slot {fallback}")

            reboot_slot(console, fallback)

            raise RuntimeError(f"Installation stopped. The router booted slot {SLOTS[fallback][0]}.") from error

        changed[slot] = {"kind": "OpenWrt", "version": version}

    print("OpenWrt boot verified. Run this installer with --stock to return to stock.", flush=True)

    return {"active": steps[-1], "changed": changed}


def serial_support():

    wheels = list((ROOT / "vendor").glob("pyserial-*.whl"))

    if wheels and str(wheels[0]) not in sys.path:

        sys.path.insert(0, str(wheels[0]))

    import serial

    from serial.tools import list_ports

    return serial, list_ports


def run(args, confirm=input, on_snapshot=None, trace=None):

    serial, list_ports = serial_support()


    if not args.port:

        ports = list(list_ports.comports())

        if not ports:

            raise RuntimeError("No serial adapter found. Connect UART or pass --port.")

        preferred = next((index for index, port in enumerate(ports) if port.vid == 0x10C4), 0)

        args.port = menu([(port.device, f"{port.device} - {port.description}") for port in ports],

                         f"Select UART port [{preferred + 1}]: ", preferred)

    if not args.action:

        args.action = menu(list(ACTIONS.items()), "Select action [1]: ", 0)

    check_images(args.action in STOCK_ACTIONS or args.action in BOOT_ACTIONS or args.action in ("inspect", "initialize", "prepare-ram"))

    folder = None

    if not trace or args.action != "prepare-ram":

        args.backup_dir.mkdir(parents=True, exist_ok=True)

        folder = Path(tempfile.mkdtemp(prefix="MR47BE-v2-", dir=args.backup_dir))

    location = f" Backups: {folder}" if folder else ""

    print(f"UART: {args.port}. Ethernet: {args.server_ip} -> {args.router_ip}.{location}", flush=True)

    serial_port = serial.Serial(baudrate=115200, timeout=0.035, write_timeout=3)

    serial_port.port = args.port

    serial_port.dtr = False

    serial_port.rts = False

    log_file = nullcontext(trace.technical) if trace else (folder / "uart.log").open("ab", buffering=0)

    with serial_port as port, log_file as log:

        console = Console(port, log, trace)

        if args.reuse_ram:

            console.activity("verify-ram", 30)

            try:

                console.activate_shell()

            except ConsoleUnavailable as error:

                raise RamInstallerNotReady("console", console.log_name) from error

        else:

            with Tftp(args.server_ip, args.router_ip, trace=trace):

                console.load_ram(args.server_ip, args.router_ip)

        console.check_ram()

        with tempfile.TemporaryDirectory(prefix="mr47be-ssh-") as temp:

            temp = Path(temp)

            session = Ssh(args.router_ip, temp, console, args.router_ip)

            prefix = ". /lib/functions.sh; . /lib/upgrade/mr47be.sh; "

            slot = session.read(prefix + "mr47be_check_layout && mr47be_get_slot")

            print(f"Verified model and NAND layout. Current boot slot: {slot}.", flush=True)

            if args.action == "prepare-ram":

                console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys")

                print("The RAM installer is ready. Slot backups will be read when requested or before writing.", flush=True)

                return {"active": slot, "changed": {}, "ram_ready": True}

            hashes = backup(session, folder)

            slots = {key: slot_contents(folder / fields[3]) for key, fields in SLOTS.items()}

            record = {"active": slot, "hashes": hashes, "slots": slots}

            (folder / "backup.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

            if on_snapshot:

                on_snapshot(record, folder)

            print(f"Slot A: {slots['0']}. Slot B: {slots['1']}. Boot selection: {SLOTS[slot][0]}.", flush=True)

            if args.action in ("inspect", "initialize"):

                print("Inspection complete. Nothing was written to NAND.", flush=True)

                console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys")

                if args.action == "inspect":

                    print(f"Restarting the existing boot slot {SLOTS[slot][0]}.", flush=True)

                    reboot_slot(console, slot)

                return

            if args.action in BOOT_ACTIONS:

                return boot_existing_slot(console, prefix, record, BOOT_ACTIONS[args.action], confirm, args.yes)

            target = target_for(args.action, slot, slots)

            if args.action not in STOCK_ACTIONS:

                prepare_openwrt(session)

            if args.action == "preview":

                print("Verification complete. Nothing was written to NAND.")

                console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys")

                return

            if args.action in ("stock-a", "stock-b", "stock-both"):

                plan = stock_plan(args.action, slot, slots, replace=bool(args.stock_backup))

                image = None

                if any(write for _, write in plan):

                    image = find_stock_backup(args.backup_dir, hashes["art.bin"], args.stock_backup)

                    print(f"Verified factory backup: {image}", flush=True)

                for destination, write in plan:

                    operation = "Restore factory backup to" if write else "Verify boot of existing stock in"

                    print(f"{operation} slot {SLOTS[destination][0]}.", flush=True)

                token = "STOCK BOTH" if args.action == "stock-both" else f"STOCK {SLOTS[plan[0][0]][0]}"

            elif args.action == "stock":

                token = "STOCK"

                if "stock" not in slots.values():

                    find_stock_backup(args.backup_dir, hashes["art.bin"])

                    print("Stock is absent from both slots. A verified backup for this router will be restored to B.", flush=True)

            elif target == "both":

                token = "ERASE BOTH"

                find_stock_backup(args.backup_dir, hashes["art.bin"])

                first, second = [SLOTS[item][0] for item in openwrt_steps(target, slot)]

                print(f"OpenWrt will boot from slot {first} before the installer changes slot {second}.", flush=True)

            else:

                token = f"SLOT {SLOTS[target][0]}"

                print(f"Only slot {SLOTS[target][0]} will be replaced. The other system slot is preserved.", flush=True)

            if not args.yes and confirm(f"Type {token} to proceed: ").strip() != token:

                console.shell("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys")

                if slots[slot] != "unrecognized":

                    reboot_slot(console, slot)

                raise WriteCancelled("No NAND write was started.")

            if args.action == "stock":

                return_to_stock(console, session, prefix, slots, record, args.backup_dir, temp)

                return

            if args.action in ("stock-a", "stock-b", "stock-both"):

                return apply_stock_plan(plan, console, session, prefix, args, image, record, temp)

            return apply_openwrt_plan(console, session, prefix, args, record, temp, target)


def cli():

    try:

        run(options())

    except (OSError, RuntimeError, subprocess.SubprocessError, KeyboardInterrupt) as error:

        print(f"MR47BE installer: {error}", file=sys.stderr)

        sys.exit(1)
