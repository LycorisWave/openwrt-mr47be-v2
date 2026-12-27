#!/usr/bin/ucode

'use strict';

import { connect } from 'ubus';
import { cursor } from 'uci';
import { readfile } from 'fs';
import * as uloop from 'uloop';

let socket;
try {
	socket = require('socket');
} catch (e) {
	socket = null;
}

const STEER_PERIOD = 2000;
const SYNC_INTERVAL = 12;
const PEER_TTL = 45;
const MAX_PEERS = 16;
const MAX_BSSES_PER_PEER = 32;
const BCAST_PORT = 47470;
const DEFAULT_COOLDOWN = 60;
const SOFT_TO_FIRM_DELAY = 4;
const SOFT_EXPIRE = 15;
const MIN_WEAK_SAMPLES = 2;
const BEACON_REQ_INTERVAL = 4;
const RCPI_TTL = 10;
const RCPI_MIN_PEER = 90;
const RCPI_MIN_PEER_SOLO = 100;
const RCPI_MIN_DIFF = 20;

let conn;
let sub;
let subscribed = {};
let sock;
let sock_handle;
let host_id = trim(readfile('/sys/class/net/br-lan/address') ?? '') || `${time()}`;
let peers = {};
let managed_bssids = {};
let sta_state = {};
let mac_cooldown = {};
let sta_rcpi = {};
let cached_own = {};
let last_sync_ts = 0;

function nr_key(list)
{
	let keys = map(list ?? [], (e) => join('|', e));
	return join(',', sort(keys));
}

function band_from_freq(freq)
{
	if (type(freq) != 'int' || freq <= 0)
		return '5g';
	if (freq < 2500)
		return '2g';
	if (freq < 5925)
		return '5g';
	return '6g';
}

function channel_from_nr(nr_hex)
{
	if (type(nr_hex) != 'string' || length(nr_hex) < 24)
		return 0;
	return hex(substr(nr_hex, 22, 2));
}

function op_class_20mhz(band, ch)
{
	if (band == '6g')
		return 131;
	if (band == '2g')
		return 81;
	if (ch >= 36 && ch <= 48)
		return 115;
	if (ch >= 52 && ch <= 64)
		return 118;
	if (ch >= 100 && ch <= 144)
		return 121;
	if (ch >= 149 && ch <= 177)
		return 125;
	return 115;
}

function rcpi_to_dbm(rcpi)
{
	return (rcpi / 2.0) - 110.0;
}

function valid_mac(s)
{
	return (type(s) == 'string' && match(s, /^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$/) != null);
}

function valid_hex(s)
{
	return (type(s) == 'string' && length(s) >= 26 && length(s) <= 500 && (length(s) % 2) == 0 && match(s, /^[0-9a-fA-F]+$/) != null);
}

function ensure_subscriber()
{
	if (!conn || sub)
		return;
	try {
		sub = conn.subscriber(function(req) {
			let d = req?.data;
			if (type(d) != 'object')
				return;

			if (req.type == 'beacon-report') {
				let mac = d.address ? lc(d.address) : null;
				let bssid = d.bssid ? lc(d.bssid) : null;
				let rcpi = d.rcpi;
				if (mac && bssid && type(rcpi) == 'int' && rcpi > 0 && rcpi < 220) {
					sta_rcpi[mac] ??= {};
					sta_rcpi[mac][bssid] = { rcpi, ts: time() };
				}
			} else if (req.type == 'bss-transition-response') {
				let mac = d.address ? lc(d.address) : '?';
				let st = d['status-code'] ?? '?';
				let tgt = d['target-bssid'] ?? 'none';
				warn(`wifi-nr-sync: BTM resp from ${mac} status=${st} target=${tgt}\n`);
				if (st == 0 && mac != '?') {

					for (let k in keys(sta_state)) {
						if (index(k, `|${mac}`) > 0) {
							sta_state[k].soft_ts = 0;
							sta_state[k].weak_count = 0;
						}
					}
					mac_cooldown[mac] = time() + DEFAULT_COOLDOWN;
				}
			}
		}, function(id) {

			subscribed = {};
		});
	} catch (e) {
		sub = null;
	}
}

function sync_subscriptions(own)
{
	if (!sub)
		return;
	for (let o, entry in own) {
		if (entry.meta.mlo || subscribed[o])
			continue;
		if (sub.subscribe(o))
			subscribed[o] = true;
	}
	for (let o in keys(subscribed)) {
		if (!own[o])
			delete subscribed[o];
	}
}

function load_ifname_meta()
{
	let by_ifname = {};
	let by_ssid = {};
	let steer_cfg = {
		cross_ap: true,
		enabled: false,
		rssi_2g: -77,
		rssi_5g: -72,
		rssi_6g: -70,
		firm_delta: 4,
		firm_enabled: false,
		cooldown: DEFAULT_COOLDOWN
	};

	try {
		let wstatus = conn?.call('network.wireless', 'status') ?? {};
		for (let rname, r in wstatus) {
			for (let iface in r?.interfaces ?? []) {
				let ifname = iface?.ifname;
				let c = iface?.config ?? {};
				if (!ifname)
					continue;
				let is_mlo = (c.mlo == '1' || c.mlo === true ||
					(type(c.device) == 'array' && length(c.device) > 1) ||
					match(ifname, /^ap-mld/));
				by_ifname[ifname] = {
					mdid: c.mobility_domain ?? '',
					enc: c.encryption ?? '',
					net: type(c.network) == 'array' ? join(',', c.network) : (c.network ?? ''),
					mlo: is_mlo
				};
			}
		}

		let ctx = cursor();
		ctx.load('wireless');
		let all = ctx.get_all('wireless') ?? {};
		for (let name, s in all) {
			if (s?.['.type'] != 'wifi-iface' || !s.ssid)
				continue;
			let is_mlo = (s.mlo == '1' || s.mlo === true ||
				(type(s.device) == 'array' && length(s.device) > 1));
			if (!by_ssid[s.ssid] || !is_mlo) {
				by_ssid[s.ssid] = {
					mdid: s.mobility_domain ?? '',
					enc: s.encryption ?? '',
					net: type(s.network) == 'array' ? join(',', s.network) : (s.network ?? ''),
					mlo: is_mlo
				};
			}
		}

		ctx.load('mr47be');
		let r = ctx.get_all('mr47be', 'roaming') ?? {};
		steer_cfg.cross_ap = (r.cross_ap != '0');
		steer_cfg.enabled = (r.steering == '1');
		steer_cfg.firm_enabled = (r.firm_btm == '1');
		if (r.rssi_2g && match(`${r.rssi_2g}`, /^-?[0-9]+$/))
			steer_cfg.rssi_2g = int(r.rssi_2g);
		if (r.rssi_5g && match(`${r.rssi_5g}`, /^-?[0-9]+$/))
			steer_cfg.rssi_5g = int(r.rssi_5g);
		if (r.rssi_6g && match(`${r.rssi_6g}`, /^-?[0-9]+$/))
			steer_cfg.rssi_6g = int(r.rssi_6g);
		if (r.firm_delta && match(`${r.firm_delta}`, /^[0-9]+$/))
			steer_cfg.firm_delta = int(r.firm_delta);
		if (r.cooldown && match(`${r.cooldown}`, /^[0-9]+$/))
			steer_cfg.cooldown = int(r.cooldown);
	} catch (e) {}

	return { by_ifname, by_ssid, steer_cfg };
}

function collect_local(by_ifname, by_ssid)
{
	let objs = filter(conn.list() ?? [], (o) => match(o, /^hostapd\..+/));
	let own = {};
	let bsses = [];

	for (let o in objs) {
		let ifname = substr(o, 8);
		let r = conn.call(o, 'rrm_nr_get_own');
		let cl = conn.call(o, 'get_clients');
		let freq = cl?.freq ?? 0;
		let band = band_from_freq(freq);

		if (type(r?.value) == 'array' && length(r.value) == 3) {
			let v = r.value;
			let ch = channel_from_nr(v[2]);
			let m = by_ifname[ifname] ?? by_ssid[v[1]] ?? { mdid: '', enc: '', net: '', mlo: false };
			own[o] = { value: v, meta: m, freq, band, channel: ch };
			push(bsses, {
				bssid: lc(v[0]),
				ssid: v[1],
				nr: v[2],
				mdid: m.mdid,
				enc: m.enc,
				net: m.net,
				band,
				channel: ch
			});
		}
	}

	return { own, bsses };
}

function close_socket()
{
	if (sock_handle) {
		try { sock_handle.delete(); } catch (e) {}
		sock_handle = null;
	}
	if (sock) {
		try { sock.close(); } catch (e) {}
		sock = null;
	}
	peers = {};
}

function sanitize_peer_bsses(raw_bsses)
{
	let clean = [];
	for (let pb in raw_bsses) {
		if (length(clean) >= MAX_BSSES_PER_PEER)
			break;
		if (type(pb) != 'object' || !valid_mac(pb.bssid) || !valid_hex(pb.nr))
			continue;
		if (type(pb.ssid) != 'string' || length(pb.ssid) < 1 || length(pb.ssid) > 32)
			continue;
		let ch = (type(pb.channel) == 'int' && pb.channel >= 0 && pb.channel <= 255)
			? pb.channel : channel_from_nr(pb.nr);
		let band = (pb.band == '2g' || pb.band == '5g' || pb.band == '6g') ? pb.band : '';
		push(clean, {
			bssid: lc(pb.bssid),
			ssid: pb.ssid,
			nr: lc(pb.nr),
			mdid: type(pb.mdid) == 'string' ? pb.mdid : '',
			enc: type(pb.enc) == 'string' ? pb.enc : '',
			net: type(pb.net) == 'string' ? pb.net : '',
			band,
			channel: ch
		});
	}
	return clean;
}

function init_socket()
{
	if (!socket || sock)
		return;

	try {
		let s = socket.create(socket.AF_INET, socket.SOCK_DGRAM, 0);
		if (!s)
			return;
		s.setopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1);
		s.setopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1);

		try { s.setopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, 'br-lan'); } catch (e) {}
		if (!s.bind({ address: '0.0.0.0', port: BCAST_PORT })) {
			s.close();
			return;
		}
		sock = s;
		sock_handle = uloop.handle(sock.fileno(), function() {
			try {
				let raw = sock.recv(8192);
				if (!raw)
					return;
				let msg = json(raw);
				if (type(msg) != 'object' || msg.v != 1 || !valid_mac(msg.id) || lc(msg.id) == lc(host_id))
					return;
				if (type(msg.bsses) != 'array')
					return;
				let pid = lc(msg.id);
				if (!peers[pid] && length(keys(peers)) >= MAX_PEERS)
					return;
				let clean = sanitize_peer_bsses(msg.bsses);
				if (!length(clean))
					return;
				peers[pid] = { ts: time(), bsses: clean };
			} catch (e) {}
		}, uloop.ULOOP_READ);
	} catch (e) {
		sock = null;
	}
}

function broadcast_state(bsses)
{
	if (!sock)
		return;
	try {

		let payload = sprintf('%J', { v: 1, id: host_id, bsses });
		sock.send(payload, 0, { address: '255.255.255.255', port: BCAST_PORT });
	} catch (e) {}
}

function compatible(a, b)
{
	if (a.ssid != b.ssid)
		return false;
	if ((a.mdid || b.mdid) && a.mdid != b.mdid)
		return false;
	if ((a.enc || b.enc) && a.enc != b.enc)
		return false;
	if ((a.net || b.net) && a.net != b.net)
		return false;
	return true;
}

function client_supports_btm(info)
{
	let ec = info?.extended_capabilities;
	if (type(ec) != 'array' || length(ec) < 3)
		return false;
	return (ec[2] & 0x08) != 0;
}

function client_rrm_mode(info)
{
	let rrm = info?.rrm;
	if (type(rrm) != 'array' || length(rrm) < 1)
		return -1;
	if (rrm[0] & 0x20) return 1;
	if (rrm[0] & 0x10) return 0;
	if (rrm[0] & 0x40) return 2;
	return -1;
}

function is_mlo_client(info)
{
	return !!(info?.ap_mld_address || info?.mld_address || info?.mlo_links || info?.links);
}

function nr_with_pref(nr_hex)
{
	if (!valid_hex(nr_hex))
		return null;
	let out = substr(nr_hex, 0, 26);
	let pos = 26;
	let total = length(nr_hex);
	let replaced = false;

	while (pos < total) {
		if (pos + 4 > total)
			return null;
		let sid = hex(substr(nr_hex, pos, 2));
		let slen = hex(substr(nr_hex, pos + 2, 2));
		let next_pos = pos + 4 + slen * 2;
		if (next_pos > total)
			return null;
		if (sid == 3 && slen == 1) {
			out += '0301ff';
			replaced = true;
		} else {
			out += substr(nr_hex, pos, next_pos - pos);
		}
		pos = next_pos;
	}
	if (!replaced)
		out += '0301ff';
	if (length(out) > 510)
		return null;
	return out;
}

function find_peer_bsses(entry, now)
{
	let list = [];
	let my_desc = { ssid: entry.value[1], mdid: entry.meta.mdid, enc: entry.meta.enc, net: entry.meta.net };
	for (let pid, p in peers) {
		if ((now - p.ts) > PEER_TTL)
			continue;
		for (let pb in p.bsses) {
			if (!compatible(my_desc, pb))
				continue;
			let nr = nr_with_pref(pb.nr);
			if (nr) {
				push(list, {
					bssid: lc(pb.bssid),
					nr,
					band: pb.band || entry.band,
					channel: pb.channel || channel_from_nr(pb.nr)
				});
			}
		}
	}
	return list;
}

function fresh_rcpi(km, bssid, now)
{
	let rec = sta_rcpi[km]?.[bssid];
	if (!rec || (now - rec.ts) > RCPI_TTL)
		return null;
	return rec.rcpi;
}

function request_beacon_reports(o, mac, mode, entry, peer_bsses)
{
	let ssid = entry.value[1];
	let targets = [];
	if (entry.channel > 0)
		push(targets, { band: entry.band, channel: entry.channel });
	for (let pb in peer_bsses) {
		if (pb.channel > 0)
			push(targets, { band: pb.band, channel: pb.channel });
	}
	for (let t in targets) {
		conn.call(o, 'rrm_beacon_req', {
			addr: mac,
			mode,
			op_class: op_class_20mhz(t.band, t.channel),
			channel: t.channel,
			duration: 30,
			bssid: 'ff:ff:ff:ff:ff:ff',
			ssid,
			reporting_detail: 0
		});
	}
}

function maybe_steer(own, steer_cfg)
{
	if (!steer_cfg.enabled || !steer_cfg.cross_ap)
		return;

	let now = time();
	let active_keys = {};
	let active_macs = {};

	for (let km in keys(mac_cooldown)) {
		if (now >= mac_cooldown[km])
			delete mac_cooldown[km];
	}

	for (let o, entry in own) {
		if (entry.meta.mlo)
			continue;

		let cl = conn.call(o, 'get_clients');
		if (type(cl?.clients) != 'object')
			continue;

		let band = band_from_freq(cl.freq || entry.freq);
		let thresh = (band == '6g') ? steer_cfg.rssi_6g
			: ((band == '5g') ? steer_cfg.rssi_5g : steer_cfg.rssi_2g);
		let firm_thresh = thresh - steer_cfg.firm_delta;
		let my_bssid = lc(entry.value[0]);

		for (let mac, info in cl.clients) {
			let km = lc(mac);
			let sk = `${o}|${km}`;
			active_keys[sk] = true;
			active_macs[km] = true;

			if (!info?.authorized || !client_supports_btm(info) || is_mlo_client(info))
				continue;

			let sig = info?.signal;
			let rx_pkts = info?.packets?.rx ?? 0;

			let st = sta_state[sk];
			if (!st || rx_pkts < st.last_rx_pkts) {

				sta_state[sk] = { weak_count: 0, soft_ts: 0, last_rx_pkts: rx_pkts, last_breq_ts: 0 };
				continue;
			}

			if (st.soft_ts && (now - st.soft_ts) > SOFT_EXPIRE)
				st.soft_ts = 0;

			if (type(sig) != 'int' || sig >= 0 || sig <= -110 || rx_pkts <= st.last_rx_pkts) {
				if (type(sig) != 'int' || sig >= 0 || sig <= -110) {
					st.weak_count = 0;
					st.soft_ts = 0;
				}
				continue;
			}
			st.last_rx_pkts = rx_pkts;

			let peer_bsses = find_peer_bsses(entry, now);
			if (!length(peer_bsses))
				continue;

			if (band != '2g' && sig <= thresh + 2 && (now - st.last_breq_ts) >= BEACON_REQ_INTERVAL) {
				let rmode = client_rrm_mode(info);
				if (rmode >= 0) {
					request_beacon_reports(o, mac, rmode, entry, peer_bsses);
					st.last_breq_ts = now;
				}
			}

			if (sig > thresh) {
				st.weak_count = 0;
				st.soft_ts = 0;
				continue;
			}

			if (mac_cooldown[km] && now < mac_cooldown[km])
				continue;

			st.weak_count++;
			if (st.weak_count < MIN_WEAK_SAMPLES)
				continue;

			let here_rcpi = fresh_rcpi(km, my_bssid, now);
			let best_peer_rcpi = null;
			let soft_cands = [];
			let firm_cands = [];
			for (let pb in peer_bsses) {
				let pr = fresh_rcpi(km, pb.bssid, now);
				if (pr != null && (best_peer_rcpi == null || pr > best_peer_rcpi))
					best_peer_rcpi = pr;
				if (pr != null && here_rcpi != null && pr < here_rcpi)
					continue;
				push(soft_cands, pb.nr);

				if (pr != null && here_rcpi != null && pr >= RCPI_MIN_PEER && (pr - here_rcpi) >= RCPI_MIN_DIFF)
					push(firm_cands, pb.nr);
				else if (pr != null && here_rcpi == null && pr >= RCPI_MIN_PEER_SOLO)
					push(firm_cands, pb.nr);
			}

			if (!length(soft_cands))
				continue;

			let rcpi_info = (best_peer_rcpi != null)
				? sprintf(' peer_dl=%.1fdBm', rcpi_to_dbm(best_peer_rcpi)) +
				  (here_rcpi != null ? sprintf(' here_dl=%.1fdBm', rcpi_to_dbm(here_rcpi)) : '')
				: '';

			if (!st.soft_ts) {
				conn.call(o, 'bss_transition_request', {
					addr: mac,
					disassociation_imminent: false,
					disassociation_timer: 0,
					validity_period: 30,
					abridged: false,
					neighbors: soft_cands
				});
				let err = conn.error();
				if (err) {
					warn(`wifi-nr-sync: soft BTM failed on ${o} for ${mac}: ${err}\n`);
				} else {
					warn(`wifi-nr-sync: soft BTM sent on ${o} (${band}) for ${mac} ul=${sig}<=${thresh}${rcpi_info} cand=${length(soft_cands)}\n`);
					if (steer_cfg.firm_enabled && band != '2g') {
						st.soft_ts = now;
					} else {
						st.weak_count = 0;
						mac_cooldown[km] = now + steer_cfg.cooldown;
					}
				}
			} else if (steer_cfg.firm_enabled && band != '2g' &&
				   (now - st.soft_ts) >= SOFT_TO_FIRM_DELAY &&
				   sig <= firm_thresh && length(firm_cands)) {
				conn.call(o, 'bss_transition_request', {
					addr: mac,
					disassociation_imminent: true,
					disassociation_timer: 15,
					validity_period: 30,
					abridged: true,
					neighbors: firm_cands
				});
				let err = conn.error();
				if (err) {
					warn(`wifi-nr-sync: firm BTM failed on ${o} for ${mac}: ${err}\n`);
				} else {
					warn(`wifi-nr-sync: firm BTM sent on ${o} (${band}) for ${mac} ul=${sig}<=${firm_thresh}${rcpi_info} cand=${length(firm_cands)}\n`);
				}
				st.soft_ts = 0;
				st.weak_count = 0;
				mac_cooldown[km] = now + steer_cfg.cooldown;
			}
		}
	}

	for (let sk in keys(sta_state)) {
		if (!active_keys[sk])
			delete sta_state[sk];
	}
	for (let km in keys(sta_rcpi)) {
		if (!active_macs[km])
			delete sta_rcpi[km];
	}
}

function sync_neighbors(by_ifname, by_ssid, cross_ap)
{
	let now = time();
	for (let pid, p in peers) {
		if ((now - p.ts) > PEER_TTL * 2)
			delete peers[pid];
	}

	let { own, bsses } = collect_local(by_ifname, by_ssid);
	cached_own = own;
	sync_subscriptions(own);

	if (cross_ap)
		broadcast_state(bsses);

	let current_managed = {};
	for (let b in bsses)
		current_managed[b.bssid] = true;
	if (cross_ap) {
		for (let pid, p in peers)
			for (let b in p.bsses)
				if (b?.bssid)
					current_managed[lc(b.bssid)] = true;
	}

	for (let o, entry in own) {
		let v = entry.value;
		let my_bssid = lc(v[0]);
		let my_desc = { ssid: v[1], mdid: entry.meta.mdid, enc: entry.meta.enc, net: entry.meta.net };

		let cur = conn.call(o, 'rrm_nr_list');
		if (type(cur?.list) != 'array')
			continue;

		let want = filter(cur.list, (e) => {
			if (type(e) != 'array' || length(e) < 3)
				return false;
			let eb = lc(e[0]);
			return !managed_bssids[eb] && !current_managed[eb];
		});

		let seen = {};
		for (let e in want)
			seen[lc(e[0])] = true;

		for (let p, pe in own) {
			let w = pe.value;
			let wb = lc(w[0]);
			if (p == o || wb == my_bssid || seen[wb])
				continue;
			if (!compatible(my_desc, { ssid: w[1], mdid: pe.meta.mdid, enc: pe.meta.enc, net: pe.meta.net }))
				continue;
			push(want, w);
			seen[wb] = true;
		}

		if (cross_ap) {
			for (let pid, p in peers) {
				for (let pb in p.bsses) {
					if (!pb?.bssid || !pb?.ssid || !pb?.nr)
						continue;
					let wb = lc(pb.bssid);
					if (wb == my_bssid || seen[wb])
						continue;
					if (!compatible(my_desc, pb))
						continue;
					push(want, [ wb, pb.ssid, pb.nr ]);
					seen[wb] = true;
				}
			}
		}

		if (nr_key(cur.list) == nr_key(want))
			continue;

		conn.call(o, 'rrm_nr_set', { list: want });
		let err = conn.error();
		if (err)
			warn(`wifi-nr-sync: rrm_nr_set failed on ${o}: ${err}\n`);
	}

	managed_bssids = current_managed;
	last_sync_ts = now;
}

function tick()
{
	conn ??= connect();
	if (!conn)
		return;

	ensure_subscriber();

	let { by_ifname, by_ssid, steer_cfg } = load_ifname_meta();
	if (steer_cfg.cross_ap)
		init_socket();
	else
		close_socket();

	let now = time();
	if ((now - last_sync_ts) >= SYNC_INTERVAL || !length(keys(cached_own)))
		sync_neighbors(by_ifname, by_ssid, steer_cfg.cross_ap);

	maybe_steer(cached_own, steer_cfg);
}

uloop.init();
let timer;
timer = uloop.timer(2000, function() {
	try {
		tick();
	} catch (e) {
		warn(`wifi-nr-sync: ${e}\n`);
		conn = null;
		sub = null;
		subscribed = {};
	}
	timer.set(STEER_PERIOD);
});
uloop.run();
