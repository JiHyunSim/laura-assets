#!/usr/bin/env python3
"""로라 카드 디자인 틀 (2026-12 새 버전, 'editorial cherry').

spec JSON 하나로 인스타 캐러셀(1080x1350)과 블로그 대표 이미지(1200x1500 같은 비율)를 만든다.
- 상품 사진은 쓰지 않는다. 그림은 이 스크립트가 직접 그린 도형뿐이다 (캐릭터 그림 없음).
- 사용: python3 tools/design.py spec.json out_dir
spec 예시는 posts/2026-12-16-hairbrush/design.json 참고.
"""
import json, sys, random, pathlib, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1350
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
SERIF_R = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
SANS_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SANS_R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
KR = 1  # ttc 안 Korean 글꼴 번호

PALETTES = {
    # 2026 트렌드: 체리 레드 + 밀크 아이보리 + 블러시 핑크
    "cherry": dict(bg="#F4EDE4", ink="#2B1D1B", sub="#7A6560", accent="#A8203A", soft="#F1CBD0", soft2="#E9DDD0", line="#D9CBBE", chip="#FFFFFF", cta_sub="#F6D9DE", cta_big="#C24A5E"),
    # 버터 옐로 + 모카
    "butter": dict(bg="#F6F0DE", ink="#33261F", sub="#7D6B5D", accent="#6B4A36", soft="#F0DE9C", soft2="#EADFC9", line="#DCCFB4", chip="#FFFDF6", cta_sub="#F1E3C4", cta_big="#86634B"),
    # 세이지 그린 + 크림
    "sage": dict(bg="#EEF0E8", ink="#22291F", sub="#66705F", accent="#3F5A43", soft="#CFDCC6", soft2="#E1E5D8", line="#CCD3C3", chip="#FBFCF8", cta_sub="#DCE7D5", cta_big="#58775C"),
}

def F(path, size): return ImageFont.truetype(path, size, index=KR)

def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def grain(img, amount=7, seed=3):
    rnd = random.Random(seed)
    noise = Image.effect_noise(img.size, 40).convert("L")
    noise = noise.point(lambda v: 128 + (v - 128) * amount // 40)
    base = img.convert("RGB")
    return Image.blend(base, Image.merge("RGB", (noise, noise, noise)), 0.045)

def tracked(d, xy, text, font, fill, track=6):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track
    return x

def tracked_w(d, text, font, track=6):
    return sum(d.textlength(ch, font=font) + track for ch in text) - track

def wrap(d, text, font, maxw):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            t = (cur + " " + word).strip()
            if d.textlength(t, font=font) <= maxw: cur = t
            else:
                if cur: lines.append(cur)
                cur = word
        lines.append(cur)
    return lines

def frame(P, no, idx, total, handle):
    img = Image.new("RGB", (W, H), P["bg"])
    d = ImageDraw.Draw(img)
    f = F(SANS_B, 22)
    tracked(d, (72, 64), "LAURA'S GIFT NOTE", f, P["ink"], 5)
    t = no if isinstance(no, str) else f"No.{no:02d}"
    d.text((W - 72 - d.textlength(t, font=F(SERIF, 26)), 58), t, font=F(SERIF, 26), fill=P["accent"])
    d.line((72, 108, W - 72, 108), fill=P["line"], width=2)
    d.line((72, H - 110, W - 72, H - 110), fill=P["line"], width=2)
    fs = F(SANS_R, 24)
    d.text((72, H - 88), handle, font=fs, fill=P["sub"])
    pg = f"{idx:02d} / {total:02d}"
    d.text((W - 72 - d.textlength(pg, font=fs), H - 88), pg, font=fs, fill=P["sub"])
    return img, d

def chip(d, x, y, text, P, filled=False, size=28):
    f = F(SANS_B, size)
    w = d.textlength(text, font=f) + 44
    h = size + 30
    if filled:
        d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=P["accent"])
        d.text((x + 22, y + 11), text, font=f, fill="#FFFFFF")
    else:
        d.rounded_rectangle((x, y, x + w, y + h), radius=h // 2, fill=P["chip"], outline=P["line"], width=2)
        d.text((x + 22, y + 11), text, font=f, fill=P["ink"])
    return x + w

def sparkle(d, cx, cy, r, color):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(a - math.pi / 2), cy + rr * math.sin(a - math.pi / 2)))
    d.polygon(pts, fill=color)

# ---------- 직접 그린 소품 그림 ----------
def draw_hairbrush(img, box, P):
    """빗고데기 모양을 추상적으로 그린다 (실제 상품 사진·캐릭터 아님). box 크기에 맞춰 비율로 그린다."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    S = 2  # 매끈하게 그리려고 2배로 그린 뒤 줄인다
    L = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    cx = bw * S // 2
    head_h = int(bh * S * 0.56); head_w = int(min(bw * S * 0.62, head_h * 0.78))
    hx0, hy0 = cx - head_w // 2, int(bh * S * 0.04)
    hx1, hy1 = hx0 + head_w, hy0 + head_h
    d.rounded_rectangle((hx0, hy0, hx1, hy1), radius=head_w // 2, fill=hexrgb(P["soft"]) + (255,), outline=hexrgb("#DFA3AD") + (255,), width=6)
    pad = int(head_w * 0.11)
    d.rounded_rectangle((hx0 + pad, hy0 + pad, hx1 - pad, hy1 - pad), radius=head_w // 2 - pad, fill=(247, 221, 225, 255))
    cols, rows = 5, 7
    gx = (head_w - 2 * pad) / (cols + 1); gy = (head_h - 2 * pad) / (rows + 1)
    for r in range(rows):
        for c in range(cols):
            px = hx0 + pad + gx * (c + 1); py = hy0 + pad + gy * (r + 1)
            R = int(gx * 0.26)
            d.ellipse((px - R, py - R, px + R, py + R), fill=(255, 255, 255, 255))
            d.ellipse((px - R // 2, py - R // 2, px + R // 2, py + R // 2), fill=hexrgb(P["accent"]) + (255,))
    neck_w = int(head_w * 0.5)
    d.rounded_rectangle((cx - neck_w // 2, hy1 - 24, cx + neck_w // 2, hy1 + 50), radius=30, fill=(243, 231, 225, 255))
    hw = int(head_w * 0.36)
    top = hy1 + 30; bot = int(bh * S * 0.97)
    d.rounded_rectangle((cx - hw // 2, top, cx + hw // 2, bot), radius=hw // 2, fill=(251, 246, 242, 255), outline=hexrgb(P["line"]) + (255,), width=6)
    bwid = int(hw * 0.32)
    d.rounded_rectangle((cx - bwid // 2, top + 60, cx + bwid // 2, top + 60 + bwid * 3), radius=bwid // 2, fill=hexrgb(P["accent"]) + (255,))
    for i in range(3):
        yy = top + 60 + bwid * 3 + 40 + i * 34
        d.ellipse((cx - 9, yy - 9, cx + 9, yy + 9), fill=hexrgb(P["soft"]) + (255,))
    L = L.rotate(-14, resample=Image.BICUBIC, expand=False).resize((bw, bh), Image.LANCZOS)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((x0 + bw * 0.18, y1 - 34, x1 - bw * 0.18, y1 + 6), fill=(70, 35, 35, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    base = img.convert("RGBA"); base = Image.alpha_composite(base, sh)
    base.paste(L, (x0, y0), L)
    img.paste(base.convert("RGB"))
    dd = ImageDraw.Draw(img)
    sparkle(dd, x1 + 40, y0 + 30, 30, P["accent"])
    sparkle(dd, x0 - 40, y0 + bh * 0.45, 18, P["accent"])
    sparkle(dd, x1 + 20, y0 + bh * 0.6, 12, P["sub"])

def draw_giftbox(img, box, P):
    x0, y0, x1, y1 = box
    d = ImageDraw.Draw(img)
    cx = (x0 + x1) // 2
    bw, bh = 300, 230
    by = y1 - bh - 20
    d.rounded_rectangle((cx - bw // 2, by, cx + bw // 2, by + bh), radius=18, fill=P["soft"])
    d.rounded_rectangle((cx - bw // 2 - 18, by - 60, cx + bw // 2 + 18, by + 10), radius=16, fill=P["soft"], outline=P["line"], width=2)
    d.rectangle((cx - 22, by - 60, cx + 22, by + bh), fill=P["accent"])
    d.ellipse((cx - 110, by - 150, cx - 6, by - 56), outline=P["accent"], width=22)
    d.ellipse((cx + 6, by - 150, cx + 110, by - 56), outline=P["accent"], width=22)
    sparkle(d, x1 - 60, y0 + 40, 28, P["accent"]); sparkle(d, x0 + 60, y0 + 120, 16, P["sub"])

def draw_tarts(img, box, P):
    """위에서 본 타르트 상자: 4가지 색 필링의 동그란 타르트 8개 (상품 사진 아님)."""
    x0, y0, x1, y1 = box
    S = 2
    w, h = (x1 - x0) * S, (y1 - y0) * S
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    bw, bh = int(w * 0.98), int(h * 0.62)
    bx, by = (w - bw) // 2, (h - bh) // 2 + 40
    d.rounded_rectangle((bx + 16, by + 26, bx + bw + 16, by + bh + 26), radius=40, fill=(0, 0, 0, 40))
    d.rounded_rectangle((bx, by, bx + bw, by + bh), radius=40, fill=hexrgb(P["chip"]), outline=hexrgb(P["line"]), width=6)
    fills = ["#5B3A2E", "#3B2722", "#B0384B", "#8A5A7A"]  # 호두·카카오닙스·라즈베리·무화과 느낌의 색
    cols, rows = 4, 2
    cw, ch = bw / cols, bh / rows
    r = int(min(cw, ch) * 0.40)
    crust = hexrgb("#D9A56B")
    for j in range(rows):
        for i in range(cols):
            cx, cy = bx + cw * (i + .5), by + ch * (j + .5)
            for k in range(14):  # 주름진 타르트 가장자리
                a = 2 * math.pi * k / 14
                d.ellipse((cx + r * .86 * math.cos(a) - r * .22, cy + r * .86 * math.sin(a) - r * .22,
                           cx + r * .86 * math.cos(a) + r * .22, cy + r * .86 * math.sin(a) + r * .22), fill=crust)
            d.ellipse((cx - r * .9, cy - r * .9, cx + r * .9, cy + r * .9), fill=crust)
            d.ellipse((cx - r * .7, cy - r * .7, cx + r * .7, cy + r * .7), fill=hexrgb(fills[i]))
            d.ellipse((cx - r * .42, cy - r * .5, cx - r * .12, cy - r * .3), fill=(255, 255, 255, 70))
    lay = lay.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    img.paste(lay, (x0, y0), lay)
    dd = ImageDraw.Draw(img)
    sparkle(dd, x1 - 20, y0 + 30, 26, P["accent"]); sparkle(dd, x0 + 30, y0 + 70, 14, P["sub"])

ART = {"hairbrush": draw_hairbrush, "giftbox": draw_giftbox, "tarts": draw_tarts}

# ---------- 장 종류 ----------
def slide_cover(s, P, ctx):
    img, d = frame(P, ctx["no"], ctx["idx"], ctx["total"], ctx["handle"])
    y = 160
    if s.get("kicker"):
        chip(d, 72, y, s["kicker"], P, filled=True, size=26); y += 92
    fh = F(SERIF, 76)
    for line in s["title"].split("\n"):
        d.text((72, y), line, font=fh, fill=P["ink"]); y += 100
    if s.get("subtitle"):
        y += 8
        d.text((72, y + 6), s["subtitle"], font=F(SANS_R, 32), fill=P["sub"]); y += 56
    # 그림 카드
    top = max(y + 36, 560)
    d.rounded_rectangle((72, top, W - 72, H - 150), radius=36, fill=P["soft2"])
    ab = s.get("art_box") or ((140, top + 60, W - 140, H - 190) if s.get("art") == "tarts" else (330, top + 40, W - 330, H - 180))
    ART[s.get("art", "giftbox")](img, tuple(ab), P)
    return img

def slide_list(s, P, ctx):
    img, d = frame(P, ctx["no"], ctx["idx"], ctx["total"], ctx["handle"])
    y = 170
    if s.get("kicker"):
        tracked(d, (72, y), s["kicker"], F(SANS_B, 24), P["accent"], 4); y += 56
    fh = F(SERIF, 66)
    for line in s["title"].split("\n"):
        d.text((72, y), line, font=fh, fill=P["ink"]); y += 88
    y += 30
    fn = F(SERIF, 54); fb = F(SANS_B, 38); fr = F(SANS_R, 31)
    blocks = []
    for it in s["items"]:
        lines = wrap(d, it.get("body", ""), fr, W - 200 - 110)
        blocks.append((it["head"], lines, 60 + len(lines) * 48))
    area = (H - 150) - y
    gap = max(40, (area - sum(b[2] for b in blocks)) // (len(blocks)))
    gap = min(gap, 110)
    for i, (head, lines, h) in enumerate(blocks, 1):
        d.rounded_rectangle((72, y, W - 72, y + h + 50), radius=28, fill=P["chip"], outline=P["line"], width=2)
        d.text((104, y + 22), f"{i:02d}", font=fn, fill=P["accent"])
        d.text((200, y + 28), head, font=fb, fill=P["ink"])
        yy = y + 28 + 60
        for ln in lines:
            d.text((200, yy), ln, font=fr, fill=P["sub"]); yy += 48
        y += h + 50 + min(gap, 36)
    return img

def slide_facts(s, P, ctx):
    img, d = frame(P, ctx["no"], ctx["idx"], ctx["total"], ctx["handle"])
    y = 170
    if s.get("kicker"):
        tracked(d, (72, y), s["kicker"], F(SANS_B, 24), P["accent"], 4); y += 56
    fh = F(SERIF, 62)
    for line in s["title"].split("\n"):
        d.text((72, y), line, font=fh, fill=P["ink"]); y += 84
    y += 30
    # 가격 강조 카드
    if s.get("price"):
        d.rounded_rectangle((72, y, W - 72, y + 200), radius=30, fill=P["chip"], outline=P["line"], width=2)
        d.text((112, y + 34), s.get("price_label", "판매가"), font=F(SANS_B, 28), fill=P["sub"])
        d.text((112, y + 76), s["price"], font=F(SERIF, 78), fill=P["accent"])
        if s.get("price_note"):
            fnote = F(SANS_R, 26)
            d.text((W - 112 - d.textlength(s["price_note"], font=fnote), y + 140), s["price_note"], font=fnote, fill=P["sub"])
        y += 240
    fk = F(SANS_B, 34); fv = F(SANS_R, 34)
    for k, v in s["rows"]:
        d.text((72, y), k, font=fk, fill=P["ink"])
        yy = y
        for ln in wrap(d, v, fv, W - 260 - 72):
            d.text((260, yy), ln, font=fv, fill=P["sub"]); yy += 50
        y = max(y + 50, yy) + 40
        d.line((72, y - 20, W - 72, y - 20), fill=P["line"], width=1)
    if s.get("chips"):
        x = 72; y += 20
        for i, c in enumerate(s["chips"]):
            x = chip(d, x, y, c, P, filled=(i == 0), size=28) + 14
    if s.get("footnote"):
        d.text((72, H - 170), s["footnote"], font=F(SANS_R, 24), fill=P["sub"])
    return img

def slide_cta(s, P, ctx):
    img, d = frame(P, ctx["no"], ctx["idx"], ctx["total"], ctx["handle"])
    d.rounded_rectangle((72, 160, W - 72, H - 150), radius=40, fill=P["accent"])
    y = 240
    tracked(d, (132, y), s.get("kicker", "HOW TO FIND"), F(SANS_B, 24), P["cta_sub"], 5); y += 70
    for line in s["title"].split("\n"):
        d.text((132, y), line, font=F(SERIF, 70), fill="#FFFFFF"); y += 96
    y += 40
    for st in s["steps"]:
        d.rounded_rectangle((132, y, W - 132, y + 96), radius=48, fill="#FFFFFF")
        d.text((172, y + 26), st, font=F(SANS_B, 34), fill=P["ink"]); y += 124
    # 큰 번호
    if s.get("big_no"):
        fb = F(SERIF, 300)
        t = s["big_no"]
        d.text((W - 132 - d.textlength(t, font=fb), H - 560), t, font=fb, fill=P["cta_big"])
    if s.get("footnote"):
        for i, ln in enumerate(s["footnote"].split("\n")):
            d.text((132, H - 250 + i * 40), ln, font=F(SANS_R, 26), fill=P["cta_sub"])
    return img

KINDS = {"cover": slide_cover, "list": slide_list, "facts": slide_facts, "cta": slide_cta}

def build(spec, out):
    P = PALETTES[spec.get("palette", "cherry")]
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    total = len(spec["slides"]); files = []
    for i, s in enumerate(spec["slides"], 1):
        ctx = dict(no=spec["no"], idx=i, total=total, handle=spec.get("handle", "@infinaxis.dev"))
        img = grain(KINDS[s["kind"]](s, P, ctx))
        p = out / f"{i}.jpg"; img.save(p, quality=92); files.append(str(p))
    return files

if __name__ == "__main__":
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    for f in build(spec, sys.argv[2]): print(f)
