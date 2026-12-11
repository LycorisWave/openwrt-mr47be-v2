'use strict';
'require view';
'require dom';
'require poll';
'require rpc';
'require uci';
'require ui';
'require form';
'require network';
'require tools.widgets as widgets';
'require mlo.common as mlo';

const isReadonlyView = !L.hasViewPermission();

const callCapabilities = rpc.declare({
	object: 'luci.mlo',
	method: 'getCapabilities'
});

const callStatus = rpc.declare({
	object: 'luci.mlo',
	method: 'getStatus',
	expect: { interfaces: [] }
});

const callStations = rpc.declare({
	object: 'luci.mlo',
	method: 'getStations',
	params: [ 'ifname' ],
	expect: { stations: [] }
});

const callCountryList = rpc.declare({
	object: 'iwinfo',
	method: 'countrylist',
	params: [ 'device' ],
	expect: { results: [] }
});

function callDelClient(ifname, mac) {
	return rpc.declare({
		object: 'hostapd.%s'.format(ifname),
		method: 'del_client',
		params: [ 'addr', 'deauth', 'reason', 'ban_time' ]
	})(mac, true, 5, 60000);
}

const ENCRYPTION_LABELS = {
	'sae': _('WPA3-SAE'),
	'sae-compat': _('WPA2-PSK/WPA3-SAE Compatibility Mode')
};

function reasonText(code) {
	switch (code) {
	case 'unknown_radio':      return _('Radio not found');
	case 'band_unsupported':   return _('Band not supported by the hardware');
	case 'no_eht_hw':          return _('Radio does not support Wi-Fi 7 (EHT)');
	case 'no_radio_index':     return _('Radio is not part of a multi-radio wiphy');
	case 'no_channels':        return _('No channels on this band in the current regulatory domain');
	case 'no_usable_channels': return _('No channel on this band permits an access point in the current regulatory domain');
	case 'no_eht_region':      return _('Wi-Fi 7 is not permitted on this band in the current regulatory domain (NO_EHT)');
	case 'not_eht_mode':       return _('The radio is not in a Wi-Fi 7 (EHT) mode');
	case 'radio_disabled':     return _('The radio is disabled; it will be enabled for this network');
	case 'width_unsupported':  return _('The channel width is not available on this radio or channel');
	case 'channel_unavailable': return _('The channel is not usable for an access point in the current regulatory domain');
	case 'dfs':                return _('DFS channel: the link starts after a radar check (CAC) of about 60 s');
	case 'too_few_links':      return _('Select at least two links');
	case 'mixed_phys':         return _('All links must be radios of the same wiphy');
	case 'encryption':         return _('MLO requires WPA3 (SAE)');
	case 'key':                return _('The key must be 8 to 63 characters or 64 hexadecimal digits');
	case 'ft':                 return _('802.11r Fast Transition is not supported with MLO');
	case 'macaddr':            return _('Invalid unicast MAC address');
	case 'radio_macaddr':      return _('Invalid link MAC address');
	case 'radio_macaddr_count': return _('Set a MAC address for every link or for none');
	case 'country':            return _('The country code differs between the radios; fix it above the MLO networks list');
	}

	return code;
}

function linkStateText(link) {
	switch (link?.reason ?? link?.state) {
	case 'up':             return _('active');
	case 'cac':            return _('radar check (DFS), up to %d s').format(Math.ceil((link.cac_time ?? 60000) / 1000));
	case 'pending':        return _('starting');
	case 'iface_disabled': return _('network disabled');
	case 'radio_disabled': return _('radio disabled');
	case 'radio_down':     return _('radio not available');
	case 'radar_detected': return _('radar detected, channel temporarily blocked');
	case 'iface_missing':  return _('interface not running');
	case 'not_in_mld':     return _('link not active');
	case 'no_link_info':   return _('no per-link data from the kernel');
	case 'link_disabled':  return _('link disabled');
	case 'no_radio':       return _('radio section missing');
	}

	return _('not running');
}

function dot(cls, title) {
	return E('span', { 'class': 'mlo-dot mlo-%s'.format(cls), 'title': title ?? '' });
}

function count_changes(section_id) {
	const changes = ui.changes.changes?.wireless;

	if (!Array.isArray(changes))
		return 0;

	return changes.reduce((n, c) => n + (c[1] === section_id), 0);
}

const UILinkSelect = ui.AbstractElement.extend({
	__init__(value, options) {
		this.value = L.toArray(value);
		this.options = options;
	},

	render() {
		const frameEl = E('div', { 'id': this.options.id, 'class': 'mlo-links' });

		for (const c of this.options.choices) {
			const id = '%s.%s'.format(this.options.id, c.value);
			const checked = this.value.includes(c.value);

			frameEl.appendChild(E('div', { 'class': 'mlo-link-choice' }, [
				E('div', { 'class': 'cbi-checkbox' }, [
					E('input', {
						'id': id,
						'type': 'checkbox',
						'value': c.value,
						'checked': checked ? '' : null,

						'disabled': (this.options.disabled || (c.blocked && !checked)) ? '' : null
					}),
					E('label', { 'for': id })
				]),
				' ',
				E('label', { 'for': id, 'class': c.blocked ? 'mlo-muted' : null }, [ E('strong', c.title), ' ', c.subtitle ?? '' ]),
				c.notes.length ? E('ul', { 'class': 'cbi-value-description mlo-notes' },
					c.notes.map(n => E('li', { 'class': n.blocking ? 'mlo-error' : null }, n.text))) : ''
			]));
		}

		frameEl.appendChild(E('div', { 'class': 'cbi-value-description mlo-error mlo-links-error' }));

		return this.bind(frameEl);
	},

	bind(frameEl) {
		this.node = frameEl;

		for (const input of frameEl.querySelectorAll('input[type="checkbox"]')) {
			this.setChangeEvents(input, 'change');
			input.addEventListener('change', () => this.triggerValidation());
		}

		dom.bindClassInstance(frameEl, this);

		return frameEl;
	},

	getValue() {
		return Array.from(this.node.querySelectorAll('input[type="checkbox"]:checked')).map(i => i.value);
	},

	setValue(value) {
		const values = L.toArray(value);

		for (const input of this.node.querySelectorAll('input[type="checkbox"]'))
			input.checked = values.includes(input.value);
	},

	isValid() {
		const res = this.options.validate ? this.options.validate(this.getValue()) : true;

		this.validationError = (res === true) ? '' : res;

		return (res === true);
	},

	triggerValidation() {
		const wasValid = (this.validState !== false);

		this.validState = this.isValid();
		this.node.classList.toggle('cbi-input-invalid', !this.validState);
		dom.content(this.node.querySelector('.mlo-links-error'), this.validationError);

		return wasValid != this.validState;
	}
});

return view.extend({
	load() {
		return Promise.all([
			L.resolveDefault(callCapabilities(), null),
			L.resolveDefault(callStatus(), []),
			uci.load('wireless'),
			uci.load('network')
		]).then(data => {
			const caps = data[0];
			const radio = caps?.phys?.[0]?.radios?.[0]?.section;

			return L.resolveDefault(radio ? callCountryList(radio) : Promise.resolve([]), []).then(countries => {
				data.push(countries);
				return data;
			});
		});
	},

	mloPhys() {
		return (this.caps?.phys ?? []).filter(p => p.multi_radio || p.mlo_ok);
	},

	radioUci(section) {
		return {
			htmode: uci.get('wireless', section, 'htmode'),
			channel: uci.get('wireless', section, 'channel'),
			disabled: uci.get('wireless', section, 'disabled'),
			country: uci.get('wireless', section, 'country')
		};
	},

	statusOf(section_id) {
		return (this.status ?? []).find(s => s.section == section_id) ?? null;
	},

	enableRadios(section_id, devices) {
		for (const radio of L.toArray(devices)) {
			if (uci.get('wireless', radio, 'disabled') != '1')
				continue;

			for (const wif of uci.sections('wireless', 'wifi-iface')) {
				const devs = L.toArray(wif.device);

				if (wif['.name'] == section_id || wif.disabled == '1' || !devs.includes(radio))
					continue;

				if (devs.every(d => uci.get('wireless', d, 'disabled') == '1'))
					uci.set('wireless', wif['.name'], 'disabled', '1');
			}

			uci.unset('wireless', radio, 'disabled');
		}
	},

	renderSupportNotice() {
		const caps = this.caps;
		const notes = [];

		if (caps == null) {
			notes.push(_('The luci.mlo backend is not available. Reload rpcd (<code>service rpcd reload</code>) or reinstall luci-app-mlo.'));
		}
		else if (!caps.supported) {
			switch (caps.reason) {
			case 'no_nl80211':
				notes.push(_('The ucode nl80211 module (ucode-mod-nl80211) is not installed.'));
				break;

			case 'no_backend_mlo':
			case 'no_radio_info':
				notes.push(_('This OpenWrt version does not support Multi-Link Operation: the wireless scripts or the kernel do not provide the per-radio information MLO needs.'));
				break;

			case 'no_eht_region':
				break;

			case 'no_eht_hw':
				notes.push(_('The Wi-Fi hardware does not support Wi-Fi 7 (802.11be) on at least two radios.'));
				break;

			case 'too_few_radios':
				notes.push(_('Fewer than two radios can currently be used for MLO. The reasons are listed per radio in the network editor.'));
				break;

			default:
				notes.push(_('No multi-radio Wi-Fi 7 hardware found. MLO needs one wiphy with several Wi-Fi 7 radios, as provided by e.g. Qualcomm ath12k or MediaTek mt7996 based devices.'));
			}
		}

		if (caps?.supported && !L.hasSystemFeature('hostapd', '11be'))
			notes.push(_('The installed hostapd lacks 802.11be support; MLO networks will not start.'));

		if (caps?.supported && !L.hasSystemFeature('hostapd', 'sae'))
			notes.push(_('The installed hostapd lacks WPA3 (SAE) support, which MLO requires. Install a full wpad variant, e.g. wpad-mbedtls.'));

		if (!notes.length)
			return E([]);

		return E('div', { 'class': 'alert-message warning' }, [
			...notes.map(n => E('p', n)),
			E('p', _('Regular networks remain available in the <a href="%s">Wireless overview</a>.').format(L.url('admin/network/wireless')))
		]);
	},

	renderRegion(countries) {
		const container = E('div', { 'class': 'cbi-section mlo-region' });

		for (const phy of this.mloPhys()) {
			const cfg = {};

			for (const r of phy.radios)
				cfg[r.section] = uci.get('wireless', r.section, 'country');

			const state = mlo.regionState(cfg);
			const active = phy.reg?.alpha2;
			const noEht = mlo.regNoEhtBands(phy.reg);
			const rows = [];

			rows.push(E('p', [
				E('strong', _('Regulatory domain of %s').format(phy.name)), ': ',
				active ? '%s%s'.format(active, phy.reg?.dfs_region ? ' (%s)'.format(phy.reg.dfs_region) : '') : E('em', _('unknown')),
				' · ',
				Object.keys(cfg).map(r => '%s: %s'.format(r, cfg[r] || '-')).join(', ')
			]));

			if (state.state == 'ok' && active && state.value != active && active != '99')
				rows.push(E('p', { 'class': 'mlo-muted' },
					_('The configured country %s is not active yet. It takes effect after applying the configuration; if it stays different, the driver rejected the country code.').format(state.value)));

			if (state.state != 'ok') {
				let msg;

				switch (state.state) {
				case 'unset':
					msg = _('No country code is set. Select the country the device is operated in; it must be the same on all radios of %s.').format(phy.name);
					break;

				case 'world':
					msg = _('The country code "00" (world) set on %s is not accepted by hostapd. Select the country the device is operated in; it must be the same on all radios of %s.')
						.format(state.world.join(', '), phy.name);
					break;

				default:
					msg = _('The country code differs between the radios of %s. One country applies to the whole wiphy, so hostapd would use an arbitrary one of them.').format(phy.name);
				}

				const choices = { '': _('-- Please choose --') };

				for (const c of countries ?? [])
					choices[c.iso3166] = '%s - %s'.format(c.iso3166, c.country);

				const preset = (active && cfg && Object.values(cfg).includes(active) && active != '00') ? active : '';
				const select = new ui.Select(preset, choices, { sort: false, disabled: isReadonlyView });
				const btn = E('button', {
					'class': 'cbi-button cbi-button-apply',
					'disabled': (isReadonlyView || !preset) ? '' : null,
					'click': ui.createHandlerFn(this, 'handleSetCountry', phy, select)
				}, _('Set on all radios of %s').format(phy.name));

				const selectNode = select.render();
				selectNode.addEventListener('change', () => {
					btn.disabled = (isReadonlyView || !select.getValue());
				});

				rows.push(E('div', { 'class': 'alert-message warning' }, [
					E('p', msg),
					E('div', { 'class': 'mlo-inline' }, [ selectNode, ' ', btn ])
				]));
			}

			if (noEht.length || phy.reason == 'no_eht_region')
				rows.push(E('div', { 'class': 'alert-message warning' }, [
					E('p', {}, E('strong', _('Wi-Fi 7 is not permitted in this regulatory domain'))),
					E('p', _('The regulatory rules of %s (%s) forbid 802.11be (EHT) on %s. Multi-Link Operation requires Wi-Fi 7 on every link and is therefore not available.')
						.format(phy.name, active ?? '?', noEht.length ? mlo.linksLabel(noEht) : _('the remaining bands'))),
					E('p', _('Use separate Wi-Fi 6/6E (802.11ax) access points per band instead, configured in the <a href="%s">Wireless overview</a>.')
						.format(L.url('admin/network/wireless')))
				]));

			container.appendChild(E('div', { 'class': 'mlo-region-phy' }, rows));
		}

		return container;
	},

	handleSetCountry(phy, select, ev) {
		const cc = select.getValue();

		if (!cc)
			return;

		for (const dev of uci.sections('wireless', 'wifi-device'))
			if (dev.country != cc)
				uci.set('wireless', dev['.name'], 'country', cc);

		return this.map.save(null, true).then(() => {
			ui.addNotification(null, E('p',
				_('Country %s was set on all radios. Press "Save & Apply" to activate it.').format(cc)), 'info');

			return this.refreshRegion();
		});
	},

	refreshRegion() {
		const node = document.querySelector('.mlo-region');

		if (node)
			node.parentNode.replaceChild(this.renderRegion(this.countries), node);
	},

	renderLinks(section_id) {
		const st = this.statusOf(section_id);
		const devices = L.toArray(uci.get('wireless', section_id, 'device'));
		const changes = count_changes(section_id) + devices.reduce((n, d) => n + count_changes(d), 0);
		const node = E('div', { 'class': 'mlo-link-list' });

		for (const dev of devices) {
			const link = st?.links?.find(l => l.device == dev);
			const band = link?.band ?? uci.get('wireless', dev, 'band');
			const parts = [ E('strong', mlo.bandLabel(band)) ];

			if (link?.state == 'up') {
				parts.push(
					' · ', _('channel %s').format(link.channel ?? '?'),
					' · ', link.width ? '%d\xa0MHz'.format(link.width) : '?',
					' · ', (link.txpower != null) ? '%.0f\xa0dBm'.format(link.txpower) : '?',
					' · ', E('code', link.mac ?? '?'));
			}
			else {
				const w = mlo.htmodeWidth(uci.get('wireless', dev, 'htmode'));

				parts.push(' · ', _('channel %s').format(uci.get('wireless', dev, 'channel') ?? '?'),
					' · ', w ? '%d\xa0MHz'.format(w) : '?');
			}

			const issues = mlo.radioIssues(this.caps, dev, this.radioUci(dev));
			const problem = [ ...issues.blocking, ...issues.fixable ][0];
			const cls = link ? mlo.linkClass(link) : 'off';
			let text = link ? linkStateText(link) : _('no status');

			if (problem && link?.state != 'up' && link?.state != 'disabled')
				text = reasonText(problem);

			node.appendChild(E('div', { 'class': 'mlo-link', 'data-device': dev }, [
				dot(cls, text), ' ', E('span', { 'class': 'mlo-link-radio' }, dev), ' ', ...parts, ' — ',
				E('span', { 'class': 'mlo-link-state mlo-%s'.format(cls) }, text)
			]));

			if (problem && link?.state == 'up')
				node.appendChild(E('div', { 'class': 'mlo-error mlo-link-note' }, '⚠ %s'.format(reasonText(problem))));
		}

		if (changes)
			node.appendChild(E('a', {
				'href': '#',
				'click': L.bind(ui.changes.displayChanges, ui.changes)
			}, _('%d pending changes').format(changes)));

		return node;
	},

	renderBadge(section_id) {
		const st = this.statusOf(section_id);
		const disabled = (uci.get('wireless', section_id, 'disabled') == '1');
		const up = !disabled && st?.links?.some(l => l.state == 'up');

		return E('div', { 'class': 'center' }, E('span', { 'class': 'ifacebadge', 'style': 'white-space:nowrap' }, [
			E('img', { 'src': L.resource('icons/wifi%s.svg'.format(up ? '' : '_disabled')) }),
			' ',
			st?.ifname ?? uci.get('wireless', section_id, 'ifname') ?? E('em', _('not running'))
		]));
	},

	renderClientCount(section_id) {
		const st = this.statusOf(section_id);

		return E('span', { 'class': 'mlo-clients' }, (st?.stations != null) ? '%d'.format(st.stations) : '-');
	},

	handleToggle(section_id, ev) {
		const enable = (uci.get('wireless', section_id, 'disabled') == '1');

		if (enable) {
			uci.unset('wireless', section_id, 'disabled');
			this.enableRadios(section_id, uci.get('wireless', section_id, 'device'));
		}
		else {
			uci.set('wireless', section_id, 'disabled', '1');
		}

		return this.map.save(null, true);
	},

	addModalOptions(s, section_id) {
		const view = this;
		const phys = this.mloPhys();
		const radios = phys.flatMap(p => p.radios);
		let o;

		s.tab('general', _('General Setup'));
		s.tab('links', _('Links'), _('Each link is one radio of the access point. Wi-Fi 7 clients use all links at once; older clients connect to one of them like to a regular access point.'));
		s.tab('security', _('Wireless Security'));
		s.tab('advanced', _('Advanced Settings'));

		o = s.taboption('general', form.Flag, 'disabled', _('Enable'));
		o.enabled = '0';
		o.disabled = '1';
		o.default = o.enabled;

		o = s.taboption('general', form.Value, 'ssid', _('<abbr title="Extended Service Set Identifier">ESSID</abbr>'),
			_('One network name for all links.'));
		o.datatype = 'maxlength(32)';
		o.rmempty = false;

		o = s.taboption('general', form.Flag, 'hidden', _('Hide <abbr title="Extended Service Set Identifier">ESSID</abbr>'),
			_('Where the ESSID is hidden, clients may fail to roam and airtime efficiency may be significantly reduced.'));

		o = s.taboption('general', widgets.NetworkSelect, 'network', _('Network'),
			_('The network interface(s) the MLO interface is bridged into.'));
		o.multiple = true;
		o.nocreate = true;
		o.novirtual = true;
		o.rmempty = true;

		o = s.taboption('general', form.Flag, 'isolate', _('Isolate Clients'),
			_('Prevents client-to-client communication'));

		o = s.taboption('links', form.Value, 'device', _('Links'));
		o.rmempty = false;
		o.renderWidget = function(sid, option_index, cfgvalue) {
			const selected = L.toArray(cfgvalue ?? this.default);
			const choices = radios.map(r => {
				const issues = mlo.radioIssues(view.caps, r.section, view.radioUci(r.section));
				const notes = [
					...issues.blocking.map(c => ({ text: reasonText(c), blocking: true })),
					...issues.warnings.filter(w => w == 'radio_disabled').map(c => ({ text: reasonText(c) }))
				];

				return {
					value: r.section,
					title: mlo.bandLabel(r.band),
					subtitle: '(%s%s)'.format(r.section, phys.length > 1 ? ', %s'.format(mlo.findRadio(view.caps, r.section).phy.name) : ''),
					blocked: issues.blocking.length > 0,
					notes: notes
				};
			});

			for (const dev of selected)
				if (!choices.find(c => c.value == dev))
					choices.push({ value: dev, title: dev, blocked: true, notes: [ { text: reasonText('unknown_radio'), blocking: true } ] });

			return new UILinkSelect(selected, {
				id: this.cbid(sid),
				choices: choices,
				disabled: this.readonly ?? this.map.readonly,
				validate: L.bind(this.validate, this, sid)
			}).render();
		};
		o.validate = function(sid, value) {
			const devices = L.toArray(value);
			const errors = mlo.validateMld(view.caps, {
				devices: devices,
				radios: Object.fromEntries(devices.map(d => [ d, view.radioUci(d) ])),
				encryption: 'sae',
				key: '12345678'
			}).filter(e => [ 'too_few_links', 'mixed_phys', 'country', ...mlo.BLOCKING_REASONS, 'unknown_radio' ].includes(e.code));

			if (!errors.length)
				return true;

			return errors.map(e => e.device ? '%s: %s'.format(e.device, reasonText(e.code)) : reasonText(e.code)).join('; ');
		};
		o.write = function(sid, value) {

			uci.set('wireless', sid, 'device', L.toArray(value));
		};

		o.parse = function(sid) {
			return form.Value.prototype.parse.apply(this, [ sid ]).then(() => {
				if (!this.isActive(sid))
					return;

				const devices = L.toArray(this.formvalue(sid));
				const macs = devices.map(d => this.map.lookupOption('_linkmac_%s'.format(d), sid)?.[0]?.formvalue(sid) ?? '');
				const cur = L.toArray(uci.get('wireless', sid, 'radio_macaddr'));

				if (!macs.some(m => m))
					macs.length = 0;

				if (JSON.stringify(cur) != JSON.stringify(macs)) {
					if (macs.length)
						uci.set('wireless', sid, 'radio_macaddr', macs);
					else
						uci.unset('wireless', sid, 'radio_macaddr');
				}

				if (this.section.children.find(c => c.option == 'disabled')?.formvalue(sid) != '1')
					view.enableRadios(sid, devices);
			});
		};

		for (const r of radios)
			this.addRadioOptions(s, section_id, r);

		o = s.taboption('security', form.ListValue, 'encryption', _('Encryption'),
			_('Wi-Fi 7 certification requires WPA3 for MLO. Management frame protection (802.11w) and beacon protection are enabled automatically.'));
		o.value('sae', ENCRYPTION_LABELS['sae']);
		o.value('sae-compat', '%s (%s)'.format(ENCRYPTION_LABELS['sae-compat'], _('experimental with MLO')));
		o.default = 'sae';

		o.rmempty = false;
		o.load = function(sid) {
			const cur = uci.get('wireless', sid, 'encryption');

			if (cur && !mlo.MLO_ENCRYPTION.includes(cur))
				this.value(cur, '%s (%s)'.format(cur, _('not permitted for MLO')));

			return form.ListValue.prototype.load.apply(this, [ sid ]);
		};
		o.validate = function(sid, value) {
			return mlo.MLO_ENCRYPTION.includes(value) || reasonText('encryption');
		};

		o = s.taboption('security', form.Value, 'key', _('Key'));
		o.datatype = 'wpakey';
		o.password = true;
		o.rmempty = false;

		o = s.taboption('security', form.Flag, 'sae_ext_key', _('SAE-EXT-KEY (SAE-GDH)'),
			_('Advertise the SAE-EXT-KEY AKM. Required by the Wi-Fi 7 certification, but some clients fail to connect when it is offered. On by default only in Compatibility Mode, where legacy clients do not see it.'));
		o.defaults = { '1': [ { encryption: 'sae-compat' } ], '0': [ { encryption: 'sae' } ] };

		o = s.taboption('security', form.Flag, 'gcmp256', _('GCMP-256 pairwise cipher'),
			_('Advertise the GCMP-256 cipher. Required by the Wi-Fi 7 certification, but many clients work with MLO on CCMP-128 and some fail to connect when GCMP-256 is offered. On by default only in Compatibility Mode.'));
		o.defaults = { '1': [ { encryption: 'sae-compat' } ], '0': [ { encryption: 'sae' } ] };

		if (mlo.parseBool(uci.get('wireless', section_id, 'ieee80211r'))) {
			o = s.taboption('security', form.Flag, 'ieee80211r', _('802.11r Fast Transition'));
			o.validate = function(sid, value) {
				return (value != '1') || reasonText('ft');
			};
		}
		else {
			o = s.taboption('security', form.DummyValue, '_ft', _('802.11r Fast Transition'));
			o.cfgvalue = () => _('Not available for MLO networks: hostapd does not support Fast Transition for multi-link devices yet.');
		}

		o = s.taboption('advanced', form.Value, 'macaddr', _('MLD MAC address'),
			_('The address clients see for the multi-link device. Leave empty to derive it automatically.'));
		o.datatype = 'macaddr';
		o.placeholder = _('automatic');

		for (const r of radios) {
			o = s.taboption('advanced', form.Value, '_linkmac_%s'.format(r.section),
				_('Link MAC address (%s)').format(mlo.bandLabel(r.band)),
				_('BSSID of the %s link. Either set it for every link or for none.').format(mlo.bandLabel(r.band)));
			o.datatype = 'macaddr';
			o.placeholder = _('automatic');
			o.depends({ ['wireless.%s.device'.format(section_id)]: r.section, '!contains': true });
			o.cfgvalue = function(sid) {
				const devices = L.toArray(uci.get('wireless', sid, 'device'));
				const idx = devices.indexOf(r.section);

				return (idx > -1) ? L.toArray(uci.get('wireless', sid, 'radio_macaddr'))[idx] : null;
			};
			o.validate = function(sid, value) {
				const devices = L.toArray(this.map.lookupOption('device', sid)?.[0]?.formvalue(sid));
				const macs = devices.map(d => this.map.lookupOption('_linkmac_%s'.format(d), sid)?.[0]?.formvalue(sid) ?? '');

				if (!value && macs.some(m => m))
					return reasonText('radio_macaddr_count');

				return true;
			};
			o.write = o.remove = function() {};
		}

		o = s.taboption('advanced', form.Value, 'ifname', _('Interface name'),
			_('Name of the MLD network interface. Leave empty for the automatic name ap-mldN.'));
		o.datatype = 'netdevname';
		o.placeholder = _('automatic');
	},

	addRadioOptions(s, section_id, r) {
		let o, ss;

		const selected = (map) => L.toArray(map.lookupOption('device', section_id)?.[0]?.formvalue(section_id)).includes(r.section);

		o = s.taboption('links', form.SectionValue, '_radio_%s'.format(r.section), form.NamedSection, r.section, 'wifi-device',
			_('%s link (%s)').format(mlo.bandLabel(r.band), r.section),
			_('These are settings of the radio %s: they apply to every network on it.').format(r.section));
		o.depends({ ['wireless.%s.device'.format(section_id)]: r.section, '!contains': true });

		ss = o.subsection;

		const cur = uci.get('wireless', r.section, 'htmode');
		const widths = mlo.widthChoices(r);

		o = ss.option(form.ListValue, 'htmode', _('Channel width'));
		if (cur == null)
			o.value('', _('not set'));
		else if (!mlo.isEHT(cur) || !widths.includes(mlo.htmodeWidth(cur)))
			o.value(cur, '%s (%s)'.format(cur, mlo.isEHT(cur) ? _('not available') : _('not Wi-Fi 7')));
		for (const w of widths)
			o.value('EHT%d'.format(w), '%d MHz'.format(w));
		o.validate = function(sid, value) {
			if (!selected(this.map))
				return true;

			if (!mlo.isEHT(value))
				return reasonText('not_eht_mode');

			const channel = this.map.lookupOption('channel', sid)?.[0]?.formvalue(sid);

			if (!mlo.widthChoices(r, channel).includes(mlo.htmodeWidth(value)))
				return reasonText('width_unsupported');

			return true;
		};

		if (!mlo.isEHT(cur)) {
			const target = mlo.ehtEquivalent(cur, widths);

			o = ss.option(form.Button, '_to_eht', ' ');
			o.inputtitle = _('Switch %s to Wi-Fi 7 (%s)').format(r.section, target);
			o.inputstyle = 'apply';
			o.depends('htmode', cur ?? '');
			o.onclick = function(ev, sid) {
				const opt = this.map.lookupOption('htmode', sid);
				const widget = opt?.[0]?.getUIElement(sid);

				if (widget) {
					widget.setValue(target);
					widget.node.dispatchEvent(new CustomEvent('widget-change', { bubbles: true }));
				}
			};
			o.write = o.remove = function() {};
		}

		const channel = uci.get('wireless', r.section, 'channel');
		const usable = (r.channels ?? []).filter(c => mlo.channelUsable(c));

		o = ss.option(form.ListValue, 'channel', _('Channel'));
		if (channel == null)
			o.value('', _('not set'));
		if (L.hasSystemFeature('hostapd', 'acs') || channel == 'auto')
			o.value('auto', _('auto'));
		if (channel != null && channel != 'auto' && !usable.find(c => c.channel == +channel))
			o.value(channel, '%s (%s)'.format(channel, _('not permitted')));
		for (const c of usable)
			o.value(String(c.channel), c.radar
				? '%d (%d MHz, DFS)'.format(c.channel, c.freq)
				: '%d (%d MHz)'.format(c.channel, c.freq));
		o.validate = function(sid, value) {
			if (!selected(this.map) || value == 'auto' || usable.find(c => c.channel == +value))
				return true;

			return reasonText('channel_unavailable');
		};

		const dfs = usable.filter(c => c.radar);

		if (dfs.length) {
			o = ss.option(form.DummyValue, '_dfs', ' ');
			o.rawhtml = true;
			o.cfgvalue = () => E('em', reasonText('dfs'));
			for (const c of dfs)
				o.depends('channel', String(c.channel));
		}

		o = ss.option(form.Value, 'txpower', _('Maximum transmit power'),
			_('In dBm. The driver may reduce it to meet regulatory limits.'));
		o.datatype = 'range(1,%d)'.format(Math.max(1, Math.floor(r.max_txpower ?? 30)));
		o.placeholder = _('driver default');

	},

	handleAdd(ev) {
		const phy = this.mloPhys().find(p => p.mlo_ok);
		const sid = mlo.nextSectionName(Object.keys(uci.get('wireless') ?? {}));

		uci.add('wireless', 'wifi-iface', sid);
		uci.set('wireless', sid, 'mode', 'ap');
		uci.set('wireless', sid, 'mlo', '1');
		uci.set('wireless', sid, 'device', (phy?.radios ?? []).filter(r => r.mlo_ok).map(r => r.section));
		uci.set('wireless', sid, 'ssid', 'OpenWrt-MLO');
		uci.set('wireless', sid, 'encryption', 'sae');

		if (uci.get('network', 'lan'))
			uci.set('wireless', sid, 'network', [ 'lan' ]);

		this.map.addedSection = sid;

		return this.section.renderMoreOptionsModal(sid);
	},

	renderStations(stations, hints) {
		const table = document.getElementById('mlo_stations');

		if (!table)
			return;

		const rows = [];

		for (const { iface, sta } of stations) {
			const mac = sta.mld_addr ?? sta.mac;
			const host = hints?.getHostnameByMACAddr(mac.toUpperCase()) ?? hints?.getIPAddrByMACAddr(mac.toUpperCase()) ?? '?';
			const links = sta.links?.length
				? sta.links.map(l => l.link_id).join(', ')
				: ((sta.link_id != null) ? '%d'.format(sta.link_id) : '-');

			rows.push([
				E('span', { 'class': 'ifacebadge' }, '%s (%s)'.format(iface.ssid ?? '?', iface.ifname)),
				E('code', mac),
				host,
				(sta.signal != null) ? '%d\xa0dBm'.format(sta.signal) : '-',
				E('span', {}, [ mlo.formatRate(sta.rx_rate), E('br'), mlo.formatRate(sta.tx_rate) ]),
				(sta.connected_time != null) ? '%t'.format(sta.connected_time) : '-',
				links,
				E('button', {
					'class': 'cbi-button cbi-button-remove',
					'disabled': (isReadonlyView || !iface.hostapd) ? '' : null,
					'click': ui.createHandlerFn(this, (ev) => {
						ev.currentTarget.closest('.tr').style.opacity = 0.5;
						return callDelClient(iface.ifname, mac);
					})
				}, _('Disconnect'))
			]);
		}

		cbi_update_table(table, rows, E('em', _('No clients connected')));
	},

	pollStatus() {
		return L.resolveDefault(callStatus(), null).then(status => {
			if (status == null)
				return;

			this.status = status;

			for (const row of document.querySelectorAll('.cbi-section-table-row[data-sid]')) {
				const sid = row.getAttribute('data-sid');

				if (!this.section.filter(sid))
					continue;

				const cells = {
					'_links': this.renderLinks(sid),
					'_badge': this.renderBadge(sid),
					'_clients': this.renderClientCount(sid)
				};

				for (const [ name, content ] of Object.entries(cells)) {
					const cell = row.querySelector('[data-name="%s"]'.format(name));

					if (cell)
						dom.content(cell, content);
				}
			}

			const ifaces = status.filter(s => s.up && s.ifname);

			return Promise.all([
				network.getHostHints(),
				...ifaces.map(i => L.resolveDefault(callStations(i.ifname), []))
			]).then(([ hints, ...lists ]) => {
				const stations = [];

				lists.forEach((list, i) => list.forEach(sta => stations.push({ iface: ifaces[i], sta: sta })));

				this.renderStations(stations, hints);
			});
		});
	},

	render(data) {
		const [ caps, status, , , countries ] = data;
		const view = this;
		let m, s, o;

		this.caps = caps;
		this.status = status;
		this.countries = countries;

		m = new form.Map('wireless', _('Multi-Link Operation (MLO)'),
			_('Wi-Fi 7 Multi-Link Operation combines several radios into one access point, an <em>AP MLD</em> (multi-link device): one network name, one MLD MAC address and one WPA3 configuration on 2.4, 5 and 6 GHz at the same time. Wi-Fi 7 clients connect once and use all links; older clients use one link like a regular access point.'));
		m.chain('network');
		this.map = m;

		s = m.section(form.GridSection, 'wifi-iface', _('MLO networks'),
			_('Applying changes briefly interrupts Wi-Fi on the affected radios. Links on DFS channels (5 GHz, 160 MHz always includes some) start only after a radar check of about 60 seconds.'));
		this.section = s;
		s.anonymous = true;
		s.addremove = true;
		s.addbtntitle = _('Add MLO network');
		s.nodescriptions = true;
		s.filter = (sid) => mlo.isMldSection(uci.get('wireless', sid));
		s.modaltitle = (sid) => '%s » %s'.format(_('MLO network'), uci.get('wireless', sid, 'ssid') ?? sid);
		s.addModalOptions = (ms, sid) => this.addModalOptions(ms, sid);
		s.handleAdd = L.bind(this.handleAdd, this);

		s.renderSectionAdd = function(extra_class) {
			const el = form.GridSection.prototype.renderSectionAdd.apply(this, [ extra_class ]);
			const btn = el.querySelector('button');

			if (btn && !view.caps?.supported) {
				btn.disabled = true;
				btn.title = _('Multi-Link Operation is not available on this device');
			}

			return el;
		};

		s.renderRowActions = function(sid) {
			const disabled = (uci.get('wireless', sid, 'disabled') == '1');

			return E('td', { 'class': 'td middle cbi-section-actions' }, E('div', [
				E('button', {
					'class': 'cbi-button cbi-button-neutral enable-disable',
					'title': disabled ? _('Enable this network') : _('Disable this network'),
					'disabled': isReadonlyView ? '' : null,
					'click': ui.createHandlerFn(view, 'handleToggle', sid)
				}, disabled ? _('Enable') : _('Disable')),
				E('button', {
					'class': 'cbi-button cbi-button-action important',
					'title': _('Edit this network'),
					'click': ui.createHandlerFn(this, 'renderMoreOptionsModal', sid)
				}, _('Edit')),
				E('button', {
					'class': 'cbi-button cbi-button-negative remove',
					'title': _('Delete this network'),
					'disabled': isReadonlyView ? '' : null,
					'click': ui.createHandlerFn(this, 'handleRemove', sid)
				}, _('Remove'))
			]));
		};

		o = s.option(form.DummyValue, '_badge', _('Interface'));
		o.modalonly = false;
		o.textvalue = (sid) => this.renderBadge(sid);

		o = s.option(form.DummyValue, 'ssid', _('SSID'));
		o.modalonly = false;

		o = s.option(form.DummyValue, '_links', _('Links'));
		o.modalonly = false;
		o.textvalue = (sid) => this.renderLinks(sid);

		o = s.option(form.DummyValue, '_security', _('Security'));
		o.modalonly = false;
		o.textvalue = (sid) => {
			const enc = uci.get('wireless', sid, 'encryption');
			return ENCRYPTION_LABELS[enc] ?? E('span', { 'class': 'mlo-error' }, '%s (%s)'.format(enc ?? 'none', _('not permitted for MLO')));
		};

		o = s.option(form.DummyValue, 'network', _('Network'));
		o.modalonly = false;
		o.textvalue = (sid) => L.toArray(uci.get('wireless', sid, 'network')).join(', ') || '-';

		o = s.option(form.DummyValue, '_clients', _('Clients'));
		o.modalonly = false;
		o.textvalue = (sid) => this.renderClientCount(sid);

		return m.render().then(mapNode => {
			const stations = E('table', { 'class': 'table', 'id': 'mlo_stations' }, [
				E('tr', { 'class': 'tr table-titles' }, [
					E('th', { 'class': 'th nowrap' }, _('Network')),
					E('th', { 'class': 'th' }, _('MLD address')),
					E('th', { 'class': 'th hide-xs' }, _('Host')),
					E('th', { 'class': 'th' }, _('Signal')),
					E('th', { 'class': 'th' }, _('RX Rate / TX Rate')),
					E('th', { 'class': 'th hide-xs' }, _('Connected')),
					E('th', { 'class': 'th hide-xs' }, _('Links')),
					E('th', { 'class': 'th cbi-section-actions' })
				])
			]);

			cbi_update_table(stations, [], E('em', { 'class': 'spinning' }, _('Collecting data...')));

			poll.add(L.bind(this.pollStatus, this), 5);

			return this.assemble(mapNode, this.renderRegion(countries), stations);
		});
	},

	assemble(mapNode, regionNode, stations) {
		const sectionNode = mapNode.querySelector('.cbi-section');

		if (sectionNode)
			sectionNode.parentNode.insertBefore(regionNode, sectionNode);
		else
			mapNode.appendChild(regionNode);

		return E([], [
			E('style', {}, [
				'.mlo-dot{display:inline-block;width:.7em;height:.7em;border-radius:50%;vertical-align:middle;background:#999}',
				'.mlo-dot.mlo-up{background:#2e7d32}.mlo-dot.mlo-wait{background:#f9a825}.mlo-dot.mlo-down{background:#c62828}',
				'.mlo-link-state.mlo-down,.mlo-error{color:#c62828}.mlo-link-state.mlo-wait{color:#b26a00}',
				'.mlo-muted{opacity:.65}.mlo-link{white-space:nowrap}.mlo-link-radio{opacity:.7}',
				'.mlo-link-choice{margin:.25em 0}.mlo-link-choice>.cbi-checkbox{display:inline-block}',
				'.mlo-notes{margin:.1em 0 .4em 2em}.mlo-inline{display:flex;gap:.5em;align-items:center;flex-wrap:wrap}',
				'.mlo-links.cbi-input-invalid{outline:1px solid #c62828;padding:.2em}'
			].join('')),
			this.renderSupportNotice(),
			mapNode,
			E('div', { 'class': 'cbi-section' }, [
				E('h3', _('Associated MLO clients')),
				E('div', { 'class': 'cbi-section-descr' },
					_('Wi-Fi 7 clients are listed with their MLD address. Per-link details are shown when the driver reports them.')),
				stations
			])
		]);
	}
});
