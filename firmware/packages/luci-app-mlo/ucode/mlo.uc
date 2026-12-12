'use strict';

const CHAN_WIDTH_MHZ = [ 20, 20, 40, 80, 80, 160, 5, 10, 1, 2, 4, 8, 16, 320 ];

const REG_RULE_FLAGS = {
	no_ofdm:            1 << 0,
	no_cck:             1 << 1,
	no_indoor:          1 << 2,
	no_outdoor:         1 << 3,
	dfs:                1 << 4,
	ptp_only:           1 << 5,
	ptmp_only:          1 << 6,
	no_ir:              1 << 7,
	auto_bw:            1 << 11,
	ir_concurrent:      1 << 12,
	no_ht40minus:       1 << 13,
	no_ht40plus:        1 << 14,
	no_80mhz:           1 << 15,
	no_160mhz:          1 << 16,
	no_he:              1 << 17,
	no_320mhz:          1 << 18,
	no_eht:             1 << 19,
	psd:                1 << 20,
	dfs_concurrent:     1 << 21,
	no_6ghz_vlp_client: 1 << 22,
	no_6ghz_afc_client: 1 << 23,
	allow_6ghz_vlp_ap:  1 << 24,
	allow_20mhz_activity: 1 << 25
};

const DFS_STATES = [ 'usable', 'unavailable', 'available' ];

const DFS_REGIONS = [ 'unset', 'FCC', 'ETSI', 'JP' ];

const NL_BANDS = [ '2g', '5g', '60g', '6g' ];

const BAND_WIDTHS = {
	'2g': [ 20, 40 ],
	'5g': [ 20, 40, 80, 160 ],
	'6g': [ 20, 40, 80, 160, 320 ]
};

const CENTERS_5G = {
	'40':  [ 38, 46, 54, 62, 102, 110, 118, 126, 134, 142, 151, 159, 167, 175 ],
	'80':  [ 42, 58, 106, 122, 138, 155, 171 ],
	'160': [ 50, 114, 163 ]
};

const DEFAULT_CAC_MS = 60000;

export function parse_bool(val) {
	switch (type(val) == 'string' ? lc(val) : val) {
	case true:
	case 1:
	case '1':
	case 'on':
	case 'yes':
	case 'true':
	case 'enabled':
		return true;
	}

	return false;
};

export function to_array(val) {
	if (val == null)
		return [];

	return (type(val) == 'array') ? val : [ val ];
};

export function chan_width_mhz(width) {
	return (type(width) == 'int' && width >= 0) ? (CHAN_WIDTH_MHZ[width] ?? null) : null;
};

export function reg_rule_flags(flags) {
	let rv = [];

	for (let name, bit in REG_RULE_FLAGS)
		if ((flags ?? 0) & bit)
			push(rv, name);

	return rv;
};

export function freq_to_channel(freq) {
	if (freq == 2484)
		return 14;
	if (freq == 5935)
		return 2;
	if (freq >= 2407 && freq < 2484)
		return (freq - 2407) / 5;
	if (freq >= 4910 && freq <= 4980)
		return (freq - 4000) / 5;
	if (freq > 4980 && freq < 5950)
		return (freq - 5000) / 5;
	if (freq >= 5950 && freq <= 7125)
		return (freq - 5950) / 5;
	if (freq >= 58320 && freq <= 70200)
		return (freq - 56160) / 2160;

	return null;
};

export function freq_to_band(freq) {
	if (freq >= 2400 && freq < 2500)
		return '2g';
	if (freq >= 5925 && freq <= 7125)
		return '6g';
	if (freq >= 4900 && freq < 5925)
		return '5g';
	if (freq >= 57000 && freq <= 71000)
		return '60g';

	return null;
};

export function htmode_width(htmode) {
	let m = match(htmode ?? '', /^(NOHT|HT|VHT|HE|EHT)([0-9]+)?/);

	if (!m)
		return null;

	return (m[1] == 'NOHT') ? 20 : +(m[2] ?? 20);
};

export function covered_channels(band, channel, width) {
	channel = +channel;

	if (band != '5g' || !channel || !width || width <= 20)
		return channel ? [ channel ] : [];

	let half = width / 10;

	for (let center in (CENTERS_5G[`${width}`] ?? [])) {
		if (channel <= center - half || channel >= center + half)
			continue;

		let rv = [];

		for (let c = center - half + 2; c <= center + half - 2; c += 4)
			push(rv, c);

		return rv;
	}

	return [ channel ];
};

function reg_rule_for(rules, freq) {
	for (let rule in rules)
		if (freq * 1000 >= rule.freq_range_start && freq * 1000 <= rule.freq_range_end)
			return rule;

	return null;
}

export function decode_reg(reg) {
	if (type(reg) != 'object')
		return null;

	return {
		alpha2: reg.reg_alpha2 ?? null,
		dfs_region: DFS_REGIONS[reg.dfs_region] ?? null,

		wiphy_specific: reg.wiphy != null,
		rules: map(reg.reg_rules ?? [], (r) => ({
			start: (type(r.freq_range_start) == 'int') ? r.freq_range_start / 1000 : null,
			end: (type(r.freq_range_end) == 'int') ? r.freq_range_end / 1000 : null,
			max_bw: (type(r.freq_range_max_bw) == 'int') ? r.freq_range_max_bw / 1000 : null,
			max_eirp: (type(r.power_rule_max_eirp) == 'int') ? r.power_rule_max_eirp / 100 : null,
			cac_time: r.dfs_cac_time ?? null,
			flags: reg_rule_flags(r.reg_rule_flags)
		}))
	};
};

function band_hw_caps(band_name, band) {
	let he_phy = 0, eht_phy = 0, he = false, eht = false;

	for (let ift in band?.iftype_data ?? []) {
		if (type(ift) != 'object' || (ift.iftypes && !ift.iftypes.ap))
			continue;

		if (!ift.he_cap_phy)
			continue;

		he = true;
		he_phy |= ift.he_cap_phy[0] ?? 0;

		if (!ift.eht_cap_phy)
			continue;

		eht = true;
		eht_phy |= ift.eht_cap_phy[0] ?? 0;
	}

	let widths = [ 20 ];

	if (band_name == '2g') {
		if ((he_phy & 0x2) || ((band?.ht_capa ?? 0) & 0x2))
			push(widths, 40);
	}
	else {
		if ((he_phy & 0x4) || ((band?.ht_capa ?? 0) & 0x2))
			push(widths, 40);

		if ((he_phy & 0x4) || (band?.vht_capa ?? 0) > 0)
			push(widths, 80);

		if ((he_phy & 0x18) || (((band?.vht_capa ?? 0) >> 2) & 0x3))
			push(widths, 160);

		if (band_name == '6g' && eht && (eht_phy & 0x2))
			push(widths, 320);
	}

	return { he, eht, widths };
}

function channel_max_width(band_name, freq, rule) {
	let rflags = rule?.reg_rule_flags ?? 0;
	let widths = BAND_WIDTHS[band_name] ?? [ 20 ];
	let mw = widths[length(widths) - 1];

	if (freq.no_320mhz || (rflags & REG_RULE_FLAGS.no_320mhz))
		mw = min(mw, 160);

	if (freq.no_160mhz || (rflags & REG_RULE_FLAGS.no_160mhz))
		mw = min(mw, 80);

	if (freq.no_80mhz || (rflags & REG_RULE_FLAGS.no_80mhz))
		mw = min(mw, 40);

	if ((freq.no_ht40_minus && freq.no_ht40_plus) ||
	    ((rflags & REG_RULE_FLAGS.no_ht40minus) && (rflags & REG_RULE_FLAGS.no_ht40plus)))
		mw = min(mw, 20);

	if (rule && !(rflags & REG_RULE_FLAGS.auto_bw) && rule.freq_range_max_bw > 0)
		mw = min(mw, rule.freq_range_max_bw / 1000);

	return mw;
}

function in_ranges(ranges, freq) {
	if (!length(ranges))
		return true;

	for (let r in ranges)
		if (freq * 1000 >= r.start && freq * 1000 <= r.end)
			return true;

	return false;
}

function band_channels(band_name, band, ranges, reg_rules) {
	let rv = [];

	for (let f in band?.freqs ?? []) {
		if (type(f) != 'object' || !f.freq || f.disabled || !in_ranges(ranges, f.freq))
			continue;

		let rule = reg_rule_for(reg_rules, f.freq);
		let rflags = rule?.reg_rule_flags ?? 0;

		push(rv, {
			channel: freq_to_channel(f.freq),
			freq: f.freq,
			no_ir: !!f.no_ir,
			radar: !!(f.radar || (rflags & REG_RULE_FLAGS.dfs)),
			dfs_state: f.radar ? (DFS_STATES[f.dfs_state] ?? null) : null,
			cac_time: f.radar ? (f.dfs_cac_time ?? rule?.dfs_cac_time ?? DEFAULT_CAC_MS) : null,
			no_he: !!(f.no_he || (rflags & REG_RULE_FLAGS.no_he)),
			no_eht: !!(f.no_eht || (rflags & REG_RULE_FLAGS.no_eht)),
			indoor_only: !!f.indoor_only,
			max_txpower: (f.max_tx_power != null) ? f.max_tx_power / 100 : null,
			max_width: channel_max_width(band_name, f, rule)
		});
	}

	return rv;
}

export function match_phy(dev, sysfs) {
	let phys = sort(keys(sysfs ?? {}), (a, b) => (sysfs[a].index ?? 0) - (sysfs[b].index ?? 0));

	for (let path in to_array(dev?.path)) {
		if (!path)
			continue;

		let parts = split(path, '+');
		let hits = filter(phys, (p) => {
			let devpath = sysfs[p].device ?? '';
			return length(devpath) >= length(parts[0]) && substr(devpath, -length(parts[0])) == parts[0];
		});
		let hit = hits[(parts[1] != null && match(`${parts[1]}`, /^[0-9]+$/)) ? int(parts[1]) : 0];

		if (hit)
			return hit;
	}

	if (dev?.macaddr)
		for (let p in phys)
			if (lc(sysfs[p].macaddress ?? '') == lc(dev.macaddr))
				return p;

	if (dev?.phy && sysfs?.[dev.phy])
		return dev.phy;

	return null;
};

function wifi_devices(uci) {
	let rv = [];

	for (let name, s in uci ?? {})
		if (s?.['.type'] == 'wifi-device')
			push(rv, { ...s, '.name': s['.name'] ?? name });

	return sort(rv, (a, b) => (a['.index'] ?? 0) - (b['.index'] ?? 0));
}

export function radio_map(uci, sysfs) {
	let rv = {};

	for (let dev in wifi_devices(uci)) {
		let phy = match_phy(dev, sysfs);

		rv[dev['.name']] = {
			phy,
			wiphy: phy ? (sysfs[phy].index ?? null) : null,
			radio: (dev.radio != null && match(`${dev.radio}`, /^[0-9]+$/)) ? int(dev.radio) : null,
			band: dev.band ?? null
		};
	}

	return rv;
};

function country_state(radios) {
	let values = {}, missing = [], world = [];

	for (let r in radios) {
		let cc = uc(r.country ?? '');

		if (cc == '')
			push(missing, r.section);
		else if (cc == '00')
			push(world, r.section);

		values[cc] ??= [];
		push(values[cc], r.section);
	}

	return {
		missing,
		world,
		values,
		consistent: !length(missing) && !length(world) && length(keys(values)) == 1
	};
}

export function build_capabilities(raw) {
	let rmap = radio_map(raw.uci, raw.sysfs);
	let devs = wifi_devices(raw.uci);
	let phys = [];

	for (let wiphy in raw.wiphys ?? []) {
		if (type(wiphy) != 'object' || wiphy.wiphy == null)
			continue;

		let name = wiphy.wiphy_name ?? `phy${wiphy.wiphy}`;
		let reg_raw = raw.regs?.[`${wiphy.wiphy}`] ?? raw.regs?.global;
		let reg = decode_reg(reg_raw);
		let nl_radios = filter(wiphy.radios ?? [], (r) => type(r) == 'object');
		let radios = [];

		for (let dev in devs) {
			let m = rmap[dev['.name']];

			if (m.phy != name)
				continue;

			let nl_radio = (m.radio != null)
				? filter(nl_radios, (r) => r.index == m.radio)[0]
				: (length(nl_radios) <= 1 ? nl_radios[0] : null);

			let ranges = map(nl_radio?.freq_ranges ?? [], (r) => ({ start: r.start, end: r.end }));
			let band_name = dev.band;
			let band = null;

			for (let i, b in wiphy.wiphy_bands ?? [])
				if (NL_BANDS[i] == band_name)
					band = b;

			let hw = band ? band_hw_caps(band_name, band) : { he: false, eht: false, widths: [] };
			let channels = band ? band_channels(band_name, band, ranges, reg_raw?.reg_rules ?? []) : [];
			let usable = filter(channels, (c) => !c.no_ir && !c.no_eht);
			let widths = filter(hw.widths, (w) =>
				index(BAND_WIDTHS[band_name] ?? [], w) >= 0 &&
				length(filter(usable, (c) => c.max_width >= w)) > 0);
			let reasons = [];

			if (!band)
				push(reasons, 'band_unsupported');
			else if (!hw.eht)
				push(reasons, 'no_eht_hw');

			if (m.radio == null || (length(nl_radios) > 1 && !nl_radio))
				push(reasons, 'no_radio_index');

			if (band && !length(channels))
				push(reasons, 'no_channels');
			else if (band && hw.eht && !length(usable))
				push(reasons, length(filter(channels, (c) => !c.no_eht)) ? 'no_usable_channels' : 'no_eht_region');

			let max_tx = null;
			for (let c in usable)
				if (c.max_txpower != null && (max_tx == null || c.max_txpower > max_tx))
					max_tx = c.max_txpower;

			push(radios, {
				section: dev['.name'],
				index: m.radio,
				band: band_name,
				freq_ranges: map(ranges, (r) => [ r.start / 1000, r.end / 1000 ]),
				disabled: parse_bool(dev.disabled),
				country: dev.country ?? null,
				he: hw.he,
				eht: hw.eht,
				widths,
				channels,
				max_txpower: max_tx,
				mlo_ok: !length(reasons),
				reasons
			});
		}

		let eligible = filter(radios, (r) => r.mlo_ok);
		let reason = null;

		if (length(nl_radios) < 2 && length(filter(radios, (r) => r.index != null)) > 1)
			reason = 'no_radio_info';
		else if (length(nl_radios) < 2)
			reason = 'single_radio';
		else if (length(filter(radios, (r) => r.eht)) < 2)
			reason = 'no_eht_hw';
		else if (length(eligible) < 2)
			reason = length(filter(radios, (r) => index(r.reasons, 'no_eht_region') >= 0)) ? 'no_eht_region' : 'too_few_radios';

		push(phys, {
			name,
			wiphy: wiphy.wiphy,
			path: (length(radios) ? filter(devs, (d) => d['.name'] == radios[0].section)[0]?.path : null) ?? null,
			multi_radio: length(nl_radios) > 1,
			radios,
			reg,
			country: country_state(radios),
			mlo_ok: reason == null,
			reason
		});
	}

	let unmatched = [];
	for (let dev in devs)
		if (!rmap[dev['.name']].phy)
			push(unmatched, dev['.name']);

	let supported = length(filter(phys, (p) => p.mlo_ok)) > 0;
	let reason = null;

	if (!length(raw.wiphys))
		reason = 'no_wiphy';
	else if (!supported)
		reason = (filter(phys, (p) => p.multi_radio || p.reason == 'no_radio_info')[0] ?? phys[0])?.reason ?? 'no_wiphy';

	return {
		supported,
		reason,
		phys,
		unmatched
	};
};

export function mld_sections(uci) {
	let rv = [];

	for (let name, s in uci ?? {}) {
		if (s?.['.type'] != 'wifi-iface' || !parse_bool(s.mlo))
			continue;

		if (s.mode != null && s.mode != 'ap')
			continue;

		push(rv, { ...s, '.name': s['.name'] ?? name });
	}

	return sort(rv, (a, b) => (a['.index'] ?? 0) - (b['.index'] ?? 0));
};

function find_freq(wiphy, freq) {
	for (let band in wiphy?.wiphy_bands ?? [])
		for (let f in band?.freqs ?? [])
			if (f?.freq == freq)
				return f;

	return null;
}

function channel_freq(band, channel) {
	channel = +channel;

	if (!channel)
		return null;

	switch (band) {
	case '2g':
		return (channel == 14) ? 2484 : 2407 + channel * 5;
	case '5g':
		return 5000 + channel * 5;
	case '6g':
		return (channel == 2) ? 5935 : 5950 + channel * 5;
	}

	return null;
}

function dfs_link_state(dev, wiphy) {
	if (!wiphy || dev.band != '5g')
		return null;

	let covered = covered_channels(dev.band, dev.channel, htmode_width(dev.htmode) ?? 20);
	let state = null, cac_time = 0;

	for (let c in covered) {
		let f = find_freq(wiphy, channel_freq(dev.band, c));

		if (!f?.radar)
			continue;

		if (f.dfs_state == 1)
			return { state: 'radar' };

		if (f.dfs_state != 2) {
			state = 'cac';
			cac_time = max(cac_time, f.dfs_cac_time ?? DEFAULT_CAC_MS);
		}
	}

	return state ? { state, cac_time } : null;
}

export function build_status(raw) {
	let rv = [];

	for (let s in mld_sections(raw.uci)) {
		let devices = to_array(s.device);
		let iface_disabled = parse_bool(s.disabled);
		let ifname = null, radio_state = {};

		for (let radio, rs in raw.wstatus ?? {}) {
			radio_state[radio] = rs;

			for (let ifc in rs?.interfaces ?? [])
				if (ifc?.section == s['.name'] && ifc.ifname)
					ifname ??= ifc.ifname;
		}

		let nl = ifname ? raw.ifaces?.[ifname] : null;
		let nl_links = {};

		for (let l in nl?.mlo_links ?? [])
			if (type(l) == 'object' && l.link_id != null)
				nl_links[`${l.link_id}`] = l;

		let links = [];

		for (let devname in devices) {
			let dev = raw.uci?.[devname];
			let rinfo = raw.radios?.[devname] ?? {};
			let link = {
				device: devname,
				radio: rinfo.radio ?? null,
				band: dev?.band ?? rinfo.band ?? null,
				channel: dev?.channel ?? null,
				htmode: dev?.htmode ?? null,
				state: 'down',
				reason: null
			};

			let nll = (rinfo.radio != null) ? nl_links[`${rinfo.radio}`] : null;

			if (dev?.['.type'] != 'wifi-device') {
				link.reason = 'no_radio';
			}
			else if (iface_disabled) {
				link.state = 'disabled';
				link.reason = 'iface_disabled';
			}
			else if (parse_bool(dev.disabled)) {
				link.state = 'disabled';
				link.reason = 'radio_disabled';
			}
			else if (nll) {
				let width = chan_width_mhz(nll.channel_width);

				link.state = nll.mlo_link_disabled ? 'down' : 'up';
				link.reason = nll.mlo_link_disabled ? 'link_disabled' : null;
				link.link_id = nll.link_id;
				link.mac = nll.mac ?? null;
				link.freq = nll.wiphy_freq ?? null;
				link.channel = nll.wiphy_freq ? freq_to_channel(nll.wiphy_freq) : link.channel;
				link.band = nll.wiphy_freq ? freq_to_band(nll.wiphy_freq) : link.band;
				link.width = width;
				link.center_freq1 = nll.center_freq1 ?? null;
				link.center_freq2 = nll.center_freq2 ?? null;
				link.txpower = (nll.wiphy_tx_power_level != null) ? nll.wiphy_tx_power_level / 100 : null;
				link.punct_bitmap = nll.punct_bitmap ?? null;
			}
			else {
				let dfs = dfs_link_state(dev, raw.wiphys?.[`${rinfo.wiphy}`]);
				let rs = radio_state[devname];

				if (dfs?.state == 'cac') {
					link.state = 'cac';
					link.reason = 'cac';
					link.cac_time = dfs.cac_time;
				}
				else if (dfs?.state == 'radar') {
					link.reason = 'radar_detected';
				}
				else if (rs?.pending) {
					link.state = 'starting';
					link.reason = 'pending';
				}
				else if (rs && !rs.up) {
					link.reason = 'radio_down';
				}
				else if (!ifname || !nl) {
					link.reason = 'iface_missing';
				}
				else if (nl.mlo_links == null) {
					link.reason = 'no_link_info';
				}
				else {
					link.reason = 'not_in_mld';
				}
			}

			push(links, link);
		}

		push(rv, {
			section: s['.name'],
			ssid: s.ssid ?? null,
			disabled: iface_disabled,
			ifname: ifname ?? s.ifname ?? null,
			up: !!nl,
			mld_addr: nl?.mac ?? null,
			radio_mask: nl?.vif_radio_mask ?? null,
			wiphy: nl?.wiphy ?? null,
			hostapd: !!raw.hostapd?.[ifname],
			stations: (ifname && raw.stations?.[ifname] != null) ? raw.stations[ifname] : null,
			links
		});
	}

	return rv;
};

function bitrate(r) {
	if (type(r) != 'object')
		return null;

	let rv = {
		rate: ((r.bitrate32 ?? r.bitrate) != null) ? (r.bitrate32 ?? r.bitrate) * 100 : null,
		mhz: r.width_320 ? 320 : (r.width_160 || r.width_80p80) ? 160 : r.width_80 ? 80
			: (r.width_40 || r['40_mhz_width']) ? 40 : r.width_10 ? 10 : r.width_5 ? 5 : 20
	};

	if (r.eht_mcs != null) {
		rv.mode = 'eht';
		rv.mcs = r.eht_mcs;
		rv.nss = r.eht_nss ?? null;
		rv.gi = r.eht_gi ?? null;
	}
	else if (r.he_mcs != null) {
		rv.mode = 'he';
		rv.mcs = r.he_mcs;
		rv.nss = r.he_nss ?? null;
		rv.gi = r.he_gi ?? null;
		rv.dcm = r.he_dcm ?? null;
	}
	else if (r.vht_mcs != null) {
		rv.mode = 'vht';
		rv.mcs = r.vht_mcs;
		rv.nss = r.vht_nss ?? null;
		rv.short_gi = !!r.short_gi;
	}
	else if (r.mcs != null) {
		rv.mode = 'ht';
		rv.mcs = r.mcs;
		rv.short_gi = !!r.short_gi;
	}
	else {
		rv.mode = 'legacy';
	}

	return rv;
}

export function build_station(sta) {
	let si = sta?.sta_info ?? {};
	let rv = {
		mac: sta?.mac ?? null,
		mld_addr: sta?.mld_addr ?? null,
		link_id: sta?.mlo_link_id ?? null,
		signal: si.signal ?? null,
		signal_avg: si.signal_avg ?? null,
		rx_rate: bitrate(si.rx_bitrate),
		tx_rate: bitrate(si.tx_bitrate),
		rx_bytes: si.rx_bytes64 ?? si.rx_bytes ?? null,
		tx_bytes: si.tx_bytes64 ?? si.tx_bytes ?? null,
		rx_packets: si.rx_packets ?? null,
		tx_packets: si.tx_packets ?? null,
		connected_time: si.connected_time ?? null,
		inactive_time: si.inactive_time ?? null,
		links: null
	};

	if (type(sta?.mlo_links) == 'array' && length(sta.mlo_links)) {
		rv.links = [];

		for (let l in sta.mlo_links)
			if (type(l) == 'object')
				push(rv.links, {
					link_id: l.link_id ?? null,
					mac: l.mac ?? null,
					freq: l.wiphy_freq ?? null
				});
	}

	return rv;
};
