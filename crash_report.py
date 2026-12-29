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
    args = parser.parse_args(argv)

    issues = normalize(load(args.input))
    report = render(issues, args.period, args.crash_free, args.crash_free_prev)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"리포트 작성 완료: {args.output} (이슈 {len(issues)}건)")
    else:
        sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
