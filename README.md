# crash-report-tool

크래시/ANR 이슈 목록(JSON/CSV)을 영향 사용자 순으로 줄 세워, 우선순위(P0~P2)와 결론 한 줄이 담긴 마크다운 리포트로 바꿔주는 작은 도구입니다.

Crashlytics/Sentry 콘솔을 매일 들여다보기 어려운 1인·소규모 앱 운영자를 위해 만들었습니다. 네트워크 접속 없이 로컬에서만 동작합니다.

![대시보드 예시](examples/dashboard.png)

## 결과 예시 (가상 수치)

> 결론: 영향이 가장 큰 이슈는 '결제 화면 진입 시 NullPointerException'(412명, 전체의 76%)입니다. 이 1건을 먼저 고치는 것이 가장 빠릅니다.

| 순위 | 이슈 | 영향 사용자 | 이벤트 |
|---|---|---:|---:|
| P0 | 결제 화면 진입 시 NullPointerException | 412명 | 980건 |
| P1 | 메인 화면 ANR (input dispatching timed out) | 96명 | 210건 |
| P2 | iOS 로그인 토큰 만료 시 강제 종료 | 31명 | 44건 |

전체 샘플 리포트는 [`examples/sample_report.md`](examples/sample_report.md)에서 볼 수 있습니다. 우선순위를 이렇게 잡는 이유는 [벨로그 글](https://velog.io/@app-ops-note/Crashlytics-%EC%9D%B4%EC%8A%88-%EC%9A%B0%EC%84%A0%EC%88%9C%EC%9C%84%EB%A7%8C-%EC%A0%95%EB%A6%AC%ED%95%B4%EB%8F%84-%EC%A0%88%EB%B0%98%EC%9D%80-%ED%95%B4%EA%B2%B0%EB%90%A9%EB%8B%88%EB%8B%A4)에 정리했습니다.

## 사용법

```bash
python3 crash_report.py examples/sample_issues.json \
  --period "2026-12-18 ~ 2026-12-24 (7일)" \
  --crash-free 99.21 --crash-free-prev 99.48 \
  -o report.md

# HTML 대시보드로 뽑기
python3 crash_report.py examples/sample_issues.json --html -o report.html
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

## 직접 하기 어려우면

스택 트레이스를 보고 추정 원인·예상 작업시간까지 채운 진단 리포트가 필요하면, [크몽에서 진단 서비스를 신청](https://kmong.com/gig/988767)할 수 있습니다.
