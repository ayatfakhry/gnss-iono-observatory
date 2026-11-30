"""Fill the criteria table and the gradient numbers on the overview page from results/.

The page keeps the prose; every number in these blocks comes from results/criteria.json and
results/summary.json, so a change in the data cannot leave the page saying something else.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "index.html"

VERDICT = {
    ("pass", False): ('<span class="tag t-down">pass</span>', ""),
    ("pass", True): ('<span class="tag t-flat">null held</span>', ""),
    ("fail", False): ('<span class="tag t-up">failed</span>', ""),
}


def table(crit):
    rows = []
    for c in crit["criteria"]:
        chip, _ = VERDICT[(c["verdict"], bool(c.get("null_result")))]
        note = c["note"].replace("&", "&amp;")
        rows.append(
            f'<tr><td class="l"><b>{c["id"]}</b></td>'
            f'<td class="l">{c["question"]}<div class="small">{c["metric"]}</div></td>'
            f'<td class="l"><b>{c["display"]}</b><div class="small">threshold {c["threshold"]}</div></td>'
            f'<td>{chip}</td></tr>')
    return "\n".join(rows)


def summary_line(crit, summ):
    c = summ["counts"]
    return (f'<b>{c["pass_"]} effects confirmed, {c["null_confirmed"]} expected nulls held, '
            f'{c["fail"]} checks failed</b>, out of {c["total"]}. The failures are kept in the table: '
            f'they are the reason the conclusion is narrow.')


def gradient_line(summ):
    g = summ["gradient"]
    q, st = g["median_quiet_mm_per_km"], g["median_storm_mm_per_km"]
    unc = json.loads((ROOT / "results" / "uncertainty.json").read_text())["gradient"]
    ci = (f' (95% interval {unc["median_quiet_mm_per_km"]["lo"]:.1f} to '
          f'{unc["median_quiet_mm_per_km"]["hi"]:.1f}, post-hoc bootstrap)')
    level = (f'the median evening gradient across the stations is <b>unchanged at {q:.1f} mm/km</b>{ci}'
             if abs(st - q) < 0.1 else
             f'the median evening gradient across the stations is <b>{q:.1f} mm/km</b> on quiet days and '
             f'<b>{st:.1f} mm/km</b> on the storm evenings')
    return (f'From the CODE maps, {level}, so the background field itself barely moved. The largest '
            f'hourly value in the set is <b>{g["max_mm_per_km"]:.1f} mm/km</b> at {g["max_station"]} '
            f'(10 Oct 2024), which is about {g["cm_over_30km"]:.0f} cm of unmodelled delay across a 30 km '
            f'baseline at L1.')


def replace_block(html, tag, body):
    begin, end = f"<!-- {tag}:BEGIN -->", f"<!-- {tag}:END -->"
    i, j = html.index(begin) + len(begin), html.index(end)
    return html[:i] + "\n" + body + "\n" + html[j:]


def main():
    crit = json.loads((ROOT / "results" / "criteria.json").read_text())
    summ = json.loads((ROOT / "results" / "summary.json").read_text())
    html = PAGE.read_text()
    html = replace_block(html, "CHECKS", table(crit))
    html = replace_block(html, "CHECKS-SUMMARY", summary_line(crit, summ))
    html = replace_block(html, "GRADIENT", gradient_line(summ))
    PAGE.write_text(html)
    print("index.html updated")


if __name__ == "__main__":
    main()
