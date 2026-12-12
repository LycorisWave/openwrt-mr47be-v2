import ctypes

import os

import queue

import re

import shutil

import sys

import threading

import time

import unicodedata


import mr47be_i18n as i18n

from mr47be_session import CancelledError


if sys.platform == "win32":

    import msvcrt

else:

    import select

    import termios

    import tty


RESET = "\x1b[0m"

BOLD = "\x1b[1m"

DIM = "\x1b[2m"

CYAN = "\x1b[36m"

BRIGHT_CYAN = "\x1b[96m"

GREEN = "\x1b[92m"

YELLOW = "\x1b[93m"

RED = "\x1b[91m"

WHITE = "\x1b[97m"

REV_CYAN = "\x1b[30;106m"

BG_HEADER = "\x1b[97;44m"


def _enable_windows_console():

    if sys.platform != "win32":

        return sys.stdout.isatty()

    vt_ok = False

    try:

        k32 = ctypes.windll.kernel32

        k32.SetConsoleOutputCP(65001)

        k32.SetConsoleCP(65001)

        handle = k32.GetStdHandle(ctypes.c_uint32(-11 & 0xFFFFFFFF))

        if handle and handle != ctypes.c_void_p(-1).value:

            mode = ctypes.c_uint32()

            if k32.GetConsoleMode(handle, ctypes.byref(mode)):

                if k32.SetConsoleMode(handle, mode.value | 0x0004):

                    vt_ok = True

    except Exception:

        pass

    for stream in (sys.stdout, sys.stderr, sys.stdin):

        try:

            stream.reconfigure(encoding="utf-8", errors="replace")

        except Exception:

            pass

    return vt_ok


def format_bytes(num):

    num = int(max(0, num))

    if num >= 1024 * 1024:

        return f"{num / (1024 * 1024):.2f} MB"

    if num >= 1024:

        return f"{num / 1024:.1f} KB"

    return f"{num} B"


def format_duration(seconds):

    sec = max(0, int(seconds))

    m, s = divmod(sec, 60)

    return f"{m:02d}:{s:02d}"


class ConsoleTUI:


    def __init__(self, trace=None, lang="ru"):

        self.trace = trace

        self.lang = lang

        self.vt = _enable_windows_console()

        self.interactive = bool(sys.stdin.isatty() and sys.stdout.isatty())

        self.color = self.vt and self.interactive


    def t(self, en, ru=None):

        return i18n.translate_pair(self.lang, en, ru)


    def tr(self, key, **kwargs):

        return i18n.tr(self.lang, key, **kwargs)


    @classmethod

    def _disp_width(cls, text):

        plain = cls._strip_ansi(str(text))

        w = 0

        for ch in plain:

            if unicodedata.combining(ch):

                continue

            w += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1

        return w


    @classmethod

    def _pad_disp(cls, text, width):

        s = str(text)

        vis = cls._disp_width(s)

        if vis > width:

            plain = cls._strip_ansi(s)

            out = []

            cur = 0

            for ch in plain:

                cw = 0 if unicodedata.combining(ch) else (2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1)

                if cur + cw > max(1, width - 1):

                    break

                out.append(ch)

                cur += cw

            return "".join(out) + "…" + " " * max(0, width - cur - 1)

        return s + " " * (width - vis)


    def width(self):

        cols = shutil.get_terminal_size((90, 26)).columns

        return max(66, min(cols - 2, 108))


    def _s(self, code, text):

        return f"{code}{text}{RESET}" if self.color else text


    def clear(self):

        if self.vt and self.interactive:

            sys.stdout.write("\x1b[2J\x1b[H")

            sys.stdout.flush()

        else:

            sys.stdout.write("\n" + "=" * self.width() + "\n")

            sys.stdout.flush()


    def render_screen(self, title, subtitle="", body_lines=None, footer=""):

        w = self.width()

        out = []

        if self.vt and self.interactive:

            out.append("\x1b[2J\x1b[H")

        else:

            out.append("\n")


        inner = w - 2

        header_txt = self._pad_disp(f" {title}", inner)

        out.append(self._s(CYAN, "┌" + "─" * inner + "┐"))

        out.append(self._s(CYAN, "│") + self._s(BG_HEADER + BOLD, header_txt) + self._s(CYAN, "│"))

        if subtitle:

            sub_txt = self._pad_disp(f" {subtitle}", inner)

            out.append(self._s(CYAN, "│") + self._s(DIM, sub_txt) + self._s(CYAN, "│"))

        out.append(self._s(CYAN, "└" + "─" * inner + "┘"))

        out.append("")


        for line in (body_lines or ()):

            out.append(line)


        if footer:

            out.append("")

            out.append(self._s(DIM, "─" * w))

            out.append(self._s(DIM, f" {footer}"))


        text = "\n".join(out) + "\n"

        sys.stdout.write(text)

        sys.stdout.flush()

        if self.trace:


            clean = self._strip_ansi(text)

            self.trace.history(clean.strip())


    @staticmethod

    def _strip_ansi(text):

        return re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", text)


    def box(self, headers, rows, col_widths=None):

        w = self.width()

        ncols = len(headers)

        if not col_widths:

            col_widths = [max(self._disp_width(headers[i]), *(self._disp_width(r[i]) for r in rows)) for i in range(ncols)]

            total = sum(col_widths) + ncols * 3 + 1

            if total > w:

                excess = total - w


                widest = max(range(ncols), key=lambda i: col_widths[i])

                col_widths[widest] = max(12, col_widths[widest] - excess)


        pad_cell = self._pad_disp


        top = "┌" + "┬".join("─" * (cw + 2) for cw in col_widths) + "┐"

        mid = "├" + "┼".join("─" * (cw + 2) for cw in col_widths) + "┤"

        bot = "└" + "┴".join("─" * (cw + 2) for cw in col_widths) + "┘"


        lines = [self._s(CYAN, top)]

        hdr_cells = [self._s(BOLD + WHITE, pad_cell(headers[i], col_widths[i])) for i in range(ncols)]

        lines.append(self._s(CYAN, "│ ") + self._s(CYAN, " │ ").join(hdr_cells) + self._s(CYAN, " │"))

        lines.append(self._s(CYAN, mid))

        for r in rows:

            cells = [pad_cell(r[i], col_widths[i]) for i in range(ncols)]

            lines.append(self._s(CYAN, "│ ") + self._s(CYAN, " │ ").join(cells) + self._s(CYAN, " │"))

        lines.append(self._s(CYAN, bot))

        return lines


    def badge_ok(self, text):

        return self._s(GREEN + BOLD, text)


    def badge_warn(self, text):

        return self._s(YELLOW + BOLD, text)


    def badge_err(self, text):

        return self._s(RED + BOLD, text)


    def badge_info(self, text):

        return self._s(BRIGHT_CYAN + BOLD, text)


    def badge_dim(self, text):

        return self._s(DIM, text)


    def _read_key(self):

        if sys.platform == "win32":

            ch = msvcrt.getwch()

            if ch == "\x03":

                return "CTRL_C"

            if ch in ("\r", "\n"):

                return "ENTER"

            if ch == "\x1b":

                return "ESC"

            if ch == "\x08":

                return "BACKSPACE"

            if ch in ("\x00", "\xe0"):

                code = msvcrt.getwch()

                return {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT"}.get(code, "")

            return ch

        fd = sys.stdin.fileno()

        old = termios.tcgetattr(fd)

        try:

            tty.setraw(fd)

            raw = os.read(fd, 1)

            if not raw:

                return ""

            if raw == b"\x03":

                return "CTRL_C"

            if raw in (b"\r", b"\n"):

                return "ENTER"

            if raw in (b"\x7f", b"\x08"):

                return "BACKSPACE"

            if raw == b"\x1b":

                if select.select([fd], [], [], 0.06)[0]:

                    b2 = os.read(fd, 1)

                    if b2 in (b"[", b"O") and select.select([fd], [], [], 0.06)[0]:

                        b3 = os.read(fd, 1)


                        while b3 and b3 not in (b"A", b"B", b"C", b"D", b"~", b"H", b"F") and select.select([fd], [], [], 0.02)[0]:

                            b3 = os.read(fd, 1)

                        if b3 == b"A":

                            return "UP"

                        if b3 == b"B":

                            return "DOWN"

                        if b3 == b"C":

                            return "RIGHT"

                        if b3 == b"D":

                            return "LEFT"

                        return ""

                    return ""

                return "ESC"


            first = raw[0]

            need = 0

            if (first & 0xE0) == 0xC0:

                need = 1

            elif (first & 0xF0) == 0xE0:

                need = 2

            elif (first & 0xF8) == 0xF0:

                need = 3

            if need and select.select([fd], [], [], 0.05)[0]:

                raw += os.read(fd, need)

            return raw.decode("utf-8", errors="ignore")

        finally:

            termios.tcsetattr(fd, termios.TCSADRAIN, old)


    def _drain_input(self):

        if not self.interactive:

            return

        if sys.platform == "win32":

            try:

                while msvcrt.kbhit():

                    msvcrt.getwch()

            except Exception:

                pass

        else:

            try:

                fd = sys.stdin.fileno()

                while select.select([fd], [], [], 0)[0]:

                    if not os.read(fd, 1024):

                        break

            except Exception:

                pass


    def menu(self, title, options, subtitle="", header_lines=None, back_label=None, default_index=0, extra_keys=None):

        extra_keys = {k.lower(): v for k, v in (extra_keys or {}).items()}

        items = []

        for opt in options:

            if len(opt) == 2:

                items.append((opt[0], opt[1], ""))

            else:

                items.append((opt[0], opt[1], opt[2]))

        if back_label is not None:

            items.append((None, back_label, ""))


        if not items:

            return None


        idx = max(0, min(default_index, len(items) - 1))

        self._drain_input()


        if not (self.interactive and self.vt):


            body = list(header_lines or ())

            if body:

                body.append("")

            for i, (key_id, label, desc) in enumerate(items):

                num = "0" if key_id is None else str(i + 1)

                line = f"  [{num}] {label}"

                if desc:

                    line += f" — {desc}"

                body.append(line)

            self.render_screen(title, subtitle, body)

            while True:

                try:

                    raw = input(self.t("Select> ", "Выбор> ")).strip().lstrip("\ufeff").lower()

                except (EOFError, KeyboardInterrupt):

                    return None

                if raw in extra_keys:

                    return extra_keys[raw]

                if back_label is not None and raw in ("0", "q", "b"):

                    return None

                if raw.isdigit():

                    n = int(raw)

                    if 1 <= n <= len(options):

                        return options[n - 1][0]


        footer = self.t(

            "↑/↓ Navigate · Enter Select · 1-9 Quick · Esc/0 Back",

            "↑/↓ Навигация · Enter Выбор · 1-9 Быстро · Esc/0 Назад",

        )

        while True:

            body = list(header_lines or ())

            if body:

                body.append("")

            for i, (key_id, label, desc) in enumerate(items):

                num = "0" if key_id is None else str(i + 1)

                selected = i == idx

                if selected:

                    prefix = self._s(REV_CYAN + BOLD, f" ▸ [{num}] {label} ")

                    line = " " + prefix

                    if desc:

                        line += "  " + self._s(BRIGHT_CYAN, desc)

                else:

                    num_s = self._s(CYAN, f"[{num}]")

                    lbl_s = self._s(DIM if key_id is None else WHITE, label)

                    line = f"   {num_s} {lbl_s}"

                    if desc:

                        line += "  " + self._s(DIM, f"· {desc}")

                body.append(line)


            self.render_screen(title, subtitle, body, footer=footer)

            key = self._read_key()

            if key == "UP":

                idx = (idx - 1) % len(items)

            elif key == "DOWN":

                idx = (idx + 1) % len(items)

            elif key == "ENTER":

                return items[idx][0]

            elif key in ("ESC", "BACKSPACE", "CTRL_C"):

                if back_label is not None:

                    return None

                if key == "CTRL_C":

                    raise KeyboardInterrupt

            elif key == "0" and back_label is not None:

                return None

            elif isinstance(key, str) and len(key) == 1:

                low = key.lower()

                if low in extra_keys:

                    return extra_keys[low]

                if "1" <= key <= "9":

                    n = int(key)

                    if 1 <= n <= len(options):

                        return options[n - 1][0]


    def grid_menu(self, title, options, subtitle="", cols=3, back_label=None, default_key=None):

        if not options:

            return None

        idx = 0

        if default_key is not None:

            for i, opt in enumerate(options):

                if opt[0] == default_key:

                    idx = i

                    break

        self._drain_input()

        n = len(options)

        rows = (n + cols - 1) // cols


        if not (self.interactive and self.vt):

            body = []

            col_w = max(20, (self.width() - 4) // cols)

            for r in range(rows):

                parts = []

                for c in range(cols):

                    i = c * rows + r

                    if i < n:

                        code, label = options[i][0], options[i][1]

                        parts.append(self._pad_disp(f"[{i+1:2d}] {label} ({code})", col_w))

                body.append("  " + "".join(parts))

            if back_label:

                body.append("")

                body.append(f"  [0] {back_label}")

            self.render_screen(title, subtitle, body)

            code_map = {opt[0].lower(): opt[0] for opt in options}

            while True:

                try:

                    raw = input(self.tr("select_prompt")).strip().lstrip("\ufeff").lower()

                except (EOFError, KeyboardInterrupt):

                    return None

                if back_label is not None and raw in ("0", "q", "b"):

                    return None

                if raw in code_map:

                    return code_map[raw]

                if raw.isdigit():

                    k = int(raw)

                    if 1 <= k <= n:

                        return options[k - 1][0]


        footer = self.tr("grid_footer")

        col_w = max(20, (self.width() - 4) // cols)

        while True:

            body = []

            for r in range(rows):

                parts = []

                for c in range(cols):

                    i = c * rows + r

                    if i < n:

                        code, label = options[i][0], options[i][1]

                        cell_txt = self._pad_disp(f" {label} ({code}) ", col_w - 2)

                        if i == idx:

                            parts.append(" " + self._s(REV_CYAN + BOLD, cell_txt) + " ")

                        else:

                            parts.append(" " + self._s(WHITE, cell_txt) + " ")

                    else:

                        parts.append(" " * col_w)

                body.append(" " + "".join(parts))

            if back_label:

                body.append("")

                body.append(f"   {self._s(CYAN, '[0]')} {self._s(DIM, back_label)}")

            self.render_screen(title, subtitle, body, footer=footer)

            key = self._read_key()

            if key == "UP":

                idx = (idx - 1) % n

            elif key == "DOWN":

                idx = (idx + 1) % n

            elif key == "LEFT":

                cand = idx - rows

                idx = cand if cand >= 0 else idx

            elif key == "RIGHT":

                cand = idx + rows

                idx = cand if cand < n else idx

            elif key == "ENTER":

                return options[idx][0]

            elif key in ("ESC", "BACKSPACE", "CTRL_C", "0"):

                if back_label is not None:

                    return None

                if key == "CTRL_C":

                    raise KeyboardInterrupt


    def pause(self, title, lines, kind="info", subtitle=""):

        styled = []

        for ln in lines:

            if kind == "error":

                styled.append("  " + self._s(RED, ln))

            elif kind == "warn":

                styled.append("  " + self._s(YELLOW, ln))

            elif kind == "ok":

                styled.append("  " + self._s(GREEN, ln))

            else:

                styled.append("  " + ln)

        footer = self.t("Press Enter to continue...", "Нажмите Enter для продолжения...")

        self.render_screen(title, subtitle, styled, footer=footer)

        self._drain_input()

        if self.interactive:

            while True:

                k = self._read_key()

                if k in ("ENTER", "ESC", "CTRL_C", " "):

                    return

        else:

            try:

                input()

            except (EOFError, KeyboardInterrupt):

                pass


    def confirm(self, title, summary_lines, danger=False, subtitle="", default_no=True):

        opts = [

            ("yes", self.t("Confirm", "Подтвердить"), ""),

            ("no", self.t("Cancel", "Отмена"), ""),

        ]

        if danger:

            banner = [self._s(YELLOW + BOLD, "  ! " + self.t("Confirm write operation:", "Подтвердите запись:")), ""]

        else:

            banner = []

        choice = self.menu(

            title,

            opts,

            subtitle=subtitle,

            header_lines=banner + list(summary_lines),

            back_label=None,

            default_index=1 if default_no else 0,

        )

        return choice == "yes"


    def ask_text(self, title, prompt, default="", info_lines=None, subtitle="", allow_empty=False):

        body = list(info_lines or ())

        if default:

            body.append("")

            body.append("  " + self._s(DIM, self.tr("default_hint", default=default)))

        else:

            body.append("")

            body.append("  " + self._s(DIM, self.tr("enter_hint")))

        self.render_screen(title, subtitle, body)

        self._drain_input()

        try:

            raw = input("  " + self._s(BRIGHT_CYAN, f"{prompt}: ")).strip()

        except (EOFError, KeyboardInterrupt):

            return None

        if raw == "0" and not allow_empty:

            return None

        if not raw:

            return default if (default or allow_empty) else None

        return raw


    def ask_password(self, title, prompt, info_lines=None, subtitle="", allow_empty=True):

        body = list(info_lines or ())

        hint = self.tr("pwd_hint_empty" if allow_empty else "pwd_hint")

        self.render_screen(title, subtitle, body, footer=hint)

        self._drain_input()

        prefix = "  " + self._s(BRIGHT_CYAN, f"{prompt}: ")

        sys.stdout.write(prefix)

        sys.stdout.flush()


        if not self.interactive:

            try:

                val = input()

            except (EOFError, KeyboardInterrupt):

                return None

            return val if (val or allow_empty) else None


        buf = []

        while True:

            key = self._read_key()

            if key in ("ESC", "CTRL_C"):

                sys.stdout.write("\n")

                sys.stdout.flush()

                return None

            if key == "ENTER":

                sys.stdout.write("\n")

                sys.stdout.flush()

                val = "".join(buf)

                if not val and not allow_empty:

                    sys.stdout.write("  " + self._s(YELLOW, self.tr("pwd_empty_err") + "\n"))

                    sys.stdout.write(prefix)

                    sys.stdout.flush()

                    continue

                return val

            if key == "BACKSPACE":

                if buf:

                    buf.pop()

                    sys.stdout.write("\b \b")

                    sys.stdout.flush()

            elif isinstance(key, str) and len(key) == 1 and ord(key) >= 32:

                buf.append(key)

                sys.stdout.write("*")

                sys.stdout.flush()


    def run_task(self, title, fn, subtitle="", info_lines=None, cancellable=True, phase_labels=None):

        phase_labels = phase_labels or {}

        if self.trace:

            self.trace.reset_cancel()

            self.trace.activity("prepare", detail="")


        footer = (

            self.t("Ctrl+C Cancel", "Ctrl+C Отмена")

            if cancellable

            else self.t("Write in progress — do not power off", "Идёт запись — не отключайте питание")

        )

        self.render_screen(title, subtitle, list(info_lines or ()), footer=footer)


        box = queue.Queue(maxsize=1)


        def worker():

            try:

                res = fn()

                box.put((True, res))

            except BaseException as exc:

                box.put((False, exc))


        thread = threading.Thread(target=worker, daemon=True)

        thread.start()


        frames = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏") if self.color else ("|", "/", "-", "\\")

        tick = 0

        start_time = time.monotonic()

        warn_locked_until = 0.0


        try:

            while True:

                try:

                    ok, payload = box.get(timeout=0.18)

                    break

                except queue.Empty:

                    pass

                except KeyboardInterrupt:

                    if cancellable:

                        if self.trace:

                            self.trace.cancel()


                        try:

                            ok, payload = box.get(timeout=1.5)

                            break

                        except queue.Empty:

                            sys.stdout.write("\r\x1b[2K\n" if self.vt else "\n")

                            sys.stdout.flush()

                            return False, CancelledError("Cancelled by user.")

                    else:

                        warn_locked_until = time.monotonic() + 3.0


                tick += 1

                elapsed = format_duration(time.monotonic() - start_time)

                st = self.trace.progress() if self.trace else {"phase": "working", "total": 0, "done": 0, "limit": None, "detail": ""}

                phase = st.get("phase", "")

                label = phase_labels.get(phase, phase)

                if st.get("detail"):

                    label = f"{label} ({st['detail']})" if label else st["detail"]


                spin = frames[tick % len(frames)]

                total = st.get("total") or 0

                done = st.get("done") or 0

                if total > 0:

                    ratio = min(1.0, max(0.0, done / total))

                    bar_w = 24

                    filled = int(bar_w * ratio)

                    bar = "█" * filled + "░" * (bar_w - filled)

                    pct = int(ratio * 100)

                    extra = f"[{bar}] {pct:3d}%  {format_bytes(done)} / {format_bytes(total)}"

                elif st.get("limit"):

                    rem = max(0, int(st["limit"] - (time.monotonic() - st.get("since", start_time))))

                    extra = f"{elapsed}  (timeout {format_duration(rem)})"

                else:

                    extra = elapsed


                if time.monotonic() < warn_locked_until:

                    status_line = f"  {self._s(YELLOW + BOLD, '! ' + self.t('Flash write in progress — cancellation blocked for safety', 'Идёт запись во флеш — отмена заблокирована ради безопасности'))}"

                else:

                    status_line = f"  {self._s(BRIGHT_CYAN, spin)}  {self._s(WHITE, label)}   {self._s(CYAN, extra)}"


                if self.vt and self.interactive:

                    sys.stdout.write("\r\x1b[2K" + status_line)

                    sys.stdout.flush()

                elif tick % 10 == 1:

                    sys.stdout.write(status_line + "\n")

                    sys.stdout.flush()

        finally:

            if self.vt and self.interactive:

                sys.stdout.write("\r\x1b[2K\n")

                sys.stdout.flush()


        return ok, payload
