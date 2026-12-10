#!/usr/bin/ucode

'use strict';

import { connect } from 'ubus';
import * as uloop from 'uloop';

const PERIOD = 20000;
let conn;

function nr_key(list)
{
	let keys = map(list ?? [], (e) => join('|', e));
	return join(',', sort(keys));
}

function sync()
{
	conn ??= connect();
	if (!conn)
		return;

	let objs = filter(conn.list() ?? [], (o) => match(o, /^hostapd\..+/));
	let own = {};

	for (let o in objs) {
		let r = conn.call(o, 'rrm_nr_get_own');
		if (type(r?.value) == 'array' && length(r.value) == 3)
			own[o] = r.value;
	}

	for (let o, v in own) {
		let want = [];
		for (let p, w in own)
			if (p != o && w[1] == v[1] && lc(w[0]) != lc(v[0]))
				push(want, w);

		let cur = conn.call(o, 'rrm_nr_list');
		if (nr_key(cur?.list) == nr_key(want))
			continue;

		conn.call(o, 'rrm_nr_set', { list: want });
	}
}

uloop.init();
let timer;
timer = uloop.timer(5000, function() {
	try {
		sync();
	} catch (e) {
		warn(`wifi-nr-sync: ${e}\n`);
		conn = null;
	}
	timer.set(PERIOD);
});
uloop.run();
