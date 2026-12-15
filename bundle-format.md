# 로라 인스타 게시 묶음 형식 (laura-assets 저장소)

경로: posts/<YYYY-MM-DD-이름>/post.json

{
  "id": "2026-12-15-tart",
  "account": "infinaxis.dev",
  "product": "르까도드마비 플라워벌룬 한입 타르트 16개입",
  "source_images": ["<캔바 JPG 내보내기 주소 1>", "... 최대 10개"],
  "images": [],            // 맥 스크립트가 채움: jsDelivr 커밋 고정 주소
  "caption": "<대가성 문구로 시작하는 전체 캡션>",
  "approved": false,       // 대표님 '올려' 후 로라가 true 로 바꿈
  "approved_at": null,     // 로라가 기록 (UTC)
  "approved_by": null,     // 대표님 '올려' 채팅 메시지 id
  "status": "new",         // new → images_ready → dry_run_ok → published / error
  "dry_run": null,         // {"at": "...", "result": "FINISHED"}
  "published": null,       // {"at": "...", "media_id": "...", "permalink": "..."}
  "error": null
}

규칙
- 이미지는 JPEG, 4:5(1080x1350), 최대 10장.
- 캡션 첫 줄은 항상 대가성 문구, 링크 없음.
- 스크립트는 approved=true 이고 published=null 인 묶음만 게시.
- 토큰은 맥 .env 에만, 저장소·로그에 절대 쓰지 않음.
- 전체 흐름과 안전 규칙은 PIPELINE.md.
