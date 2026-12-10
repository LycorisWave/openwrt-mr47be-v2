#!/usr/bin/env python3
import argparse

from pathlib import Path

import sys

import traceback


import mr47be_engine as engine

import mr47be_flow as flow

import mr47be_i18n as i18n

import mr47be_session as session

import mr47be_tui as tui

import mr47be_webui_image as webui_img


def parse_args(argv=None):

    parser = argparse.ArgumentParser(

        description="Mercusys MR47BE v2 OpenWrt Console Installer (WebUI / SSH / UART / U-Boot HTTP)."

    )

    parser.add_argument("--lang", choices=sorted(i18n.LANG_CODES), default=None, help="Pre-select interface language.")

    parser.add_argument("--backup-dir", type=Path, default=engine.ROOT / "backups", help="Directory for router backups.")

    parser.add_argument("--logs-dir", type=Path, default=engine.ROOT / "logs", help="Directory for session logs.")

    parser.add_argument("--status", action="store_true", help="Print local firmware image status and exit.")

    parser.add_argument("--setup", action="store_true", help="Start interactive installer (default).")

    parser.add_argument("--build-webui", metavar="FACTORY_UBI", type=Path, help="Build mr47be-factory-webui.bin from a factory.ubi and exit.")

    return parser.parse_args(argv)


def print_status():

    tui._enable_windows_console()

    print("MR47BE v2 Installer · Local Assets")

    print("=" * 56)

    for name in (flow.WEBUI_IMAGE_NAME, engine.UPGRADE, engine.INITRAMFS, flow.STOCK_UBI_NAME):

        p = engine.ROOT / name

        if p.is_file():

            sha = engine.sha256(p)[:16]

            print(f"  [OK]      {name:28s} {tui.format_bytes(p.stat().st_size):>10s}  sha256:{sha}...")

        else:

            print(f"  [MISSING] {name:28s}")

    print("=" * 56)


def main(argv=None):

    args = parse_args(argv)

    if args.build_webui:

        out = engine.ROOT / flow.WEBUI_IMAGE_NAME

        info = webui_img.build_webui_image(args.build_webui, out)

        print(f"Built & verified: {out} ({info['size']} B, md5={info['md5']}, ubi_offset=0x{info['ubi_offset']:x})")

        return 0

    if args.status:

        print_status()

        return 0


    trace = session.SessionLog(args.logs_dir)

    rc = 0

    try:

        app = flow.InstallerApp(args, trace)

        rc = app.run() or 0

    except KeyboardInterrupt:

        print("\nInterrupted by user.", file=sys.stderr)

        rc = 130

    except Exception as exc:

        trace.log(traceback.format_exc())

        print(f"\nFatal error: {exc}", file=sys.stderr)

        rc = 1

    finally:

        trace.close()


        print(f"\nLogs: {trace.directory}")

    return rc


if __name__ == "__main__":

    raise SystemExit(main())
