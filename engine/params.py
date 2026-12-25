"""全部选项和默认值"""
LAYOUT=dict(hand='kai',font=None,beauty=65,neat=60,link=30,tired=30,mistake=10,size=5.0,gap=0,slant=0,page='A4',ar=1.4143,rule='none',pitch=8.0,ml=20,mr=14,mt=16,mb=14,pageno='top',indent2=False,headcolor=False,seed=7)
RENDER=dict(ink='#22232b',mark='same',note='same',pen=.32,vary=45,paper='white',papercolor='#ffffff',texture=30,holes=False,bg=None,back=20,
 effect='none',clean=70,skew=30,dust=20,desk='wood',deskimg=None,angle=35,shadow=45,warm=50,wave=40,noise=30,blur=15,stamp='',stamppos='br')
def clean(d,base):
    o=dict(base)
    for k,v in (d or {}).items():
        if k not in base:continue
        b=base[k]
        if isinstance(b,bool):o[k]=bool(v)
        elif isinstance(b,(int,float)):
            try:o[k]=float(v)
            except Exception:pass
        else:o[k]=v if v is None else str(v)[:120]
    return o
BOX=dict(id='0',p=1,x=0.,y=0.,w=60.,h=20.,rot=0.,text='',size=0.,hand='',font='',align='left',mid=False,color='')
LIM=dict(ar=(.33,3),size=(2.5,14),pitch=(3.5,25),beauty=(0,100),neat=(0,100),link=(0,100),tired=(0,100),mistake=(0,100),gap=(-20,80),slant=(-30,30),ml=(4,60),mr=(4,60),mt=(6,70),mb=(6,60),pen=(.1,1.4))
def clamp(o):
    for k,(a,b) in LIM.items():
        if k in o:o[k]=min(b,max(a,float(o[k])))
    if 'pitch' in o:o['pitch']=max(o['pitch'],o['size']*1.05)
    return o
def boxes(L):
    """整理前端传来的框"""
    o=[]
    for b in (L or [])[:200]:
        if not isinstance(b,dict):continue
        t=str(b.get('text') or '')[:6000];b=clean({k:v for k,v in b.items() if k!='text'},BOX);b['text']=t;b['id']=''.join(c for c in str(b['id']).lower() if c.isascii() and c.isalnum())[:12] or '0'
        b['p']=int(min(500,max(1,b['p'])));b['w']=min(600.,max(3.,b['w']));b['h']=min(900.,max(2.,b['h']));b['size']=0. if b['size']<=0 else min(60.,max(1.5,b['size']));b['rot']=min(180.,max(-180.,b['rot']))
        if b['align'] not in('left','center','right'):b['align']='left'
        if t.strip():o.append(b)
    return o
PAGE=dict(bg='',page='',ar=0.,paper='',papercolor='#ffffff',rule='',skip=False,rep=False)
AREA=dict(x=0.,y=0.,w=60.,h=60.,size=0.,pitch=0.)
def pages(d):
    """每页自己的设置：{页码: {...}}，没写的跟整份一样"""
    o={}
    for k,v in list((d or {}).items())[:300]:
        try:n=int(k)
        except Exception:continue
        if not(1<=n<=300) or not isinstance(v,dict):continue
        g=clean(v,PAGE);A=[]
        for a in (v.get('areas') or [])[:20]:
            if not isinstance(a,dict):continue
            a=clean(a,AREA);a['w']=min(600.,max(12.,a['w']));a['h']=min(900.,max(6.,a['h']));a['size']=0. if a['size']<=0 else min(20.,max(2.,a['size']));a['pitch']=0. if a['pitch']<=0 else min(40.,max(3.,a['pitch']));A.append(a)
        o[n]=dict(g,areas=A)
    return o
def geom(G):
    """只留影响排版的部分"""
    return {n:{k:g[k] for k in('page','ar','rule','skip','rep','areas')} for n,g in G.items()}
def own(G,n):
    """第 n 页用哪份设置：自己的，或者前面标了“后面都照这页”的"""
    if n in G:return G[n]
    m=max([k for k in G if k<n],default=0)
    while m and not G[m]['rep']:m=max([k for k in G if k<m],default=0)
    return dict(G[m],skip=False) if m else None
def pageP(P,n):
    g=own(P.get('pages') or {},n);o=dict(P,pages={},skip=False,areas=[])
    if g:
        o.update(skip=g['skip'],areas=g['areas'])
        if g['page']:o['page']=g['page'];o['ar']=min(3.,max(.33,g['ar'] or 1.4143))
        if g['page']=='IMG':o['pageno']='none'          # 图片当纸，不再写页码
        if g['rule']:o['rule']=g['rule']
    return o
def pageR(R,G,n):
    g=own(G,n)
    if not g:return R
    o=dict(R)
    if g['bg']:o['bg']=None if g['bg']=='-' else g['bg']
    if g['paper']:
        o['paper']=g['paper'];o['papercolor']=g['papercolor'];h=R['ink'].lstrip('#');dark=len(h)==6 and sum(int(h[i:i+2],16) for i in(0,2,4))<420
        if g['paper']=='black' and dark:o['ink']='#f4f3ee'
        elif g['paper']!='black' and R['paper']=='black' and not dark:o['ink']='#22232b'
    return o
