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
