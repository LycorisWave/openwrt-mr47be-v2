from concurrent.futures import ThreadPoolExecutor, as_completed

from contextlib import contextmanager

from dataclasses import dataclass

import ctypes

import ipaddress

import json

from pathlib import Path

import secrets

import socket

import struct

import subprocess

import sys

import time


@dataclass(frozen=True)

class Adapter:

    index: int

    name: str

    mac: bytes

    addresses: tuple

    up: bool = True


def windows_adapters():

    from ctypes import wintypes


    class SocketAddress(ctypes.Structure):

        _fields_ = [("pointer", ctypes.c_void_p), ("length", ctypes.c_int)]


    class Unicast(ctypes.Structure):

        pass


    Unicast._fields_ = [("head", ctypes.c_uint64), ("next", ctypes.POINTER(Unicast)), ("address", SocketAddress),

                        ("prefix_origin", ctypes.c_int), ("suffix_origin", ctypes.c_int), ("dad", ctypes.c_int),

                        ("valid", wintypes.ULONG), ("preferred", wintypes.ULONG), ("lease", wintypes.ULONG),

                        ("prefix", ctypes.c_ubyte)]


    class AdapterAddress(ctypes.Structure):

        pass


    AdapterAddress._fields_ = [("head", ctypes.c_uint64), ("next", ctypes.POINTER(AdapterAddress)), ("id", ctypes.c_char_p),

                               ("unicast", ctypes.POINTER(Unicast)), ("anycast", ctypes.c_void_p), ("multicast", ctypes.c_void_p),

                               ("dns", ctypes.c_void_p), ("suffix", ctypes.c_wchar_p), ("description", ctypes.c_wchar_p),

                               ("friendly", ctypes.c_wchar_p), ("mac", ctypes.c_ubyte * 8), ("mac_length", wintypes.ULONG),

                               ("flags", wintypes.ULONG), ("mtu", wintypes.ULONG), ("type", wintypes.ULONG), ("status", ctypes.c_int)]

    library = ctypes.WinDLL("iphlpapi")

    query = library.GetAdaptersAddresses

    query.argtypes = [wintypes.ULONG, wintypes.ULONG, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wintypes.ULONG)]

    query.restype = wintypes.ULONG

    size = wintypes.ULONG(16384)

    for _ in range(3):

        storage = ctypes.create_string_buffer(size.value)

        result = query(socket.AF_INET, 0x0E, None, storage, ctypes.byref(size))

        if result != 111:

            break

    if result == 232:

        return []

    if result:

        raise ctypes.WinError(result)

    adapter = ctypes.cast(storage, ctypes.POINTER(AdapterAddress))

    adapters = []

    while adapter:

        item = adapter.contents

        if item.type == 6 and item.mac_length == 6:

            label = f"{item.friendly} ({item.description})"

            if not any(marker in label.lower() for marker in ("loopback", "virtual", "radmin", "tap-", "wireguard", "bluetooth", "hyper-v", "wsl", "npcap")):

                addresses = []

                entry = item.unicast

                while entry:

                    address = entry.contents

                    if address.address.pointer and address.address.length >= 16 and address.dad in (3, 4):

                        raw = ctypes.string_at(address.address.pointer, 16)

                        if raw[:2] == struct.pack("=H", socket.AF_INET):

                            ip_s = socket.inet_ntoa(raw[4:8])

                            if not ip_s.startswith("169.254."):

                                addresses.append(f"{ip_s}/{address.prefix}")

                    entry = address.next

                adapters.append(Adapter(item.head >> 32, label, bytes(item.mac[:6]), tuple(addresses), up=(item.status == 1)))

        adapter = item.next

    adapters.sort(key=lambda a: (not a.up, not bool(a.addresses), a.name.lower()))

    return adapters


def adapters():

    if sys.platform == "win32":

        return windows_adapters()

    if not sys.platform.startswith("linux"):

        raise OSError("Automatic Ethernet configuration is available on Windows and Linux.")

    interfaces = json.loads(subprocess.check_output(["ip", "-j", "-4", "address", "show"], text=True))

    result = []

    for item in interfaces:

        name = item["ifname"]

        device = Path("/sys/class/net") / name

        if item.get("link_type") != "ether" or "LOWER_UP" not in item.get("flags", []) or not (device / "device").exists():

            continue

        if (device / "wireless").exists() or (device / "phy80211").exists():

            continue

        mac = bytes.fromhex((device / "address").read_text().strip().replace(":", ""))

        addresses = tuple(f"{entry['local']}/{entry['prefixlen']}" for entry in item.get("addr_info", []))

        result.append(Adapter(item["ifindex"], name, mac, addresses))

    return result


@contextmanager

def temporary_address(adapter, address):

    interface = ipaddress.IPv4Interface(address)

    if str(interface) in adapter.addresses:

        yield

        return

    if sys.platform == "win32":

        from ctypes import wintypes


        library = ctypes.WinDLL("iphlpapi")

        add = library.AddIPAddress

        add.argtypes = [wintypes.ULONG] * 3 + [ctypes.POINTER(wintypes.ULONG)] * 2

        add.restype = wintypes.DWORD

        remove = library.DeleteIPAddress

        remove.argtypes = [wintypes.ULONG]

        remove.restype = wintypes.DWORD

        context = wintypes.ULONG()

        instance = wintypes.ULONG()

        host, mask = (struct.unpack("=I", part.packed)[0] for part in (interface.ip, interface.netmask))

        status = add(host, mask, adapter.index, ctypes.byref(context), ctypes.byref(instance))

        if status:

            raise ctypes.WinError(status)

        try:

            yield

        finally:

            status = remove(context.value)

            if status and status != 1168:

                raise ctypes.WinError(status)

    else:

        command = ["ip", "address", "add", str(interface), "dev", adapter.name, "valid_lft", "7200"]

        subprocess.run(command, check=True, capture_output=True)

        try:

            yield

        finally:

            subprocess.run(["ip", "address", "del", str(interface), "dev", adapter.name], check=True, capture_output=True)


def dhcp_server(packet, transaction, mac):

    if len(packet) < 241 or packet[0] != 2 or packet[4:8] != transaction or packet[28:34] != mac or packet[236:240] != b"\x63\x82\x53\x63":

        return None

    options = {}

    cursor = 240

    while cursor < len(packet):

        code = packet[cursor]

        cursor += 1

        if code == 255:

            break

        if code == 0:

            continue

        if cursor >= len(packet):

            break

        length = packet[cursor]

        cursor += 1

        if cursor + length > len(packet):

            break

        options[code] = packet[cursor:cursor + length]

        cursor += length

    source = options.get(54, b"")

    return socket.inet_ntoa(bytes(source)) if options.get(53) == b"\x02" and len(source) == 4 else None


def discover_dhcp(adapter, source, seconds=3):

    transaction = secrets.token_bytes(4)

    request = bytearray(240)

    request[:4] = b"\x01\x01\x06\x00"

    request[4:8] = transaction

    request[10:12] = b"\x80\x00"

    request[28:34] = adapter.mac

    request[236:240] = b"\x63\x82\x53\x63"

    request.extend(b"\x35\x01\x01\xff")

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:

        probe.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

        if sys.platform == "win32":

            probe.setsockopt(socket.IPPROTO_IP, 31, struct.pack("!I", adapter.index))

        else:

            probe.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, adapter.name.encode() + b"\x00")

        probe.bind(("", 68))

        probe.sendto(request, (str(ipaddress.IPv4Interface(source).network.broadcast_address), 67))

        deadline = time.monotonic() + seconds

        found = set()

        while (remaining := deadline - time.monotonic()) > 0:

            probe.settimeout(remaining)

            try:

                packet, peer = probe.recvfrom(1472)

            except socket.timeout:

                break

            if peer[1] == 67 and (server := dhcp_server(packet, transaction, adapter.mac)):

                found.add(server)

        return found


def local_services(address, source):

    found = []

    for port in (22, 80, 443):

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:

            probe.settimeout(0.35)

            probe.bind((source, 0))

            try:

                probe.connect((str(address), port))

            except OSError:

                continue

            found.append(port)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:

        probe.settimeout(0.35)

        probe.bind((source, 0))

        try:

            probe.sendto(b"\x00\x01.mr47be-presence-probe\x00octet\x00", (str(address), 69))

            reply, peer = probe.recvfrom(1024)

            if peer[0] == str(address) and reply[:2] in (b"\x00\x03", b"\x00\x05", b"\x00\x06"):

                found.append(69)

        except OSError:

            pass

    return found


def scan_local(address, trace=None):

    selected = ipaddress.IPv4Interface(address)

    scope = selected.network

    if not selected.ip.is_private or scope.prefixlen < 22:

        raise ValueError("Select a private LAN prefix of /22 or narrower.")

    peers = [host for host in scope.hosts() if host != selected.ip]

    if trace:

        trace.activity("lan-search", total=len(peers))

    found = []

    with ThreadPoolExecutor(max_workers=48) as pool:

        checks = {pool.submit(local_services, host, str(selected.ip)): host for host in peers}

        for index, result in enumerate(as_completed(checks), start=1):

            if ports := result.result():

                found.append((checks[result], ports))

            if trace:

                trace.advance("lan-search", index)

    return [(str(ip), ports) for ip, ports in sorted(found)]
