#!/usr/bin/env python3
"""Blog-Cover im Collage-Stil (nur Python + Pillow + fontTools).

Aufruf im Repo-Root:  python3 tools/make-cover.py <stamm> [<stamm> ...]
  <stamm> = Dateiname ohne "blog-" und ".html", z. B. planung-2027
  ohne Argument: alle blog-*.html
Liest Titel (h1) und Kategorie (x-eyebrow) aus blog-<stamm>.html und schreibt
  assets/covers/<stamm>.jpg   (1200x1200, für og:image)
  assets/covers/<stamm>.webp  (640x640, für das Polaroid im Kopfbereich)
Voraussetzung: pip install pillow fonttools brotli
"""
import glob, html, os, random, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FONTDIR = os.path.join(ROOT, 'assets', 'fonts')
CACHE = os.path.join(os.path.expanduser('~'), '.cache', 'schweikhardt-fonts')
PAPER, PET, DARK, SAND, LIGHT, INK, MUTED = (239, 232, 218), (18, 103, 106), (31, 43, 45), (221, 191, 142), (247, 241, 227), (23, 32, 74), (58, 70, 72)
W = 1200


def ttf(name):
    os.makedirs(CACHE, exist_ok=True)
    out = os.path.join(CACHE, name.replace('.woff2', '.ttf'))
    if not os.path.exists(out):
        from fontTools.ttLib import TTFont
        f = TTFont(os.path.join(FONTDIR, name)); f.flavor = None; f.save(out)
    return out


def plain(s):
    s = re.sub(r'</span>\s*</span>\s*<span class="r">', ' ', s)
    s = re.sub(r'<br\s*/?>', ' ', s)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s).replace('&shy;', ''))).strip()


def split_title(t):
    m = re.match(r'^(.{12,}?)(:| —| –|\?)\s+(.+)$', t)
    if not m: return t, ''
    return m.group(1) + ('?' if m.group(2) == '?' else ''), m.group(3)


def rows(t, n):
    words = ' '.join(w.replace('-', '- ') if len(w) > 20 else w for w in t.split(' ')).split(' ')
    target = len(t) / n; out = []; cur = ''
    for w in words:
        if cur and len(cur + w) > target * 1.12 and len(out) < n - 1:
            out.append(cur); cur = w
        else:
            cur = (cur + w if cur.endswith('-') else cur + ' ' + w) if cur else w
    out.append(cur)
    return out


def tlen(font, text):
    sp = font.size * .26
    return sum(font.getlength(w) for w in text.split(' ')) + sp * (len(text.split(' ')) - 1)


def tdraw(d, xy, text, font, fill):
    x, y = xy; sp = font.size * .26
    for w in text.split(' '):
        d.text((x, y), w, font=font, fill=fill); x += font.getlength(w) + sp


def ring(size, alpha=1.0):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = size / 2; r = size * .36
    for i in range(3):
        rr = r + random.uniform(-3, 3)
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(112, 74, 36, int(60 * alpha)), width=int(size * .04))
    d.ellipse([c - r * .86, c - r * .86, c + r * .86, c + r * .86], outline=(112, 74, 36, int(25 * alpha)), width=int(size * .02))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def box(text, font, bg, fg, angle):
    l, t, r, b = font.getbbox('HXE')
    padx, pady = int(font.size * .16), int(font.size * .1)
    w, h = int(tlen(font, text)) + 2 * padx, int(font.size * 1.02) + pady
    sh = 8
    im = Image.new('RGBA', (w + sh, h + sh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([sh, sh, w + sh - 1, h + sh - 1], fill=(31, 43, 45, 40))
    d.rectangle([0, 0, w - 1, h - 1], fill=bg)
    tdraw(d, (padx - l, pady + int(font.size * .02) - t + int(font.size * .08)), text, font, fg)
    return im.rotate(angle, resample=Image.BICUBIC, expand=True)


def make(stamm):
    random.seed(stamm)
    src = open(os.path.join(ROOT, f'blog-{stamm}.html'), encoding='utf-8').read()
    title = plain(re.search(r'<h1[^>]*>(.*?)</h1>', src, re.S).group(1))
    e = re.search(r'class="x-eyebrow">([^<]*)<', src); cat = plain(e.group(1)) if e else 'Blog'
    main, sub = split_title(title)
    n = 3 if len(main) > 44 else 2 if len(main) > 16 else 1
    R = rows(main, n)
    A, Hd, M = ttf('anton-400.woff2'), ttf('reenie-beanie-400.woff2'), ttf('ibm-plex-mono-500.woff2')
    size = 170
    while size > 40:
        f = ImageFont.truetype(A, size)
        if max(tlen(f, r.upper()) for r in R) + size * .32 + 60 <= 1010: break
        size -= 2
    fA = ImageFont.truetype(A, size)
    img = Image.new('RGB', (W, W), PAPER)
    noise = Image.effect_noise((W, W), 18).convert('L').point(lambda v: 128 + (v - 128) // 3)
    img = Image.composite(img, Image.new('RGB', (W, W), (225, 214, 192)), noise.point(lambda v: 255 - max(0, 140 - v)))
    img = img.convert('RGBA')
    img.alpha_composite(ring(520), (W - 350, -150)); img.alpha_composite(ring(300, .7), (-120, W - 240))
    cols = [(PET, LIGHT), (DARK, LIGHT), (SAND, DARK), (PET, LIGHT)]; rots = [1.6, -1, .7, -.8]
    boxes = [box(r.upper(), fA, cols[i][0], cols[i][1], rots[i]) for i, r in enumerate(R)]
    fS = ImageFont.truetype(Hd, 74)
    sub_lines = []
    if sub:
        words = sub.split(' '); cur = ''
        for w in words:
            if tlen(fS, cur + ' ' + w) > 940 and cur: sub_lines.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        sub_lines.append(cur)
    block_h = sum(b.height - 6 for b in boxes) + 14 * (len(boxes) - 1) + (len(sub_lines) * 70 + 30 if sub_lines else 0)
    top = max(250, 250 + (720 - block_h) // 2)
    d = ImageDraw.Draw(img)
    tape = Image.new('RGBA', (220, 52), (221, 191, 142, 205)).rotate(5, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(tape, (120, top - 175))
    tdraw(d, (96, top - 110), cat, ImageFont.truetype(Hd, 72), INK)
    y = top
    for i, b in enumerate(boxes):
        img.alpha_composite(b, (96 + (36 if i % 2 else 0), y)); y += b.height - 6 + 14
    y += 18
    for ln in sub_lines:
        tdraw(d, (96, y), ln, fS, INK); y += 70
    # Pfeil-Kritzel
    d.line([(1010, 1000), (1050, 1005), (1090, 990), (1120, 950)], fill=INK, width=4, joint='curve')
    d.line([(1100, 952), (1122, 948), (1124, 970)], fill=INK, width=4)
    logo = box('SCHWEIKHARDT', ImageFont.truetype(A, 46), PET, LIGHT, 2)
    img.alpha_composite(logo, (90, 1040))
    fm = ImageFont.truetype(M, 24); url = 'schweikhardt.de/blog'
    tdraw(d, (W - 96 - tlen(fm, url), 1068), url, fm, MUTED)
    os.makedirs(os.path.join(ROOT, 'assets', 'covers'), exist_ok=True)
    out = img.convert('RGB')
    out.save(os.path.join(ROOT, 'assets', 'covers', f'{stamm}.jpg'), quality=85)
    out.resize((640, 640), Image.LANCZOS).save(os.path.join(ROOT, 'assets', 'covers', f'{stamm}.webp'), 'WEBP', quality=82)
    print('cover', stamm, f'{len(R)} Zeilen, {size}px')


if __name__ == '__main__':
    stems = sys.argv[1:] or [os.path.basename(p)[5:-5] for p in sorted(glob.glob(os.path.join(ROOT, 'blog-*.html')))]
    for s in stems: make(s)
