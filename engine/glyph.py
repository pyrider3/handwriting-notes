"""字形 -> 单线笔画骨架"""
import numpy as np, pickle, os, math
from PIL import Image, ImageDraw, ImageFont
from collections import defaultdict
import functools
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS=[HERE+'/fonts',HERE+'/data/fonts',os.path.expanduser('~/.local/share/fonts/office-common'),os.path.expanduser('~/.local/share/fonts'),'/usr/share/fonts/TTF']
FILES={'kai':'simkai.ttf','fs':'simfang.ttf','dl':'Dengl.ttf','xl':'Xiaolai-Regular.ttf','sp':'segoepr.ttf','ink':'Inkfree.ttf','ss':'segoesc.ttf','mv':'mvboli.ttf','cm':'comic.ttf'}
@functools.lru_cache(None)
def path(k):
    """字体文件路径；u: 开头是用户导入的字体"""
    if k.startswith('u:'):
        p=HERE+'/data/fonts/'+os.path.basename(k[2:]);return p if os.path.exists(p) else None
    for d in DIRS:
        if os.path.exists(d+'/'+FILES[k]):return d+'/'+FILES[k]
def real(k):
    """缺字体时退回小赖（自带）"""
    return k if path(k) else 'xl'
EM=240
_f={}
def font(k):
    if k not in _f:_f[k]=ImageFont.truetype(path(k),EM)
    return _f[k]
_nd={}
def has(k,ch):
    """字体里有没有这个字：和“缺字框”比较"""
    f=font(k)
    if k not in _nd:_nd[k]=bytes(f.getmask('\U0010fffe')) 
    b=bytes(f.getmask(ch));return len(b)>0 and b!=_nd[k]
def nb(I):
    P=np.pad(I,1)
    g=lambda dy,dx:P[1+dy:P.shape[0]-1+dy,1+dx:P.shape[1]-1+dx]
    return [g(-1,0),g(-1,1),g(0,1),g(1,1),g(1,0),g(1,-1),g(0,-1),g(-1,-1)]
def thin(I):
    I=I.astype(np.uint8).copy()
    while True:
        ch=0
        for s in (0,1):
            p=nb(I);B=sum(p);q=p+[p[0]]
            A=sum(((q[i]==0)&(q[i+1]==1)).astype(np.uint8) for i in range(8))
            if s==0:c=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0)
            else:c=(p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0)
            m=(I==1)&(B>=2)&(B<=6)&(A==1)&c
            ch+=m.sum();I[m]=0
        if ch==0:break
    # 去掉阶梯角点
    ys,xs=np.nonzero(I)
    I=np.pad(I,1)
    for y,x in zip(ys+1,xs+1):
        n,e,s_,w=I[y-1,x],I[y,x+1],I[y+1,x],I[y,x-1]
        ne,se,sw,nw=I[y-1,x+1],I[y+1,x+1],I[y+1,x-1],I[y-1,x-1]
        if (n and e and not sw and not s_ and not w) or (e and s_ and not nw and not n and not w) or (s_ and w and not ne and not n and not e) or (w and n and not se and not s_ and not e):
            I[y,x]=0
    return I[1:-1,1:-1]
def plen(p):
    p=np.asarray(p,float);d=p[1:]-p[:-1];return float(np.sqrt((d*d).sum(1)).sum()) if len(p)>1 else 0
def trace(I,r):
    pts=set(zip(*map(lambda a:a.tolist(),np.nonzero(I))))
    N8=[(-1,0),(0,1),(1,0),(0,-1),(-1,1),(1,1),(1,-1),(-1,-1)]
    nbs={p:[(p[0]+a,p[1]+b) for a,b in N8 if (p[0]+a,p[1]+b) in pts] for p in pts}
    J={p for p in pts if len(nbs[p])>=3}
    node={};cent=[]
    for p in J:
        if p in node:continue
        k=len(cent);st=[p];node[p]=k;c=[]
        while st:
            q=st.pop();c.append(q)
            for z in nbs[q]:
                if z in J and z not in node:node[z]=k;st.append(z)
        cent.append(np.mean(c,axis=0))
    njun=len(cent)
    for p in pts:
        if len(nbs[p])<=1 and p not in node:
            node[p]=len(cent);cent.append(np.array(p,float))
    edges=[];used=set()
    for p in list(node):
        for q in nbs[p]:
            if q in node:
                if node[q]!=node[p] and (q,p) not in used:
                    used.add((p,q));used.add((q,p));edges.append([node[p],node[q],[p,q]])
                continue
            if (p,q) in used:continue
            path=[p,q];used.add((p,q));prev=p;cur=q
            while cur not in node:
                nx=[z for z in nbs[cur] if z!=prev and z not in path[-3:]]
                if not nx:break
                nd=[z for z in nx if z in node];z=nd[0] if nd else nx[0]
                path.append(z);prev,cur=cur,z
                if len(path)>5000:break
            if cur in node:
                used.add((cur,prev));edges.append([node[p],node[cur],path])
    seen=set(node)|{q for e in edges for q in e[2]}
    rest=pts-seen
    loops=[]
    while rest:
        s=min(rest);path=[s];rest.discard(s);cur=s
        while True:
            nx=[z for z in nbs[cur] if z in rest]
            if not nx:break
            cur=nx[0];rest.discard(cur);path.append(cur)
        if len(path)>3:loops.append(np.array(path+[path[0]],float))
    # 孤立点
    single=[p for p in pts if len(nbs[p])==0]
    E=[]
    for a,b,p in edges:
        p=np.array(p,float)
        if a<njun:p=np.vstack([cent[a],p[1:]])
        if b<njun:p=np.vstack([p[:-1],cent[b]])
        E.append([a,b,p])
    return E,cent,njun,loops,single
def build(I,r,prune=1.3):
    E,cent,nj,loops,single=trace(I,r)
    deg=defaultdict(int)
    for a,b,_ in E:deg[a]+=1;deg[b]+=1
    # 剪毛刺
    E2=[]
    for a,b,p in E:
        L=plen(p);ea=a>=nj;eb=b>=nj
        if (ea!=eb) and L<prune*r and deg[a if eb else b]>=3:
            deg[a]-=1;deg[b]-=1;continue
        E2.append([a,b,p])
    E=E2
    # 合并相邻岔点
    par=list(range(len(cent)))
    def fd(x):
        while par[x]!=x:x=par[x]
        return x
    E2=[]
    for e in E:
        a,b,p=e
        if a<nj and b<nj and a!=b and plen(p)<1.9*r:par[fd(a)]=fd(b)
        else:E2.append(e)
    E=E2;grp=defaultdict(list)
    for i in range(nj):grp[fd(i)].append(cent[i])
    C={k:np.mean(v,axis=0) for k,v in grp.items()}
    ends=defaultdict(list)
    paths=[e[2] for e in E]
    for i,(a,b,p) in enumerate(E):
        for s,n in ((0,a),(1,b)):
            if n<nj:ends[fd(n)].append((i,s))
    def dirn(i,s):
        p=paths[i] if s==0 else paths[i][::-1]
        d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
        a=p[min(np.searchsorted(d,1.0*r),len(p)-1)];b=p[min(np.searchsorted(d,3.2*r),len(p)-1)]
        if np.allclose(a,b):a=p[0]
        v=b-a;return v/(np.hypot(*v)+1e-9)
    link={}
    for n,L in ends.items():
        c=[]
        for x in range(len(L)):
            for y in range(x+1,len(L)):
                dd=float(np.dot(dirn(*L[x]),dirn(*L[y])));c.append((dd,L[x],L[y]))
        c.sort(key=lambda t:t[0]);u=set()
        th=-0.72 if len(L)>2 else 0.6
        for dd,x,y in c:
            if dd<th and x not in u and y not in u and x[0]!=y[0]:
                u|={x,y};link[x]=(y,n);link[y]=(x,n)
    def trimmed(i,s0,s1):
        """去掉岔点附近的点"""
        p=paths[i];d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];T=d[-1]
        k=np.ones(len(p),bool);t=min(1.15*r,T*0.35)
        if s0:k&=d>=t
        if s1:k&=d<=T-t
        return p[k]
    out=[];done=set()
    order=[(i,s) for i in range(len(E)) for s in (0,1) if (i,s) not in link]+[(i,0) for i in range(len(E))]
    for i,s in order:
        if i in done:continue
        cur=(i,s);acc=[]
        while True:
            i0,s0=cur;done.add(i0)
            p=trimmed(i0,(i0,0) in link,(i0,1) in link)
            if s0==1:p=p[::-1]
            acc.append(p);o=(i0,1-s0)
            if o not in link:break
            nx,_=link[o]
            if nx[0] in done:break
            cur=nx
        out.append((np.vstack(acc),(i,s) not in link and E[i][s]>=nj,o not in link and E[o[0]][o[1]]>=nj))
    out+=[(l,False,False) for l in loops]
    for p in single:out.append((np.array([p,(p[0]+1,p[1]+1)],float),False,False))
    return out
def resample(p,step):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
    if d[-1]<1e-6:return p[:1].repeat(2,0)
    n=max(2,int(round(d[-1]/step))+1);t=np.linspace(0,d[-1],n)
    return np.c_[np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])]
L_=plen
def cut(p,t):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];k=np.searchsorted(d,t)
    return p[k:] if len(p)-k>=2 else p
@functools.lru_cache(256)
def _kern(s):
    s=max(s,.1);k=int(3*s)+1;w=np.exp(-.5*(np.arange(-k,k+1)/s)**2);return k,w/w.sum()
def smooth(p,s,closed=False):
    if len(p)<5:return p
    k,w=_kern(round(s,1))
    if closed:q=np.vstack([p[:-1][-k:],p[:-1],p[:-1][:k]]) if len(p)>k+1 else None
    else:q=np.vstack([2*p[0]-p[1:k+1][::-1],p,2*p[-1]-p[-k-1:-1][::-1]]) if len(p)>k+1 else None
    if q is None:return p
    o=np.c_[np.convolve(q[:,0],w,'valid'),np.convolve(q[:,1],w,'valid')]
    return np.vstack([o,o[:1]]) if closed else o
def split_corners(p,r):
    """汉字：左上/左下/右下 尖角处断笔"""
    st=4;q=resample(p,st);n=len(q);k=max(2,int(1.6*r/st))
    cuts=[];best=None;i=k
    closed=np.hypot(*(q[0]-q[-1]))<2*st
    while i<n-k:
        a=q[i-k]-q[i];b=q[i+k]-q[i]
        c=np.dot(a,b)/(np.hypot(*a)*np.hypot(*b)+1e-9)
        if c>-0.45:
            j=min(range(i,min(i+k,n-k)),key=lambda t:-np.dot(q[t-k]-q[t],q[t+k]-q[t])/(np.hypot(*(q[t-k]-q[t]))*np.hypot(*(q[t+k]-q[t]))+1e-9))
            a=q[j-k]-q[j];b=q[j+k]-q[j]
            def ax(v):
                y,x=v
                return ('R' if x>0 else 'L') if abs(x)>abs(y) else ('D' if y>0 else 'U')
            S={ax(a),ax(b)}
            if S in ({'D','R'},{'U','R'},{'U','L'}):cuts.append(j)
            i=j+k
        else:i+=1
    if not cuts:return [p]
    segs=[];pr=0
    for c in cuts:
        if (c-pr)*st>2.2*r:segs.append(q[pr:c+1]);pr=c
    if (n-pr)*st>2.2*r:segs.append(q[pr:])
    elif segs:segs[-1]=np.vstack([segs[-1],q[pr:]])
    else:segs=[q]
    if closed and len(segs)>1:
        pass
    return segs
# ---------- 缓存：每种字体一个紧凑文件 ----------
CD=HERE+'/data/glyphs/'
BASE={};CACHE={};NEW=set()
def _fn(k):return CD+k.replace(':','_').replace('/','_')+'.npz'
def _load(k):
    if k in BASE:return BASE[k]
    d={}
    if os.path.exists(_fn(k)):
        try:
            z=np.load(_fn(k));t=str(z['t']);d={'ix':{c:i for i,c in enumerate(t)},'a':z['a'],'g':z['g'],'s':z['s'],'p':z['p']}
        except Exception:d={}
    BASE[k]=d;return d
def _get(k,ch):
    d=_load(k)
    if d and ch in d['ix']:
        i=d['ix'][ch];S=d['s'][d['g'][i]:d['g'][i+1]+1];return float(d['a'][i]),[d['p'][a:b].astype(float) for a,b in zip(S[:-1],S[1:])]
def known(k,ch):return (k,ch) in CACHE or (bool(_load(k)) and ch in BASE[k]['ix'])
def save(k=None):
    """把新算的字形并进文件"""
    for q in ([k] if k else {a for a,_ in NEW}):
        N={c for a,c in NEW if a==q}
        if not N:continue
        d=_load(q);T=list(d['ix']) if d else [];V={c:_get(q,c) for c in T}
        for c in N:V[c]=CACHE[q,c]
        t=''.join(V);a=np.array([V[c][0] for c in V],np.float32);g=[0];s=[0];p=[]
        for c in V:
            for x in V[c][1]:p.append(np.asarray(x,np.float32));s.append(s[-1]+len(x))
            g.append(len(s)-1)
        os.makedirs(CD,exist_ok=True);tmp=_fn(q)+f'.{os.getpid()}.npz';np.savez(tmp,t=t,a=a,g=np.array(g),s=np.array(s),p=np.vstack(p) if p else np.zeros((0,2),np.float32));os.replace(tmp,_fn(q))
        BASE.pop(q,None);NEW.difference_update({(q,c) for c in N})
def glyph(k,ch):
    k=real(k)
    if (k,ch) in CACHE:return CACHE[k,ch]
    r=_get(k,ch)
    if r is None:
        if not has(k,ch) and k!='xl' and ch.strip():
            for q in ('xl','dl'):
                if path(q) and has(q,ch):return glyph(q,ch)
        r=compute(k,ch);NEW.add((k,ch))
    CACHE[k,ch]=r;return r
def compute(k,ch):
    f=font(k);asc,desc=f.getmetrics();pad=40
    adv=f.getlength(ch)
    im=Image.new('L',(int(adv)+2*pad+60,asc+desc+2*pad),0)
    ImageDraw.Draw(im).text((pad,pad),ch,font=f,fill=255)
    M=(np.asarray(im)>127)
    if not M.any():return (adv/EM,[])
    I=thin(M);r=M.sum()/max(1,I.sum())/2
    cjk='\u3400'<=ch<='\u9fff'
    S=build(I,r,2.0 if k=='kai' else 1.3)
    out=[]
    for p,f0,f1 in S:
        segs=split_corners(p,r) if cjk else [p]
        for qi,q in enumerate(segs):
            e0=(.55*r if f0 else -.45*r) if qi==0 else .3*r;e1=(.55*r if f1 else -.45*r) if qi==len(segs)-1 else .3*r
            closed=np.hypot(*(q[0]-q[-1]))<1.5 and len(q)>10
            q=smooth(resample(q,2.0),3.0 if cjk else 2.6,closed)
            if not closed and plen(q)>r:   # 骨架端点收缩补偿
                if L_(q)>4*r:
                    if e0<0:q=cut(q,-e0);e0=1e-3
                    if e1<0:q=cut(q[::-1],-e1)[::-1];e1=1e-3
                e0=max(e0,1e-3);e1=max(e1,1e-3)
                a=q[0]-q[min(4,len(q)-1)];b=q[-1]-q[max(-5,-len(q))]
                q=np.vstack([q[0]+a/(np.hypot(*a)+1e-9)*e0,q,q[-1]+b/(np.hypot(*b)+1e-9)*e1])
            q=resample(q,6.0)
            xy=np.c_[q[:,1]-pad,q[:,0]-pad-asc]/EM
            if cjk:      # 书写方向
                d=xy[-1]-xy[0]
                if abs(d[0])>1.7*abs(d[1]):
                    if d[0]<0:xy=xy[::-1]
                elif d[1]<0:xy=xy[::-1]
            out.append(xy)
    if ch in '天无' and out:   # 防止出头
        top=min([p[:,1].min() for p in out if abs(np.ptp(p[:,0]))>3*abs(np.ptp(p[:,1]))] or [-9])
        out=[cut(p,.05) if np.ptp(p[:,1])>.3 and p[0,1]<top+.12 else p for p in out]
    if cjk:out.sort(key=lambda s:(s[0][1]*1.0+s[0][0]*0.45))
    return (adv/EM,out)
def _job(a):
    try:return a,compute(*a)
    except Exception:return a,(.5,[])
def ensure(pairs,pool=None):
    """批量算缺的字形；pool 是进程池"""
    L=[(real(k),c) for k,c in pairs];L=[a for a in dict.fromkeys(L) if not known(*a)]
    L=[a for a in L if has(*a) or not a[1].strip()]
    for a,r in (pool.map(_job,L,chunksize=6) if pool and len(L)>8 else map(_job,L)):CACHE[a]=r;NEW.add(a)
    if L:save()
    return len(L)
