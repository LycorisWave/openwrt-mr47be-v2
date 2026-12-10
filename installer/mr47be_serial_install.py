import re

import shlex

from pathlib import Path

import tempfile


import mr47be_engine as engine


SEND_BLOCK = 512

READ_BLOCK = 32768


class SerialFiles:

    def __init__(self, console):

        self.console = console

        self.trace = console.trace

        self.read("command -v hexdump >/dev/null && command -v sha256sum >/dev/null && command -v dd >/dev/null")


    def read(self, command):

        if len(command) <= 400:

            return self.console.shell(command, 300)

        remote = "/tmp/mr47be-serial-command.sh"

        with tempfile.TemporaryDirectory(prefix="mr47be-command-") as directory:

            script = Path(directory) / "command.sh"

            script.write_bytes((command + "\n").encode("ascii"))

            self.upload(script, remote)

        try:

            return self.console.shell(f"/bin/ash {remote}", 300)

        finally:

            self.console.shell(f"rm -f {remote}")


    def digest(self, path):

        output = self.read(f"sha256sum {shlex.quote(path)}")

        match = re.search(r"(?m)^([a-f0-9]{64})[ \t]", output)

        if not match:

            raise RuntimeError("The serial checksum could not be read.")

        return match[1]


    def upload(self, path, remote):

        target = shlex.quote(remote)

        if self.trace:

            self.trace.activity("uart-transfer", total=path.stat().st_size)

        count = 0


        self.console.send(

            f"(umask 077; exec 3>{target} || exit 1; echo MR47BE_RX_READY; "

            'while IFS= read -r row; do [ "$row" = MR47BE_RX_END ] && break; '

            'printf "%b" "$row" >&3 || exit 1; echo MR47BE_RX_ACK; done; echo MR47BE_RX_DONE)'

        )

        try:

            self.console.wait(rb"^MR47BE_RX_READY\r?$", 15)

            with path.open("rb") as source:

                for block in iter(lambda: source.read(SEND_BLOCK), b""):

                    escaped = "".join(f"\\0{byte:03o}" for byte in block)

                    self.console.send(escaped)

                    self.console.wait(rb"^MR47BE_RX_ACK\r?$", 30, log_output=False)

                    count += len(block)

                    if self.trace:

                        self.trace.advance("uart-transfer", count)

            self.console.send("MR47BE_RX_END")

            self.console.wait(rb"^MR47BE_RX_DONE\r?$", 15)

            if self.trace:

                self.trace.activity("verify-image", 300)

            if self.digest(remote) != engine.sha256(path):

                raise RuntimeError("The uploaded image did not match SHA-256. NAND was not written.")

        except Exception:

            try:

                self.console.port.write(b"\x03")

                self.read(f"rm -f {target}")

            except (OSError, RuntimeError):

                pass

            raise


    def download(self, source, destination, length, phase):

        if self.trace:

            self.trace.activity(phase, total=length, file=destination)

        quoted = shlex.quote(source)

        if length % READ_BLOCK:

            raise ValueError("The requested NAND read is not block-aligned.")

        with destination.open("xb") as output:

            for block in range(length // READ_BLOCK):

                command = f"dd if={quoted} bs={READ_BLOCK} skip={block} count=1 2>/dev/null | hexdump -v -e '16/1 \"%02x\" \"\\n\"'"

                captured = self.console.shell(command, 120, log_output=False)

                data = bytes.fromhex("".join(re.findall(r"(?m)^([a-fA-F0-9]{32})\r?$", captured)))

                if len(data) != READ_BLOCK:

                    raise RuntimeError("Incomplete serial read. The backup could not be verified.")

                output.write(data)


    def prepare_openwrt(self, path):

        self.upload(path, f"/tmp/{engine.UPGRADE}")

        self.read(f"sysupgrade -T /tmp/{engine.UPGRADE}")


    def flash_openwrt(self, target, running_slot=None):

        if target not in engine.SLOTS or target == running_slot or (running_slot is not None and running_slot not in engine.SLOTS):

            raise RuntimeError("UART writing requires the inactive slot and a recognized running OpenWrt slot.")

        if running_slot is None:

            self.console.check_ram()


        self.read(f"printf '%s\\n' {target} > /tmp/mr47be-target-slot")

        self.console.activity(f"write:{engine.SLOTS[target][0]}", 360)

        self.console.send(f"sysupgrade -n /tmp/{engine.UPGRADE}")

        marker = f"MR47BE_SLOT_{target}_VERIFIED".encode()

        outcome = self.console.wait(marker + rb"|sysupgrade failed", 360)

        if marker not in outcome:

            raise RuntimeError("OpenWrt did not verify the serial installation. Read the UART boot log before retrying.")

        label, partition, _, _ = engine.SLOTS[target]

        try:

            engine.wait_for_boot(self.console, target)

            self.console.wait(rb"procd: - init -", 120)

            self.console.activate_shell()

            self.read(f"test \"$(cat /sys/class/ubi/ubi0/mtd_num)\" = {partition[3:]} && grep -q ' /rom squashfs ' /proc/mounts")

        except (OSError, RuntimeError) as error:

            raise engine.OpenWrtBootError(f"Slot {label} did not complete boot verification.") from error
