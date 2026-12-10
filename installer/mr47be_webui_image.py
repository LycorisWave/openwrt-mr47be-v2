# Спасибо circassionnart
import argparse

import hashlib

from pathlib import Path

import struct


PEB_SIZE = 0x20000

SLOT_BYTES = 0x34C0000

HEADER_SIZE = 0x1014

PTN_HDR_SIZE = 44

MD5_SALT = bytes.fromhex("7a2b15ed9b98596de504ab44ac2a9f4e")


DEFAULT_SUPPORT_LIST = (

    "SupportList:\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:45550000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:41530000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:53470000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:55530000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:52550000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:41550000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:484b0000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:4a500000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:4b520000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:43410000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:42520000}\n"

    "{product_name:MR47BE,product_ver:2.0.0,special_id:54520000}\n"

).encode("ascii")


DEFAULT_SOFT_VERSION = (

    "soft_ver:9.9.9 Build 20261210 rel.99999\n"

    "fw_id:00000000000000000000000000000000\n"

).encode("ascii")


def _pack_ptn_table(entries):

    chunks = []

    cursor = 0

    for idx, (name, payload) in enumerate(entries):

        name_bytes = name.encode("ascii")

        if len(name_bytes) >= 32:

            raise ValueError(f"Partition name too long: {name}")

        data_off = cursor + PTN_HDR_SIZE

        data_len = len(payload)

        is_last = idx == len(entries) - 1

        next_off = 0 if is_last else data_off + data_len

        hdr = struct.pack(">32sIII", name_bytes.ljust(32, b"\x00"), data_off, next_off, data_len)

        chunks.append(hdr)

        chunks.append(payload)

        cursor = data_off + data_len

    return b"".join(chunks)


def build_webui_image(ubi_path, out_path, support_list=DEFAULT_SUPPORT_LIST, soft_version=DEFAULT_SOFT_VERSION):

    ubi_data = Path(ubi_path).read_bytes()

    if len(ubi_data) < 4096 or ubi_data[:4] != b"UBI#":

        raise ValueError(f"{ubi_path} is not a valid UBI image (missing UBI# magic).")

    if len(ubi_data) > SLOT_BYTES:

        raise ValueError(f"UBI image ({len(ubi_data)} B) exceeds slot size ({SLOT_BYTES} B).")


    rem = len(ubi_data) % PEB_SIZE

    if rem:

        ubi_data = ubi_data + (b"\xff" * (PEB_SIZE - rem))

    if len(ubi_data) > SLOT_BYTES:

        raise ValueError(f"PEB-aligned UBI image ({len(ubi_data)} B) exceeds slot size ({SLOT_BYTES} B).")


    ptn_table = _pack_ptn_table([

        ("support-list", support_list),

        ("soft-version", soft_version),

    ])


    hdr_pad = b"\xff" * (HEADER_SIZE - 20)

    body = hdr_pad + ptn_table + ubi_data

    total_len = 20 + len(body)

    digest = hashlib.md5(MD5_SALT + body).digest()

    image = struct.pack(">I", total_len) + digest + body


    out = Path(out_path)

    out.parent.mkdir(parents=True, exist_ok=True)

    out.write_bytes(image)

    info = verify_webui_image(out)

    return info


def verify_webui_image(path):

    data = Path(path).read_bytes()

    if len(data) <= 0x1813 or len(data) > 0x8001814:

        raise ValueError(f"File length {len(data)} out of nvrammanager bounds.")


    hdr_len = struct.unpack_from(">I", data, 0)[0]

    if hdr_len != len(data):

        raise ValueError(f"Header length {hdr_len} does not match file size {len(data)}.")


    if data[0x14:0x14 + 13] == b"fw-type:Cloud":

        raise ValueError("Image has fw-type:Cloud header (would require RSA signature).")


    expected_md5 = data[4:20]

    actual_md5 = hashlib.md5(MD5_SALT + data[20:]).digest()

    if actual_md5 != expected_md5:

        raise ValueError(f"MD5 mismatch: header={expected_md5.hex()} computed={actual_md5.hex()}")


    buf = data[HEADER_SIZE:]

    off = 0

    seen = {}

    while True:

        if off + PTN_HDR_SIZE > len(buf):

            raise ValueError("Truncated fwup-ptn entry.")

        raw_name, data_off, next_off, data_len = struct.unpack_from(">32sIII", buf, off)

        name = raw_name.split(b"\x00", 1)[0].decode("ascii", errors="strict")

        if not name:

            raise ValueError("Empty partition name in fwup-ptn table.")

        if data_off + data_len > len(buf):

            raise ValueError(f"Partition {name!r} extends past EOF.")

        seen[name] = buf[data_off:data_off + data_len]

        if next_off == 0:

            ubi_rel = data_off + data_len

            break

        if data_off + data_len != next_off:

            raise ValueError(f"Partition {name!r} chain broken: {data_off}+{data_len} != {next_off}")

        off = next_off


    if "support-list" not in seen or not seen["support-list"].startswith(b"SupportList:"):

        raise ValueError("Missing or invalid support-list partition.")

    if "soft-version" not in seen or not seen["soft-version"].startswith(b"soft_ver:"):

        raise ValueError("Missing or invalid soft-version partition.")


    ubi_abs = HEADER_SIZE + ubi_rel

    ubi_size = len(data) - ubi_abs

    if ubi_size <= 0 or ubi_size % PEB_SIZE != 0 or ubi_size > SLOT_BYTES:

        raise ValueError(f"Invalid UBI size {ubi_size} (must be >0, <=slot, multiple of {PEB_SIZE}).")

    if data[ubi_abs:ubi_abs + 4] != b"UBI#":

        raise ValueError(f"Missing UBI# magic at offset 0x{ubi_abs:x}.")


    return {

        "path": str(path),

        "size": len(data),

        "md5": actual_md5.hex(),

        "sha256": hashlib.sha256(data).hexdigest(),

        "ubi_offset": ubi_abs,

        "ubi_size": ubi_size,

        "ubi_pebs": ubi_size // PEB_SIZE,

        "partitions": list(seen.keys()),

    }


def main():

    parser = argparse.ArgumentParser(description="Build or verify MR47BE v2 stock-WebUI transition image.")

    parser.add_argument("input", help="Input squashfs-factory.ubi (or .bin with --verify)")

    parser.add_argument("output", nargs="?", help="Output mr47be-factory-webui.bin")

    parser.add_argument("--verify", action="store_true", help="Verify an existing transition .bin")

    args = parser.parse_args()


    if args.verify:

        info = verify_webui_image(args.input)

        print("VERIFIED OK:")

    else:

        if not args.output:

            raise SystemExit("Specify output path (e.g. mr47be-factory-webui.bin).")

        info = build_webui_image(args.input, args.output)

        print("BUILT & VERIFIED OK:")

    for k, v in info.items():

        if k == "ubi_offset":

            print(f"  {k}: 0x{v:x} ({v})")

        else:

            print(f"  {k}: {v}")


if __name__ == "__main__":

    main()
