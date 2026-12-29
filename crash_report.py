#!/usr/bin/env python3
"""Crash/ANR issue export -> prioritized markdown report.

Input: JSON list or CSV with columns:
  title, users, events, version, platform, first_seen, last_seen
Aliases are accepted for common Crashlytics/Sentry export names.
No network access. No personal data is collected or sent anywhere.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ALIASES = {
    "title": ["title", "issue", "name", "message", "exception"],
    "users": ["users", "affected_users", "user_count", "impacted_users", "users_affected"],
    "events": ["events", "event_count", "count", "occurrences"],
    "version": ["version", "app_version", "release", "build"],
    "platform": ["platform", "os"],
    "first_seen": ["first_seen", "firstSeen", "created"],
    "last_seen": ["last_seen", "lastSeen", "updated"],
}


def pick(row, field, default=""):
    for key in ALIASES[field]:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return default


def to_int(value, default=0):
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return default


def normalize(rows):
    issues = []
    for row in rows:
        title = str(pick(row, "title", "제목 없음")).strip()
        issues.append({
            "title": title,
            "users": to_int(pick(row, "users")),
            "events": to_int(pick(row, "events")),
            "version": str(pick(row, "version", "-")),
            "platform": str(pick(row, "platform", "-")),
            "first_seen": str(pick(row, "first_seen", "-")),
            "last_seen": str(pick(row, "last_seen", "-")),
        })
    # Priority: affected users first, events as tiebreaker.
    issues.sort(key=lambda i: (i["users"], i["events"]), reverse=True)
    return issues


def priority_label(rank, total_users, users):
    share = (users / total_users) if total_users else 0
    if rank == 0 or share >= 0.5:
        return "P0"
    if share >= 0.15:
        return "P1"
    return "P2"


def render(issues, period="-", crash_free=None, crash_free_prev=None):
    total_users = sum(i["users"] for i in issues)
    total_events = sum(i["events"] for i in issues)
    lines = ["# 앱 크래시/ANR 진단 리포트", ""]
    lines.append("## 1. 한눈에 보기")
    lines.append(f"- 분석 기간: {period}")
    lines.append(f"- 이슈 {len(issues)}건 / 영향 사용자 합계 {total_users:,}명 / 이벤트 합계 {total_events:,}건")
    if crash_free is not None:
        delta = ""
        if crash_free_prev is not None:
            delta = f" (전주 {crash_free_prev:.2f}%, {crash_free - crash_free_prev:+.2f}%p)"
        lines.append(f"- Crash-free users: {crash_free:.2f}%{delta}")
    if issues:
        top = issues[0]
        share = (top["users"] / total_users * 100) if total_users else 0
        lines.append(
            f"- 결론: 영향이 가장 큰 이슈는 '{top['title']}'({top['users']:,}명, 전체의 {share:.0f}%)입니다. "
            "이 1건을 먼저 고치는 것이 가장 빠릅니다."
        )
    lines += ["", "## 2. 우선순위", ""]
    lines.append("| 순위 | 이슈 | 영향 사용자 | 이벤트 | 플랫폼 | 버전 | 처음 발생 | 마지막 발생 |")
    lines.append("|---|---|---:|---:|---|---|---|---|")
    for rank, issue in enumerate(issues):
        label = priority_label(rank, total_users, issue["users"])
        title = issue["title"].replace("|", "\\|")
        lines.append(
            f"| {label} | {title} | {issue['users']:,}명 | {issue['events']:,}건 | "
            f"{issue['platform']} | {issue['version']} | {issue['first_seen']} | {issue['last_seen']} |"
        )
    lines += [
        "",
        "## 3. 다음 액션",
        "1. P0 이슈의 재현 조건을 확인하고 핫픽스 여부를 결정합니다.",
        "2. P1은 다음 정기 배포에 포함합니다.",
        "3. 배포 후 48시간 동안 P0 신규 발생 0건 여부와 crash-free users 회복을 확인합니다.",
        "",
        "> 추정 원인과 예상 작업시간은 스택 트레이스 확인 후 채웁니다.",
    ]
    return "\n".join(lines) + "\n"


def render_html(issues, period="-", crash_free=None, crash_free_prev=None):
    import html as html_lib

    total_users = sum(i["users"] for i in issues)
    total_events = sum(i["events"] for i in issues)
    max_users = max((i["users"] for i in issues), default=1) or 1
    colors = {"P0": "#e5484d", "P1": "#f5a524", "P2": "#8b8d98"}
    rows = []
    for rank, issue in enumerate(issues):
        label = priority_label(rank, total_users, issue["users"])
        width = round(issue["users"] / max_users * 100)
        rows.append(
            f'<div class="issue"><span class="badge" style="background:{colors[label]}">{label}</span>'
            f'<div class="body"><div class="title">{html_lib.escape(issue["title"])}</div>'
            f'<div class="meta">{issue["platform"]} {html_lib.escape(issue["version"])} · '
            f'{issue["users"]:,}명 · {issue["events"]:,}건</div>'
            f'<div class="bar"><div style="width:{width}%;background:{colors[label]}"></div></div>'
            "</div></div>"
        )
    crash = ""
    if crash_free is not None:
        delta = ""
        if crash_free_prev is not None:
            delta = f'<span class="delta">{crash_free - crash_free_prev:+.2f}%p</span>'
        crash = f'<div class="card"><div class="num">{crash_free:.2f}% {delta}</div><div class="label">Crash-free users</div></div>'
    conclusion = ""
    if issues:
        top = issues[0]
        share = (top["users"] / total_users * 100) if total_users else 0
        conclusion = (
            f"<p class=\"conclusion\">결론: '{html_lib.escape(top['title'])}'({top['users']:,}명, 전체의 {share:.0f}%) "
            "1건을 먼저 고치는 것이 가장 빠릅니다.</p>"
        )
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>앱 크래시/ANR 진단 리포트</title>
<style>
body{{font-family:-apple-system,'Malgun Gothic',sans-serif;background:#111318;color:#e6e8ee;margin:0;padding:32px}}
.wrap{{max-width:860px;margin:0 auto}} h1{{font-size:26px}} .period{{color:#9ba1ad}}
.cards{{display:flex;gap:14px;margin:22px 0;flex-wrap:wrap}}
.card{{background:#1b1e26;border:1px solid #2a2e3a;border-radius:14px;padding:18px 22px;min-width:170px}}
.num{{font-size:30px;font-weight:700}} .label{{color:#9ba1ad;margin-top:4px}} .delta{{font-size:16px;color:#e5484d}}
.conclusion{{background:#241a1d;border:1px solid #5a2b30;border-radius:12px;padding:16px 18px;line-height:1.6}}
.issue{{display:flex;gap:14px;background:#1b1e26;border:1px solid #2a2e3a;border-radius:14px;padding:16px 18px;margin:12px 0}}
.badge{{color:#fff;font-weight:700;border-radius:8px;padding:4px 10px;height:fit-content}}
.body{{flex:1}} .title{{font-weight:600}} .meta{{color:#9ba1ad;margin:5px 0 10px}}
.bar{{background:#2a2e3a;border-radius:99px;height:10px;overflow:hidden}} .bar div{{height:100%;border-radius:99px}}
</style></head><body><div class="wrap">
<h1>앱 크래시/ANR 진단 리포트</h1>
<div class="period">분석 기간: {html_lib.escape(str(period))}</div>
<div class="cards">{crash}
<div class="card"><div class="num">{total_users:,}명</div><div class="label">영향 사용자 합계</div></div>
<div class="card"><div class="num">{len(issues)}건</div><div class="label">이슈 (이벤트 {total_events:,}건)</div></div></div>
{conclusion}
{''.join(rows)}
<p class="period">추정 원인과 예상 작업시간은 스택 트레이스 확인 후 채웁니다.</p>
</div></body></html>
"""


def load(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    if path.endswith(".json"):
        data = json.loads(text)
        if isinstance(data, dict):
            data = data.get("issues") or data.get("data") or []
        return data
    return list(csv.DictReader(text.splitlines()))


def main(argv=None):
    parser = argparse.ArgumentParser(description="크래시/ANR 이슈 파일을 우선순위 리포트로 변환합니다.")
    parser.add_argument("input", help="JSON 또는 CSV 이슈 파일")
    parser.add_argument("-o", "--output", help="출력 마크다운 파일 (기본: 표준 출력)")
    parser.add_argument("--period", default="-", help="분석 기간 표기")
    parser.add_argument("--crash-free", type=float, help="Crash-free users %")
    parser.add_argument("--crash-free-prev", type=float, help="전주 Crash-free users %")
    parser.add_argument("--html", action="store_true", help="HTML 대시보드로 출력")
    args = parser.parse_args(argv)

    issues = normalize(load(args.input))
    if args.html:
        report = render_html(issues, args.period, args.crash_free, args.crash_free_prev)
    else:
        report = render(issues, args.period, args.crash_free, args.crash_free_prev)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"리포트 작성 완료: {args.output} (이슈 {len(issues)}건)")
    else:
        sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
