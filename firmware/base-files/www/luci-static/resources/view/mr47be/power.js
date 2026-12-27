"use strict";
"require view";
"require form";
"require fs";
"require rpc";
"require ui";

var callPowerStatus = rpc.declare({
	object: "luci.mr47be-power",
	method: "status"
});

var callReboot = rpc.declare({
	object: "system",
	method: "reboot"
});

return view.extend({
	load: function() {
		return Promise.all([
			L.resolveDefault(callPowerStatus(), null),
			L.resolveDefault(fs.read("/sys/module/firmware_class/parameters/path"), "")
		]);
	},

	render: function(data) {
		var st = data[0];
		var fwpath = data[1] || "";
		var active = st ? !!st.licensed_active : (fwpath.indexOf("mr47be-licensed") >= 0);
		var nodfs = st ? !!st.nodfs_active : false;
		var m, s, o;

		m = new form.Map("mr47be", _("Wireless power & roaming"),
			_("Transmit power tables (2.4 / 5 / 6 GHz), 5 GHz no-DFS driver mode, and multi-AP roaming settings for Mercusys MR47BE v2."));

		s = m.section(form.NamedSection, "power", "power", _("Transmit power"));

		o = s.option(form.DummyValue, "_active", _("Active driver & BDF state"));
		o.rawhtml = true;
		o.cfgvalue = function() {
			var bdfLabel = active
				? _("<b>Licensed BDF</b> (2.4 GHz: 29.5 dBm, 5 GHz: 30 dBm, 6 GHz: 27 dBm)")
				: _("<b>Factory BDF</b> (2.4 GHz: 26 dBm, 5 GHz: 26 dBm, 6 GHz: 23 dBm)");
			var dfsLabel = nodfs
				? _("5 GHz driver DFS: <b>disabled (nodfs=Y)</b>")
				: _("5 GHz driver DFS: <b>standard (nodfs=N)</b>");
			var label = bdfLabel + " · " + dfsLabel;
			if (st && st.reboot_required) {
				label += "<div style=\"color:#d9534f;font-weight:bold;margin-top:4px;\">" +
					_("Pending change: reboot required to apply licensed BDF & driver mode.") + "</div>";
			}
			return label;
		};

		if (st && Array.isArray(st.radios) && st.radios.length) {
			o = s.option(form.DummyValue, "_radios", _("Live radio TX power"));
			o.rawhtml = true;
			o.cfgvalue = function() {
				return st.radios.map(function(r) {
					var pwr = (r.txpower_dbm != null) ? ("<b>" + r.txpower_dbm + " dBm</b>") : "<em>down</em>";
					var lim = r.configured_txpower ? ("UCI: " + r.configured_txpower + " dBm") : "UCI: auto";
					var bdf = (r.bdf_max_dbm != null) ? ("BDF max: " + r.bdf_max_dbm + " dBm") : "";
					var ch = r.channel ? ("ch " + r.channel + " " + (r.htmode || "")) : "";
					return "<div><b>" + r.device + "</b> (" + (r.band || "?") + ", " + (r.country || "?") + ", " + ch + "): " +
						pwr + " · " + lim + (bdf ? (" · " + bdf) : "") + "</div>";
				}).join("");
			};
		}

		if (st && Array.isArray(st.thermal) && st.thermal.length) {
			o = s.option(form.DummyValue, "_thermal", _("Temperatures"));
			o.cfgvalue = function() {
				return st.thermal.map(function(t) {
					return t.name + ": " + t.temp_c.toFixed(1) + " °C";
				}).join(" · ");
			};
		}

		o = s.option(form.Flag, "licensed", _("Licensed mode (high power + 5 GHz no-DFS)"),
			_("Single switch that enables licensed BDF ceilings (2.4 GHz: 29.5 dBm, 5 GHz: 30 dBm, 6 GHz: 27 dBm CTL 36/23) and ath12k nodfs=1 (instant 5 GHz 160 MHz without CAC). Individual per-radio caps in Wireless settings still apply. Takes effect after a reboot."));
		o.rmempty = false;

		if (st && st.reboot_required) {
			o = s.option(form.Button, "_reboot", _("Apply now"));
			o.inputtitle = _("Reboot router");
			o.inputstyle = "apply";
			o.onclick = function() {
				return callReboot().then(function() {
					ui.showModal(_("Rebooting..."), [
						E("p", { "class": "spinning" }, _("Waiting for device to come back online..."))
					]);
				});
			};
		}

		s = m.section(form.NamedSection, "roaming", "roaming", _("Multi-AP Roaming (802.11k/v)"));
		s.addremove = false;

		o = s.option(form.Flag, "cross_ap", _("LAN multi-AP neighbor sync"),
			_("Exchange 802.11k Neighbor Reports with peer MR47BE APs on the same LAN (UDP 47470). Disable for standalone single-router setups."));
		o.default = "1";
		o.rmempty = false;

		o = s.option(form.Flag, "steering", _("802.11v BSS Transition steering"),
			_("Sends non-disruptive 802.11v transition suggestions to a compatible peer MR47BE AP when a client signal stays below the band threshold. MLO clients are skipped."));
		o.rmempty = false;

		o = s.option(form.Value, "rssi_6g", _("6 GHz RSSI threshold (dBm)"),
			_("Start suggesting a peer AP on 6 GHz at or below this level (default: -70)."));
		o.datatype = "range(-95,-45)";
		o.placeholder = "-70";
		o.depends("steering", "1");

		o = s.option(form.Value, "rssi_5g", _("5 GHz RSSI threshold (dBm)"),
			_("Start suggesting a peer AP on 5 GHz at or below this level (default: -72)."));
		o.datatype = "range(-95,-45)";
		o.placeholder = "-72";
		o.depends("steering", "1");

		o = s.option(form.Value, "rssi_2g", _("2.4 GHz RSSI threshold (dBm)"),
			_("Start suggesting a peer AP on 2.4 GHz at or below this level (default: -77)."));
		o.datatype = "range(-95,-45)";
		o.placeholder = "-77";
		o.depends("steering", "1");

		o = s.option(form.Flag, "firm_btm", _("Firm BTM escalation (RCPI-gated)"),
			_("If a client ignores soft BTM on 5/6 GHz and drops further by the delta below, send disassociation imminent (~1.5 s timer) ONLY when client-reported 802.11k RCPI confirms a strong better peer. Disabled by default."));
		o.rmempty = false;
		o.depends("steering", "1");

		o = s.option(form.Value, "firm_delta", _("Firm BTM extra drop (dB)"),
			_("Additional dB below the band threshold before sending firm BTM (default: 4)."));
		o.datatype = "range(1,20)";
		o.placeholder = "4";
		o.depends({ "steering": "1", "firm_btm": "1" });

		o = s.option(form.Value, "cooldown", _("Cooldown (seconds)"),
			_("Minimum interval between steering attempts for the same client (default: 60)."));
		o.datatype = "range(10,600)";
		o.placeholder = "60";
		o.depends("steering", "1");

		return m.render();
	}
});
