#!/usr/bin/env python3
"""로라 자체 리뷰: 게시 전에 묶음(post.json / blogger.json / threads.json)을 규칙대로 검사한다.

이 파일은 로라(클라우드)가 실행한다. 맥 스크립트는 이 파일을 실행하지 않는다.
네트워크를 쓰지 않는다. 이미지 주소 열림 확인은 결과에 '주소 목록'으로만 남기고 따로 확인한다.

사용: python3 tools/review.py [묶음 폴더 ...]   (없으면 posts/ 아래 게시 전 묶음 전부)
결과: 화면에 표, 종료 코드 0(통과) / 1(실패 있음)
"""
import json, re, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DISCLOSURE = "이 포스팅은 제휴마케팅 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다."
COUPON = ["쿠폰", "최대혜택", "혜택가", "할인쿠폰"]
SEASONAL = ["크리스마스", "성탄", "연말", "송년", "홀리데이", "겨울", "새해", "신년", "산타"]
FIRST_PERSON = re.compile(r"(저는|제가|저도|저한테|저희|나는|내가|제 )")
CURATOR = re.compile(r"https://gift-link\.kakao\.com/c/[A-Za-z0-9]+")
URL = re.compile(r"https?://\S+")
PRICE = re.compile(r"판매가\s*:?\s*([\d,]+)\s*원")
CFG = json.loads((ROOT / "tools" / "review_config.json").read_text())


class R:
    def __init__(self, name):
        self.name, self.items = name, []

    def ok(self, cond, label, detail=""):
        self.items.append(("통과" if cond else "실패", label, detail))

    def warn(self, label, detail=""):
        self.items.append(("주의", label, detail))

    @property
    def failed(self):
        return any(s == "실패" for s, _, _ in self.items)


def common(r, text, price_check, season_is_fail):
    for w in COUPON:
        r.ok(w not in text, f"쿠폰·혜택가 표현 없음 ({w})") if w in text else None
    if not any(w in text for w in COUPON):
        r.ok(True, "쿠폰·혜택가 표현 없음")
    found = [w for w in SEASONAL if w in text]
    if found:
        (r.ok(False, "계절 단어 없음", ", ".join(found)) if season_is_fail
         else r.warn("계절 단어", ", ".join(found)))
    else:
        r.ok(True, "계절 단어 없음")
    prices = {int(p.replace(",", "")) for p in PRICE.findall(text)}
    if price_check:
        want = price_check.get("sale_price")
        r.ok(prices == {want} if prices else True, "가격 = 확인한 판매가",
             f"글 {sorted(prices) or '언급 없음'} / 확인 {want:,}원 ({price_check.get('checked_at','')})")
    else:
        r.ok(not prices, "가격 확인 기록", "글에 가격이 있는데 price_check 가 없음" if prices else "가격 언급 없음")


def hub(path, d):
    r = R(f"블로그 링크 모음 {path.parent.name}")
    html = d["content_html"]
    text = re.sub(r"<[^>]+>", " ", html)
    first_p = re.search(r"<p>(.*?)</p>", html, re.S)
    r.ok(first_p and DISCLOSURE in first_p.group(1), "대가성 문구가 맨 위")
    items = d.get("hub_items") or []
    links = re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>', html)
    cur = [l for l in links if CURATOR.fullmatch(l)]
    own = [l for l in links if l.startswith(CFG["blog_url"])]
    r.ok(len(cur) == len(items) and set(cur) == {i["curator_link"] for i in items}, "번호마다 큐레이터 링크 1개", f"링크 {len(cur)}개 / 상품 {len(items)}개")
    r.ok(len(links) == len(cur) + len(own), "다른 곳 링크 없음 (큐레이터·우리 블로그만)", f"전체 {len(links)}개")
    r.ok(all('sponsored' in a for a in re.findall(r"<a\s[^>]*>", html) if "gift-link.kakao.com" in a), "큐레이터 링크에 rel=sponsored")
    nos = [i["no"] for i in items]
    r.ok(nos == list(range(1, len(items) + 1)), "번호가 1부터 이어짐", str(nos))
    for i in items:
        r.ok(f'<h2>{i["no"]}. ' in html, f'{i["no"]}번 제목 있음')
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', html)
    r.ok(len(imgs) >= 1 and all(x.startswith(CFG["image_host"]) for x in imgs), "직접 만든 이미지(저장소 주소)", f"{len(imgs)}장")
    for w in COUPON:
        if w in text:
            r.ok(False, "쿠폰·혜택가 표현 없음", w)
    found = [w for w in SEASONAL if w in d["title"] + text]
    r.ok(not found, "계절 단어 없음", ", ".join(found))
    prices = {int(p.replace(",", "")) for p in PRICE.findall(text)}
    want = {i["price_check"]["sale_price"] for i in items}
    r.ok(prices == want, "가격 = 확인한 판매가", f"글 {sorted(prices)} / 확인 {sorted(want)}")
    return r, imgs


def blog(path, d):
    if d.get("kind") == "hub":
        return hub(path, d)
    r = R(f"블로그 {path.parent.name}")
    html = d["content_html"]
    text = re.sub(r"<[^>]+>", " ", html)
    first_p = re.search(r"<p>(.*?)</p>", html, re.S)
    r.ok(first_p and DISCLOSURE in first_p.group(1), "대가성 문구가 맨 위")
    links = re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>', html)
    r.ok(len(links) == 1, "링크 1개", f"{len(links)}개")
    r.ok(all(CURATOR.fullmatch(l) for l in links), "큐레이터 링크 형식", ", ".join(links))
    r.ok(d.get("curator_link") in links, "curator_link 칸과 본문 링크 일치", str(d.get("curator_link")))
    r.ok(all('sponsored' in a for a in re.findall(r"<a\s[^>]*>", html)), "링크에 rel=sponsored")
    imgs = re.findall(r'<img[^>]+src="([^"]+)"', html)
    r.ok(len(imgs) >= 1 and all(i.startswith(CFG["image_host"]) for i in imgs), "직접 만든 이미지(저장소 주소)", f"{len(imgs)}장")
    r.ok(len(d["title"]) <= 100, "제목 길이", f"{len(d['title'])}자")
    r.ok(len(text) >= 400, "본문 분량", f"{len(text)}자")
    common(r, d["title"] + text, d.get("price_check"), season_is_fail=True)
    return r, imgs


def ig(path, d):
    r = R(f"인스타 {path.parent.name}")
    cap = d["caption"]
    r.ok(cap.startswith(DISCLOSURE), "대가성 문구가 첫 줄")
    r.ok(not URL.search(cap), "캡션에 링크 없음")
    tags = re.findall(r"#\S+", cap)
    r.ok(len(tags) <= 30, "해시태그 30개 이하", f"{len(tags)}개")
    r.ok(len(cap) <= 2200, "캡션 2,200자 이하", f"{len(cap)}자")
    imgs = d.get("images") or []
    r.ok(1 <= len(imgs) <= 10 and all(i.startswith(CFG["image_host"]) for i in imgs), "이미지 1~10장(저장소 주소)", f"{len(imgs)}장")
    if "프로필" in cap:
        prof = CFG["instagram_profile_links"]
        if CFG["blog_url"] in prof or CFG["blog_url"] + "/" in prof:
            hubd = json.loads((ROOT / "posts" / "blog-hub" / "blogger.json").read_text())
            m = re.search(r"(\d+)번", cap)
            item = next((i for i in hubd.get("hub_items", []) if m and i["no"] == int(m.group(1))), None)
            r.ok(item is not None and item["curator_link"] == d.get("curator_link"),
                 "캡션의 번호 = 블로그 링크 모음의 같은 상품", f"캡션 {m.group(0) if m else '번호 없음'}")
            r.ok(bool(hubd.get("published")), "블로그 링크 모음 글이 올라가 있음", "아직 안 올라감" if not hubd.get("published") else hubd.get("url", ""))
        else:
            r.ok(d.get("curator_link") in prof, "'프로필 링크' 안내 = 실제 프로필 링크",
                 f"이 글 {d.get('curator_link')} / 프로필 {', '.join(prof)}")
    r.warn("슬라이드 속 글자는 사람이 확인", "이미지 안 글자는 자동 검사 못 함")
    common(r, cap, d.get("price_check"), season_is_fail=False)
    return r, imgs


def threads(path, d):
    r = R(f"스레드 {path.parent.name}")
    body = d["body"]
    lines = [l for l in body.split("\n") if l.strip()]
    r.ok(3 <= len(lines) <= 5, "본문 3~5줄", f"{len(lines)}줄")
    r.ok(len(body) <= 500, "본문 500자 이하", f"{len(body)}자")
    r.ok(not URL.search(body), "본문에 링크 없음")
    if FIRST_PERSON.search(body):
        r.ok(True, "1인칭")
    else:
        r.warn("1인칭 표현이 안 보임")
    if d.get("link_free"):
        r.ok(not d.get("first_comment"), "링크 없는 글: 첫 댓글 없음")
        r.ok(DISCLOSURE not in body, "링크 없는 글: 대가성 문구 불필요")
        common(r, body, d.get("price_check"), season_is_fail=False)
    else:
        fc = d.get("first_comment") or ""
        r.ok(fc.startswith(DISCLOSURE), "첫 댓글 맨 위 대가성 문구")
        links = URL.findall(fc)
        r.ok(len(links) == 1 and CURATOR.fullmatch(links[0]) and links[0] == d.get("curator_link"), "첫 댓글 링크 1개 = curator_link", ", ".join(links))
        r.ok(len(fc) <= 500, "첫 댓글 500자 이하", f"{len(fc)}자")
        common(r, body + "\n" + fc, d.get("price_check"), season_is_fail=False)
    return r, []


def targets(args):
    if args:
        for a in args:
            p = ROOT / a if not pathlib.Path(a).is_absolute() else pathlib.Path(a)
            yield from sorted(p.glob("*.json")) if p.is_dir() else [p]
    else:
        for p in sorted((ROOT / "posts").glob("*/*.json")):
            yield p


def main():
    kinds = {"blogger.json": blog, "post.json": ig, "threads.json": threads}
    reports, all_imgs, bad = [], [], False
    for p in targets(sys.argv[1:]):
        if p.name not in kinds:
            continue
        d = json.loads(p.read_text())
        if d.get("published") or d.get("status") == "published":
            continue
        r, imgs = kinds[p.name](p, d)
        reports.append(r); all_imgs += imgs; bad |= r.failed
    for r in reports:
        print(f"\n## {r.name}: {'실패' if r.failed else '통과'}")
        for s, label, detail in r.items:
            print(f"- [{s}] {label}" + (f" — {detail}" if detail else ""))
    if all_imgs:
        print("\n## 열림 확인할 이미지 주소")
        for i in all_imgs:
            print("-", i)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
