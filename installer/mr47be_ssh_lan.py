import os

from pathlib import Path

import re

import shlex

import stat

import subprocess

import sys

import tempfile

import time


import mr47be_engine as engine


LAYOUT = ". /lib/functions.sh; [ -f /lib/upgrade/mr47be.sh ] && . /lib/upgrade/mr47be.sh; "

EXTRA_VOL_NAME = "mr47be_data"

EXTRA_INIT_PATH = "/etc/init.d/mr47be-extra-storage"


class LanSshError(RuntimeError):

    pass


def _make_askpass(directory, password):

    if sys.platform == "win32":

        script = directory / "askpass.cmd"


        pw_file = directory / "askpass.secret"

        pw_file.write_text(password, encoding="utf-8")

        py = sys.executable

        script.write_text(

            f'@echo off\r\n"{py}" -c "import pathlib,sys; sys.stdout.write(pathlib.Path(r\'{pw_file}\').read_text(encoding=\'utf-8\'))"\r\n',

            encoding="ascii",

        )

        return script, pw_file

    script = directory / "askpass.sh"

    pw_file = directory / "askpass.secret"

    pw_file.write_text(password, encoding="utf-8")

    os.chmod(pw_file, stat.S_IRUSR | stat.S_IWUSR)

    script.write_text(f"#!/bin/sh\ncat {shlex.quote(str(pw_file))}\n", encoding="ascii")

    os.chmod(script, stat.S_IRWXU)

    return script, pw_file


class LanSshSession:


    def __init__(self, host, username="root", password="", key_path=None, source_ip=None, trace=None, port=22):

        self.host = host

        self.username = username or "root"

        self.port = int(port)

        self.source_ip = source_ip

        self.trace = trace

        self.tempdir = Path(tempfile.mkdtemp(prefix="mr47be-lanssh-"))

        self.known_hosts = self.tempdir / "known_hosts"

        self.known_hosts.touch()

        self.session_key = self.tempdir / "session_ed25519"

        self.key_installed = False

        self._askpass_files = []

        self._closed = False

        self._connect_and_install_key(password or "", key_path)


    def _log(self, msg):

        if self.trace:

            self.trace.log(f"[LAN-SSH] {msg}")


    def _base_options(self, batch=True, identity=None, timeout=15):

        opts = [

            "-p", str(self.port),

            "-o", f"UserKnownHostsFile={self.known_hosts}",

            "-o", "StrictHostKeyChecking=accept-new",

            "-o", f"ConnectTimeout={timeout}",

            "-o", "ServerAliveInterval=10",

            "-o", "ServerAliveCountMax=3",

        ]

        if self.source_ip:

            opts += ["-b", self.source_ip]

        if identity:

            opts += ["-i", str(identity), "-o", "IdentitiesOnly=yes"]

        if batch:

            opts += ["-o", "BatchMode=yes"]

        return opts


    def _connect_and_install_key(self, password, key_path):


        subprocess.run(

            [engine.ssh_tool("ssh-keygen"), "-q", "-t", "ed25519", "-N", "", "-C", "mr47be-installer", "-f", str(self.session_key)],

            check=True,

            capture_output=True,

        )

        pubkey = self.session_key.with_suffix(".pub").read_text(encoding="ascii").strip()

        install_cmd = (

            "mkdir -p /etc/dropbear && chmod 700 /etc/dropbear && "

            "touch /etc/dropbear/authorized_keys && chmod 600 /etc/dropbear/authorized_keys && "

            "sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys && "

            f"printf '%s\\n' {shlex.quote(pubkey)} >> /etc/dropbear/authorized_keys && "

            "echo MR47BE_SSH_OK"

        )


        def _try_auth(use_pubkey, use_password):

            env = os.environ.copy()

            auth_opts = self._base_options(batch=(use_pubkey and not use_password), identity=key_path, timeout=12)

            if use_pubkey and not use_password:

                auth_opts += [

                    "-o", "PreferredAuthentications=publickey,none",

                ]

            elif use_password:

                auth_opts += [

                    "-o", "PubkeyAuthentication=no",

                    "-o", "NumberOfPasswordPrompts=1",

                    "-o", "PreferredAuthentications=password,keyboard-interactive,none",

                ]

                askpass, secret = _make_askpass(self.tempdir, password)

                self._askpass_files = [askpass, secret]

                env["SSH_ASKPASS"] = str(askpass)

                env["SSH_ASKPASS_REQUIRE"] = "force"

                env["DISPLAY"] = env.get("DISPLAY") or "mr47be:0"


            cmd = [engine.ssh_tool("ssh"), *auth_opts, f"{self.username}@{self.host}", install_cmd]

            kwargs = {"env": env, "stdin": subprocess.DEVNULL, "capture_output": True, "text": True, "timeout": 25}

            if os.name != "nt" and use_password:

                kwargs["start_new_session"] = True

            res = subprocess.run(cmd, **kwargs)

            self._cleanup_askpass()

            return res


        self._log(f"Connecting to {self.username}@{self.host}:{self.port}...")

        if key_path:

            attempts = [(True, False)]

        elif password == "":

            attempts = [(True, False), (False, True)]

        else:

            attempts = [(False, True), (True, False)]


        res = None

        for use_pub, use_pwd in attempts:

            res = _try_auth(use_pub, use_pwd)

            if res.returncode == 0 and "MR47BE_SSH_OK" in res.stdout:

                break

            stderr_try = (res.stderr or res.stdout or "").strip()

            if "Connection refused" in stderr_try or "timed out" in stderr_try or "unreachable" in stderr_try.lower():

                break


        if res is None or res.returncode != 0 or "MR47BE_SSH_OK" not in res.stdout:

            stderr = ((res.stderr or res.stdout or "") if res else "").strip()

            self._log(f"Initial SSH auth failed (rc={res.returncode if res else -1}): {stderr}")

            self.close()

            if "Permission denied" in stderr or "Authentication" in stderr:

                raise LanSshError("Authentication failed (wrong username/password or SSH key not accepted).")

            if "Connection refused" in stderr or "timed out" in stderr or "unreachable" in stderr.lower():

                raise LanSshError(f"SSH port {self.port} on {self.host} is unreachable.")

            raise LanSshError(f"SSH connection failed: {stderr or f'exit code {res.returncode if res else -1}'}")


        self.key_installed = True

        self._log("Session key installed; LAN SSH session ready.")


    def _cleanup_askpass(self):

        for p in self._askpass_files:

            try:

                p.unlink(missing_ok=True)

            except OSError:

                pass

        self._askpass_files = []


    def _ssh_cmd(self, command, timeout=180):

        return [

            engine.ssh_tool("ssh"),

            *self._base_options(batch=True, identity=self.session_key, timeout=min(15, timeout)),

            f"{self.username}@{self.host}",

            command,

        ]


    def read(self, command, timeout=180):

        self._log(f"$ {command}")

        res = subprocess.run(

            self._ssh_cmd(command, timeout=timeout),

            stdin=subprocess.DEVNULL,

            capture_output=True,

            text=True,

            timeout=timeout,

        )

        if res.stderr:

            self._log(f"[stderr] {res.stderr.strip()}")

        if res.returncode != 0:

            raise RuntimeError(f"SSH command failed (rc={res.returncode}): {(res.stderr or res.stdout).strip()}")

        return res.stdout


    def run(self, command, timeout=180):

        self._log(f"$ {command}")

        res = subprocess.run(

            self._ssh_cmd(command, timeout=timeout),

            stdin=subprocess.DEVNULL,

            capture_output=True,

            text=True,

            timeout=timeout,

        )

        return res.returncode, res.stdout, res.stderr


    def upload(self, local_path, remote_path, phase="upload"):

        local = Path(local_path)

        size = local.stat().st_size

        if self.trace:

            self.trace.activity(phase, total=size)

        self._log(f"scp upload {local} -> {remote_path} ({size} B)")


        proc = subprocess.Popen(

            self._ssh_cmd(f"cat > {shlex.quote(remote_path)}", timeout=600),

            stdin=subprocess.PIPE,

            stdout=subprocess.PIPE,

            stderr=subprocess.PIPE,

        )

        sent = 0

        try:

            with local.open("rb") as fh:

                for chunk in iter(lambda: fh.read(65536), b""):

                    if self.trace:

                        self.trace.check_cancelled()

                    proc.stdin.write(chunk)

                    sent += len(chunk)

                    if self.trace:

                        self.trace.advance(phase, sent)

            proc.stdin.close()

            proc.stdin = None

            _, err = proc.communicate(timeout=120)

        except Exception:

            proc.kill()

            proc.wait()

            raise

        if proc.returncode != 0:

            raise RuntimeError(f"Upload failed: {err.decode('utf-8', 'replace').strip()}")


    def download(self, remote_path, local_path, size=0, phase="download"):

        local = Path(local_path)

        if self.trace:

            self.trace.activity(phase, total=size, file=local)

        self._log(f"ssh download {remote_path} -> {local} ({size} B)")

        proc = subprocess.Popen(

            self._ssh_cmd(f"cat {shlex.quote(remote_path)}", timeout=600),

            stdin=subprocess.DEVNULL,

            stdout=subprocess.PIPE,

            stderr=subprocess.PIPE,

        )

        received = 0

        try:

            with local.open("wb") as out:

                while True:

                    if self.trace:

                        self.trace.check_cancelled()

                    chunk = proc.stdout.read(65536)

                    if not chunk:

                        break

                    out.write(chunk)

                    received += len(chunk)

                    if self.trace:

                        self.trace.advance(phase, received)

            _, err = proc.communicate(timeout=60)

        except Exception:

            proc.kill()

            proc.wait()

            raise

        if proc.returncode != 0:

            raise RuntimeError(f"Download failed: {err.decode('utf-8', 'replace').strip()}")


    def close(self):

        if self._closed:

            return

        self._closed = True

        if self.key_installed:

            try:

                subprocess.run(

                    self._ssh_cmd("sed -i '/ mr47be-installer$/d' /etc/dropbear/authorized_keys", timeout=8),

                    stdin=subprocess.DEVNULL,

                    capture_output=True,

                    timeout=10,

                )

            except Exception:

                pass

        self._cleanup_askpass()

        try:

            for item in self.tempdir.glob("*"):

                item.unlink(missing_ok=True)

            self.tempdir.rmdir()

        except OSError:

            pass


    def inspect_router(self):

        if self.trace:

            self.trace.activity("inspect", limit=60)

        script = r"""
board=$(cat /tmp/sysinfo/board_name 2>/dev/null || echo unknown)
cmdline=$(cat /proc/cmdline 2>/dev/null)
running=ram
case " $cmdline " in
  *" ubi.mtd=rootfs "*) running=0 ;;
  *" ubi.mtd=rootfs_1 "*) running=1 ;;
esac
active=$(fw_printenv -n tp_boot_idx 2>/dev/null)
case "$active" in
  0|1) ;;
  *) active=0 ;;
esac
has_mr47be=0
[ -f /lib/upgrade/mr47be.sh ] && has_mr47be=1
art_sha=$(sha256sum /dev/mtd10 2>/dev/null | awk '{print $1}')
kernel_ver=$(uname -r 2>/dev/null)
extra_slot=""
if [ -f /etc/mr47be-extra-slot ]; then
  extra_slot=$(cat /etc/mr47be-extra-slot 2>/dev/null)
fi
extra_mounted=0
mount | grep -q " /mnt/extra " && extra_mounted=1
printf 'BOARD=%s\nRUNNING=%s\nACTIVE=%s\nHAS_MR47BE=%s\nART=%s\nKERNEL=%s\nEXTRA_SLOT=%s\nEXTRA_MOUNTED=%s\n' \
  "$board" "$running" "$active" "$has_mr47be" "$art_sha" "$kernel_ver" "$extra_slot" "$extra_mounted"
"""

        out = self.read(script, timeout=45)

        info = {}

        for line in out.splitlines():

            if "=" in line:

                k, v = line.split("=", 1)

                info[k.strip()] = v.strip()


        board = info.get("BOARD", "unknown")

        if board != "mercusys,mr47be-v2":

            raise LanSshError(f"Connected device is '{board}', expected 'mercusys,mr47be-v2'.")


        slots = {}

        details = {}

        extra_slot = info.get("EXTRA_SLOT", "")

        for slot_id, (label, mtd_dev, part_name, _) in engine.SLOTS.items():

            if self.trace:

                self.trace.activity(f"inspect-slot:{label}", limit=90)

            kind, ver = self._inspect_slot_fast(mtd_dev, slot_id == extra_slot)

            slots[slot_id] = kind

            details[slot_id] = ver


        running = info.get("RUNNING", "ram")

        return {

            "board": board,

            "running": None if running == "ram" else running,

            "active": info.get("ACTIVE", "0"),

            "has_mr47be_sh": info.get("HAS_MR47BE") == "1",

            "kernel": info.get("KERNEL", ""),

            "extra_slot": extra_slot or None,

            "extra_mounted": info.get("EXTRA_MOUNTED") == "1",

            "slots": slots,

            "details": details,

            "hashes": {"art.bin": info.get("ART", "")},

        }


    def _inspect_slot_fast(self, mtd_dev, is_extra_slot=False):

        mtd_num = mtd_dev.replace("mtd", "")

        cmd = f"""
mtd_num="{mtd_num}"
find_ubi() {{
    for u in /sys/class/ubi/ubi[0-9] /sys/class/ubi/ubi[0-9][0-9]; do
        [ -d "$u" ] || continue
        [ "$(cat "$u/mtd_num" 2>/dev/null)" = "$mtd_num" ] && basename "$u" && return 0
    done
    return 1
}}
attached_here=0
ubi=$(find_ubi || true)
if [ -z "$ubi" ]; then
    if ubiattach -m "$mtd_num" >/dev/null 2>&1; then
        attached_here=1
        ubi=$(find_ubi || true)
    fi
fi
kind="empty"
ver=""
if [ -n "$ubi" ]; then
    kdev=""
    for vf in /sys/class/ubi/"$ubi"/"$ubi"_*/name; do
        [ -f "$vf" ] || continue
        vn=$(cat "$vf" 2>/dev/null)
        vd=$(basename "$(dirname "$vf")")
        case "$vn" in
            {EXTRA_VOL_NAME}) kind="extra" ;;
            kernel) kdev="/dev/$vd" ;;
        esac
    done
    if [ -n "$kdev" ] && [ -e "$kdev" ]; then
        eval "$(ucode -e '
import {{ open }} from "fs";
let f = open(ARGV[0], "r");
if (!f) exit(0);
let hdr = f.read(64);
let magic = hdr && length(hdr) >= 16 ? ((ord(hdr,0)<<24)|(ord(hdr,1)<<16)|(ord(hdr,2)<<8)|ord(hdr,3)) : 0;
let total = hdr && length(hdr) >= 16 ? ((ord(hdr,4)<<24)|(ord(hdr,5)<<16)|(ord(hdr,6)<<8)|ord(hdr,7)) : 0;
let head = f.read(2048) || "";
let tail = "";
if (magic == 0xd00dfeed && total > 2048 && total < 16777216) {{
    f.seek(total > 8192 ? total - 8192 : 0, 0);
    tail = f.read(8192) || "";
}}
f.close();
function clean(s) {{
    let out = [];
    for (let i = 0; i < length(s); i++) {{
        let c = ord(s, i);
        push(out, (c >= 32 && c <= 126) ? chr(c) : " ");
    }}
    return join("", out);
}}
let txt = clean(head) + " " + clean(tail);
let k = "empty";
if (index(txt, "mercusys_mr47be-v2") >= 0) k = "OpenWrt";
else if (index(txt, "ipq5332-mixx") >= 0 || index(txt, "Linux-5.") >= 0) k = "stock";
else if (index(txt, "OpenWrt") >= 0) k = "OpenWrt";
let vm = match(txt, /Linux-[0-9]+\\.[0-9]+\\.[0-9]+/);
let v = vm ? vm[0] : "";
printf("kind=%s\\nver=%s\\n", k, v);
' "$kdev" 2>/dev/null || true)"
    fi
    if [ "$attached_here" = "1" ]; then
        ubidetach -m "$mtd_num" >/dev/null 2>&1 || true
    fi
fi
printf 'SLOT_KIND=%s\\nSLOT_VER=%s\\n' "$kind" "$ver"
"""

        out = self.read(cmd, timeout=30)

        k_match = re.search(r"(?m)^SLOT_KIND=(\S+)\s*$", out)

        v_match = re.search(r"(?m)^SLOT_VER=(.*)$", out)

        kind = k_match[1].strip() if k_match else "empty"

        ver = v_match[1].strip() if v_match else ""

        if kind == "extra" or (kind == "empty" and is_extra_slot):

            return "extra", "UBIFS +52.75 MiB"

        return kind, ver


    def set_active_slot(self, slot):

        if slot not in ("0", "1"):

            raise ValueError(f"Invalid slot: {slot}")

        if self.trace:

            self.trace.activity("set-slot", limit=20)

        out = self.read(

            f"fw_setenv tp_boot_idx {slot} && sync && "

            "got=$(fw_printenv -n tp_boot_idx) && "

            f"[ \"$got\" = \"{slot}\" ] && echo MR47BE_SLOT_SET_OK",

            timeout=25,

        )

        if "MR47BE_SLOT_SET_OK" not in out:

            raise RuntimeError(f"Failed to verify tp_boot_idx={slot}.")


    def _slot_guard_target(self, other_slot):

        other_mtd = engine.SLOTS[other_slot][1]

        mtd_num = other_mtd.replace("mtd", "")

        out = self.read(

            f"for u in /sys/class/ubi/ubi[0-9] /sys/class/ubi/ubi[0-9][0-9]; do "

            f"[ -d \"$u\" ] || continue; "

            f"[ \"$(cat \"$u/mtd_num\" 2>/dev/null)\" = \"{mtd_num}\" ] || continue; "

            f"for vf in \"$u\"/$(basename \"$u\")_*/name; do "

            f"[ \"$(cat \"$vf\" 2>/dev/null)\" = \"kernel\" ] && echo \"/dev/$(basename \"$(dirname \"$vf\")\")\" && exit 0; "

            f"done; done; echo /dev/{other_mtd}",

            timeout=15,

        ).strip()

        return out or f"/dev/{other_mtd}"


    def flash_openwrt_inactive(self, image_path, target_slot, activate=True):

        if target_slot not in ("0", "1"):

            raise ValueError(f"Invalid target slot: {target_slot}")

        label, mtd_dev, part_name, _ = engine.SLOTS[target_slot]

        mtd_num = mtd_dev.replace("mtd", "")

        other_slot = "1" if target_slot == "0" else "0"

        guard_dev = self._slot_guard_target(other_slot)


        other_before = self.read(f"sha256sum {guard_dev} | awk '{{print $1}}'", timeout=300).strip()

        remote_img = f"/tmp/{engine.UPGRADE}"

        self.upload(image_path, remote_img, phase=f"upload:{label}")


        if self.trace:

            self.trace.activity(f"write:{label}", limit=300)


        flash_script = f"""
set -e
. /lib/functions.sh
. /lib/upgrade/nand.sh
[ -f /lib/upgrade/mr47be.sh ] && . /lib/upgrade/mr47be.sh
[ -f /etc/mr47be-extra-slot ] && [ "$(cat /etc/mr47be-extra-slot)" = "{target_slot}" ] && {{
    umount /mnt/extra 2>/dev/null || true
    rm -f /etc/mr47be-extra-slot
}}
dir=$(mktemp -d /tmp/mr47be-lan-flash.XXXXXX)
trap 'rm -rf "$dir" "{remote_img}"' EXIT
tar xOf "{remote_img}" sysupgrade-mercusys_mr47be-v2/kernel > "$dir/kernel"
tar xOf "{remote_img}" sysupgrade-mercusys_mr47be-v2/root > "$dir/root"
ksize=$(wc -c < "$dir/kernel")
rsize=$(wc -c < "$dir/root")
ksha=$(sha256sum "$dir/kernel" | awk '{{print $1}}')
rsha=$(sha256sum "$dir/root" | awk '{{print $1}}')
[ "$ksize" -gt 0 ] && [ "$ksize" -le 6242304 ]
[ "$rsize" -gt 0 ] && [ $((ksize + rsize)) -le 50331648 ]
fw_setenv tp_boot_idx {other_slot} && sync
nand_detach_ubi {part_name} || true
ubiformat /dev/{mtd_dev} -y
ubiattach -m {mtd_num}
ubi=$(nand_find_ubi {part_name})
[ -n "$ubi" ]
ubimkvol "/dev/$ubi" -n 0 -N kernel -s "$ksize"
ubi_mknod "/sys/class/ubi/${{ubi}}_0" 2>/dev/null || true
ubiupdatevol "/dev/${{ubi}}_0" "$dir/kernel"
got_k=$(head -c "$ksize" "/dev/${{ubi}}_0" | sha256sum | awk '{{print $1}}')
[ "$got_k" = "$ksha" ]
ubimkvol "/dev/$ubi" -n 1 -N ubi_rootfs -s "$rsize"
ubi_mknod "/sys/class/ubi/${{ubi}}_1" 2>/dev/null || true
ubiupdatevol "/dev/${{ubi}}_1" "$dir/root"
got_r=$(head -c "$rsize" "/dev/${{ubi}}_1" | sha256sum | awk '{{print $1}}')
[ "$got_r" = "$rsha" ]
ubimkvol "/dev/$ubi" -n 2 -N rootfs_data -m
sync
"""

        if activate:

            flash_script += f"fw_setenv tp_boot_idx {target_slot} && sync\n"

        flash_script += "echo MR47BE_LAN_FLASH_OK\n"

        out = self.read(flash_script, timeout=300)

        if "MR47BE_LAN_FLASH_OK" not in out:

            raise RuntimeError(f"Slot {label} flash did not complete cleanly.")

        other_after = self.read(f"sha256sum {guard_dev} | awk '{{print $1}}'", timeout=300).strip()

        if other_before != other_after:

            raise RuntimeError(f"Safety check failed: alternate slot ({guard_dev}) checksum changed!")


    def flash_openwrt_running(self, image_path, target_slot, preserve_config=False):

        label = engine.SLOTS[target_slot][0]

        remote_img = f"/tmp/{engine.UPGRADE}"

        self.upload(image_path, remote_img, phase=f"upload:{label}")

        if self.trace:

            self.trace.activity(f"verify:{label}", limit=60)

        self.read(f"sysupgrade -T {shlex.quote(remote_img)}", timeout=60)

        self.read(f"printf '%s\\n' {target_slot} > /tmp/mr47be-target-slot", timeout=15)

        if self.trace:

            self.trace.activity(f"sysupgrade:{label}", limit=180)

        flag = "" if preserve_config else "-n "


        rc, _, err = self.run(

            f"(sleep 1; sysupgrade {flag}{shlex.quote(remote_img)}) </dev/null >/dev/null 2>&1 &",

            timeout=15,

        )

        if rc != 0:

            raise RuntimeError(f"Failed to start sysupgrade: {err.strip()}")


    def flash_raw_ubi_inactive(self, ubi_path, target_slot, activate=True):

        label, mtd_dev, part_name, _ = engine.SLOTS[target_slot]

        other_slot = "1" if target_slot == "0" else "0"

        guard_dev = self._slot_guard_target(other_slot)

        other_before = self.read(f"sha256sum {guard_dev} | awk '{{print $1}}'", timeout=300).strip()


        remote_ubi = "/tmp/mr47be-slot.ubi"

        self.upload(ubi_path, remote_ubi, phase=f"upload:{label}")

        if self.trace:

            self.trace.activity(f"write:{label}", limit=300)

        script = f"""
set -e
. /lib/functions.sh
. /lib/upgrade/nand.sh
[ -f /etc/mr47be-extra-slot ] && [ "$(cat /etc/mr47be-extra-slot)" = "{target_slot}" ] && {{
    umount /mnt/extra 2>/dev/null || true
    rm -f /etc/mr47be-extra-slot
}}
fw_setenv tp_boot_idx {other_slot} && sync
nand_detach_ubi {part_name} || true
ubiformat /dev/{mtd_dev} -y -f "{remote_ubi}"
rm -f "{remote_ubi}"
sync
"""

        if activate:

            script += f"fw_setenv tp_boot_idx {target_slot} && sync\n"

        script += "echo MR47BE_UBI_OK\n"

        out = self.read(script, timeout=300)

        if "MR47BE_UBI_OK" not in out:

            raise RuntimeError(f"UBI flash to slot {label} did not confirm completion.")

        other_after = self.read(f"sha256sum {guard_dev} | awk '{{print $1}}'", timeout=300).strip()

        if other_before != other_after:

            raise RuntimeError(f"Safety check failed: alternate slot ({guard_dev}) checksum changed!")


    def configure_extra_storage(self, unused_slot):

        label, mtd_dev, part_name, _ = engine.SLOTS[unused_slot]

        mtd_num = mtd_dev.replace("mtd", "")

        if self.trace:

            self.trace.activity(f"extra-storage:{label}", limit=180)

        init_script = f"""#!/bin/sh /etc/rc.common
START=12
STOP=90

start() {{
    local slot="{unused_slot}"
    local mtd_num="{mtd_num}"
    local part="{part_name}"
    case " $(cat /proc/cmdline) " in
        *" ubi.mtd=$part "*) return 0 ;;
    esac
    . /lib/upgrade/nand.sh 2>/dev/null || true
    local ubi=""
    for d in /sys/class/ubi/ubi*; do
        [ -f "$d/mtd_num" ] || continue
        [ "$(cat "$d/mtd_num")" = "$mtd_num" ] && ubi="$(basename "$d")"
    done
    if [ -z "$ubi" ]; then
        ubiattach -m "$mtd_num" >/dev/null 2>&1 || return 0
        for d in /sys/class/ubi/ubi*; do
            [ -f "$d/mtd_num" ] || continue
            [ "$(cat "$d/mtd_num")" = "$mtd_num" ] && ubi="$(basename "$d")"
        done
    fi
    [ -n "$ubi" ] || return 0
    mkdir -p /mnt/extra
    mount | grep -q " /mnt/extra " || mount -t ubifs "${{ubi}}:{EXTRA_VOL_NAME}" /mnt/extra 2>/dev/null || true
}}

stop() {{
    umount /mnt/extra 2>/dev/null || true
}}
"""

        setup = f"""
set -e
. /lib/functions.sh
. /lib/upgrade/nand.sh
umount /mnt/extra 2>/dev/null || true
nand_detach_ubi {part_name} || true
ubiformat /dev/{mtd_dev} -y
ubiattach -m {mtd_num}
ubi=$(nand_find_ubi {part_name})
[ -n "$ubi" ]
ubimkvol "/dev/$ubi" -n 0 -N {EXTRA_VOL_NAME} -m
mkdir -p /mnt/extra
mount -t ubifs "${{ubi}}:{EXTRA_VOL_NAME}" /mnt/extra
printf '%s\\n' "{unused_slot}" > /etc/mr47be-extra-slot
cat << 'EOF_INIT' > {EXTRA_INIT_PATH}
{init_script}EOF_INIT
chmod +x {EXTRA_INIT_PATH}
{EXTRA_INIT_PATH} enable
if [ -f /etc/opkg.conf ] && ! grep -q '^dest extra ' /etc/opkg.conf; then
    echo 'dest extra /mnt/extra' >> /etc/opkg.conf
fi
sync
df -h /mnt/extra
echo MR47BE_EXTRA_OK
"""

        out = self.read(setup, timeout=180)

        if "MR47BE_EXTRA_OK" not in out:

            raise RuntimeError("Failed to configure extra storage volume.")

        return out


    def remove_extra_storage(self, slot):

        _, _, part_name, _ = engine.SLOTS[slot]

        self.run(

            f"umount /mnt/extra 2>/dev/null || true; "

            f"[ -x {EXTRA_INIT_PATH} ] && {EXTRA_INIT_PATH} disable 2>/dev/null || true; "

            f"rm -f {EXTRA_INIT_PATH} /etc/mr47be-extra-slot; "

            f". /lib/upgrade/nand.sh 2>/dev/null && nand_detach_ubi {part_name} 2>/dev/null || true",

            timeout=30,

        )


    def reboot(self):

        rc, _, err = self.run("sync; (sleep 1; reboot) </dev/null >/dev/null 2>&1 &", timeout=15)

        if rc != 0:

            raise RuntimeError(f"Reboot command failed: {err.strip()}")
