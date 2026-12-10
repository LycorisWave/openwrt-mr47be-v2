#!/bin/sh

MR47BE_IMAGE_DIR='sysupgrade-mercusys_mr47be-v2'

mr47be_check_layout() {
	[ "$(board_name)" = mercusys,mr47be-v2 ] &&
		grep -qx 'mtd8: 00080000 00020000 "0:appsblenv"' /proc/mtd &&
		grep -qx 'mtd12: 034c0000 00020000 "rootfs"' /proc/mtd &&
		grep -qx 'mtd13: 034c0000 00020000 "rootfs_1"' /proc/mtd
}

mr47be_get_slot() {
	local slot
	slot="$(fw_printenv -n tp_boot_idx)" || return 1
	case "$slot" in
	0|1) printf '%s\n' "$slot" ;;
	*) echo "Unexpected boot slot: $slot" >&2; return 1 ;;
	esac
}

mr47be_set_slot() {
	local current
	current="$(mr47be_get_slot)" || return 1
	[ "$current" = "$1" ] && return 0
	fw_setenv tp_boot_idx "$1" && sync &&
		[ "$(mr47be_get_slot)" = "$1" ]
}

mr47be_target_slot() {
	local slot
	if [ -f /tmp/mr47be-target-slot ]; then
		slot="$(cat /tmp/mr47be-target-slot)"
	elif grep -Eq '(^| )ubi\.mtd=rootfs_1( |$)' /proc/cmdline; then
		slot=1
	else
		slot=0
	fi
	case "$slot" in
	0|1|both) printf '%s\n' "$slot" ;;
	*) return 1 ;;
	esac
}

mr47be_extract_image() {
	local image="$1" dir="$2" kernel_size rootfs_size
	tar xOf "$image" "$MR47BE_IMAGE_DIR/CONTROL" > "$dir/control" &&
		tar xOf "$image" "$MR47BE_IMAGE_DIR/kernel" > "$dir/kernel" &&
		tar xOf "$image" "$MR47BE_IMAGE_DIR/root" > "$dir/root" || return 1
	[ -s "$dir/control" ] || return 1
	kernel_size="$(wc -c < "$dir/kernel")"
	rootfs_size="$(wc -c < "$dir/root")"
	[ "$kernel_size" -gt 0 ] && [ "$kernel_size" -le 6242304 ] &&
		[ "$rootfs_size" -gt 0 ] && [ "$((kernel_size + rootfs_size))" -le 50331648 ] &&
		[ "$(get_magic_long "$dir/kernel")" = d00dfeed ] &&
		[ "$(get_magic_long "$dir/root")" = 68737173 ] &&
		dumpimage -l "$dir/kernel" > "$dir/fit" &&
		grep -Fq "Default Configuration: 'config@mi01.6'" "$dir/fit" &&
		! grep -Fq 'RAMDisk Image' "$dir/fit"
}

mr47be_check_image() {
	(
		local dir
		mr47be_check_layout && mr47be_get_slot >/dev/null &&
			mr47be_target_slot >/dev/null || {
			echo "MR47BE NAND layout or boot environment could not be verified"
			exit 1
		}
		dir="$(mktemp -d /tmp/mr47be-check.XXXXXX)" || exit 1
		trap 'rm -rf "$dir"' EXIT
		mr47be_extract_image "$1" "$dir" || {
			echo "Invalid MR47BE v2 sysupgrade image"
			exit 1
		}
	)
}

mr47be_write_volume() {
	local ubi="$1" id="$2" name="$3" payload="$4"
	local size want got
	size="$(wc -c < "$payload")"
	want="$(sha256sum "$payload")" || return 1
	ubimkvol "/dev/$ubi" -n "$id" -N "$name" -s "$size" &&
		ubi_mknod "/sys/class/ubi/${ubi}_$id" &&
		ubiupdatevol "/dev/${ubi}_$id" "$payload" || return 1
	got="$(head -c "$size" "/dev/${ubi}_$id" | sha256sum)" || return 1
	[ "${want%% *}" = "${got%% *}" ]
}

mr47be_write_slot() {
	local dir="$1" slot="$2" ubi part mtd fallback
	case "$slot" in
	0) part=rootfs; mtd=12; fallback=1 ;;
	1) part=rootfs_1; mtd=13; fallback=0 ;;
	*) return 1 ;;
	esac

	mr47be_set_slot "$fallback" || return 1
	nand_detach_ubi "$part" && ubiformat "/dev/mtd$mtd" -y &&
		ubiattach -m "$mtd" || return 1
	ubi="$(nand_find_ubi "$part")" || return 1
	[ -n "$ubi" ] || return 1

	mr47be_write_volume "$ubi" 0 kernel "$dir/kernel" &&
		mr47be_write_volume "$ubi" 1 ubi_rootfs "$dir/root" &&
		ubimkvol "/dev/$ubi" -n 2 -N rootfs_data -m &&
		ubi_mknod "/sys/class/ubi/${ubi}_2" &&
		CI_UBIPART="$part" nand_do_restore_config &&
		sync && mr47be_set_slot "$slot"
}

mr47be_install_slot() {
	(
		local dir slot active
		mr47be_check_layout || exit 1
		slot="$(mr47be_target_slot)" || exit 1
		dir="$(mktemp -d /tmp/mr47be-upgrade.XXXXXX)" || exit 1
		trap 'rm -rf "$dir"' EXIT
		mr47be_extract_image "$1" "$dir" || exit 1

		if [ "$slot" = both ]; then
			active="$(mr47be_get_slot)" || exit 1
			if [ -f /tmp/sysupgrade.tgz ]; then
				cp /tmp/sysupgrade.tgz "$dir/config" || exit 1
			fi
			mr47be_write_slot "$dir" "$((1 - active))" || exit 1
			if [ -f "$dir/config" ]; then
				cp "$dir/config" /tmp/sysupgrade.tgz || exit 1
			fi
			mr47be_write_slot "$dir" "$active" && mr47be_set_slot 0 || exit 1
			slot=0
		else
			mr47be_write_slot "$dir" "$slot" || exit 1
		fi
		printf 'MR47BE_SLOT_%s_VERIFIED\n' "$slot"
	)
}
