from contextlib import contextmanager

import http.client

import re

import socket

import threading

import time

import uuid


import mr47be_engine as engine

from mr47be_uboot_uart import FINGERPRINT


ADDRESS = "192.168.1.1"

MAX_PAGE = 64 * 1024

POST_WAIT = 12

RESULT_WAIT = 180

RECOVERY_FORM = (b'action="testurl"', b'name="firmware"', b'action="result.html"')

STOCK_BOOT = rb"(?:\A|[\r\n])\[\s*0\.0+\]\s+Linux version 5\."


class RecoveryError(RuntimeError):

    def __init__(self, reason):

        self.reason = reason

        super().__init__(f"Mercusys recovery: {reason}.")


def reply_body(response):

    body = bytearray()

    while len(body) < MAX_PAGE:

        chunk = response.read1(min(4096, MAX_PAGE - len(body)))

        if not chunk:

            break

        body.extend(chunk)

        if b"</html>" in body.lower():

            break

    return bytes(body)


def outcome(body):

    match = re.search(rb"<title>\s*upgrade\s+(success|failed)\s*</title>", body, re.I)

    if match:

        return match[1].lower().decode("ascii")

    return None


class FactoryRecovery:

    def __init__(self, console, source, trace=None):

        self.console = console

        self.source = source

        self.trace = trace or (console.trace if console is not None else None)


    def _activity(self, phase, limit=None, total=0):

        if self.console is not None:

            self.console.activity(phase, limit=limit, total=total)

        elif self.trace is not None:

            self.trace.activity(phase, limit=limit, total=total)


    def log(self, message):

        if self.trace:

            self.trace.output.write(f"\n[Stock recovery] {message}\n")


    def get_page(self, path, timeout):

        src = (self.source, 0) if self.source else None

        connection = http.client.HTTPConnection(ADDRESS, timeout=timeout, source_address=src)

        try:

            connection.request("GET", path, headers={"Connection": "close"})

            with connection.getresponse() as response:

                status, server = response.status, response.getheader("Server", "")

                self.log(f"GET {path}: HTTP {status}, server {server!r}.")

                return status, server, reply_body(response)

        finally:

            connection.close()


    def wait_for_recovery_page(self, timeout=180, cancel_event=None):

        self._activity("recovery-page", timeout)

        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:

            if cancel_event and cancel_event.is_set():

                raise RecoveryError("cancelled")

            try:

                status, server, page = self.get_page("/index.html", 3)

            except (OSError, http.client.HTTPException):

                time.sleep(1)

                continue

            if status == 200 and server.startswith("uIP/1.0") and all(marker in page for marker in RECOVERY_FORM):

                return

            if self.console is not None:

                raise RecoveryError("wrong-page")

            time.sleep(1.5)

        raise RecoveryError("no-page")


    def start(self):

        if self.console is None:

            self.wait_for_recovery_page(timeout=180, cancel_event=self.trace.cancel_event if self.trace else None)

            return

        try:

            boot = self.console.reboot_into_uboot()

        except engine.PowerCycleError as error:

            self.log(f"Reboot from OpenWrt: {error.reason}.")

            raise RecoveryError("reboot") from error

        if FINGERPRINT not in boot:

            raise RecoveryError("bootloader")

        self.console.send(f"setenv ipaddr {ADDRESS}")

        self.console.wait(engine.BOOTLOADER_PROMPT, 8)

        self.console.send("httpd")

        self.wait_for_recovery_page(timeout=45)


    @contextmanager

    def uart_diagnostics(self):

        if self.console is None:

            yield

            return

        stop = threading.Event()


        def capture():

            try:

                while not stop.is_set():

                    self.console.collect()

            except OSError as error:

                self.log(f"UART while transferring: {error}.")


        worker = threading.Thread(target=capture, daemon=True)

        worker.start()

        try:

            yield

        finally:

            stop.set()

            worker.join(timeout=2)


    def post_firmware(self, image):

        size = image.stat().st_size

        boundary = "----WebKitFormBoundary" + uuid.uuid4().hex[:16]

        part = (

            f"--{boundary}\r\n"

            'Content-Disposition: form-data; name="firmware"; filename="firmware.bin"\r\n'

            "Content-Type: application/octet-stream\r\n\r\n"

        ).encode("ascii")

        end = f"\r\n--{boundary}--\r\n".encode("ascii")

        headers = (

            f"POST /testurl HTTP/1.1\r\nHost: {ADDRESS}\r\n"

            f"Content-Length: {len(part) + size + len(end)}\r\n"

            f"Content-Type: multipart/form-data; boundary={boundary}\r\n"

            f"Referer: http://{ADDRESS}/\r\nOrigin: http://{ADDRESS}\r\nConnection: close\r\n\r\n"

        ).encode("ascii")

        self._activity("recovery-upload", total=size)

        trace = self.trace

        sent = 0

        src = (self.source, 0) if self.source else None

        try:

            with image.open("rb") as source, socket.create_connection((ADDRESS, 80), timeout=15, source_address=src) as link:


                prefix = source.read(1024 - len(headers) - len(part))

                link.sendall(headers + part + prefix)

                sent = len(prefix)

                if trace:

                    trace.advance("recovery-upload", sent)

                for chunk in iter(lambda: source.read(65536), b""):

                    link.sendall(chunk)

                    sent += len(chunk)

                    if trace:

                        trace.advance("recovery-upload", sent)

                link.sendall(end)

                self.log(f"POST /testurl: sent {sent} of {size} firmware bytes.")

                self._activity("recovery-ack", POST_WAIT)

                link.settimeout(POST_WAIT)

                try:

                    with http.client.HTTPResponse(link) as response:

                        response.begin()

                        self.log(f"POST /testurl: HTTP {response.status}.")

                        return outcome(reply_body(response))

                except (OSError, http.client.HTTPException) as error:

                    self.log(f"POST response unavailable: {type(error).__name__}: {error}.")

                    return None

        except OSError as error:

            self.log(f"POST stopped after {sent} of {size} firmware bytes: {type(error).__name__}: {error}.")

            raise RecoveryError("transfer") from error


    def install(self, image):

        with self.uart_diagnostics():

            result = self.post_firmware(image)

            if result is None:


                self._activity("recovery-result", RESULT_WAIT)

                try:

                    status, server, body = self.get_page("/result.html", RESULT_WAIT)

                except (OSError, http.client.HTTPException) as error:

                    self.log(f"GET /result.html unavailable: {type(error).__name__}: {error}.")

                    raise RecoveryError("uncertain") from error

                if status == 200 and server.startswith("uIP/1.0"):

                    result = outcome(body)

            if result == "failed":

                raise RecoveryError("rejected")

            if result != "success":

                raise RecoveryError("uncertain")

            self.log("Stock recovery confirmed success.")


    def wait_for_stock_boot(self):

        if self.console is None:


            self._activity("recovery-reboot", 180)

            deadline = time.monotonic() + 180

            time.sleep(10)

            while time.monotonic() < deadline:

                if self.trace and self.trace.cancel_event.is_set():

                    return False

                try:

                    status, server, _ = self.get_page("/", 3)

                    if status in (200, 301, 302) and not server.startswith("uIP/1.0"):

                        return True

                except (OSError, http.client.HTTPException):

                    pass

                time.sleep(2)

            return False

        expected = STOCK_BOOT + rb"|" + engine.BOOTLOADER_PROMPT

        self._activity("recovery-restart", 10)

        try:

            reply = self.console.wait(expected, 2)

        except TimeoutError:

            self.console.port.write(b"\x03")

            try:

                reply = self.console.wait(expected, 8)

            except TimeoutError:

                reply = b""

        if re.search(STOCK_BOOT, reply):

            return True

        if re.search(engine.BOOTLOADER_PROMPT, reply):

            self.console.send("reset")

            self._activity("nand-boot", 180)

            seconds = 180

        else:

            self._activity("recovery-reboot", 300)

            seconds = 300

        try:

            self.console.wait(STOCK_BOOT, seconds)

        except TimeoutError:

            return False

        return True
