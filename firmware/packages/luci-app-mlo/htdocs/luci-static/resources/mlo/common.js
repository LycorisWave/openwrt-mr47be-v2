'use strict';
'require baseclass';

const BAND_WIDTHS = {
	'2g': [ 20, 40 ],
	'5g': [ 20, 40, 80, 160 ],
	'6g': [ 20, 40, 80, 160, 320 ]
};

const BAND_LABELS = {
	'2g': '2.4',
	'5g': '5',
	'6g': '6',
	'60g': '60'
};

const MLO_ENCRYPTION = [ 'sae', 'sae-compat' ];

const BLOCKING_REASONS = [
	'band_unsupported', 'no_eht_hw', 'no_radio_index', 'no_channels',
	'no_usable_channels', 'no_eht_region'
];

function toArray(val) {
	if (val == null || val === '')
		return [];

	return Array.isArray(val) ? val : [ val ];
}

return baseclass.extend({
	BAND_WIDTHS: BAND_WIDTHS,
	MLO_ENCRYPTION: MLO_ENCRYPTION,
	BLOCKING_REASONS: BLOCKING_REASONS,

	toArray: toArray,

	parseBool(val) {
		return [ '1', 'on', 'yes', 'true', 'enabled' ].indexOf(String(val).toLowerCase()) > -1;
	},

	bandLabel(band) {
		return BAND_LABELS[band] ? '%s GHz'.format(BAND_LABELS[band]) : (band || '?');
	},

	linksLabel(bands) {
		const labels = toArray(bands).map(b => BAND_LABELS[b] ?? '?');

		return labels.length ? '%s GHz'.format(labels.join(' + ')) : '-';
	},

	isMldSection(s) {
		return s != null && this.parseBool(s.mlo) && (s.mode == null || s.mode == 'ap');
	},

	htmodeWidth(htmode) {
		const m = String(htmode ?? '').match(/^(NOHT|HT|VHT|HE|EHT)(\d+)?/);

		if (!m)
			return null;

		return (m[1] == 'NOHT') ? 20 : +(m[2] ?? 20);
	},

	isEHT(htmode) {
		return /^EHT\d+$/.test(htmode ?? '');
	},

	ehtEquivalent(htmode, widths) {
		const want = this.htmodeWidth(htmode) ?? 20;
		const allowed = toArray(widths).filter(w => w <= want).sort((a, b) => a - b);

		return 'EHT%d'.format(allowed.length ? allowed[allowed.length - 1] : 20);
	},

	findRadio(caps, section) {
		for (const phy of caps?.phys ?? [])
			for (const radio of phy.radios ?? [])
				if (radio.section == section)
					return { phy: phy, radio: radio };

		return null;
	},

	findChannel(radio, channel) {
		return (radio?.channels ?? []).find(c => c.channel == +channel) ?? null;
	},

	widthChoices(radio, channel) {
		const ch = (channel != null && channel != 'auto') ? this.findChannel(radio, channel) : null;

		return toArray(radio?.widths).filter(w =>
			(BAND_WIDTHS[radio.band] ?? []).includes(w) && (!ch || ch.max_width >= w));
	},

	channelUsable(ch) {
		return ch != null && !ch.no_ir && !ch.no_eht;
	},

	radioIssues(caps, section, dev) {
		const hit = this.findRadio(caps, section);
		const rv = { blocking: [], fixable: [], warnings: [] };

		if (!hit) {
			rv.blocking.push('unknown_radio');
			return rv;
		}

		rv.blocking.push(...toArray(hit.radio.reasons).filter(r => BLOCKING_REASONS.includes(r)));

		if (rv.blocking.length)
			return rv;

		if (!this.isEHT(dev?.htmode))
			rv.fixable.push('not_eht_mode');

		if (this.parseBool(dev?.disabled))
			rv.warnings.push('radio_disabled');

		const width = this.htmodeWidth(dev?.htmode);
		const channel = dev?.channel;

		if (this.isEHT(dev?.htmode) && !this.widthChoices(hit.radio).includes(width))
			rv.warnings.push('width_unsupported');

		if (channel != null && channel != '' && channel != 'auto') {
			const ch = this.findChannel(hit.radio, channel);

			if (!this.channelUsable(ch))
				rv.warnings.push('channel_unavailable');
			else if (width && ch.max_width < width)
				rv.warnings.push('width_unsupported');

			if (ch?.radar)
				rv.warnings.push('dfs');
		}

		rv.warnings = rv.warnings.filter((w, i, a) => a.indexOf(w) == i);

		return rv;
	},

	regionState(countries) {
		const values = {};
		const missing = [];
		const world = [];

		for (const [ section, cc ] of Object.entries(countries ?? {})) {
			const code = String(cc ?? '').toUpperCase();

			if (code == '')
				missing.push(section);
			else if (code == '00')
				world.push(section);

			(values[code] = values[code] ?? []).push(section);
		}

		const codes = Object.keys(values);
		let state = 'ok';

		if (codes.length == 1 && codes[0] == '')
			state = 'unset';
		else if (world.length)
			state = 'world';
		else if (codes.length > 1)
			state = 'mismatch';

		return {
			state: state,
			value: (state == 'ok') ? codes[0] : null,
			values: values,
			missing: missing,
			world: world
		};
	},

	regNoEhtBands(reg) {
		const bands = [];

		for (const rule of reg?.rules ?? []) {
			if (!toArray(rule.flags).includes('no_eht'))
				continue;

			const band = (rule.end <= 2500) ? '2g' : (rule.start >= 5925) ? '6g' : (rule.start >= 4900) ? '5g' : null;

			if (band && !bands.includes(band))
				bands.push(band);
		}

		return [ '2g', '5g', '6g' ].filter(b => bands.includes(b));
	},

	validateKey(key) {
		key = String(key ?? '');

		if (key.length == 64)
			return /^[0-9a-fA-F]{64}$/.test(key);

		return key.length >= 8 && key.length <= 63 && /^[\x20-\x7e]+$/.test(key);
	},

	validateUnicastMac(mac) {
		if (!/^([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}$/.test(mac ?? ''))
			return 'invalid';

		return (parseInt(mac.substr(0, 2), 16) & 1) ? 'multicast' : 'ok';
	},

	validateMld(caps, cfg) {
		const errors = [];
		const devices = toArray(cfg?.devices);
		const phys = new Set();

		if (devices.length < 2)
			errors.push({ code: 'too_few_links' });

		for (const dev of devices) {
			const hit = this.findRadio(caps, dev);
			const issues = this.radioIssues(caps, dev, cfg?.radios?.[dev]);

			if (hit)
				phys.add(hit.phy.name);

			for (const code of issues.blocking)
				errors.push({ code: code, device: dev });

			for (const code of issues.fixable)
				errors.push({ code: code, device: dev });

			if (issues.warnings.includes('width_unsupported'))
				errors.push({ code: 'width_unsupported', device: dev });

			if (issues.warnings.includes('channel_unavailable'))
				errors.push({ code: 'channel_unavailable', device: dev });
		}

		if (phys.size > 1)
			errors.push({ code: 'mixed_phys' });

		if (!MLO_ENCRYPTION.includes(cfg?.encryption))
			errors.push({ code: 'encryption' });
		else if (!this.validateKey(cfg?.key))
			errors.push({ code: 'key' });

		if (this.parseBool(cfg?.ieee80211r))
			errors.push({ code: 'ft' });

		if (cfg?.macaddr && this.validateUnicastMac(cfg.macaddr) != 'ok')
			errors.push({ code: 'macaddr' });

		const link_macs = toArray(cfg?.radio_macaddr);

		if (link_macs.length && link_macs.length != devices.length)
			errors.push({ code: 'radio_macaddr_count' });
		else if (link_macs.some(m => this.validateUnicastMac(m) != 'ok'))
			errors.push({ code: 'radio_macaddr' });

		const countries = {};
		for (const dev of devices)
			countries[dev] = cfg?.radios?.[dev]?.country;

		if (devices.length && this.regionState(countries).state != 'ok')
			errors.push({ code: 'country' });

		return errors;
	},

	linkClass(link) {
		switch (link?.state) {
		case 'up':
			return 'up';

		case 'cac':
		case 'starting':
			return 'wait';

		case 'disabled':
			return 'off';
		}

		return 'down';
	},

	nextSectionName(existing) {
		const names = new Set(toArray(existing));
		let n = 0;

		while (names.has('mlo%d'.format(n)))
			n++;

		return 'mlo%d'.format(n);
	},

	formatRate(rate) {
		if (!rate || rate.rate == null)
			return '-';

		const parts = [ '%s\xa0Mbit/s'.format(+(rate.rate / 1000).toFixed(1)), '%d\xa0MHz'.format(rate.mhz ?? 20) ];
		const mode = { eht: 'EHT', he: 'HE', vht: 'VHT', ht: 'HT' }[rate.mode];

		if (mode && rate.mcs != null)
			parts.push('%s-MCS\xa0%d'.format(mode, rate.mcs));

		if (mode && rate.nss != null)
			parts.push('%s-NSS\xa0%d'.format(mode, rate.nss));

		return parts.join(', ');
	}
});
