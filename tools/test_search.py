from pathlib import Path
import json,threading,functools,hashlib,argparse,tempfile,subprocess
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
repo=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description="Regressão da busca RXO: imagens atrasadas, números, links e rolagem manual.")
parser.add_argument('--browser',help='Caminho opcional para Chromium/Chrome')
parser.add_argument('--output',default='rxo-search-results.json')
args=parser.parse_args()
output=Path(args.output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
temp=tempfile.TemporaryDirectory();root=Path(temp.name)
(root/'site').symlink_to(repo,target_is_directory=True)
(root/'fixtures').mkdir();(root/'pre-fix').mkdir()
try:
 previous=subprocess.check_output(['git','-C',str(repo),'show','f128feb721f596c4926f63b7f63f7dd5e558e35e:assets/js/navigation.js'],stderr=subprocess.DEVNULL)
 (root/'pre-fix/navigation.js').write_bytes(previous)
except (subprocess.CalledProcessError,FileNotFoundError):
 print('Aviso: commit anterior indisponível; apenas reprodução comparativa antiga será omitida.')
for name in ['cover.png','favicon.png','post001.jpg','post009.jpg','post1000.png','post665.webp','post797.png','post839.png']:
 source=repo/'assets/images'/name
 if source.is_file(): (root/'fixtures'/name).symlink_to(source)

class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'; results=[]
book="https://drive.google.com/file/d/1MTSGVUNvU0jIv9rJslDf_6iEBogcDtVk/view?usp=sharing"
def route(r,old=False):
 u=r.request.url
 if old and u.endswith('/assets/js/navigation.js'):return r.fulfill(path=root/'pre-fix/navigation.js',content_type='application/javascript')
 if r.request.resource_type=='image':
  fp=root/'fixtures'/u.split('?')[0].rsplit('/',1)[-1]
  if fp.is_file():return r.fulfill(path=fp)
  return r.fulfill(content_type='image/svg+xml',body='<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450"><rect width="800" height="450" fill="#282e3a"/></svg>')
 if not u.startswith(url+'/'):
  if r.request.is_navigation_request() and u.startswith('https://drive.google.com/file/d/1MTSGVUNvU0jIv9rJslDf_6iEBogcDtVk/'):return r.fulfill(status=200,content_type='text/html',body='<title>Destino confirmado</title>')
  return r.abort()
 if r.request.resource_type=='media':return r.abort()
 return r.continue_()
def rec(name,ok,**d):
 results.append(dict(name=name,ok=bool(ok),**d));print(json.dumps(results[-1],ensure_ascii=False),flush=True)
def pos(p,num):
 return p.evaluate("""n=>{let h=document.querySelector('#publicacoes h2[data-post-num="'+n+'"]');let top=h.getBoundingClientRect().top-(visualViewport?.offsetTop||0);return {top,hash:location.hash,heading:h.textContent.trim().slice(0,100)}}""",str(num).zfill(3))
def search(p,n,enter=False):
 # Physical click on input resets any existing guard; fill then click or Enter.
 p.locator('#postSearch').click();p.locator('#postSearch').fill(str(n))
 if enter:p.locator('#postSearch').press('Enter')
 else:p.locator('#postSearchBtn').click()
def openp(b,mode,device='desktop',old=False,hash=''):
 mobile=device=='mobile';c=b.new_context(viewport={'width':390 if mobile else 1366,'height':844 if mobile else 900},device_scale_factor=1,is_mobile=mobile,has_touch=mobile)
 c.route('**/*',lambda r:route(r,old))
 p=c.new_page();p.goto(url+'/site/'+mode+hash,wait_until='domcontentloaded',timeout=90000)
 p.wait_for_function("document.querySelectorAll('#publicacoes h2[data-post-num]').length===1000",timeout=90000)
 return c,p
def swell(p):
 # Deterministic reproduction: sizes of nine prior images arrive after 4s;
 # disable native anchoring to stress the app's own guarantee.
 p.evaluate("""()=>{document.documentElement.style.overflowAnchor='none';for(let n=541;n<550;n++){const h=document.getElementById('post'+n);const img=h.nextElementSibling.nextElementSibling.querySelector('img');if(img)img.style.height='100px'};}""")
def grow(p):
 p.evaluate("""()=>{for(let n=541;n<550;n++){const h=document.getElementById('post'+n);const img=h.nextElementSibling.nextElementSibling.querySelector('img');if(img)img.style.height='900px'}}""")
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=args.browser,headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
 for old in ([True,False] if (root/'pre-fix/navigation.js').is_file() else [False]):
  c,p=openp(b,'index.html',old=old)
  swell(p);search(p,550);p.wait_for_timeout(4100);before=pos(p,550);grow(p);p.wait_for_timeout(1200);after=pos(p,550)
  rec('repro_antigo' if old else '550_atraso_4s',abs(after['top'])>100 if old else abs(after['top'])<5,before=before,after=after)
  if not old:
   p.mouse.wheel(0,650);p.wait_for_timeout(400);a=pos(p,550);p.wait_for_timeout(900);z=pos(p,550);rec('rolagem_manual_libera',abs(z['top'])>100 and abs(a['top']-z['top'])<10,after=z)
  c.close()
 for device in ['desktop','mobile']:
  c,p=openp(b,'index.html',device)
  mapping=p.evaluate("""()=>{let a=[...document.querySelectorAll('#publicacoes h2.h1[data-post-num]')];return {count:a.length,distinct:new Set(a.map(h=>Number(h.dataset.postNum))).size,exact:a.every((h,i)=>Number(h.dataset.postNum)===i+1)}}""")
  rec('mapa_1000_'+device,mapping['count']==1000 and mapping['distinct']==1000 and mapping['exact'],**mapping)
  for i,n in enumerate([1,9,100,249,400,500,541,550,599,665,839,999,1000]):
   search(p,n,enter=i%2==0);p.wait_for_timeout(400);x=pos(p,n);rec('busca_'+device+'_'+str(n),abs(x['top'])<25 and x['hash']=='#post'+str(n).zfill(3),**x)
  p.mouse.click(10,10);p.evaluate("window.scrollTo({top:0,behavior:'instant'})")
  a=p.locator('.nav a',has_text='Livro A Quebra')
  with p.expect_popup() as x:a.click()
  pop=x.value;pop.wait_for_load_state('domcontentloaded');rec('livro_'+device,pop.url==book,url=pop.url);pop.close()
  c.close()
 c,p=openp(b,'index.html','desktop',hash='#post550');p.wait_for_timeout(300);rec('link_direto_550',abs(pos(p,550)['top'])<25,**pos(p,550));c.close()
 c,p=openp(b,'arquivo-estatico.html')
 search(p,550);p.wait_for_timeout(500);rec('busca_fallback_550',abs(pos(p,550)['top'])<25,**pos(p,550));rec('livro_fallback',p.locator('.nav a',has_text='Livro A Quebra').get_attribute('href')==book);c.close()
 b.close()
output.write_text(json.dumps(results,ensure_ascii=False,indent=2));print('TOTAL',sum(x['ok'] for x in results),len(results),flush=True);server.shutdown();temp.cleanup()
raise SystemExit(0 if all(x['ok'] for x in results) else 1)
