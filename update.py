import json, os, re, html, hashlib, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

ROOT=Path(__file__).parent; DATA=ROOT/'docs'/'news.json'
QUERIES={'TFT & LCD':'TFT LCD display technology','Oxide & LTPO':'IGZO LTPO LTPS display','OLED':'OLED AMOLED display manufacturing','MicroLED':'microLED mini LED display','Automotive':'automotive display HUD cockpit','Optical bonding':'display optical bonding OCA OCR','Industry':'BOE AUO Innolux TCL CSOT LG Display Samsung Display'}
def fetch(query):
    q=urllib.parse.urlencode({'q':query+' when:7d','hl':'en-US','gl':'US','ceid':'US:en'})
    req=urllib.request.Request('https://news.google.com/rss/search?'+q,headers={'User-Agent':'TFTDisplayIntelligence/1.0'})
    with urllib.request.urlopen(req,timeout=25) as r: return ET.fromstring(r.read())
def main():
    old=json.loads(DATA.read_text()) if DATA.exists() else {'updated':None,'articles':[]}
    seen={x['id']:x for x in old['articles']}; fresh=[]; errors=[]
    for category,query in QUERIES.items():
        try:
            for item in fetch(query).findall('.//item'):
                title=(item.findtext('title') or '').strip(); link=(item.findtext('link') or '').strip()
                if not title or not link: continue
                date=item.findtext('pubDate') or ''
                try: published=parsedate_to_datetime(date).astimezone(timezone.utc).isoformat()
                except Exception: published=datetime.now(timezone.utc).isoformat()
                source=item.find('source'); publisher=source.text if source is not None and source.text else 'News source'
                key=hashlib.sha256(re.sub(r'\W+','',title.lower()).encode()).hexdigest()[:18]
                if key not in seen:
                    entry={'id':key,'title':title,'url':link,'category':category,'source':publisher,'published':published}
                    seen[key]=entry; fresh.append(entry)
        except Exception as e: errors.append(f'{category}: {e}')
    if errors: print('Feed errors:', '; '.join(errors))
    articles=sorted(seen.values(),key=lambda x:x['published'],reverse=True)[:600]
    if not articles and errors: raise RuntimeError('No news available; feed retrieval failed')
    DATA.write_text(json.dumps({'updated':datetime.now(timezone.utc).isoformat(),'articles':articles},ensure_ascii=False,indent=2))
    print('New articles:',len(fresh),'Total:',len(articles))
    if fresh: send_digest(sorted(fresh,key=lambda x:x['published'],reverse=True)[:15])
def send_digest(items):
    key=os.getenv('RESEND_API_KEY'); sender=os.getenv('EMAIL_FROM'); recipient=os.getenv('EMAIL_TO')
    if not all([key,sender,recipient]): print('Email not configured; website updated'); return
    website=os.getenv('WEBSITE_URL','')
    parts=['<h2>TFT Display Intelligence | Daily Update</h2>',f'<p>{len(items)} recent new articles selected. Headlines are from publishers; no AI verification or summaries are applied.</p>']
    for a in items:
        parts.append('<p><b>'+html.escape(a['category'])+'</b><br><a href="'+html.escape(a['url'],quote=True)+'">'+html.escape(a['title'])+'</a><br>'+html.escape(a['source'])+'</p>')
    if website: parts.append('<p><a href="'+html.escape(website,quote=True)+'">Open the news dashboard</a></p>')
    body=json.dumps({'from':sender,'to':[recipient],'subject':'TFT Display Intelligence: '+str(len(items))+' new articles','html':'\n'.join(parts)}).encode()
    req=urllib.request.Request('https://api.resend.com/emails',data=body,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':'TFTDisplayIntelligence/1.0'},method='POST')
    with urllib.request.urlopen(req,timeout=25) as response: print('Email sent:',response.status)
if __name__=='__main__': main()
