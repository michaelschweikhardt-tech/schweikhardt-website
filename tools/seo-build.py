#!/usr/bin/env python3
"""SEO/GEO-Build für schweikhardt.de — läuft lokal oder in der Deploy-Action.

Erzeugt/aktualisiert:
  - sitemap.xml   (alle indexierbaren Seiten, lastmod aus git)
  - llms.txt      (Kurzprofil + Seiten + Blog-Artikel für KI-Assistenten)
  - blog.html     (ItemList-JSON-LD aus den Postcards, Postcard-Titel als <h2>)
  - je Seite      canonical + og:url passend zum Dateinamen (fängt kopierte Vorlagen ab)
Idempotent: mehrfaches Ausführen ändert nichts.
"""
import re, os, json, glob, html, subprocess, datetime
BASE = 'https://schweikhardt.de/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SKIP = {'404.html', 'impressum.html', 'datenschutz.html', 'design-manual.html'}
today = datetime.date.today().isoformat()

def lastmod(f):
    try:
        d = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', f], capture_output=True, text=True).stdout.strip()
        if d: return d
    except Exception: pass
    return datetime.date.fromtimestamp(os.path.getmtime(f)).isoformat()

def url_of(f): return BASE if f == 'index.html' else BASE + f

def read(f): return open(f, encoding='utf-8').read()
def write(f, s):
    if read(f) != s: open(f, 'w', encoding='utf-8').write(s); print('aktualisiert:', f)

# --- Blog-Karten auslesen (Reveal-Datum beachten) ---
blog = read('blog.html')
blog = re.sub(r'(<a class="postcard"[^>]*>\s*<div class="cat">.*?</div>\s*)<h3>(.*?)</h3>', r'\1<h2>\2</h2>', blog, flags=re.S)
cards = []
for m in re.finditer(r'<a class="postcard" href="([^"]+)"[^>]*data-date="([^"]+)"[^>]*>(.*?)</a>', blog, re.S):
    href, date, body = m.groups()
    t = re.search(r'<h[23]>(.*?)</h[23]>', body, re.S); p = re.search(r'<p>(.*?)</p>', body, re.S)
    cards.append(dict(href=href, date=date, title=html.unescape(re.sub('<[^>]+>', '', t.group(1))).strip() if t else href,
                      desc=html.unescape(re.sub('<[^>]+>', '', p.group(1))).strip() if p else ''))
future = {c['href'] for c in cards if c['date'] > today}
live = [c for c in cards if c['href'] not in future]
itemlist = {"@context": "https://schema.org", "@type": "Blog", "@id": BASE + "blog.html#blog", "url": BASE + "blog.html",
            "name": "Blog — Michael Schweikhardt", "inLanguage": "de", "author": {"@id": BASE + "#person"},
            "blogPost": [{"@type": "BlogPosting", "headline": c['title'], "url": BASE + c['href'], "datePublished": c['date']} for c in live]}
block = '<script type="application/ld+json" id="ld-bloglist">\n' + json.dumps(itemlist, ensure_ascii=False, separators=(',', ':')) + '\n</script>'
if 'id="ld-bloglist"' in blog:
    blog = re.sub(r'<script type="application/ld\+json" id="ld-bloglist">.*?</script>', lambda m: block, blog, flags=re.S)
else:
    blog = blog.replace('</head>', block + '\n</head>', 1)
write('blog.html', blog)

# --- canonical / og:url je Seite ---
pages = []
for f in sorted(glob.glob('*.html')):
    s = read(f)
    if f in SKIP or 'name="robots" content="noindex' in s: continue
    u = url_of(f)
    if 'rel="canonical"' in s: s = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{u}">', s)
    else: s = s.replace('</head>', f'<link rel="canonical" href="{u}">\n</head>', 1)
    if 'property="og:url"' in s: s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{u}">', s)
    write(f, s)
    if f not in future: pages.append(f)

# --- sitemap.xml ---
def prio(f):
    if f == 'index.html': return '1.0'
    if f in ('digital.html', 'paid-social.html', 'blog.html', 'referenzen.html'): return '0.9'
    if f.startswith('blog-'): return '0.8'
    return '0.6'
xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for f in pages:
    xml.append(f'  <url><loc>{url_of(f)}</loc><lastmod>{lastmod(f)}</lastmod><priority>{prio(f)}</priority></url>')
xml.append('</urlset>')
open('sitemap.xml', 'w', encoding='utf-8').write('\n'.join(xml) + '\n')

# --- llms.txt ---
def meta_desc(f):
    m = re.search(r'<meta name="description" content="([^"]*)"', read(f)); return html.unescape(m.group(1)) if m else ''
def title(f):
    t = html.unescape(re.search(r'<title>(.*?)</title>', read(f), re.S).group(1)).strip()
    return t.split(' — Michael Schweikhardt')[0]
L = ['# Schweikhardt Digital Concepts — Michael Schweikhardt', '',
     '> Berliner Berater mit 25 Jahren Erfahrung an der Schnittstelle von digitalem Projekt-/Produktmanagement und Performance-Marketing. '
     'Schwerpunkte: Meta Ads und Paid Social für D2C-Marken (optimiert auf Deckungsbeitrag), Creative-Testing, Tracking/Conversions API/Consent Mode, '
     'E-Mail-Marketing & CRM, KI-gestützte Workflows und Websites. Referenzen u. a. BMW, Vodafone, DB Schenker, Universal Music, gigmit.', '',
     'Kontakt: michael@schweikhardt.de · Erstgespräch: https://calendly.com/michael-schweikhardt/30min · LinkedIn: https://www.linkedin.com/in/michael-schweikhardt-1a6b9b8', '',
     '## Leistungen', '']
for f in ('digital.html', 'paid-social.html', 'studio.html'):
    if os.path.exists(f): L.append(f'- [{title(f)}]({url_of(f)}): {meta_desc(f)}')
L += ['', '## Über mich und Referenzen', '']
for f in ('vita.html', 'referenzen.html'):
    if os.path.exists(f): L.append(f'- [{title(f)}]({url_of(f)}): {meta_desc(f)}')
L += ['', '## Blog (Fachartikel, neueste zuerst)', '']
for c in live: L.append(f"- [{c['title']}]({BASE}{c['href']}): {c['desc']}")
L += ['', '## Cases', '']
for f in sorted(glob.glob('case-*.html')): L.append(f'- [{title(f)}]({url_of(f)}): {meta_desc(f)}')
open('llms.txt', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'sitemap: {len(pages)} URLs · llms.txt: {len(live)} Artikel')
