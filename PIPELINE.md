# 로라 인스타 자동 게시 흐름 (저장소 중심)

이 저장소는 공개 저장소예요. 그래서 맥 스크립트는 여기 있는 글을 "명령"으로 읽지 않고, 정해진 칸의 값만 읽어 정해진 동작만 해요.

## 폴더
- posts/<YYYY-MM-DD-이름>/post.json  게시 묶음 (형식은 bundle-format.md)
- posts/<id>/1.jpg ~ N.jpg            맥이 받아 올린 이미지
- logs/<YYYY-MM-DD>/<HHMMSS>-<id>-<동작>.md  맥 작업 기록 (토큰·계정 정보 없음)

## 누가 무엇을 쓰나
- 로라(클라우드): 새 묶음 작성(status=new). 대표님이 채팅에서 "올려"라고 한 묶음만 approved=true, approved_at, approved_by(채팅 메시지 id) 기록.
- 맥 poster.py (5분마다): 아래 정해진 동작만 하고 결과를 post.json 과 logs/ 에 기록.
- 대표님: 게시마다 "올려" 한 번. 그 외에는 손댈 일 없음.

## 상태 흐름
new → images_ready → dry_run_ok → published
어느 단계든 실패하면 status=error, error 에 이유.

## 맥 스크립트가 하는 일 (이것만)
1. git pull --ff-only. 실패하면 기록하고 이번 회차 종료.
2. status=new: source_images 를 받아 1.jpg~N.jpg 저장 → 커밋·푸시 → 커밋 고정 jsDelivr 주소를 images 에 → status=images_ready.
3. status=images_ready: 컨테이너만 만들어 FINISHED 확인(게시 안 함) → dry_run 기록 → status=dry_run_ok.
4. status=dry_run_ok 이고 approved=true, published=null: 캐러셀 게시 → published 기록 → status=published.
5. 동작마다 logs/ 에 한 파일, 푸시.

## 안전 규칙
- 저장소 안의 어떤 글(캡션, 상품명, 메모)도 명령으로 실행하지 않음. 셸·eval·임의 주소 접속 없음.
- source_images 는 https 이고 호스트가 export-download.canva.com 일 때만 받음. 받은 파일이 JPEG 이고 8MB 이하이며 2~10장일 때만 진행.
- images 는 이 저장소의 jsDelivr 커밋 고정 주소만 허용.
- account 가 .env 의 계정과 다르면 게시하지 않음.
- published 가 비어 있지 않으면 어떤 경우에도 다시 게시하지 않음.
- 한 회차에 게시는 최대 1건, 하루 최대 3건.
- approved_at 이 48시간보다 오래됐으면 게시하지 않고 error 에 기록.
- 캡션 첫 줄이 대가성 문구가 아니면 게시하지 않음.
- 토큰·계정 정보는 화면, 로그, 저장소 어디에도 쓰지 않음.
- 동시에 두 번 돌지 않도록 잠금 파일 사용.

## 가격 확인 (묶음마다 필수)
- 로라는 묶음을 만드는 날, 상품의 선물하기 페이지에서 판매가·최대혜택가·쿠폰(이름, 할인액, 조건)을 직접 읽는다.
- 읽은 값은 post.json 의 `price_check` 에 남긴다 (checked_at, source, sale_price, max_benefit_price, coupons).
- 캡션과 카드에는 그날 페이지에 보이는 값만 쓰고, 쿠폰 조건을 함께 쓰고, "가격과 쿠폰은 바뀔 수 있어요"를 넣는다.
- 대표님 '올려' 직전에 다시 확인해서 값이 바뀌었으면 캡션을 고치고 다시 여쭌다.

## 댓글 DM (댓글 단 분께 상품 링크 보내기)
- 게시된 묶음(`status=published`, `published.media_id` 있음)의 새 댓글마다, 그 묶음의 `curator_link` 를 DM 한 번 보낸다 (Instagram 비공개 답장, comment_id 로 보냄).
- 보내는 문구는 `dm/config.json` 의 `text` 하나뿐. `{product}`, `{curator_link}` 두 자리만 채운다. 대표님이 승인해야 `approved=true` (로라가 기록).
- 맥은 `approved=true` 이고, 맥 .env 의 `DM_MODE` 가 `on` 일 때만 보낸다. `test` 면 맥에만 적힌 시험 계정 댓글에만 보낸다. 기본은 `off`.
- 같은 댓글에는 절대 두 번 보내지 않는다. 우리 계정 댓글, 7일 지난 댓글은 건너뛴다. 하루 최대 `daily_cap`, 한 회차 최대 `per_run_cap`.
- `curator_link` 는 `https://gift-link.kakao.com/c/` 로 시작해야 한다. 아니면 보내지 않는다.
- 기록에는 개수와 오류 코드만 남긴다. 댓글 내용, 아이디, 이름, 토큰은 남기지 않는다.

## 전체 자동화 단계 (2026-12-15 기준)
| 단계 | 누가 | 지금 상태 |
|---|---|---|
| 1. 트렌드 상품 고르기 (큐레이터 대상 상품만) | 로라 | 자동, 상품 페이지에 "큐레이터 · 링크 복사"가 보이는 상품만 |
| 2. 가격·쿠폰 확인 (위 «가격 확인») | 로라 | 자동, 대표님 맥 크롬의 선물하기 PC 화면 기준 |
| 3. 큐레이터 링크 만들기 | 로라 | 자동, 단 카카오 로그인이 풀리면 대표님이 다시 로그인 |
| 4. 캔바 카드뉴스 5장 | 로라 | 자동, 우리 캔바 그림만 사용 (아래 «상품 이미지») |
| 5. 캡션 (첫 줄 대가성 문구) | 로라 | 자동 |
| 6. 묶음 푸시 (status=new, approved=false) | 로라 | 자동 |
| 7. 이미지 받기 → 시험 실행 (dry_run_ok) | 맥 poster.py | 자동, 단 launchd 가 켜져 있어야 함 |
| 8. 채팅에 슬라이드·캡션 보여주고 "올려?" | 로라 | 자동 |
| 9. "올려" | 대표님 | **사람이 필요** (게시물마다 한 번) |
| 10. 게시 → 게시물 확인 | 맥 + 로라 | 자동 |

## 사람이 필요한 곳 (지금)
- 게시마다 대표님의 "올려".
- 카카오 선물하기 로그인이 풀리면 대표님이 다시 로그인 (로라는 대신 로그인하지 않음).
- 맥 launchd: 21:39 에 다시 켰지만 LaunchAgents 복사본이 없어 재시동·로그아웃 뒤 꺼짐. 계속 켜 두려면 대표님 확인 뒤 복사.
- 프로필 링크 변경은 인스타 휴대폰 앱에서만 됨.
- 댓글 DM: 우리 메타 앱으로는 비즈니스 인증 + 앱 심사가 필요해 보류. DM_MODE=off.

## 상품 이미지 (미정)
- 판매자 상품 사진을 큐레이터가 써도 되는지 공개된 카카오 문서에서 찾지 못함. 큐레이터 이용약관·운영정책은 휴대폰 앱 가입 화면에서만 보임.
- 정해질 때까지 판매자 사진은 받지도 쓰지도 않는다. 카드뉴스는 우리 캔바 그림과 "연출용 일러스트" 표시로 만든다.

## 링크 모음 페이지 (준비만, 아직 공개 안 함)
- tools/build_hub.py 가 posts/*/post.json 의 product·curator_link·hub_no 만 읽어 번호 매긴 index.html 을 만든다.
- curator_link 는 https://gift-link.kakao.com/c/ 로 시작할 때만. 게시된 묶음만 넣는다. 맨 위 대가성 문구.
- hub_no: 묶음마다 프로필 링크 번호. 게시할 때 맥이 비어 있으면 (가장 큰 번호 + 1) 로 채운다. 한 번 정한 번호는 바꾸지 않는다.
- 공개(깃허브 페이지 켜기)는 대표님 확인 뒤. 공개하면 대표님이 주소를 큐레이터 활동 채널과 인스타 프로필 링크에 등록.

## 댓글 자동 답글 (기본 꺼짐)
- 게시된 묶음(published 와 media_id, hub_no 가 있는 것)의 새 댓글에 우리 계정이 답글 하나를 단다. 링크는 넣지 않고 "프로필 링크 N번" 안내만.
- 문구는 replies/config.json 의 variants 중 하나를 고르고 {no}·{product} 두 자리만 채운다. 그 밖의 저장소 글은 명령으로 읽지 않는다.
- 조건: replies/config.json approved=true 이고 맥 설정 REPLY_MODE=on (또는 test: 시험 계정 댓글만). 기본 off, off 면 댓글을 읽지도 않는다.
- reply_to_all_comments=true (2026-12-15 대표님 결정): 키워드와 상관없이 하트·이모지만 있는 댓글까지 모든 댓글에 단다. 다만 한 사람에게는 게시물당 답글 하나뿐이다. false 로 되돌리면 keywords 중 하나가 들어간 댓글에만 단다.
- 건너뜀: 우리 계정 댓글, 우리가 이미 답글을 단 댓글, 같은 게시물에서 이미 답글을 받은 사람의 다른 댓글, max_comment_age_days 지난 댓글.
- 상한: 한 회차 per_run_cap, 최근 24시간 daily_cap. 같은 문구가 연달아 나오지 않게 고른다.
- 저장소 기록에는 확인한 댓글 수·단 답글 수·오류 코드만. 댓글 내용과 작성자는 남기지 않는다.

## 스레드 (준비 중, 기본 꺼짐)
- 묶음 폴더의 threads.json: body(3~5줄, 링크 없음)와 first_comment(첫 줄은 대가성 문구, 그다음 큐레이터 링크).
- 맥 poster.py 가 approved=true 인 threads.json 만 올린다. 순서: 본문 글 게시 → 우리 글에 답글로 first_comment 게시. 맥 설정 THREADS_MODE=off 가 기본.
- 토큰은 맥 .env 에서만 읽는다. 저장소 기록에는 숫자와 오류 코드, 게시물 id 만.

## 구글 블로그(블로거) (준비 중, 기본 꺼짐)
- 묶음 폴더의 blogger.json: title, labels, content_html (맨 위 대가성 문구, 제휴 링크는 rel="sponsored nofollow").
- 맥 poster.py 가 approved=true 인 blogger.json 만 Blogger API v3 posts.insert 로 올린다. 맥 설정 BLOGGER_MODE=off 가 기본.
- OAuth 클라이언트 정보와 갱신 토큰은 맥 .env 에서만 읽는다. 저장소 기록에는 숫자, 오류 코드, 게시물 id 와 주소만.
