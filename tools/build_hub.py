#!/usr/bin/env python3
"""posts/*/post.json 을 읽어 번호 매긴 선물 링크 모음 페이지(index.html)를 만든다.
- 저장소 글을 명령으로 실행하지 않는다. 정해진 칸(product, curator_link, hub_no)만 읽는다.
- curator_link 는 https://gift-link.kakao.com/c/ 로 시작할 때만 넣는다.
- 기본은 게시된 묶음(published 칸이 있는 것)만. --preview 면 게시 전 묶음도 넣는다.
"""
import json, sys, html, pathlib
PREFIX = "https://gift-link.kakao.com/c/"
DISCLOSURE = "이 페이지는 제휴마케팅 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."

def load(repo, preview):
    items = []
    for p in sorted(pathlib.Path(repo, "posts").glob("*/post.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        link = d.get("curator_link") or ""
        if not link.startswith(PREFIX) or any(c in link for c in '"<> '):
            continue
        if not preview and not d.get("published"):
            continue
        pub = d.get("published") or {}
        items.append({"no": d.get("hub_no"), "name": d.get("product", ""), "link": link, "id": d.get("id", p.parent.name),
                      "order": (0 if pub else 1, str(pub.get("at") or pub.get("published_at") or ""), d.get("id", ""))})
    nxt = max([i["no"] or 0 for i in items] + [0]) + 1
    # 번호가 없는 묶음은 게시된 순서대로, 게시 전 묶음은 그 뒤에 번호를 붙인다.
    for i in sorted(items, key=lambda i: i["order"]):
        if not i["no"]:
            i["no"] = nxt; nxt += 1
    return sorted(items, key=lambda i: -i["no"])  # 최신 번호가 위

def render(items):
    rows = "\n".join(
        f'<a class="item" href="{html.escape(i["link"])}" rel="sponsored noopener">'
        f'<span class="no">{i["no"]}</span><span class="name">{html.escape(i["name"])}</span>'
        f'<span class="go">선물 정보 확인 ›</span></a>' for i in items)
    return f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>로라 선물 링크</title>
<style>
body{{margin:0;background:#f6efe4;font-family:-apple-system,'Apple SD Gothic Neo','Noto Sans KR',sans-serif;color:#3b1f1f}}
main{{max-width:480px;margin:0 auto;padding:20px 16px 40px}}
.disc{{background:#7a1f2b;color:#fff;font-size:13px;line-height:1.5;padding:10px 12px;border-radius:10px}}
h1{{font-size:22px;margin:20px 0 4px}} p.sub{{margin:0 0 16px;font-size:14px;color:#6b4b4b}}
.item{{display:flex;align-items:center;gap:12px;background:#fff;border:1px solid #e6d6c2;border-radius:14px;padding:14px;margin:10px 0;text-decoration:none;color:inherit}}
.no{{flex:none;width:34px;height:34px;border-radius:50%;background:#1f4d3a;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700}}
.name{{flex:1;font-size:15px;font-weight:600;line-height:1.4}} .go{{flex:none;font-size:12px;color:#7a1f2b}}
.foot{{font-size:12px;color:#6b4b4b;margin-top:18px;line-height:1.6}}
</style></head><body><main>
<div class="disc">{DISCLOSURE}</div>
<h1>로라 선물 링크</h1><p class="sub">게시물 번호와 같은 번호를 눌러 주세요.</p>
{rows}
<p class="foot">가격과 쿠폰은 카카오톡 선물하기 상품 페이지에서 확인해 주세요. 가격과 쿠폰은 바뀔 수 있어요.</p>
</main></body></html>"""

if __name__ == "__main__":
    repo = sys.argv[1]; out = sys.argv[2]; preview = "--preview" in sys.argv
    pathlib.Path(out).write_text(render(load(repo, preview)), encoding="utf-8")
    print(out)
