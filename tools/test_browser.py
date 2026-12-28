from pathlib import Path
import json,re,hashlib,threading,functools,io,time,argparse,tempfile,shutil
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image,ImageChops
repo=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description="Compare a versão modular com o fallback estático do mesmo commit.")
parser.add_argument('--browser',help='Caminho opcional para Chromium/Chrome')
parser.add_argument('--output',default='rxo-test-results')
args=parser.parse_args()
out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
temp=tempfile.TemporaryDirectory();root=Path(temp.name)
(root/'site').symlink_to(repo,target_is_directory=True)
(root/'baseline').mkdir();(root/'fixtures').mkdir()
shutil.copy2(repo/'arquivo-estatico.html',root/'baseline/index.html')
shutil.copy2(repo/'styles.css',root/'baseline/styles.css')
(root/'baseline/assets').symlink_to(repo/'assets',target_is_directory=True)
for name in ['cover.png','favicon.png','post001.jpg','post009.jpg','post1000.png','post665.webp','post797.png','post839.png']:
 source=repo/'assets/images'/name
 if source.is_file(): (root/'fixtures'/name).symlink_to(source)

class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'

res={'checks':{},'screenshots':[],'fixtures':sorted(p.name for p in (root/'fixtures').iterdir()),'notes':['Recursos externos de áudio e vídeo não reproduzidos. URLs, controles e atributos comparados; requisições bloqueadas em ambos os lados.','Imagens de amostra reais; demais imagens substituídas pelo mesmo placeholder determinístico nos dois lados. Font Awesome remoto bloqueado identicamente.']}
def assertcheck(name,condition,detail=None):
 res['checks'][name]={'ok':bool(condition),'detail':detail}
 if not condition:print('FAIL',name,detail,flush=True)
def route(r):
 q=r.request;u=q.url
 if q.resource_type=='image':
  fp=root/'fixtures'/u.split('?')[0].rsplit('/',1)[-1]
  if fp.is_file():return r.fulfill(path=fp)
  return r.fulfill(content_type='image/svg+xml',body='<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><rect width="800" height="450" fill="#282e3a"/></svg>')
 if not u.startswith(url+'/') or q.resource_type=='media':return r.abort()
 return r.continue_()
def openpage(browser,which,w,h,hash='',extra=None):
 ctx=browser.new_context(viewport={'width':w,'height':h},device_scale_factor=1,reduced_motion='reduce')
 ctx.add_init_script("let seed=42;Math.random=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296);")
 p=ctx.new_page();p.route('**/*',route)
 if extra:extra(p)
 errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
 p.goto(url+'/'+which+'/index.html'+hash,wait_until='domcontentloaded',timeout=90000)
 if which=='site':p.wait_for_function("document.documentElement.dataset.rxoReady==='true'",timeout=90000)
 else:p.wait_for_function("document.querySelector('#sug1 a')!==null")
 p.wait_for_function("document.querySelectorAll('#publicacoes h2[data-post-num]').length===1000",timeout=90000)
 p.evaluate("document.fonts.ready")
 return ctx,p,errs
def snapshot(p):
 return p.evaluate("""() => {
 const section=document.querySelector('#publicacoes');
 const attr=(s)=>Array.from(document.querySelectorAll(s)).map(e=>[e.tagName,Array.from(e.attributes).map(a=>[a.name,a.value])]);
 return {html:section.innerHTML, numbers:[...section.querySelectorAll('h2[data-post-num]')].map(e=>e.dataset.postNum), titles:[...section.querySelectorAll('h2[data-post-num]')].map(e=>e.textContent),img:attr('img'),audio:attr('audio,source'),video:attr('iframe'),links:attr('a').filter(x=>x[1].some(a=>a[0]==='href')),suggestions:[...document.querySelectorAll('.sugestoes-grid a')].map(a=>[a.getAttribute('href'),a.textContent]), categories:[...section.querySelectorAll('h2:not([data-post-num])')].map(e=>e.textContent), css:[...document.querySelectorAll('link[rel=stylesheet]')].map(e=>e.getAttribute('href'))};
 }""")
def shot(p,label,anchor):
 p.evaluate("""a=>{document.documentElement.style.scrollBehavior='auto'; const e=a?document.getElementById(a):null;if(e)e.scrollIntoView({block:'start',behavior:'instant'});else window.scrollTo({top:0,behavior:'instant'})}""",anchor)
 p.wait_for_timeout(220)
 p.evaluate("""()=>Promise.all(Array.from(document.images).filter(i=>{const r=i.getBoundingClientRect();return r.bottom>=0&&r.top<innerHeight}).map(i=>i.decode().catch(()=>{})))""")
 p.wait_for_timeout(90)
 return p.screenshot(path=str(out/(label+'.png')),animations='disabled')
def compare_shots(pa,pb,viewport,label,anchor):
 a=shot(pa,viewport+'_'+label+'_original',anchor);b=shot(pb,viewport+'_'+label+'_modular',anchor)
 ia=Image.open(io.BytesIO(a)).convert('RGB');ib=Image.open(io.BytesIO(b)).convert('RGB');diff=ImageChops.difference(ia,ib);bbox=diff.getbbox();n=sum(1 for px in diff.getdata() if px!=(0,0,0));frac=n/(ia.width*ia.height)
 res['screenshots'].append({'viewport':viewport,'section':label,'different_pixels':n,'fraction':frac,'bbox':bbox})
 assertcheck('visual_'+viewport+'_'+label,frac<=0.00002,{'pixels':n,'percent':round(frac*100,5)})
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=args.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for w,h,label in [(1366,900,'desktop'),(390,844,'mobile')]:
  ca,pa,ea=openpage(b,'baseline',w,h)
  cb,pb,eb=openpage(b,'site',w,h)
  sa,sb=snapshot(pa),snapshot(pb)
  assertcheck('dom_artigos_'+label,sa['html']==sb['html'],{'original_sha256':hashlib.sha256(sa['html'].encode()).hexdigest(),'modular_sha256':hashlib.sha256(sb['html'].encode()).hexdigest()})
  if sa['html']!=sb['html']:
   (out/'dom_original.html').write_text(sa['html']);(out/'dom_modular.html').write_text(sb['html'])
  for key in ['numbers','titles','img','audio','video','suggestions','categories','css']:
   assertcheck(label+'_'+key,sa[key]==sb[key],len(sa[key]))
  # The refresh action's handler moved to external JS; compare all original link destinations/order.
  assertcheck(label+'_links',[next(v for k,v in x[1] if k=='href') for x in sa['links']]==[next(v for k,v in x[1] if k=='href') for x in sb['links']],len(sa['links']))
  assertcheck(label+'_no_page_errors',not ea and not eb,{'original':ea,'modular':eb})
  for title,anchor in [('hero',None),('sobre','sobre'),('001','post001'),('665','post665'),('839','post839'),('audio','post797'),('latest','latest'),('videos','videos')]:
   compare_shots(pa,pb,label,title,anchor)
  if label=='desktop':
   def search(n,enter=False):
    pb.locator('#postSearch').click();pb.locator('#postSearch').fill(str(n))
    if enter:pb.locator('#postSearch').press('Enter')
    else:pb.locator('#postSearchBtn').click()
   search('009');assertcheck('busca_009',pb.evaluate('location.hash')=='#post009')
   search('550',True);pb.wait_for_timeout(300);actual=pb.evaluate("document.querySelector('#publicacoes h2[data-post-num=\"550\"]').getBoundingClientRect().top");assertcheck('busca_550_posicao',abs(actual)<5,actual)
   search('1',True);assertcheck('busca_1_alias',pb.evaluate('location.hash')=='#post001')
   search('839');assertcheck('busca_839',pb.evaluate('location.hash')=='#post839')
   search('1000',True);assertcheck('busca_1000',pb.evaluate('location.hash')=='#post1000')
   alerts=[];pb.on('dialog',lambda d:(alerts.append(d.message),d.dismiss()))
   search('1001');assertcheck('busca_inexistente',alerts==['Post 1001 não encontrado.'],alerts)
   pb.locator('.nav a[href="#sobre"]').click();assertcheck('nav_sobre',pb.evaluate('location.hash')=='#sobre')
   pb.locator('.nav a[href="#publicacoes"]').click();assertcheck('nav_primeiros',pb.evaluate('location.hash')=='#publicacoes')
   pb.locator('.nav a[href="#latest"]').click();assertcheck('nav_ultimos',pb.evaluate('location.hash')=='#latest')
   pb.locator('.nav a[href="#videos"]').click();assertcheck('nav_videos',pb.evaluate('location.hash')=='#videos')
   pb.locator('#sug1 a').click();assertcheck('sugestao_link',pb.evaluate('location.hash')==sb['suggestions'][0][0])
   pb.locator('#publicacoes a[href="#topo"]').first.click();assertcheck('retorno_topo',pb.evaluate('location.hash')=='#topo')
   pb.locator('#rxoReload').click();pb.wait_for_function("document.documentElement.dataset.rxoReady==='true'",timeout=90000);assertcheck('atualizar',pb.locator('#publicacoes h2[data-post-num]').count()==1000)
  ca.close();cb.close()
 # Deep-link / failure recovery checks.
 for hash in ['#post001','#post839','#post1000','#latest']:
  c,page,errs=openpage(b,'site',390,844,hash)
  page.wait_for_timeout(800)
  top=page.evaluate("""h=>{let e=document.getElementById(h.slice(1));if(!e&&h==='#post1000')e=document.getElementById('latest');return e?.getBoundingClientRect().top}""",hash)
  # Very long scrolls may take longer than animation, use the actual scroll end.
  page.wait_for_timeout(2200)
  top=page.evaluate("""h=>{let e=document.getElementById(h.slice(1));if(!e&&h==='#post1000')e=document.getElementById('latest');return e?.getBoundingClientRect().top}""",hash)
  assertcheck('deep_'+hash,top is not None and abs(top)<100,top);c.close()
 def fail_first(page):page.route('**/catalogo/lotes/001-050.html',lambda r:r.abort())
 c,page,errs=openpage(b,'site',800,800,extra=fail_first)
 assertcheck('fallback_lote',page.locator('#publicacoes h2[data-post-num]').count()==1000);c.close()
 c=b.new_context(java_script_enabled=False,viewport={'width':800,'height':800});page=c.new_page();page.route('**/*',route);page.goto(url+'/site/index.html');assertcheck('noscript_link',page.locator('noscript a').count()==1);page.locator('noscript a').click();page.wait_for_url('**/arquivo-estatico.html#publicacoes');page.wait_for_load_state('domcontentloaded');assertcheck('fallback_estatico',page.locator('#publicacoes h2').count()==1002,page.locator('#publicacoes h2').count());c.close()
 b.close()
res['passed']=sum(v['ok'] for v in res['checks'].values());res['total']=len(res['checks']);(out/'resultados.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print(f'TESTS {res["passed"]}/{res["total"]}',flush=True)
server.shutdown();temp.cleanup()
raise SystemExit(0 if res['passed']==res['total'] else 1)
