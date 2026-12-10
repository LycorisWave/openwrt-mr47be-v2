import re

import struct

import zlib


import mr47be_engine as engine


RAM_ADDRESS = 0x46000000

MAX_IMAGE_SIZE = 32 * 1024 * 1024

VERIFY_BLOCK = 64 * 1024


WORDS_PER_LINE = 8

FINGERPRINT = b"U-Boot 2016.01 (Jan 22 2025 - 08:48:52 +0000)"

CRC_RESULT = rb"CRC32 for ([0-9a-f]{8})\s*\.\.\.\s*([0-9a-f]{8})\s*==>\s*([0-9a-f]{8})\b"


class BootstrapError(RuntimeError):

    def __init__(self, reason):

        self.reason = reason

        super().__init__(f"UART RAM installer: {reason}.")


def memory_commands(address, data):

    commands = []

    for offset, (word,) in enumerate(struct.iter_unpack("<I", data)):

        commands.append(f"mw.l {address + offset * 4:08x} {word:08x}")

        if len(commands) == WORDS_PER_LINE:

            yield ";".join(commands)

            commands.clear()

    if commands:

        yield ";".join(commands)


class BootloaderSerial:

    def __init__(self, console):

        self.console = console


    def command(self, command, timeout=8, log_output=True):

        self.console.send(command)

        try:

            output = self.console.wait(engine.BOOTLOADER_PROMPT, timeout, log_output=log_output)

        except TimeoutError as error:

            raise BootstrapError("bootloader-reply") from error

        if b"Unknown command" in output or b"Usage:" in output:

            raise BootstrapError("bootloader-command")

        return output


    def matches_crc(self, address, data):

        output = self.command(f"crc32 {address:x} {len(data):x}", timeout=30)

        match = re.search(CRC_RESULT, output, re.I)

        return bool(match and tuple(int(value, 16) for value in match.groups()) == (

            address, address + len(data) - 1, zlib.crc32(data),

        ))


    def upload(self, data, boot_output):

        if not (4 <= len(data) <= MAX_IMAGE_SIZE and data.startswith(b"\xd0\x0d\xfe\xed")):

            raise BootstrapError("image")

        if FINGERPRINT not in boot_output:

            raise BootstrapError("bootloader-version")

        aligned = data + b"\0" * (-len(data) % 4)

        self.console.activity("uart-bootstrap", total=len(data))

        for offset in range(0, len(aligned), VERIFY_BLOCK):

            block = aligned[offset:offset + VERIFY_BLOCK]

            address = RAM_ADDRESS + offset

            for attempt in range(2):

                for command in memory_commands(address, block):

                    self.command(command, log_output=False)

                if self.matches_crc(address, block):

                    break

                if self.console.trace:

                    self.console.trace.output.write(f"[UART bootstrap] CRC mismatch at offset {offset}, attempt {attempt + 1}.\n")

            else:

                raise BootstrapError("block-checksum")

            if self.console.trace:

                self.console.trace.advance("uart-bootstrap", min(offset + len(block), len(data)))

        self.console.activity("verify-image", 30)

        if not self.matches_crc(RAM_ADDRESS, data):

            raise BootstrapError("image-checksum")


    def boot(self, path, boot_output):

        self.upload(path.read_bytes(), boot_output)

        self.console.send(f"bootm {RAM_ADDRESS:x}")

        self.console.activity("ram-boot", 150)

        try:

            result = self.console.wait(rb"procd: - init -|" + engine.BOOTLOADER_PROMPT, 150)

        except TimeoutError as error:

            raise BootstrapError("ram-boot") from error

        if b"procd: - init -" not in result:

            raise BootstrapError("ram-boot")

        self.console.activate_shell()

        self.console.check_ram()
