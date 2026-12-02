#!/usr/bin/env python3
"""Baut die Kopfbereiche der Unterseiten im Collage-Stil um (einmalig, idempotent).

Aufbau: Hook (Handschrift) -> H1 in farbigen Zeilen-Kästen -> Lead/Meta.
Rechts: Polaroid(s) mit Klebestreifen und optionalem Stempel (Zahl).
Leistungsseiten bekommen darunter drei Karten (Problem / Was ich mache / Ergebnis).
Blog-Artikel: Cover aus assets/covers/<stamm>.webp (erzeugt von tools/make-cover.py).

Aufruf im Repo-Root:  python3 tools/subhero.py [datei.html ...]
Neue Blog-Artikel: HOOKS um einen Eintrag ergänzen (sonst ohne Hook) und Skript nur für die Datei laufen lassen.
"""
import re, sys, glob, html as H
try:
    from PIL import Image
except ImportError:
    Image = None

def dims(src, dw, dh):
    try:
        w, h = Image.open(src).size
        return w, h
    except Exception:
        return dw, dh

HOOKS = {
 # Leistungsseiten & Übersichten
 'digital': 'Zu spät, zu teuer, und keiner weiß, warum?',
 'paid-social': '5.000 € weg. Und die Kunden?',
 'studio': 'Von Hand gemacht. Und mit KI.',
 'vita': 'Angefangen mit Stift und Papier.',
 'referenzen': 'Konzerne, Plattformen, kleine Marken.',
 'blog': 'Mit echten Zahlen. Ohne Floskeln.',
 '404': 'Hier war mal was.',
 # Cases
 'case-bmw': 'Das konfigurierte Auto aufs Handy. Im Jahr 2012.',
 'case-db-schenker': 'Viele Ressorts, ein Konzern, eine Website.',
 'case-gaiastore': 'Verkaufen, ohne den Markenton zu verlieren.',
 'case-gigmit-cmo': 'Von 4.000 auf 65.000 Nutzer.',
 'case-gigmit-email': 'Über 100 Segmente. Jede Mail passt.',
 'case-gigmit-paidsocial': 'Leads für 5 € und weniger.',
 'case-jazzecho': 'Aus einem Print-Magazin wird eine iPad-App.',
 'case-masshoff-marketing': 'Teure Schlagzeuge, online verkauft.',
 'case-masshoff-website': 'Konzept, Design, Code: alles aus einer Hand.',
 'case-vodafone': '30 Leute, 4 Länder, ein Portal.',
 # Blog
 'blog-attribution-2026': 'Jeder Kanal sagt: Der Verkauf war meiner.',
 'blog-capi-gtm-setup': 'Doppelt gezählt ist auch falsch gemessen.',
 'blog-claude-code-fuer-nicht-entwickler': 'Programmieren musst du nicht. Beurteilen schon.',
 'blog-cms-vs-claude-github': 'Brauchst du WordPress wirklich?',
 'blog-consent-mode-v2': 'Dein Banner und Google reden aneinander vorbei.',
 'blog-creative-fatigue-andromeda': 'Wenn Meta „müde“ sagt, ist es schon spät.',
 'blog-creative-testing-system': 'Das Creative ist das neue Targeting.',
 'blog-deckungsbeitrag-statt-roas': 'Hoher ROAS. Trotzdem kein Gewinn?',
 'blog-email-crm-2026': 'Der einzige Kanal, der dir gehört.',
 'blog-formulare-mini-apps-ohne-backend': 'Ein Kontaktformular braucht keinen Server.',
 'blog-hook-hold-rate': 'Drei Sekunden entscheiden über deine Ad.',
 'blog-hosting-deployment-kleine-firmen': 'Das Hosting ist billig. Die Wartung nicht.',
 'blog-ki-automatisierung-workflows': 'Nicht alles, was „Agent“ heißt, ist einer.',
 'blog-ki-creatives-authentisch': 'Sobald jemand „KI“ denkt, sinkt die Klickrate.',
 'blog-ki-funnel-lead-generierung': 'Vollautomatisch? Nur im Betrieb.',
 'blog-ki-website-qualitaetscheck': 'Sieht fertig aus. Ist es selten.',
 'blog-landingpage-cro': 'Der Klick war teuer. Dann kam die Seite.',
 'blog-lead-scoring-funnel': 'Mehr Leads, mehr Arbeit?',
 'blog-meta-advantage-andromeda-2026': 'Wie viel darfst du bei Meta noch steuern?',
 'blog-meta-andromeda-2-0': 'Was wirklich neu ist und was Folklore.',
 'blog-meta-lernphase-skalieren': 'Eine Änderung, und Meta lernt von vorn.',
 'blog-planung-2027': 'Der Januar ist der billigste Monat zum Testen.',
 'blog-prototyping-mit-ki': 'Ein Nachmittag statt sechs Wochen.',
 'blog-relaunch-mit-ki': 'Schnell und hübsch reicht nicht.',
 'blog-reporting-tool': 'Die wichtigsten Zahlen fehlen im Ads Manager.',
 'blog-tracking-capi-server-side': '30 bis 50 % deiner Conversions fehlen.',
 'blog-was-ist-aeo-und-geo': 'Deine Kunden fragen jetzt ChatGPT.',
 'blog-website-kosten-2026': 'Von 5 € im Monat bis 15.000 €. Warum?',
 'blog-website-sicherheit-wartung': 'Fünf Stunden bis zum Angriff.',
 'blog-website-texte-bilder-ki': 'Klingt gut. Klingt aber wie alle.',
}

# Bild-Collage rechts: imgs = [Haupt, optional zweites], cap = Handschrift unter dem Polaroid,
# stamp = (oben, Zahl, unten)
VIS = {
 'digital': dict(imgs=['assets/cases/bmw.webp','assets/cases/vodafone.webp'], cap='BMW, 2012', stamp=('Team','30','Leute, 4 Länder')),
 'paid-social': dict(imgs=['assets/cases/gigmit-paidsocial.webp','assets/cases/sofaconcerts.webp'], cap='gigmit-Ads', stamp=('skaliert','1,68 Mio €','Werbebudget')),
 'studio': dict(imgs=['assets/cases/sofaconcerts.webp','assets/cases/masshoff-marketing.webp'], cap='Ads, Reels, Sound', stamp=None),
 'vita': dict(imgs=['assets/cases/jazzecho.webp','assets/cases/gigmit-cmo.webp'], cap='Jazz Echo, 2011', stamp=('seit','25','Jahren')),
 'blog': dict(imgs=['assets/covers/planung-2027.webp','assets/covers/meta-lernphase-skalieren.webp'], cap='neu im Blog', stamp=None),
 'referenzen': dict(imgs=['assets/cases/db-schenker.webp','assets/cases/masshoff-website.webp'], cap='DB Schenker', stamp=('gigmit','16×','Nutzer')),
 'case-bmw': dict(stamp=('Jahr','2012','mobil')),
 'case-db-schenker': dict(stamp=('Konzern','DB','international')),
 'case-gaiastore': dict(stamp=('Newsletter','2020','plastikfrei')),
 'case-gigmit-cmo': dict(stamp=('Nutzer','16×','4.000 → 65.000')),
 'case-gigmit-email': dict(stamp=('über','100','Segmente')),
 'case-gigmit-paidsocial': dict(stamp=('Kosten','5 €','pro Lead')),
 'case-jazzecho': dict(stamp=('iPad','2011','Universal')),
 'case-masshoff-marketing': dict(stamp=('Umsatz','2×','verdoppelt')),
 'case-masshoff-website': dict(stamp=('Relaunch','2018','Eigenregie')),
 'case-vodafone': dict(stamp=('Team','30','4 Länder')),
}

STEPS = {
 'digital': [
  ('das Problem','Alle reden, keiner entscheidet','Fachabteilung, Technik und Dienstleister ziehen in verschiedene Richtungen. Termine rutschen.'),
  ('was ich mache','Klären, planen, steuern','Ich kläre, was gebaut wird, plane realistisch und steuere Design, Entwicklung und Dienstleister bis zur Abnahme.'),
  ('das Ergebnis','Ein Go-live, der hält','Getestet und abgenommen. So lief es bei BMW, DB Schenker und Universal Music.'),
 ],
 'paid-social': [
  ('das Problem','Klicks statt Kunden','Reichweite und ROAS sehen gut aus. Auf dem Konto kommt trotzdem wenig an.'),
  ('was ich mache','Rechnen, testen, bauen','Deckungsbeitrag als Ziel, Creatives im Test-System, sauberes Tracking.'),
  ('das Ergebnis','1,68 Mio € skaliert','Für einen Finanzcoach, mit 8.491 Ads. Und Leads für 5 € bei gigmit.'),
 ],
}

ICONS = [
 '<svg class="ic" viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="22" cy="22" r="17"/><path d="M14 30c4-5 12-5 16 0"/><circle cx="16" cy="18" r="1" fill="currentColor"/><circle cx="28" cy="18" r="1" fill="currentColor"/></svg>',
 '<svg class="ic" viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 36l14-14m4-12a7 7 0 1 0 8 8l-4 4-5-1-1-5z"/></svg>',
 '<svg class="ic" viewBox="0 0 44 44" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 34l11-11 7 7 14-16"/><path d="M30 14h8v8"/></svg>',
]

def plain(s):
    s = re.sub(r'<br\s*/?>', ' ', s)
    s = re.sub(r'<[^>]+>', '', s).replace('&shy;', '')
    return re.sub(r'\s+', ' ', H.unescape(s)).strip()

def rows(t, n):
    words = t.split(' ')
    target = len(t) / n
    out, cur = [], ''
    for w in words:
        if cur and len(cur + ' ' + w) > target * 1.15 and len(out) < n - 1:
            out.append(cur); cur = w
        else:
            cur = (cur + ' ' + w) if cur else w
    out.append(cur)
    return out

def h1_rows(text):
    L = len(text)
    n = 1 if L <= 18 else 2 if L <= 42 else 3 if L <= 75 else 4
    return ''.join(f'<span class="r"><span>{H.escape(r, quote=False)}</span></span>' for r in rows(text, n))

def small(src, width):
    # verkleinerte Hero-Variante (…-h.webp) erzeugen/verwenden, spart Ladezeit
    import os
    if not src.endswith('.webp') or Image is None: return src
    out = src[:-5] + '-h.webp'
    if not os.path.exists(out):
        try:
            im = Image.open(src)
            if im.width <= width: return src
            im.thumbnail((width, 10000)); im.save(out, 'WEBP', quality=80)
        except Exception:
            return src
    return out

def vis_html(key, img_list, cap, stamp, alt):
    if not img_list: return ''
    img_list = [small(img_list[0], 760)] + [small(x, 760) for x in img_list[1:]]
    w, h = dims(img_list[0], 640, 640 if 'covers/' in img_list[0] else 480)
    main = f'<img src="{img_list[0]}" alt="{H.escape(alt)}" width="{w}" height="{h}" decoding="async" fetchpriority="high">'
    second = ''
    if len(img_list) > 1:
        w2, h2 = dims(img_list[1], 400, 300)
        second = f'<div class="xh-pol2"><img src="{img_list[1]}" alt="" width="{w2}" height="{h2}" loading="lazy" decoding="async"></div>'
    st = ''
    if stamp:
        st = f'<div class="xh-stamp{" xh-stamp-l" if len(stamp[1]) > 4 else ""}" aria-hidden="true"><small>{H.escape(stamp[0])}</small>{H.escape(stamp[1])}<small>{H.escape(stamp[2])}</small></div>'
    capt = f'<span class="xh-cap">{H.escape(cap)}</span>' if cap else ''
    return f'<figure class="xh-vis"><div class="xh-pol"><span class="xh-tape"></span>{main}{capt}{second}{st}</div></figure>'

def steps_html(key):
    s = STEPS.get(key)
    if not s: return ''
    cards = ''.join(f'<div class="xst">{ICONS[i]}<div class="k">{H.escape(a)}</div><h2>{H.escape(b)}</h2><p>{H.escape(c)}</p></div>' for i, (a, b, c) in enumerate(s))
    return f'\n<section class="xsteps" aria-label="Kurz erklärt"><div class="wrap"><div class="xst-g">{cards}</div></div></section>\n'

def process(path):
    key = path[:-5]
    s = open(path, encoding='utf-8').read()
    if 'class="x-hero xh' in s:
        return 'schon umgebaut'
    m = re.search(r'<header class="x-hero"><div class="wrap( article)?">(.*?)</div></header>', s, re.S)
    if not m: return 'kein x-hero'
    inner = m.group(2)
    is_art = key.startswith('blog-')
    back = re.search(r'\s*<a class="zurueck-s"[^>]*>.*?</a>', inner, re.S)
    eb = re.search(r'\s*<div class="x-eyebrow">.*?</div>', inner, re.S)
    h1 = re.search(r'<h1 class="x-h1"[^>]*>(.*?)</h1>', inner, re.S)
    if not h1: return 'kein h1'
    rest = inner[h1.end():]
    title = plain(h1.group(1))
    hook = HOOKS.get(key)
    hook_html = f'\n    <p class="xh-hook">{H.escape(hook, quote=False)}<span class="xh-arrow" aria-hidden="true"></span></p>' if hook else ''
    # Visual
    v = VIS.get(key, {})
    imgs = v.get('imgs')
    cap = v.get('cap')
    if key.startswith('case-') and not imgs:
        imgs = re.findall(r'src="(assets/cases/[^"]+\.webp)"', s)[:2]
        meta = re.search(r'Kunde: <b>([^<]+)</b>', s)
        cap = None
    if is_art:
        imgs = [f'assets/covers/{key[5:]}.webp']
        rt = re.search(r'(\d+) Min\. Lesezeit', s)
        cap = f'{rt.group(1)} Min. Lesezeit' if rt else None
    vis = vis_html(key, imgs, cap, v.get('stamp'), title)
    cls = 'x-hero xh' + (' xh-art' if is_art else '') + (' xh-hasvis' if vis else ' xh-solo')
    new = (f'<header class="{cls}"><div class="wrap">' + (back.group(0) if back else '') +
           f'\n  <div class="xh-g">\n   <div class="xh-txt">' + (eb.group(0) if eb else '') + hook_html +
           f'\n    <h1 class="x-h1 xh-h1">{h1_rows(title)}</h1>' + rest.rstrip() +
           f'\n   </div>\n   {vis}\n  </div>\n</div></header>' + steps_html(key))
    s = s[:m.start()] + new + s[m.end():]
    if key.startswith('case-') and imgs:
        # gleiches Bild im Inhalt nur im klassischen Design zeigen (Collage zeigt es oben als Polaroid)
        s = re.sub(r'(<img fetchpriority="high"[^>]*class=")case-img(" src="' + re.escape(imgs[0]) + ')', r'\1case-img dup-hero\2', s, count=1)
        s = s.replace('<img fetchpriority="high" decoding="async"', '<img loading="lazy" decoding="async"')
    if is_art:
        cov = f'https://schweikhardt.de/assets/covers/{key[5:]}.jpg'
        s = re.sub(r'(<meta property="og:image" content=")[^"]+(")', r'\g<1>' + cov + r'\2', s)
        s = re.sub(r'"image":"https://schweikhardt\.de/assets/(?:cases/blog-[^"]+\.png|portrait-color\.png)"', f'"image":"{cov}"', s)
    open(path, 'w', encoding='utf-8').write(s)
    return f'ok ({len(title)} Z., {"Bild" if vis else "ohne Bild"}{", Steps" if key in STEPS else ""})'

if __name__ == '__main__':
    files = sys.argv[1:] or sorted(set(glob.glob('*.html')) - {'index.html', 'design-manual.html'})
    for f in files:
        print(f, '->', process(f))
