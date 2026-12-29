# crash-report-tool

크래시/ANR 이슈 목록(JSON/CSV)을 영향 사용자 순으로 줄 세워, 우선순위(P0~P2)와 결론 한 줄이 담긴 마크다운 리포트로 바꿔주는 작은 도구입니다.

Crashlytics/Sentry 콘솔을 매일 들여다보기 어려운 1인·소규모 앱 운영자를 위해 만들었습니다. 네트워크 접속 없이 로컬에서만 동작합니다.

## 사용법

```bash
python3 crash_report.py examples/sample_issues.json \
  --period "2026-12-18 ~ 2026-12-24 (7일)" \
  --crash-free 99.21 --crash-free-prev 99.48 \
  -o report.md
```

## 입력 형식

JSON 배열 또는 CSV. 컬럼 이름은 아래 중 하나면 됩니다.

| 의미 | 허용 컬럼 |
|---|---|
| 이슈 제목 | title, issue, name, message, exception |
| 영향 사용자 | users, affected_users, user_count, impacted_users |
| 이벤트 수 | events, event_count, count, occurrences |
| 버전 | version, app_version, release, build |
| 플랫폼 | platform, os |
| 처음/마지막 발생 | first_seen, last_seen |

## 우선순위 기준

- 영향 사용자 수 내림차순 정렬 (동률이면 이벤트 수)
- P0: 1순위이거나 전체 영향의 50% 이상
- P1: 전체 영향의 15% 이상
- P2: 그 외

추정 원인과 예상 작업시간은 스택 트레이스를 보고 사람이 채우는 것을 전제로 합니다.
