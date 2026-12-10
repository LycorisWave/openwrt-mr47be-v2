from dataclasses import dataclass

from datetime import datetime

import hashlib

import ipaddress

import json

from pathlib import Path

import re

import shutil

import socket

import struct

import tempfile

import zipfile


import mr47be_engine as engine


BASE_VERSION = (1, 1, 10)

BASE_BUILD = "20250805"

BASE_LABEL = "1.1.10 Build 20250805"

BASE_KERNEL = "aa3cdf56936e41ab8cb2c8708d513fe52ddb985e9408080e99bd5b1cdcf331b2"

BASE_ROOTFS = "040b9ba3c1a6b560b52d83b515247b165810964622622b95cf8fc22ca7c9f822"

ARCHIVE_NAME = re.compile(r"^MR47BE\(EU\)_V2_(\d+)\.(\d+)\.(\d+)_Build_(\d{8})(?:_(HK|AU))?[^/\\]*\.zip$", re.I)

BIN_NAME = re.compile(r"^MR47BEv2-up-(?:eu-)?ver(\d+)-(\d+)-(\d+)-[^/\\]*\[(\d{8})-rel\d+\][^/\\]*\.bin$", re.I)

MAX_UPDATE_SIZE = 64 * 1024 * 1024


@dataclass(frozen=True)

class VendorArchive:

    path: Path

    member: str

    version: tuple

    build: str

    region: str

    sha256: str


    @property

    def label(self):

        version = ".".join(map(str, self.version))

        return f"{version} Build {self.build}" + (f" · {self.region}" if self.region else "")


    @property

    def risky(self):

        return self.version > BASE_VERSION or self.build > BASE_BUILD or bool(self.region)


def read_vendor_archive(path):

    archive_match = ARCHIVE_NAME.fullmatch(path.name)

    if not archive_match:

        raise ValueError("Нужен официальный ZIP с маркировкой MR47BE(EU) V2.")

    with zipfile.ZipFile(path) as archive:

        members = [entry for entry in archive.infolist() if entry.filename.lower().endswith(".bin")]

        if len(members) != 1:

            raise ValueError("В ZIP должен быть ровно один файл прошивки BIN.")

        member = members[0]

        bin_match = BIN_NAME.fullmatch(member.filename)

        if not bin_match or archive_match.group(1, 2, 3, 4) != bin_match.group(1, 2, 3, 4):

            raise ValueError("Маркировка BIN не совпадает с моделью или версией архива.")

        if not 0 < member.file_size <= MAX_UPDATE_SIZE:

            raise ValueError("Размер пакета обновления не соответствует формату.")

        with archive.open(member) as stream:

            header = stream.read(4096)

            if b"fw-type:Cloud" not in header:

                raise ValueError("Не найден заголовок пакета обновления Mercusys Cloud.")

            digest = hashlib.sha256(header)

            for block in iter(lambda: stream.read(1024 * 1024), b""):

                digest.update(block)

    version = tuple(map(int, archive_match.group(1, 2, 3)))

    return VendorArchive(path, member.filename, version, bin_match[4], archive_match[5] or "", digest.hexdigest())


def save_vendor_bin(package, destination):

    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".mr47be-", delete=False) as output:

        temporary = Path(output.name)

        try:

            with zipfile.ZipFile(package.path) as archive, archive.open(package.member) as stream:

                shutil.copyfileobj(stream, output)

        except Exception:

            output.close()

            temporary.unlink()

            raise

    try:

        if engine.sha256(temporary) != package.sha256:

            raise ValueError("ZIP изменился после проверки. Выбери его заново.")


        with destination.open("xb") as output:

            try:

                with temporary.open("rb") as stream:

                    shutil.copyfileobj(stream, output)

            except Exception:

                output.close()

                destination.unlink()

                raise

    finally:

        temporary.unlink()


def slot_version(path, kind):

    try:

        if kind == "stock":


            with tempfile.TemporaryDirectory(prefix="mr47be-identify-") as temporary:

                volumes = engine.stock_volume_hashes(path, Path(temporary) / "stock.ubi")

            if [digest for _, digest in volumes] == [BASE_KERNEL, BASE_ROOTFS]:

                return BASE_LABEL

        if kind == "OpenWrt":

            for block, volume, index, _ in engine.ubi_blocks(path):

                if volume == 0 and index == 0:

                    match = re.search(rb"Linux-([0-9]+\.[0-9]+\.[0-9]+)", block[4096:8192])

                    if match:

                        return "Ядро " + match[1].decode("ascii")

    except (OSError, RuntimeError, struct.error):

        pass

    return "Версия не определена"


def snapshot(record, folder):

    return {

        "checked": datetime.now().astimezone().isoformat(timespec="seconds"),

        "active": record["active"],

        "backup": str(folder),

        "slots": {

            slot: {"kind": kind, "version": slot_version(folder / engine.SLOTS[slot][3], kind)}

            for slot, kind in record["slots"].items()

        },

    }


def read_status(directory):

    try:

        data = json.loads((directory / "last-inspection.json").read_text(encoding="utf-8"))

        datetime.fromisoformat(data["checked"])

        if data["active"] in engine.SLOTS and set(data["slots"]) == set(engine.SLOTS):

            for slot in data["slots"].values():

                if not isinstance(slot["kind"], str) or not isinstance(slot["version"], str):

                    return None

            return data

    except (OSError, ValueError, KeyError, TypeError):

        pass

    return None


def save_status(directory, data):

    directory.mkdir(parents=True, exist_ok=True)

    write_json(directory / "last-inspection.json", data)


def backup_workspace(root):

    try:

        state = json.loads((root / "workspace.json").read_text(encoding="utf-8"))

        directory = Path(state["backups"])

        if directory.is_absolute() and directory.is_dir():

            return directory

    except (OSError, KeyError, TypeError, ValueError):

        pass

    return root / "backups"


def write_json(path, data):

    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as output:

        temporary = Path(output.name)

        json.dump(data, output, ensure_ascii=False, indent=2)

    try:

        temporary.replace(path)

    finally:

        if temporary.exists():

            temporary.unlink()


def temporary_ipv4(value):

    address = ipaddress.IPv4Address(value)

    if address.is_unspecified or address.is_loopback or address.is_multicast or address.packed[-1] in (0, 255):

        raise ValueError("Enter a usable host IPv4 address for the temporary /24.")

    return address


def ethernet_source(router, preferred=""):

    address = temporary_ipv4(router)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:

        route.connect((str(address), 69))

        detected = route.getsockname()[0]

    source = temporary_ipv4(preferred or detected)

    if preferred:

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as listener:

            listener.bind((str(source), 0))

    if source == address or source not in ipaddress.IPv4Network(f"{address}/24", strict=False):

        raise ValueError("Адрес ПК и временный адрес роутера должны быть в одной подсети /24.")

    return str(source)


def action_for(kind, destination):

    if kind == "openwrt":

        return {"A": "install-a", "B": "install-b", "A+B": "clean"}[destination]

    if kind == "backup":

        return {"A": "stock-a", "B": "stock-b", "A+B": "stock-both"}[destination]

    if kind == "vendor":

        return "vendor"

    raise ValueError("Выбери источник прошивки.")
