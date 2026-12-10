#!/usr/bin/env python3
import argparse

from pathlib import Path

import platform

import shutil

import struct

import subprocess

import sys

import tempfile


import mr47be_engine as engine


def target_slug():

    mach = platform.machine().lower()

    bits = struct.calcsize("P") * 8

    if sys.platform == "win32":

        if "arm" in mach or "aarch64" in mach:

            return "windows-arm64"

        return "windows-x64" if bits == 64 else "windows-x86"

    if mach in ("aarch64", "arm64"):

        return "linux-arm64"

    if mach.startswith("arm"):

        return "linux-armv7"

    return "linux-x64" if bits == 64 else "linux-x86"


def build(args):

    sources = args.assets.resolve()

    required = ("images.json", engine.INITRAMFS, engine.UPGRADE)

    for filename in required:

        if not (sources / filename).is_file():

            raise SystemExit(f"Required build asset missing: {sources / filename}")


    slug = args.target_name or target_slug()

    name = f"mr47be-installer-{slug}"

    args.output.mkdir(parents=True, exist_ok=True)

    archive_format, extension = ("zip", ".zip") if sys.platform == "win32" else ("gztar", ".tar.gz")

    archive = args.output.resolve() / f"{name}{extension}"

    if archive.exists():

        archive.unlink()


    with tempfile.TemporaryDirectory(prefix="mr47be-portable-") as temporary:

        work = Path(temporary)

        source = engine.ROOT / "mr47be_terminal.py"

        cmd = [

            sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir",

            "--console", "--name", name, "--paths", str(engine.ROOT),

            "--collect-submodules", "serial",

            "--hidden-import", "mr47be_i18n",

            "--distpath", str(work / "dist"),

            "--workpath", str(work / "work"),

            "--specpath", str(work),

            str(source),

        ]

        subprocess.run(cmd, check=True, cwd=work)


        release = work / "dist" / name

        for filename in required:

            shutil.copy2(sources / filename, release / filename)

        for extra_name in ("mr47be-factory-webui.bin", "mr47be-factory.ubi"):

            extra_file = sources / extra_name

            if extra_file.is_file():

                shutil.copy2(extra_file, release / extra_file.name)

        if args.include_stock:

            stock = sources / "mr47be-stock.ubi"

            if stock.is_file():

                shutil.copy2(stock, release / stock.name)


        if args.ssh_dir and args.ssh_dir.is_dir():

            portable_ssh = release / "tools"

            portable_ssh.mkdir(exist_ok=True)

            allowed = {"ssh", "scp", "ssh-keygen", "ssh.exe", "scp.exe", "ssh-keygen.exe", "license.txt", "notice.txt"}

            for item in args.ssh_dir.iterdir():

                if item.is_file() and (item.name.lower() in allowed or item.suffix.lower() in (".dll", ".so") or ".so." in item.name):

                    shutil.copy2(item, portable_ssh / item.name)


        shutil.make_archive(str(archive.parent / name), archive_format, root_dir=release.parent, base_dir=release.name)

    print(archive)


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("--assets", type=Path, default=engine.ROOT)

    parser.add_argument("--ssh-dir", type=Path, default=None)

    parser.add_argument("--output", type=Path, default=engine.ROOT / "dist")

    parser.add_argument("--target-name", default=None)

    parser.add_argument("--include-stock", action="store_true")

    build(parser.parse_args())
