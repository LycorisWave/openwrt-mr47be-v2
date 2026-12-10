"use strict";
"require view";
"require form";
"require fs";

return view.extend({
	load: function() {
		return L.resolveDefault(fs.read("/sys/module/firmware_class/parameters/path"), "");
	},

	render: function(fwpath) {
		var active = (fwpath || "").indexOf("mr47be-licensed") >= 0;
		var m, s, o;

		m = new form.Map("mr47be", _("Wireless power"),
			_("Transmit power of the radios. By default the router uses the factory power tables."));

		s = m.section(form.NamedSection, "power", "power");

		o = s.option(form.DummyValue, "_active", _("Now in use"));
		o.cfgvalue = function() {
			return active ? _("Licensed power tables") : _("Factory power tables");
		};

		o = s.option(form.Flag, "licensed", _("Licensed transmit power"),
			_("Raises the target power of the 2.4 GHz and 5 GHz radios to 27 dBm per antenna (30 dBm in total, the limit of the radio firmware); 6 GHz is not changed. This exceeds the regional limits: turn it on only if you hold an authorization for it. The radios stay below the temperatures the manufacturer allows, but run warmer. Takes effect after a reboot."));
		o.rmempty = false;

		return m.render();
	}
});
