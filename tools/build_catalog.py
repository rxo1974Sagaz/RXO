#!/usr/bin/env python3
"""Rebuild the catalog and transport packs from the 1,000 editable HTML fragments.
Run from any working directory: python3 tools/build_catalog.py
Only Python's standard library is required.
"""
from pathlib import Path
from html.parser import HTMLParser
import hashlib,json,re
ROOT=Path(__file__).resolve().parents[1]
CAT=ROOT/'catalogo'
ART=ROOT/'artigos'
PACK=CAT/'lotes'
PACK.mkdir(parents=True,exist_ok=True)
def sha(data):return hashlib.sha256(data).hexdigest()
def dump(path,data):path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
class Meta(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True);self.headings=[];self.current=None;self.images=[];self.audio=[];self.sources=[];self.links=[];self.videos=[]
 def handle_starttag(self,tag,attrs):
  x=dict(attrs)
  if tag=='h2':self.current={'text':'','id':x.get('id'),'class':x.get('class')}
  elif tag=='img':self.images.append(x)
  elif tag=='audio':self.audio.append(x)
  elif tag=='source':self.sources.append(x)
  elif tag=='a':self.links.append(x)
  elif tag=='iframe':self.videos.append(x)
 def handle_data(self,data):
  if self.current is not None:self.current['text']+=data
 def handle_endtag(self,tag):
  if tag=='h2' and self.current is not None:self.headings.append(self.current);self.current=None
def main():
 entries=[];packs=[];chunks=[]
 assert set(p.name for p in ART.glob('*.html'))=={f'{i:03d}.html' for i in range(1,1001)},'A coleção deve ter exatamente 1.000 artigos numerados.'
 for i in range(1,1001):
  p=ART/f'{i:03d}.html';b=p.read_bytes();m=Meta();m.feed(b.decode('utf-8'));m.close()
  heads=[h for h in m.headings if re.match(r'^\s*\d+\s*#',h['text'])]
  assert len(heads)==1 and int(re.match(r'^\s*(\d+)',heads[0]['text'])[1])==i,(i,heads)
  heading=heads[0]['text'];num=re.match(r'^\s*(\d+)\s*#\s*',heading)
  rawtitle=heading[num.end():].strip();date=re.search(r'(\d{1,2}/\d{1,2}/\d{2,4})\s*$',rawtitle)
  title=re.sub(r'\s*[-–—|]\s*$','',rawtitle[:date.start()]).strip() if date else rawtitle
  # Keep the exact rendered heading alongside the parsed fields. Missing original dates remain null.
  e={'numero':i,'id':num[1],'titulo':title,'cabecalho':heading,'data':date[1] if date else None,'categorias':[h['text'] for h in m.headings if h not in heads],'arquivo':p.relative_to(ROOT).as_posix(),'sha256':sha(b),'bytes':len(b),'imagens':m.images,'audios':m.audio,'fontes_audio':m.sources,'videos':m.videos,'links':m.links}
  assert len(m.images)==1,(i,m.images)
  entries.append(e);chunks.append(b)
  if i%50==0:
   start=i-49;dest=PACK/f'{start:03d}-{i:03d}.html';content=b''.join(chunks);dest.write_bytes(content)
   packs.append({'inicio':start,'fim':i,'arquivo':dest.relative_to(ROOT).as_posix(),'sha256':sha(content),'bytes':len(content),'artigos':[{'arquivo':o['arquivo'],'sha256':o['sha256'],'bytes':o['bytes']} for o in entries[-50:]]})
   chunks=[]
 template=(ROOT/'tools/arquivo-template.html').read_bytes()
 assert template.count(b'<!-- RXO_ARTIGOS -->')==1
 (ROOT/'arquivo-estatico.html').write_bytes(template.replace(b'<!-- RXO_ARTIGOS -->',b''.join((ART/f'{i:03d}.html').read_bytes() for i in range(1,1001))))
 dump(CAT/'catalogo.json',{'versao':1,'total':len(entries),'artigos':entries})
 dump(CAT/'manifesto.json',{'versao':1,'total':len(entries),'lotes':packs})
 print(f'{len(entries)} artigos; {len(packs)} lotes; {sum(e["bytes"] for e in entries)} bytes.')
if __name__=='__main__':main()
