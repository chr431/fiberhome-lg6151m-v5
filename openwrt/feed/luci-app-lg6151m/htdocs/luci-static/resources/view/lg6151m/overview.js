'use strict';
'require view';
'require rpc';
'require ui';
'require poll';

var callSlotStatus = rpc.declare({
	object: 'luci.lg6151m',
	method: 'slot_status',
	expect: {}
});

var callThermalFan = rpc.declare({
	object: 'luci.lg6151m',
	method: 'thermal_fan',
	expect: {}
});

var callModemStatus = rpc.declare({
	object: 'luci.lg6151m',
	method: 'modem_status',
	expect: {}
});

var callUpgradeStatus = rpc.declare({
	object: 'luci.lg6151m',
	method: 'upgrade_status',
	expect: {}
});

var callUsbStatus = rpc.declare({
	object: 'luci.lg6151m',
	method: 'usb_status',
	expect: {}
});

var callModemRedial = rpc.declare({
	object: 'luci.lg6151m',
	method: 'modem_redial',
	expect: {}
});

function ensureCss() {
	var id = 'lg6151m-css';
	if (!document.getElementById(id)) {
		var link = document.createElement('link');
		link.id = id;
		link.rel = 'stylesheet';
		link.href = L.resource('lg6151m/lg6151m.css');
		document.head.appendChild(link);
	}
}

function parseCsqPct(csq) {
	if (!csq || csq === '-') return 0;
	var m = String(csq).match(/(\d+)/);
	if (!m) return 0;
	var rssi = parseInt(m[1], 10);
	if (isNaN(rssi) || rssi === 99) return 0;
	return Math.max(0, Math.min(100, Math.round((rssi / 31) * 100)));
}

function badge(text, kind) {
	return E('span', { 'class': 'lg-badge lg-badge-' + (kind || 'info') }, text);
}

function kvRow(label, value) {
	return E('div', { 'class': 'lg-kv' }, [
		E('span', { 'class': 'lg-kv-label' }, label),
		E('span', { 'class': 'lg-kv-val' }, value)
	]);
}

function quickCard(title, desc, path) {
	return E('a', {
		'class': 'lg-quick-link',
		'href': L.url(path)
	}, [
		E('span', { 'class': 'lg-quick-name' }, title),
		E('span', { 'class': 'lg-quick-desc' }, desc)
	]);
}

return view.extend({
	load: function() {
		ensureCss();
		return Promise.all([
			L.resolveDefault(callSlotStatus(), {}),
			L.resolveDefault(callThermalFan(), {}),
			L.resolveDefault(callModemStatus(), {}),
			L.resolveDefault(callUpgradeStatus(), {}),
			L.resolveDefault(callUsbStatus(), {})
		]);
	},

	buildCards: function(results) {
		var slot = results[0] || {};
		var thermal = results[1] || {};
		var modem = results[2] || {};
		var upg = results[3] || {};
		var usb = results[4] || {};

		var tempMc = thermal.max_temp_mc || 0;
		var tempC = tempMc ? (tempMc / 1000).toFixed(1) + ' °C' : '-';
		var tempKind = !tempMc ? 'info' : (tempMc < 65000 ? 'ok' : (tempMc < 80000 ? 'warn' : 'err'));
		var pwmStr = (thermal.pwm !== undefined && thermal.pwm !== null) ? String(thermal.pwm) : '-';
		var rpmStr = (thermal.rpm !== undefined && thermal.rpm !== null) ? String(thermal.rpm) : '-';

		var csqPct = parseCsqPct(modem.csq);
		var wwanUp = !!modem.wwan0_up;
		var slotName = String(slot.active_slot || 'unknown').toUpperCase();
		var isTrial = (upg.trial && upg.trial !== 'none');
		var trialStr = isTrial
			? (_('Trial on slot ') + String(upg.trial).toUpperCase() + (upg.pending_version ? (' (' + upg.pending_version + ')') : ''))
			: _('Committed');

		var usbLabel = usb.mode === 'lan_bridge'
			? _('LAN Bridge (Internet + LAN)')
			: (usb.mode === 'oob'
				? (_('OOB SSH') + ' (' + (usb.ip4 || '169.254.9.1/16') + ')')
				: _('Absent (unplugged)'));
		var usbBadge = usb.mode === 'lan_bridge'
			? badge(_('LAN Bridge'), 'ok')
			: (usb.mode === 'oob' ? badge(_('OOB'), 'info') : badge(_('Offline'), 'warn'));

		return E('div', { 'class': 'lg-grid' }, [
			E('div', { 'class': 'lg-card' }, [
				E('div', {}, [
					E('div', { 'class': 'lg-card-head' }, [
						E('h3', { 'class': 'lg-card-title' }, _('5G Cellular')),
						wwanUp ? badge(_('Connected'), 'ok') : badge(_('Disconnected'), 'err')
					]),
					E('div', { 'class': 'lg-kv-list' }, [
						kvRow(_('MD1 Modem State'), modem.md1_state ? ('md1:' + modem.md1_state) : '-'),
						kvRow(_('5G IPv4'), modem.wwan0_ip4 || '-'),
						kvRow(_('Gateway'), modem.wwan0_gw || '-'),
						kvRow(_('5G Signal (CSQ)'), (modem.csq || '-') + (csqPct ? (' (' + csqPct + '%)') : ''))
					]),
					E('div', { 'class': 'lg-bar' }, [
						E('div', { 'class': 'lg-bar-fill', 'style': 'width:' + csqPct + '%' })
					])
				]),
				E('div', { 'class': 'lg-card-foot' }, [
					E('a', { 'class': 'cbi-button cbi-button-neutral', 'href': L.url('admin/lg6151m/modem') }, _('5G RF & Lock')),
					E('button', {
						'type': 'button',
						'class': 'cbi-button cbi-button-action',
						'click': function() {
							return callModemRedial().then(function() {
								ui.addNotification(null, E('p', _('5G redial triggered.')));
							});
						}
					}, _('Redial 5G'))
				])
			]),

			E('div', { 'class': 'lg-card' }, [
				E('div', {}, [
					E('div', { 'class': 'lg-card-head' }, [
						E('h3', { 'class': 'lg-card-title' }, _('Thermal & Fan')),
						badge(tempC, tempKind)
					]),
					E('div', { 'class': 'lg-kv-list' }, [
						kvRow(_('Max SoC Temperature'), tempC),
						kvRow(_('Fan PWM'), pwmStr),
						kvRow(_('Fan RPM'), rpmStr)
					])
				]),
				E('div', { 'class': 'lg-card-foot' }, [
					E('a', { 'class': 'cbi-button cbi-button-neutral', 'href': L.url('admin/lg6151m/system') }, _('Hardware Details'))
				])
			]),

			E('div', { 'class': 'lg-card' }, [
				E('div', {}, [
					E('div', { 'class': 'lg-card-head' }, [
						E('h3', { 'class': 'lg-card-title' }, _('Firmware & Boot Slot')),
						badge(_('Slot ') + slotName, isTrial ? 'warn' : 'ok')
					]),
					E('div', { 'class': 'lg-kv-list' }, [
						kvRow(_('Firmware Version'), upg.running_version || '-'),
						kvRow(_('Active Boot Slot'), slotName),
						kvRow(_('Upgrade State'), trialStr),
						kvRow(_('Anti-Rollback Floor'), upg.floor || '-')
					])
				]),
				E('div', { 'class': 'lg-card-foot' }, [
					E('a', { 'class': 'cbi-button cbi-button-neutral', 'href': L.url('admin/lg6151m/system') }, _('Manage Slots'))
				])
			]),

			E('div', { 'class': 'lg-card' }, [
				E('div', {}, [
					E('div', { 'class': 'lg-card-head' }, [
						E('h3', { 'class': 'lg-card-title' }, _('USB-C Network')),
						usbBadge
					]),
					E('div', { 'class': 'lg-kv-list' }, [
						kvRow(_('Current Mode'), usbLabel),
						kvRow(_('UDC Controller'), usb.udc || '-')
					])
				]),
				E('div', { 'class': 'lg-card-foot' }, [
					E('a', { 'class': 'cbi-button cbi-button-neutral', 'href': L.url('admin/lg6151m/system') }, _('Switch USB Mode'))
				])
			])
		]);
	},

	render: function(results) {
		var self = this;
		var cardsWrap = E('div', {}, [ this.buildCards(results) ]);

		poll.add(function() {
			return Promise.all([
				L.resolveDefault(callSlotStatus(), {}),
				L.resolveDefault(callThermalFan(), {}),
				L.resolveDefault(callModemStatus(), {}),
				L.resolveDefault(callUpgradeStatus(), {}),
				L.resolveDefault(callUsbStatus(), {})
			]).then(function(next) {
				while (cardsWrap.firstChild)
					cardsWrap.removeChild(cardsWrap.firstChild);
				cardsWrap.appendChild(self.buildCards(next));
			});
		}, 5);

		return E('div', { 'class': 'cbi-map' }, [
			E('h2', {}, _('LG6151M 5G Gateway')),

			E('div', { 'class': 'lg-section-title' }, _('Quick Settings')),
			E('div', { 'class': 'lg-quick-grid' }, [
				quickCard(_('Wi-Fi'), _('SSID, password & channel'), 'admin/network/wireless'),
				quickCard(_('Interfaces'), _('LAN, WAN & 5G WWAN'), 'admin/network/network'),
				quickCard(_('DHCP & Leases'), _('Connected clients & static IP'), 'admin/network/dhcp'),
				quickCard(_('Firewall'), _('Port forwards & zones'), 'admin/network/firewall'),
				quickCard(_('5G RF & Lock'), _('NR mode, band & cell lock'), 'admin/lg6151m/modem'),
				quickCard(_('SMS'), _('Inbox & send messages'), 'admin/lg6151m/sms'),
				quickCard(_('Slot & Hardware'), _('A/B slot, USB-C & thermal'), 'admin/lg6151m/system'),
				quickCard(_('System & Language'), _('Timezone, hostname & UI'), 'admin/system/system'),
				quickCard(_('Administration'), _('Router password & SSH'), 'admin/system/admin'),
				quickCard(_('Backup / Flash'), _('Firmware upgrade & backup'), 'admin/system/flash')
			]),

			E('div', { 'class': 'lg-section-title' }, _('Live Status')),
			cardsWrap
		]);
	},

	handleSaveApply: null,
	handleSave: null,
	handleReset: null
});
