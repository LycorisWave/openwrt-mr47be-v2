#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
EXPECTED_REV="b442595547"

if [ ! -f "rules.mk" ] || [ ! -d "target/linux/qualcommbe" ]; then
    echo "Error: run this script from the root of openwrt-flint3." >&2
    exit 1
fi

CUR_REV="$(git rev-parse --short=10 HEAD 2>/dev/null || true)"
if [ "$CUR_REV" != "$EXPECTED_REV" ]; then
    echo "Warning: expected openwrt-flint3 commit $EXPECTED_REV, got '${CUR_REV:-unknown}'." >&2
    echo "Run: git checkout $EXPECTED_REV" >&2
    if [ "${ALLOW_ANY_REV:-0}" != "1" ]; then
        exit 1
    fi
fi

if [ ! -f "$SCRIPT_DIR/openwrt-tree-overlay.tar.xz" ] || [ ! -f "$SCRIPT_DIR/openwrt-tree-deleted.txt" ]; then
    echo "Error: missing overlay files in $SCRIPT_DIR" >&2
    exit 1
fi

echo "Removing obsolete files from base tree..."
while IFS= read -r rel; do
    [ -n "$rel" ] && rm -f "$rel"
done < "$SCRIPT_DIR/openwrt-tree-deleted.txt"

echo "Extracting MR47BE v2 overlay (kernel 6.18.67 + patches + firmware)..."
tar -xJf "$SCRIPT_DIR/openwrt-tree-overlay.tar.xz"

BASE="target/linux/qualcommbe/ipq53xx/base-files"
if [ -d "$BASE" ]; then
    find "$BASE" -type d -exec chmod 0755 {} +
    find "$BASE" -type f -exec chmod 0644 {} +
    for d in "$BASE/etc/init.d" "$BASE/etc/uci-defaults" "$BASE/etc/board.d" "$BASE/usr/sbin" "$BASE/etc/hotplug.d"; do
        [ -d "$d" ] && find "$d" -type f -exec chmod 0755 {} +
    done
    [ -f "$BASE/usr/share/ucode/mr47be/wifi-nr-sync.uc" ] && chmod 0755 "$BASE/usr/share/ucode/mr47be/wifi-nr-sync.uc"
fi

if [ ! -f ".config" ] || [ "${1:-}" = "--force-config" ]; then
    cp "$SCRIPT_DIR/config/dot-config" .config
    echo "Installed $SCRIPT_DIR/config/dot-config -> .config"
else
    echo "Existing .config kept (pass --force-config to overwrite)."
fi

echo "Done. Next steps:"
echo "  make defconfig"
echo "  make menuconfig   # optional: add kmod-* or packages"
echo "  export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
echo "  make -j\$(nproc)"
