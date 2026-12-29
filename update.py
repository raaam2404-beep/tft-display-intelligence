"""TFT Display Intelligence Hub v2: engineering-focused headline monitoring.
No AI article summaries: insights are inferred from headline keywords only.
"""
import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

DATA = Path(__file__).resolve().parent / 'docs' / 'news.json'
QUERIES = {
    'TFT & LCD': 'TFT LCD display panel technology manufacturing',
    'Oxide & LTPO': 'IGZO LTPO LTPS oxide TFT display technology',
    'OLED': 'AMOLED OLED display panel manufacturing automotive',
    'MicroLED': 'microLED mini LED display panel automotive technology',
    'Automotive': 'automotive display instrument cluster HUD cockpit technology',
    'Optical bonding': 'display optical bonding OCA OCR lamination automotive',
    'Industry': 'BOE AUO Innolux TCL CSOT LG Display Samsung Display panel production',
}
# Broad but relevant engineering terms. Keep rules understandable and editable.
TECH = ['tft', 'lcd', 'display', 'panel', 'oled', 'amoled', 'microled', 'mini led', 'ltpo', 'ltps', 'igzo', 'backlight', 'bonding', 'touchscreen', 'touch screen', 'hud', 'head-up']
STRONG = ['automotive', 'vehicle', 'cockpit', 'instrument cluster', 'head-up', 'hud', 'optical bonding', 'oca', 'ocr', 'igzo', 'ltpo', 'ltps', 'tft', 'sunlight', 'mura', 'anti-reflection', 'anti-glare', 'local dimming', 'reliability', 'display manufacturing']
WEAK = ['tv review', 'best tv', 'buy now', 'discount', 'coupon', 'sale', 'streaming', 'smartphone review', 'phone review', 'gaming monitor review', 'price drop', 'black friday', 'cyber monday']
INSIGHTS = [
    (['bonding', 'oca', 'ocr', 'lamination'], 'Potential relevance to optical bonding, reflections and module integration.'),
    (['automotive', 'vehicle', 'cockpit', 'instrument cluster', 'hud', 'head-up'], 'Potential relevance to automotive display integration and operating requirements.'),
    (['igzo', 'ltpo', 'ltps', 'oxide tft'], 'Potential relevance to TFT backplane performance and power consumption.'),
    (['microled', 'mini led', 'local dimming'], 'Potential relevance to brightness, contrast and backlight architecture.'),
    (['oled', 'amoled'], 'Potential relevance to emissive display technology and module design.'),
    (['tft', 'lcd', 'ips', 'va'], 'Potential relevance to LCD panel development and display performance.'),
    (['manufacturing', 'production', 'factory', 'capacity'], 'Potential relevance to display supply chain and manufacturing capability.'),
]

def assess(title, category):
    t = title.lower()
    if not any(word in t for word in TECH):
        return None
    if any(word in t for word in WEAK) and not any(word in t for word in STRONG):
        return None
    hits = sum(word in t for word in STRONG)
    score = min(100, 35 + 15 * hits + (10 if category in ('Automotive', 'Optical bonding', 'Oxide & LTPO') else 0))
    priority = 'High' if score >= 70 else 'Medium' if score >= 50 else 'Low'
    insight = next((text for words, text in INSIGHTS if any(w in t for w in words)), 'Potential relevance to display technology development; review the source for details.')
    automotive = 'High' if any(w in t for w in ['automotive', 'vehicle', 'cockpit', 'instrument cluster', 'hud', 'head-up']) else ('Possible' if any(w in t for w in ['bonding', 'sunlight', 'reliability', 'anti-glare', 'anti-reflection', 'igzo', 'tft']) else 'Not established')
    return {'priority': priority, 'relevance_score': score, 'technical_insight': insight, 'automotive_relevance': automotive, 'insight_basis': 'Headline keyword assessment, not a verified article summary'}

def fetch(query):
    params = urllib.parse.urlencode({'q': query + ' when:7d', 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})
    req = urllib.request.Request('https://news.google.com/rss/search?' + params, headers={'User-Agent': 'TFTDisplayIntelligence/2.0'})
    with urllib.request.urlopen(req, timeout=25) as response:
        return ET.fromstring(response.read())

def send_digest(items):
    key, sender, recipient = (os.getenv(x, '').strip() for x in ('RESEND_API_KEY', 'EMAIL_FROM', 'EMAIL_TO'))
    if not (key and sender and recipient):
        print('Email not configured; website updated')
        return
    website = os.getenv('WEBSITE_URL', '').strip()
    parts = ['<h2>TFT Display Intelligence | Engineering Update</h2>', '<p>Priority and insights are based on headline keywords, not full-article analysis. Open source links to verify.</p>']
    for a in items[:15]:
        url = html.escape(a['url'], quote=True)
        parts.append('<p><strong>' + html.escape(a['priority'] + ' | ' + a['category']) + '</strong><br><a href="' + url + '">' + html.escape(a['title']) + '</a><br>' + html.escape(a['source']) + '<br><em>' + html.escape(a['technical_insight']) + '</em><br>Automotive relevance: ' + html.escape(a['automotive_relevance']) + '</p>')
    if website:
        parts.append('<p><a href="' + html.escape(website, quote=True) + '">Open TFT news dashboard</a></p>')
    payload = json.dumps({'from': sender, 'to': [recipient], 'subject': 'TFT Display Intelligence: ' + str(len(items)) + ' new engineering headlines', 'html': '\n'.join(parts)}).encode('utf-8')
    req = urllib.request.Request('https://api.resend.com/emails', data=payload, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'User-Agent': 'TFTDisplayIntelligence/2.0'}, method='POST')
    with urllib.request.urlopen(req, timeout=25) as response:
        print('Email sent:', response.status)

def main():
    old = json.loads(DATA.read_text(encoding='utf-8')) if DATA.exists() else {'articles': []}
    seen = {a['id']: a for a in old.get('articles', [])}
    # Reassess archived headlines too, while preserving original URLs and dates.
    seen = {k: {**a, **assessment} for k, a in seen.items() if (assessment := assess(a.get('title', ''), a.get('category', '')))}
    fresh = []
    successes = 0
    for category, query in QUERIES.items():
        try:
            feed = fetch(query)
            successes += 1
            for item in feed.findall('.//item'):
                title = (item.findtext('title') or '').strip()
                url = (item.findtext('link') or '').strip()
                assessment = assess(title, category)
                if not url or not assessment:
                    continue
                uid = hashlib.sha256(re.sub(r'\W+', '', title.lower()).encode()).hexdigest()[:18]
                if uid in seen:
                    continue
                try:
                    published = parsedate_to_datetime(item.findtext('pubDate') or '').astimezone(timezone.utc).isoformat()
                except Exception:
                    published = datetime.now(timezone.utc).isoformat()
                source = item.find('source')
                article = {'id': uid, 'title': title, 'url': url, 'category': category, 'source': source.text if source is not None and source.text else 'News source', 'published': published, **assessment}
                seen[uid] = article
                fresh.append(article)
        except Exception as exc:
            print('Feed error for', category, ':', str(exc))
    if not successes:
        raise RuntimeError('All feeds failed. Existing news retained; no email sent.')
    articles = sorted(seen.values(), key=lambda a: a.get('published', ''), reverse=True)[:600]
    DATA.write_text(json.dumps({'updated': datetime.now(timezone.utc).isoformat(), 'articles': articles}, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Total retained:', len(articles), '| New qualifying:', len(fresh))
    if fresh:
        fresh.sort(key=lambda a: (a['relevance_score'], a['published']), reverse=True)
        send_digest(fresh[:15])

if __name__ == '__main__':
    main()
