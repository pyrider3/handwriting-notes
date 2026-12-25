#!/usr/bin/env python3
"""手写笔记生成器：python3 app.py，浏览器里打开。只在本机可访问。"""
import subprocess,tempfile,glob,sys,os,json,time,threading,hashlib,re,io,zipfile,argparse,urllib.parse,webbrowser,socket
HERE=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,HERE+'/engine')
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import params,glyph,layout,ink,work,hand as H
DOC,SMP,OUT,UP,FD=(HERE+'/'+x for x in('我的内容','范例','导出','data/uploads','data/fonts'))
for d in(DOC,OUT,UP,FD):os.makedirs(d,exist_ok=True)
POOL=None;LOCK=threading.Lock();CV=threading.Condition()
JOBS={};ORDER=[];WANT=[None];EXP={}
class Job:
    def __init__(s,k,P,text):s.id,s.P,s.text,s.pages,s.done,s.warn,s.err,s.t=k,P,text,[],False,[],None,time.time()
def submit(text,lp,pg=None):
    P=params.clamp(params.clean(lp,params.LAYOUT));G=params.geom(params.pages(pg))
    if G:P['pages']=G
    text=text[:200000];k=hashlib.sha1((json.dumps(P,sort_keys=True)+text).encode()).hexdigest()[:16]
    with CV:
        j=JOBS.get(k)
        if j is None:
            j=JOBS[k]=Job(k,P,text);ORDER.append(k)
            while len(ORDER)>10:JOBS.pop(ORDER.pop(0),None)
        else:ORDER.remove(k);ORDER.append(k)
        if not j.done:WANT[0]=k;CV.notify_all()
    return j
def layout_loop():
    """只排最新要的那份；有更新的就放下手里的"""
    while True:
        with CV:
            while WANT[0] is None or WANT[0] not in JOBS or JOBS[WANT[0]].done:CV.wait()
            j=JOBS[WANT[0]]
        try:
            with LOCK:
                F=H.fonts(j.P['hand'],j.P['font']);C={c for c in layout.chars(j.text) if H.cjk(c)}
                glyph.ensure([(f,c) for f in F for c in C],POOL)
                with CV:j.pages=[]
                D=layout.Doc(j.P,j.text)
                for n,p in enumerate(D.pages()):
                    q=ink.prepare(p,int(j.P['seed'])*31+n)
                    with CV:
                        j.pages.append(q);CV.notify_all()
                        if WANT[0]!=j.id:break
                else:
                    with CV:j.warn=D.warn;j.done=True;CV.notify_all()
                glyph.save()
        except Exception as e:
            import traceback;traceback.print_exc()
            with CV:j.err=f'{type(e).__name__}: {e}';j.done=True;CV.notify_all()
BOXC={}
def boxed(j,n,B):
    """第 n 页的笔画，加上框里的字；返回 (笔画, 各框的提醒)"""
    q=j.pages[n-1] if n<=len(j.pages) else None;L=[];info={};F=[]
    for b in B:
        if b['p']!=n:continue
        k=json.dumps([{a:j.P[a] for a in('hand','font','beauty','neat','link','mistake','size','gap','slant','rule','pitch','seed')},{a:b[a] for a in('id','w','h','text','size','hand','font','align','mid')}],sort_keys=True);f=BOXC.get(k)
        if f is None:
            if len(BOXC)>600:
                for x in list(BOXC)[:200]:BOXC.pop(x,None)
            f=BOXC[k]=POOL.submit(work.box,j.P,b)
        F.append((k,b,f))
    for k,b,f in F:
        try:i,z,h,w=f.result()
        except Exception as e:BOXC.pop(k,None);info[b['id']]=dict(size=0,h=0,warn=[f'没写成：{e}']);continue
        L.append((i,b['x'],b['y'],b['rot'],b['color']));info[b['id']]=dict(size=round(z,2),h=round(h,1),warn=[re.sub(r'^第 \d+ 行的','',x) for x in w[:3]])
    return (ink.merge(q,L) if L else q),info
def back(j,n,B):
    m=n+1 if n%2 else n-1;return boxed(j,m,B)[0] if m>=1 and same(j,m,n) else None
def same(j,a,b):return layout.psize(params.pageP(j.P,a))==layout.psize(params.pageP(j.P,b))
def rparams(d):return params.clamp(params.clean(d,params.RENDER))
def safe(n):return re.sub(r'[\\/:*?"<>|\x00-\x1f]','',n).strip(' .')[:60] or '手写笔记'
def export(e,j,R,o):
    try:
        with CV:
            while not j.done:
                w=JOBS.get(WANT[0])
                if w is None or w.done:JOBS[j.id]=j;WANT[0]=j.id;CV.notify_all()      # 排版被别的请求抢走了，等它完再接着排
                CV.wait(1)
        if j.err:raise RuntimeError(j.err)
        f=o.get('format','pdf');B=params.boxes(o.get('boxes'));PG=params.pages(o.get('pages'));N=max([len(j.pages)]+[b['p'] for b in B]+list(PG));PR=[(params.pageP(j.P,i+1),params.pageR(R,PG,i+1)) for i in range(N)];G=[boxed(j,i+1,B)[0] for i in range(N)];e['total']=N;seed=int(j.P['seed']);name=safe(o.get('name') or '手写笔记');dpi=int(min(600,max(100,o.get('dpi') or 300)));stem=f"{name} {time.strftime('%m%d-%H%M%S')}"
        if f=='vector':data=POOL.submit(work.vector,[(p,r,q) for (p,r),q in zip(PR,G)]).result();e['n']=N;fn=stem+'.pdf'
        else:
            fmt={'pdf':'jpg','bw':'bw','png':'png','jpg':'jpg'}[f];Q=[POOL.submit(work.full,*PR[i],q,G[i^1] if (i^1)<N and same(j,i+1,(i^1)+1) else None,i+1,dpi,seed,fmt) for i,q in enumerate(G)];I=[]
            for q in Q:I.append(q.result());e['n']+=1
            if f in('pdf','bw'):data=work.pdf(I,f=='bw');fn=stem+'.pdf'
            elif N==1:data=I[0][0];fn=stem+'.'+f
            else:
                b=io.BytesIO()
                with zipfile.ZipFile(b,'w') as z:
                    for i,x in enumerate(I):z.writestr(f'{name}-{i+1:02d}.{f}',x[0])
                data=b.getvalue();fn=stem+'.zip'
        a,x=os.path.splitext(fn);i=2
        while os.path.exists(OUT+'/'+fn):fn=f'{a} ({i}){x}';i+=1
        open(OUT+'/'+fn,'wb').write(data);e.update(file=fn,size=len(data),done=True)
    except Exception as x:
        import traceback;traceback.print_exc();e.update(error=str(x) or type(x).__name__,done=True)
def docs():
    f=lambda d:sorted([x[:-4] for x in os.listdir(d) if x.endswith('.txt')],key=lambda n:-os.path.getmtime(f'{d}/{n}.txt'));return {'mine':f(DOC),'samples':sorted(f(SMP),key=lambda n:['写法说明','读后感'].index(n) if n in('写法说明','读后感') else 9)}
def fonts():return [dict(id=x,name=x.split('_',1)[-1].rsplit('.',1)[0]) for x in sorted(os.listdir(FD)) if x.lower().endswith(('.ttf','.otf','.ttc'))]
class Web(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a):pass
    def send(s,code,body,ct='application/json; charset=utf-8',extra=()):
        if not isinstance(body,(bytes,bytearray)):body=json.dumps(body,ensure_ascii=False).encode()
        s.send_response(code);s.send_header('Content-Type',ct);s.send_header('Content-Length',str(len(body)));s.send_header('X-Content-Type-Options','nosniff')
        for k,v in extra:s.send_header(k,v)
        if not any(k=='Cache-Control' for k,_ in extra):s.send_header('Cache-Control','no-store')
        s.end_headers()
        try:s.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError):pass
    def ok(s):
        h=(s.headers.get('Host') or '').rsplit(':',1)[0]
        if h in('127.0.0.1','localhost'):return True
        s.send(403,{'error':'只能在本机打开'});return False
    def do_GET(s):
        if not s.ok():return
        u=urllib.parse.urlparse(s.path);q={k:v[0] for k,v in urllib.parse.parse_qs(u.query).items()};p=u.path;year=[('Cache-Control','max-age=86400')]
        try:
            if p=='/':return s.send(200,open(HERE+'/web/index.html','rb').read(),'text/html; charset=utf-8')
            if p=='/api/init':return s.send(200,dict(layout=params.LAYOUT,render=params.RENDER,docs=docs(),fonts=fonts(),hands=[dict(id=k,name=v['name'],ugly='q' in v,ok=all(glyph.path(f) for f in(v['main'],))) for k,v in H.STYLE.items()],out=OUT))
            if p=='/api/doc':
                f=(DOC if q.get('w')=='mine' else SMP)+'/'+os.path.basename(q['name']);b=json.load(open(f+'.框.json')) if os.path.exists(f+'.框.json') else [];pg=json.load(open(f+'.页.json')) if os.path.exists(f+'.页.json') else {};return s.send(200,{'text':open(f+'.txt').read(),'boxes':b,'pages':pg})
            if p=='/api/job':
                have=int(q.get('have',0));end=time.time()+20
                with CV:
                    j=JOBS.get(q['id'])
                    while j and not j.done and len(j.pages)<=have and time.time()<end and WANT[0]==j.id:CV.wait(1)
                if not j:return s.send(404,{'error':'gone'})
                return s.send(200,dict(pages=len(j.pages),done=j.done,warn=j.warn[:30],error=j.err,stale=WANT[0]!=j.id and not j.done))
            if p=='/api/sample':
                if q.get('hand')=='u':glyph.ensure([('u:'+q['font'],c) for c in q['text']],POOL)
                return s.send(200,POOL.submit(work.sample,q['hand'],q.get('font'),q['text'][:12],440,110).result(),'image/png',year)
            if p=='/api/swatch':return s.send(200,POOL.submit(work.swatch,q['t'],q['k']).result(),'image/jpeg',year)
            if p=='/api/export':return s.send(200,EXP.get(q['id']) or {'error':'没有这个任务','done':True})
            if p=='/api/file':
                f=OUT+'/'+os.path.basename(q['name']);b=open(f,'rb').read();ct={'pdf':'application/pdf','png':'image/png','jpg':'image/jpeg','zip':'application/zip'}[f.rsplit('.',1)[-1]]
                return s.send(200,b,ct,[('Content-Disposition',"attachment; filename*=UTF-8''"+urllib.parse.quote(os.path.basename(f)))])
            s.send(404,{'error':'没有这个地址'})
        except FileNotFoundError:s.send(404,{'error':'文件不在了'})
        except Exception as e:s.send(500,{'error':f'{type(e).__name__}: {e}'})
    def do_POST(s):
        if not s.ok():return
        n=int(s.headers.get('Content-Length') or 0)
        if s.headers.get('X-App')!='1' or n>60_000_000:s.close_connection=True;return s.send(403,{'error':'请求不对'})
        body=s.rfile.read(n);u=urllib.parse.urlparse(s.path);q={k:v[0] for k,v in urllib.parse.parse_qs(u.query).items()};p=u.path
        try:
            if p=='/api/upload':return s.upload(q,body)
            d=json.loads(body or b'{}')
            if p=='/api/layout':return s.send(200,{'id':submit(str(d.get('text','')),d.get('layout'),d.get('pages')).id})
            if p=='/api/render':
                j=JOBS.get(d['id']);i=int(d['n'])
                B=params.boxes(d.get('boxes'));PG=params.pages(d.get('pages'))
                if not j or i>len(j.pages) and not(j.done and i<=max([0]+[b['p'] for b in B]+list(PG))):return s.send(409,{'error':'这页还没写好'})
                R=rparams(d.get('render'));q,info=boxed(j,i,B);bk=back(j,i,B) if R['effect']!='none' and R['back']>0 else None
                w=int(min(1600,max(240,d.get('width',800))));b,g=POOL.submit(work.preview,params.pageP(j.P,i),params.pageR(R,PG,i),q,bk,i,w,int(j.P['seed'])).result();return s.send(200,b,'image/jpeg',[('X-Info',json.dumps(dict(geom=[round(v,5) for v in g],boxes=info)))])
            if p=='/api/export':
                j=submit(str(d.get('text','')),d.get('layout'),d.get('pages'));k=os.urandom(6).hex();e=EXP[k]=dict(n=0,total=0,done=False);threading.Thread(target=export,args=(e,j,rparams(d.get('render')),d),daemon=True).start();return s.send(200,{'id':k})
            if p=='/api/save':
                n=safe(str(d.get('name','')));open(f'{DOC}/{n}.txt','w').write(str(d.get('text','')));B=params.boxes(d.get('boxes'));g=f'{DOC}/{n}.框.json'
                if B:json.dump(B,open(g,'w'),ensure_ascii=False,indent=1)
                elif os.path.exists(g):os.remove(g)
                pg=d.get('pageset') or {};g=f'{DOC}/{n}.页.json'
                if isinstance(pg,dict) and pg:json.dump(pg,open(g,'w'),ensure_ascii=False,indent=1)
                elif os.path.exists(g):os.remove(g)
                return s.send(200,dict(name=n,docs=docs()))
            s.send(404,{'error':'没有这个地址'})
        except Exception as e:
            import traceback;traceback.print_exc();s.send(500,{'error':f'{type(e).__name__}: {e}'})
    def upload(s,q,b):
        k=q.get('kind');h=hashlib.sha1(b).hexdigest()[:8]
        if k=='font':
            n=safe(q.get('name','字体.ttf'));e=n.rsplit('.',1)[-1].lower()
            if e not in('ttf','otf','ttc'):return s.send(400,{'error':'只认 ttf / otf / ttc 字体文件'})
            f=f'{h}_{n}';open(f'{FD}/{f}','wb').write(b);glyph.path.cache_clear()
            try:
                if not glyph.has('u:'+f,'的'):raise ValueError('这个字体里没有中文')
            except Exception as x:
                os.remove(f'{FD}/{f}');glyph.path.cache_clear();return s.send(400,{'error':str(x) if '中文' in str(x) else '这个文件打不开，可能不是字体'})
            return s.send(200,dict(id=f,fonts=fonts()))
        from PIL import Image,ImageOps
        if b[:1024].lstrip().startswith(b'%PDF'):
            if k!='page':return s.send(400,{'error':'PDF 请从“放入多张图片或 PDF”导入'})
            with tempfile.TemporaryDirectory() as t:
                open(t+'/a.pdf','wb').write(b)
                try:subprocess.run(['pdftoppm','-jpeg','-scale-to','2600','-l','100',t+'/a.pdf',t+'/p'],timeout=150,check=True,capture_output=True)
                except FileNotFoundError:return s.send(400,{'error':'读 PDF 要先装 poppler'})
                except Exception:return s.send(400,{'error':'这个 PDF 打不开，可能加了密码'})
                I=[]
                for f in sorted(glob.glob(t+'/p*.jpg')):
                    d=open(f,'rb').read();n=hashlib.sha1(d).hexdigest()[:8]+'.jpg';open(f'{UP}/{n}','wb').write(d);m=Image.open(io.BytesIO(d));I.append(dict(id=n,w=m.width,h=m.height))
            if not I:return s.send(400,{'error':'这个 PDF 里没有页'})
            for x,a in zip(I,POOL.map(work.blank,[UP+'/'+x['id'] for x in I])):x['area']=a
            return s.send(200,{'items':I})
        try:im=ImageOps.exif_transpose(Image.open(io.BytesIO(b))).convert('RGB')
        except Exception:return s.send(400,{'error':'这张图片打不开，换成 jpg 或 png 试试'})
        im.thumbnail((4096,4096));f=h+'.jpg';im.save(f'{UP}/{f}',quality=93);r=dict(id=f,w=im.width,h=im.height)
        if k=='page':r=dict(items=[dict(r,area=POOL.submit(work.blank,f'{UP}/{f}').result())])
        s.send(200,r)
def main():
    global POOL
    a=argparse.ArgumentParser(description='手写笔记生成器');a.add_argument('--port',type=int,default=8790);a.add_argument('--no-browser',action='store_true');a=a.parse_args()
    for port in range(a.port,a.port+20):
        try:S=ThreadingHTTPServer(('127.0.0.1',port),Web);break
        except OSError:pass
    else:sys.exit('找不到可用的端口')
    S.daemon_threads=True;POOL=ProcessPoolExecutor(max(2,min(6,(os.cpu_count() or 4)//2)),mp_context=get_context('forkserver'))
    threading.Thread(target=layout_loop,daemon=True).start();url=f'http://127.0.0.1:{port}';print('手写笔记生成器已打开：',url,'\n关掉这个窗口就退出。',flush=True)
    if not a.no_browser:threading.Timer(.6,webbrowser.open,[url]).start()
    try:S.serve_forever()
    except KeyboardInterrupt:pass
    finally:POOL.shutdown(wait=False,cancel_futures=True)
if __name__=='__main__':main()
