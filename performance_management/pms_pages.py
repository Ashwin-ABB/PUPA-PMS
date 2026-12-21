import frappe
from frappe import _
from frappe.utils import flt, getdate, nowdate

from performance_management.kra.rating_utils import MONTHS
from performance_management.kra.report.ho_traffic_light.ho_traffic_light import execute as ho_execute
from performance_management.sales_traffic_light.report.sales_traffic_light_report.sales_traffic_light_report import (
	execute as sales_execute,
)

HR_ROLES = ("HR Manager", "System Manager")
BANDS = ["Green", "Yellow", "Red", "Grey"]
HO_COLUMNS = [
	("team_rating", "Team Rating", 10),
	("internal_feedback", "Internal Feedback", 20),
	("kpi_score", "KPI Score", 60),
	("pts_score", "PTS", 10),
]


def _defaults(month, year):
	today = getdate(nowdate())
	return (month or MONTHS[today.month - 1]), int(year or today.year)


def _count(ratings):
	counts = {b: 0 for b in BANDS}
	for r in ratings:
		if r in counts:
			counts[r] += 1
	return counts


def _avg(values):
	nums = [flt(v) for v in values if v not in (None, "")]
	return round(sum(nums) / len(nums), 1) if nums else 0


def _add_counts(*parts):
	total = {b: 0 for b in BANDS}
	for p in parts:
		for b in BANDS:
			total[b] += p.get(b, 0)
	return total


@frappe.whitelist()
def get_ho_page(month=None, year=None, branch=None):
	frappe.only_for(HR_ROLES)
	month, year = _defaults(month, year)
	_cols, data, *_rest = ho_execute({"month": month, "year": year, "branch": branch or None})

	rows = []
	for r in data:
		rows.append({
			"employee": r["employee"],
			"employee_name": r["employee_name"],
			"branch": "",
			"pending": r.get("pending", ""),
			"values": {k: {"v": r.get(k), "rating": r.get(k + "_rating")} for k, _l, _m in HO_COLUMNS},
			"total": {"v": r.get("total_score"), "rating": r.get("total_score_rating")},
		})

	bands = {k: _count([row["values"][k]["rating"] for row in rows]) for k, _l, _m in HO_COLUMNS}
	total_bands = _count([row["total"]["rating"] for row in rows])
	section = {
		"name": "HO Traffic Light",
		"has_branch": False,
		"has_pending": True,
		"columns": [{"key": k, "label": l, "max": m} for k, l, m in HO_COLUMNS],
		"rows": rows,
		"bands": bands,
	}
	pending = sum(1 for r in rows if r["pending"])
	cards = [
		{"label": _("Employees"), "value": len(rows), "note": _("in the selected branch")},
		{"label": _("Average total"), "value": _avg([r["total"]["v"] for r in rows]), "note": _("out of 100"), "tone": "green"},
		{"label": _("Pending"), "value": pending, "note": _("with missing scores"), "tone": "red"},
		{"label": _("Green"), "value": total_bands["Green"], "note": _("employees in the Green band")},
	]
	return {"cards": cards, "sections": [section], "donut": total_bands}


@frappe.whitelist()
def get_sales_page(month=None, year=None, employee=None):
	frappe.only_for(HR_ROLES)
	month, year = _defaults(month, year)
	_cols, data = sales_execute({"month": month, "year": year, "employee": employee or None})

	raw, cur = [], None
	for d in data:
		kind = d.get("row_type")
		if kind == "title":
			cur = {"title": d["employee_name"], "labels": {}, "rows": []}
			raw.append(cur)
		elif kind == "labels" and cur is not None:
			cur["labels"] = d
		elif kind == "row" and cur is not None:
			cur["rows"].append(d)

	sections, all_rows, all_totals = [], [], []
	for s in raw:
		labels = s["labels"]
		cols = []
		for i in range(1, 10):
			key = "c%d" % i
			if key not in labels:
				continue
			label, _sep, maxpart = labels[key].rpartition(" (")
			cols.append({"key": key, "label": label, "max": int(flt(maxpart.rstrip(")")))})

		rows = []
		for r in s["rows"]:
			rows.append({
				"employee": r["employee"],
				"employee_name": r["employee_name"],
				"branch": r.get("branch") or "",
				"status": r.get("status") or "",
				"pending": "",
				"values": {c["key"]: {"v": r.get(c["key"]), "rating": r.get(c["key"] + "_rating")} for c in cols},
				"total": {"v": r.get("total"), "rating": r.get("total_rating")},
			})
		all_rows.extend(rows)
		all_totals.extend(row["total"]["v"] for row in rows)

		bands = {c["key"]: _count([row["values"][c["key"]]["rating"] for row in rows]) for c in cols}
		bands["total"] = _count([row["total"]["rating"] for row in rows])
		name = s["title"].split(" - ")[0].replace(" TRAFFIC LIGHT", "").title()
		sections.append({
			"name": name,
			"has_branch": True,
			"has_pending": False,
			"columns": cols,
			"rows": rows,
			"bands": bands,
		})

	donut = _add_counts(*[s["bands"]["total"] for s in sections]) if sections else _count([])
	drafts = sum(1 for r in all_rows if r["status"] == "Draft")
	cards = [
		{"label": _("Sheets"), "value": len(sections), "note": _("submitted or in draft this month")},
		{"label": _("Entries"), "value": len(all_rows), "note": _("employees scored")},
		{"label": _("Average total"), "value": _avg(all_totals), "note": _("out of 100"), "tone": "green"},
		{"label": _("Drafts"), "value": drafts, "note": _("not yet submitted"), "tone": "red"},
	]
	return {"cards": cards, "sections": sections, "donut": donut}
