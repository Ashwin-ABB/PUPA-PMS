(function () {
	var MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"];
	var BANDS = ["Green", "Yellow", "Red", "Grey"];
	var PILL = { Green: ["#bbf7d0", "#166534"], Yellow: ["#fef08a", "#854d0e"], Red: ["#fecaca", "#991b1b"], Grey: ["#e5e7eb", "#374151"] };
	var BAR = { Green: "#16a34a", Yellow: "#eab308", Red: "#dc2626", Grey: "#9ca3af" };

	function $(id) { return document.getElementById(id); }
	function esc(s) { var d = document.createElement("div"); d.textContent = s == null ? "" : s; return d.innerHTML; }

	function pill(v, rating, bold) {
		var c = PILL[rating] || ["", ""];
		var txt = (v == null || v === "") ? "" : (Math.round(parseFloat(v) * 10) / 10);
		return '<td style="text-align:center;background:' + c[0] + ";color:" + c[1] + ";" + (bold ? "font-weight:700" : "") + '">' + esc(txt) + "</td>";
	}

	window.PMS_PAGE = function (cfg) {
		var state = { section: 0, data: null };
		var now = new Date();
		var monthSel = $("f-month"), yearEl = $("f-year"), extraEl = $("f-extra");

		MONTHS.forEach(function (m) { monthSel.add(new Option(m, m)); });
		monthSel.value = MONTHS[now.getMonth()];
		yearEl.value = now.getFullYear();
		$("f-extra-label").textContent = cfg.extraLabel;
		$("refresh").onclick = load;
		load();

		function fail(text) { var e = $("err"); e.textContent = text; e.style.display = "block"; }

		function load() {
			$("err").style.display = "none";
			var qs = "?month=" + encodeURIComponent(monthSel.value) +
				"&year=" + encodeURIComponent(yearEl.value) +
				"&" + cfg.extraParam + "=" + encodeURIComponent(extraEl.value.trim());
			fetch("/api/method/" + cfg.api + qs, { credentials: "same-origin", headers: { Accept: "application/json" } })
				.then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
				.then(function (res) {
					if (!res.ok || !res.d.message) { fail("Could not load this page. Please log in as HR and try again."); return; }
					state.data = res.d.message;
					state.section = 0;
					render();
				})
				.catch(function () { fail("Could not load this page. Please try again."); });
		}

		function render() { renderCards(); renderTabs(); renderSection(); renderDonut(); }

		function renderCards() {
			$("cards").innerHTML = state.data.cards.map(function (c) {
				return '<div class="card ' + (c.tone || "") + '"><div class="label">' + esc(c.label) +
					'</div><div class="value">' + esc(c.value) + '</div><div class="note">' + esc(c.note || "") + "</div></div>";
			}).join("");
		}

		function renderTabs() {
			$("tabs").innerHTML = state.data.sections.map(function (s, i) {
				return '<button class="tab' + (i === state.section ? " on" : "") + '" data-i="' + i + '">' + esc(s.name) + "</button>";
			}).join("");
			Array.prototype.forEach.call($("tabs").querySelectorAll("button"), function (b) {
				b.onclick = function () { state.section = parseInt(b.getAttribute("data-i"), 10); renderTabs(); renderSection(); };
			});
		}

		function renderSection() {
			var s = state.data.sections[state.section];
			if (!s) {
				$("bars").innerHTML = '<div class="empty">No data for this month.</div>';
				$("table").innerHTML = '<div class="empty">No data for this month.</div>';
				return;
			}
			$("bars").innerHTML = s.columns.map(function (c) {
				var b = s.bands[c.key] || {};
				var total = BANDS.reduce(function (t, k) { return t + (b[k] || 0); }, 0);
				var segs = BANDS.map(function (k) {
					var n = b[k] || 0;
					return n ? '<div title="' + k + ": " + n + '" style="width:' + (total ? n * 100 / total : 0) + "%;background:" + BAR[k] + '"></div>' : "";
				}).join("");
				return '<div class="brow"><div class="blabel">' + esc(c.label) + ' <span class="muted">(' + c.max + ')</span></div><div class="bar">' + segs + "</div></div>";
			}).join("") + '<div class="legend">' + BANDS.map(function (k) {
				return "<span><i style=\"background:" + BAR[k] + '"></i>' + k + "</span>";
			}).join("") + "</div>";

			var head = "<tr><th>Emp code</th><th>Name</th>" + (s.has_branch ? "<th>Branch</th>" : "") +
				s.columns.map(function (c) { return "<th>" + esc(c.label) + " (" + c.max + ")</th>"; }).join("") +
				"<th>Total (100)</th>" + (s.has_pending ? "<th>Pending</th>" : "") + "</tr>";
			var body = s.rows.map(function (r) {
				return "<tr><td>" + esc(r.employee) + "</td><td style=\"text-align:left\">" + esc(r.employee_name) + "</td>" +
					(s.has_branch ? "<td>" + esc(r.branch) + "</td>" : "") +
					s.columns.map(function (c) { var v = r.values[c.key] || {}; return pill(v.v, v.rating); }).join("") +
					pill(r.total.v, r.total.rating, true) +
					(s.has_pending ? "<td>" + esc(r.pending) + "</td>" : "") + "</tr>";
			}).join("");
			$("table").innerHTML = '<div style="overflow-x:auto"><table><thead>' + head + "</thead><tbody>" + body + "</tbody></table></div>";
		}

		function renderDonut() {
			var d = state.data.donut || {};
			var total = BANDS.reduce(function (t, k) { return t + (d[k] || 0); }, 0);
			var C = 2 * Math.PI * 52, off = 0, arcs = "";
			BANDS.forEach(function (k) {
				var n = d[k] || 0;
				if (!n) { return; }
				var len = total ? C * n / total : 0;
				arcs += '<circle r="52" cx="70" cy="70" fill="none" stroke="' + BAR[k] + '" stroke-width="22" stroke-dasharray="' +
					len + " " + (C - len) + '" stroke-dashoffset="' + (-off) + '" transform="rotate(-90 70 70)"/>';
				off += len;
			});
			$("donut").innerHTML = '<svg viewBox="0 0 140 140" width="180" height="180"><circle r="52" cx="70" cy="70" fill="none" stroke="#f1f5f9" stroke-width="22"/>' +
				arcs + '<text x="70" y="66" text-anchor="middle" font-size="22" font-weight="700">' + total +
				'</text><text x="70" y="84" text-anchor="middle" font-size="11" fill="#64748b">entries</text></svg>';
			$("legend-list").innerHTML = BANDS.map(function (k) {
				var n = d[k] || 0;
				var p = total ? Math.round(n * 100 / total) : 0;
				return '<div class="lrow"><span><i style="background:' + BAR[k] + '"></i>' + k + "</span><b>" + n + '</b><span class="muted">' + p + "%</span></div>";
			}).join("");
		}
	};
})();
