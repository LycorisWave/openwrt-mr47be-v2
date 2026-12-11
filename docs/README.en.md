# OpenWrt for Mercusys MR47BE v2 (IPQ5322 / IPQ5332)

[![ru](https://img.shields.io/badge/lang-ru-green.svg)](../README.md)
[![en](https://img.shields.io/badge/lang-en-blue.svg)](./README.en.md)

OpenWrt port (Linux 6.18.67, `qualcommbe/ipq53xx`) and console installer for the Mercusys MR47BE v2 Wi-Fi 7 router.

Supports UART-less installation directly through the stock Mercusys WebUI, dual-slot NAND management (Slot A / Slot B), stock rollback, and LuCI Wi-Fi 7 MLO configuration.

***

- [Quick Start](#quick-start)
- [Hardware Support](#hardware-support)
- [LuCI & MLO Screenshots](#luci--mlo-screenshots)
- [Installer Modes](#installer-modes)
- [Dual-Slot NAND (A / B) & 100% Mode](#dual-slot-nand-a--b--100-mode)
- [IPQ5322 / IPQ5332 Technical Reference](#ipq5322--ipq5332-technical-reference)
- [Disassembly, UART & Antenna Map (RU)](./DISASSEMBLY.md)
- [Recovery & Stock Rollback](#recovery--stock-rollback)
- [Building from Source](#building-from-source)

***

## Quick Start

1. Download the installer package for your OS (Windows x64/x86/ARM64 or Linux x64/x86/ARM64) from [Releases](../../../releases).
2. Connect your PC via Ethernet to any LAN port on the router.
3. Run `install-openwrt.cmd` (Windows) or `./install-openwrt.sh` (Linux).
4. Pick your interface language (26 European languages + Chinese + Japanese).
5. Select `[1] Mercusys Stock WebUI (HTTP API · no UART)` and enter the router IP and WebUI password.
6. The installer flashes OpenWrt into the inactive NAND slot (leaving stock firmware untouched in the other slot), switches `tp_boot_idx`, and offers a SHA-256 verified NAND backup once OpenWrt boots.

Default OpenWrt address: `http://192.168.1.1` (`root`, empty password).

---

## Hardware Support

| Subsystem | Status | Notes |
|---|---|---|
| 2.4 GHz Wi-Fi (IPQ5332 Q6/WCSS) | Working | `ath12k` AHB, `802.11be`, `0:art` caldata (`0x1000`, `0xf800`) |
| 5 GHz Wi-Fi (QCN6274 PCIe1) | Working | `ath12k` PCI, `802.11be`, up to 160 MHz |
| 6 GHz Wi-Fi (QCN6274 PCIe1) | Working | `ath12k` PCI, `802.11be`, up to 320 MHz, `0:art` (`0x58800`, `0x27800`) |
| Wi-Fi 7 MLO | Working | Hardware WSI (`wifi0` <-> `wifi1`), unified `phy0`, dedicated **Multi-Link (MLO)** LuCI view |
| Roaming & RF tuning | Working | `802.11r/k/v/MBO`, `wifi-nr-sync`, AQL, `fw_ini_cfg.bin`, REO flush fix |
| Ethernet 4 × 2.5GbE | Working | Native `qca8386` DSA driver (`wan`, `lan1..3`), PPE + EDMA RSS (VLAN 4081..4084) |
| Factory MACs | Working | Read from `tp_data` during `preinit` |
| Dual-boot (Slot A / B) | Working | SHA-256 verified flashing, `tp_boot_idx` switching |
| LEDs & Reset button | Working | WAN (31), LAN1 (32), LAN2 (39), LAN3 (24), Green (33), Red (34), Reset (30) |
| `apk` feeds | Working | Nonexistent target feed disabled; official `aarch64_cortex-a53` feeds work without 404 |

---

## LuCI & MLO Screenshots

![LuCI Multi-Link Operation (MLO)](./img/luci-mlo-overview.png)

![MLO Links Configuration](./img/luci-mlo-links.png)

![LuCI Wireless Overview](./img/luci-wireless.png)

---

## Installer Modes

| Mode | Purpose | UART Required? |
|---|---|---|
| `[1] Mercusys Stock WebUI` | Initial install over stock Mercusys firmware (SafeLoader v5 + HTTP API) | No |
| `[2] OpenWrt (SSH)` | Slot management, upgrades, stock rollback, 100% storage mode, SHA-256 backup | No |
| `[3] UART + Ethernet` | TFTP `initramfs` boot into RAM + SSH NAND management | Yes |
| `[4] UART only` | Serial console fallback (`115200 8N1`) | Yes |
| `[5] U-Boot HTTP Recovery` | Flash signed official Mercusys `.zip` via `http://192.168.1.1` (Reset or UART) | Optional |

---

## Dual-Slot NAND (A / B) & 100% Mode

| Slot | MTD | Partition | Size | `tp_boot_idx` |
|---|---|---|---|---|
| Slot A | `mtd12` | `rootfs` | 52.75 MiB | `0` |
| Slot B | `mtd13` | `rootfs_1` | 52.75 MiB | `1` |

**100% OpenWrt mode** formats the unused 52.75 MiB slot as UBIFS (`mr47be_data`) mounted at `/mnt/extra` without touching `0:mibib` or U-Boot (fully reversible).

---

## IPQ5322 / IPQ5332 Technical Reference

Full hardware/register/SMC/memory/GPIO/MTD/SafeLoader table reference:
-> **[IPQ5332-REFERENCE.md](./IPQ5332-REFERENCE.md)**

---

## Recovery & Stock Rollback

- **Over OpenWrt SSH (no UART / no Reset):** Mode `[2]` -> select inactive slot -> `[2] Original Firmware` -> flash UBI or backup, set slot active, reboot.
- **Via U-Boot HTTP Recovery:** Power off, hold `Reset`, power on and hold ~10s -> U-Boot starts `http://192.168.1.1`. Use Mode `[5]` with an official Mercusys `.zip`.
- **Never erase `0:sbl1`, `0:mibib`, `0:qsee`, `0:appsbl`, `0:art`, or `tp_data`.**

---

## Building from Source

```bash
export PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
make -j$(nproc)
```

Generate the SafeLoader v5 transition image for stock WebUI installation:

```bash
python3 installer/mr47be_terminal.py --build-webui path/to/openwrt-...-squashfs-factory.ubi
```
