from datetime import datetime

import io

import tempfile

import threading

import time

from pathlib import Path


class CancelledError(RuntimeError):

    pass


class SessionLog:

    def __init__(self, base):

        base.mkdir(parents=True, exist_ok=True)

        self.directory = Path(tempfile.mkdtemp(prefix=datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=base))

        self.history_path = self.directory / "window.log"

        self.history_path.touch()

        self.technical = (self.directory / "operation.log").open("ab", buffering=0)

        self.lock = threading.Lock()

        self.cancel_event = threading.Event()

        self.state = {

            "phase": "prepare",

            "detail": "",

            "since": time.monotonic(),

            "limit": None,

            "total": 0,

            "done": 0,

            "file": None,

        }

        self.output = TechnicalOutput(self)


    def reset_cancel(self):

        self.cancel_event.clear()


    def cancel(self):

        self.cancel_event.set()


    def check_cancelled(self):

        if self.cancel_event.is_set():

            raise CancelledError("Operation cancelled by user.")


    def history(self, text):

        with self.lock:

            with self.history_path.open("a", encoding="utf-8") as journal:

                journal.write(f"\n[{datetime.now().astimezone().isoformat(timespec='seconds')}]\n{text}\n")


    def log(self, text):

        if not text:

            return

        line = text if text.endswith("\n") else text + "\n"

        self.output.write(line)


    def activity(self, phase, limit=None, total=0, file=None, detail=""):

        with self.lock:

            self.state = {

                "phase": phase,

                "detail": detail,

                "since": time.monotonic(),

                "limit": limit,

                "total": total,

                "done": 0,

                "file": file,

            }


    def advance(self, phase, count, detail=None):

        with self.lock:

            if self.state["phase"] == phase:

                self.state["done"] = count

                if detail is not None:

                    self.state["detail"] = detail


    def progress(self):

        with self.lock:

            state = self.state.copy()

        if state["file"] is not None:

            try:

                state["done"] = state["file"].stat().st_size

            except OSError:

                pass

        return state


    def close(self):

        with self.lock:

            if not self.technical.closed:

                self.technical.close()


class TechnicalOutput(io.TextIOBase):

    def __init__(self, journal):

        self.journal = journal


    def write(self, text):

        if not text:

            return 0

        raw = text.encode("utf-8", errors="replace") if isinstance(text, str) else bytes(text)

        with self.journal.lock:

            if not self.journal.technical.closed:

                self.journal.technical.write(raw)

        return len(text)
