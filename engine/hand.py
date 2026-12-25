"""字迹引擎：单字、公式。单位 mm。
外部只需 configure() 设字迹参数，再调用 ch / txt / tex。"""
import math,re
import numpy as np,glyph
from types import SimpleNamespace as NS
G=glyph.glyph
BLK,BLU,RED='k','n','m'          # 墨色标签：正文 / 旁注 / 重点；真正的颜色在上墨时决定
S0=5.0
R=np.random.default_rng(7)
WARN=[]
def seed(n):
    global R;R=np.random.default_rng(n)
def N(s=1.0,m=0.0):return m+s*min(2.,max(-2.,R.normal()))
_RA={'的':'30 8,22 22|14 26,15 78|13 28,41 23,39 75|15 50,38 47|15 76,38 72|62 8,50 38|55 30,86 24,83 60,76 88,66 78|62 46,70 58',
'时':'12 22,13 74|11 24,38 19,37 71|14 47,35 44|14 72,36 69|46 34,90 28|73 8,74 85,62 74|54 48,62 60',
'为':'26 10,34 22|16 36,72 28,68 66,58 90,46 78|46 6,42 42,14 86|50 48,58 60',
'有':'10 26,90 20|48 4,34 42,8 66|36 42,35 92|36 44,73 38,72 90,61 82|38 58,70 55|38 73,70 70',
'是':'30 8,32 42|29 8,70 4,67 40|33 24,65 21|34 42,66 39|10 54,90 48|52 52,52 84|53 67,76 64|34 62,26 80,10 92|24 76,44 88,92 90',
'分':'40 8,28 34,6 52|58 6,70 30,94 46|26 54,72 48,68 74,58 94,46 84|46 52,40 76,16 96',
'过':'16 10,26 22|36 30,90 24|70 6,70 66,58 58|46 42,54 54|8 38,26 34,16 54,24 62,14 80|6 84,24 80,50 90,96 88',
'定':'48 2,53 12|16 16,12 32|16 20,86 16,78 30|30 40,72 36|52 40,52 80|53 58,76 55|34 54,28 74,8 92|26 72,46 86,94 90',
'程':'36 6,12 18|4 34,42 28|24 14,24 92|23 36,4 66|26 40,40 54|54 12,56 36|54 13,84 10,80 34,57 35|50 50,86 45|68 48,68 84|52 67,84 63,48 88,94 84',
'布':'8 28,90 20|46 4,34 42,6 72|28 50,28 80|28 50,78 44,76 78,66 72|52 32,53 96',
'平':'20 14,76 9|30 24,38 38|70 20,58 38|6 54,94 46|50 12,51 96',
'间':'16 6,24 16|12 24,13 92|34 14,86 10,86 88,74 80|36 36,37 70|36 36,64 33,62 70|38 53,61 50|38 71,62 68',
'对':'10 24,44 18,34 52,6 86|14 36,30 60,46 80|52 36,94 30|78 8,79 88,66 78|60 48,68 62'}
_RB={'的':'28 12,16 34,16 72,40 68,42 34,18 36,20 54,40 52|64 12,52 38,84 30,82 62,70 88,62 78|62 50,72 60',
'是':'32 10,30 38,66 36,68 12,34 12,35 24,64 24|10 52,88 50|50 52,48 72,72 68|34 62,20 88,44 84,92 94',
'时':'14 26,16 72,36 70,38 26,16 28,18 48,36 48|48 38,92 34|74 12,74 86,60 76|54 52,62 64',
'有':'12 30,88 26|46 6,30 52,8 74|38 50,34 94|38 50,72 46,70 92,58 84|38 62,66 60|38 76,64 74',
'为':'22 14,32 26|14 42,70 38,66 90,50 82|44 10,36 56,10 92|46 56,56 68',
'过':'34 34,92 32|70 10,70 70,56 62|44 46,54 58|12 14,22 26|8 42,24 42,12 64,22 72,10 90,30 84,96 94',
'不':'10 16,90 14|54 16,34 44,6 62|50 34,50 94|60 44,88 62',
'这':'58 6,66 16|36 26,92 24|78 28,60 56,38 72|44 36,66 56,88 70|10 14,20 26|8 42,24 42,12 64,22 72,10 90,30 84,96 94',
'个':'50 6,30 34,4 54|50 8,70 32,96 48|50 44,50 96',
'了':'20 16,76 14,52 40|52 38,52 88,34 78',
'在':'10 26,90 24|44 6,30 44,6 66|24 52,24 94|44 52,86 50|64 36,64 86|38 90,94 88',
'则':'14 14,14 62|14 16,46 14,44 60|30 28,28 62,8 90|32 66,50 84|64 22,64 66|86 8,86 90,72 80',
'到':'8 16,52 14|32 16,14 42,48 38|40 28,52 44|10 60,50 58|30 44,30 84|6 90,54 82|68 22,68 64|88 8,88 92,74 82',
'间':'18 8,26 18|14 28,14 94|36 16,86 14,86 90,74 82|38 38,38 72,62 70,62 38,40 39,40 54,60 54',
'平':'18 14,80 12|30 26,36 42|72 24,62 42|6 56,94 54|50 14,50 96'}
def _run(r):
    o={}
    for c,t in r.items():
        o[c]=[]
        for p in t.split('|'):
            q=np.array([[float(v)/100 for v in xy.split()] for xy in p.split(',')]);q=glyph.resample(q,.025);q=glyph.smooth(q,1.5) if len(q)>6 else q;q[:,1]-=.86;o[c].append(q)
    return o
_ra,_rb=_run(_RA),_run(_RB)
# main/alt 主副字形；cx 笔画多的字写大一点；tilt 往右上抬；sl 向右斜；b 第二个人的写法习惯
STYLE={
 'kai': dict(name='端正楷体',main='kai',alt='fs',altp=.33,narrow=.93,cx=(.80,.021,11),run=_ra,tilt=.062,sl=.02,gap=.078,b=False,lat='sp'),
 'yuan':dict(name='圆润随手',main='xl',alt='dl',altp=.35,narrow=1.,cx=(.70,.028,12),run=_rb,tilt=.012,sl=.15,gap=.040,b=True,lat='mv'),
 'shou':dict(name='清瘦小字',main='fs',alt='kai',altp=.12,narrow=.80,cx=(.80,.020,11),run=_ra,tilt=.085,sl=.10,gap=.085,b=False,lat='ss'),
 'fang':dict(name='方正大字',main='dl',alt='xl',altp=.25,narrow=1.03,cx=(.74,.025,12),run=_rb,tilt=-.004,sl=-.02,gap=.050,b=True,lat='cm'),
 # ---- 没那么好看的：q 是这个人固定的毛病，同一个字每次都歪成差不多的样子 ----
 'xiao':dict(name='小学生',main='dl',alt=None,altp=0.,narrow=1.04,cx=(.70,.034,14),run={},tilt=-.012,sl=.0,gap=.075,b=True,lat='cm',shm=1.15,jm=1.45,q=dict(fix=.050,comp=.10,straight=.75,over=.030)),
 'wai': dict(name='歪歪扭扭',main='xl',alt='dl',altp=.2,narrow=1.,cx=(.72,.026,12),run={},tilt=.0,sl=.04,gap=.045,b=True,lat='ink',shm=1.3,jm=1.5,q=dict(fix=.078,comp=.12,over=.012)),
 'bian':dict(name='又扁又挤',main='xl',alt=None,altp=0.,narrow=1.10,cx=(.76,.026,12),run={},tilt=.02,sl=.05,gap=-.005,b=True,lat='mv',shm=1.,jm=1.1,q=dict(fix=.036,comp=.05,tall=.80,rnd=1.1)),
 'zuo': dict(name='往左倒',main='kai',alt=None,altp=0.,narrow=.88,cx=(.80,.021,11),run={},tilt=-.045,sl=-.38,gap=.060,b=False,lat='sp',shm=1.1,jm=1.15,q=dict(fix=.045,comp=.07,tall=1.02)),
 'cao': dict(name='赶着写',main='xl',alt=None,altp=0.,narrow=.96,cx=(.70,.022,12),run=_rb,tilt=.05,sl=.24,gap=.000,b=True,lat='ss',shm=1.2,jm=1.3,lkm=.55,q=dict(fix=.050,comp=.08,tall=.88,rnd=2.6,over=-.02)),
 'tou': dict(name='头重脚轻',main='fs',alt=None,altp=0.,narrow=.96,cx=(.78,.022,11),run={},tilt=.03,sl=.03,gap=.055,b=False,lat='ink',shm=1.1,jm=1.2,q=dict(fix=.045,comp=.05,top=.55,updown=.16,drop=.07))}
QD=dict(fix=0.,comp=0.,straight=0.,over=0.,rnd=0.,tall=1.,top=0.,updown=0.,drop=0.)
Y=NS(**STYLE['kai']);Y.q=None;Y.id='kai';Y.SH=Y.J=1.;Y.LK=.3;Y.TR=0.;Y.CG=0.;Y.SL=0.
HURRY=1.15;FAT=.2;SZ=1.;NEAT=False;SLA=.03
def fonts(style,custom=None):
    """这种字迹会用到的字形来源"""
    y=STYLE.get(style) or dict(main='u:'+(custom or ''),alt=None);return [k for k in(y['main'],y['alt']) if k]
def configure(style='kai',custom=None,beauty=.65,neat=.6,link=.3,gap=0.,slant=0.,size=5.):
    global S0,SZ
    if style=='u' and custom:y=dict(STYLE['kai'],main='u:'+custom,alt=None,altp=0.,narrow=1.,cx=(.90,.008,11),run={},tilt=.0,sl=.0,gap=.05)
    else:y=STYLE.get(style,STYLE['kai'])
    Y.q=None;Y.shm=Y.jm=1.;Y.lkm=0.
    for k,v in y.items():setattr(Y,k,v)
    Y.id=style;Y.q=dict(QD,**Y.q) if Y.q else None
    Y.SH=(.22+2.1*(1-beauty)**1.25)*Y.shm+.25*(Y.shm-1);Y.TR=.0085*max(0.,(.40-beauty)/.40);Y.J=(.10+2.15*(1-neat)**1.25)*Y.jm;Y.LK=max(link,Y.lkm+(1-Y.lkm)*link if Y.lkm else link);Y.CG=gap;Y.SL=slant;S0=size;SZ=1.;WARN.clear()
class Box:
    __slots__=('w','h','d','s','kind','hl')
    def __init__(s,w=0,h=0,d=0,st=None,kind='ord'):s.w,s.h,s.d,s.s,s.kind=w,h,d,st or [],kind
    def put(s,b,x,y):
        for p,w,c in b.s:s.s.append((p+np.array([x,y]),w,c))
    def color(s,c):
        s.s=[(p,w,cc or c) for p,w,cc in s.s];return s

def st(pts,w=1.0,c=None):return (np.asarray(pts,float),w,c)
def rs(p,step):return glyph.resample(np.asarray(p,float),step)
# ---------- 单字 ----------
def cplx(n):a,k,m=Y.cx;return a+k*min(n,m)
def wave():
    global SZ
    m=.03+.10*min(1.5,Y.J);SZ=1+float(np.clip(.90*(SZ-1)+N(.012+.013*FAT)*Y.J,-m,m));return SZ*(1+.03*FAT)
def pick(c):
    if NEAT:return deform(c,Y.main,G(Y.main,c)[1])
    if c in Y.run and R.random()<min(.95,1.15*Y.LK+.15*FAT):return [p.copy() for p in Y.run[c]]
    if Y.alt and (R.random()<Y.altp or (Y.main=='xl' and c in '率概随隔链爆球')):return deform(c,Y.alt,G(Y.alt,c)[1])
    return deform(c,Y.main,G(Y.main,c)[1])
def split(S):
    """找出左右或上下两部分：(轴, 是否属于前一部分)"""
    for ax in (0,1):
        lo=np.array([p[:,ax].min() for p in S]);hi=np.array([p[:,ax].max() for p in S]);a0,a1=lo.min(),hi.max()
        for t in np.linspace(a0+.28*(a1-a0),a0+.72*(a1-a0),12):
            L=hi<=t+.015
            if np.all(L|(lo>=t-.015)) and L.any() and (~L).any():return ax,L
    return None,None
def _gaps(S):
    """平行笔画之间的间距表"""
    o={};I=[(i,p.mean(0),np.ptp(p,axis=0),p) for i,p in enumerate(S)]
    for x in (0,1):
        L=[(i,m,p) for i,m,w,p in I if w[x]>1.7*w[1-x] and w[x]>.12]
        for a in range(len(L)):
            for b in range(a+1,len(L)):
                p,q=L[a][2][:,x],L[b][2][:,x];v=min(p.max(),q.max())-max(p.min(),q.min())
                if v>.45*min(np.ptp(p),np.ptp(q)):o[L[a][0],L[b][0]]=L[b][1][1-x]-L[a][1][1-x]
    return o
_dc={}
def deform(c,src,S,k=1.):
    """按这个人的毛病改字形；结果固定，同一个字总是歪成一个样。先歪出几版，挑笔画没糊在一起的"""
    if not Y.q:return S
    key=(Y.id,src,c)
    if key not in _dc:
        if len(_dc)>9000:_dc.clear()
        g0={a:v for a,v in _gaps(S).items() if abs(v)<.30};best=None
        for t in range(6 if g0 and k==1. else 1):
            D=_deform(c,S,k,t);g1=_gaps(D);w=min([g1.get(a,v)/v if abs(v)>.02 else 1. for a,v in g0.items()] or [1.])
            if best is None or w>best[0]:best=(w,D)
            if w>.80*Y.q['tall']:break
        _dc[key]=best[1]
    return [p.copy() for p in _dc[key]]
def _deform(c,S,k,trial):
    q=Y.q;g=np.random.default_rng(ord(c)*7919+sum(map(ord,Y.id))+trial*104729);n=lambda:float(np.clip(g.normal(),-1.8,1.8));o=[]
    for p in S:
        L=glyph.plen(p);p=np.asarray(p,float).copy()
        if q['straight'] and len(p)>2:
            d=p[-1]-p[0];m=math.hypot(*d)
            if m>.55*L and m>1e-3:                       # 本来就差不多直的笔画，写得更死板
                t=np.linspace(0,1,len(p))[:,None];w=q['straight']*min(1,max(0,(m/L-.82)/.12));p=p*(1-w)+(p[0]+d*t)*w
        if q['rnd'] and len(p)>5:p=glyph.smooth(p,q['rnd'],math.hypot(*(p[0]-p[-1]))<.03)
        if q['over'] and L>.12 and len(p)>2:
            for e,(a,b) in ((0,(0,2)),(-1,(-1,-3))):
                v=p[a]-p[b];v/=math.hypot(*v)+1e-9;x=q['over']*(1+.8*n());x=max(x,-.25*L)
                if x>0:p=np.vstack([p[0]+v*x,p]) if e==0 else np.vstack([p,p[-1]+v*x])
                elif len(p)>6:
                    r=glyph.cut(p if e==0 else p[::-1],-x);p=r if e==0 else r[::-1]
        o.append(p)
    ax,M=split(o) if len(o)>1 else (None,None)
    if ax is not None and k==1.:
        for f in (True,False):
            I=[i for i in range(len(o)) if bool(M[i])==f];P=np.vstack([o[i] for i in I]);cc=(P.min(0)+P.max(0))/2;z=1+q['comp']*n();mv=np.array([.35*q['comp']*n(),.45*q['comp']*n()])
            if ax==1:z*=1+(q['updown'] if f else -q['updown'])
            elif not f:mv[1]+=q['drop']
            for i in I:o[i]=(o[i]-cc)*z+cc+mv
    F=q['fix']*(1 if k==1. else .5);K=[(g.uniform(2.5,5)*np.array([math.cos(t),math.sin(t)]),g.uniform(0,6.28),g.uniform(0,6.28),F*.62*n(),F*.62*n()) for t in g.uniform(0,6.28,3)];r=[]
    for p in o:
        c0=p.mean(0);t=F*1.5*n();co,si=math.cos(t),math.sin(t);p=(p-c0)@np.array([[co,si],[-si,co]])*(1+F*1.6*n())+c0+np.array([F*.42*n(),F*.42*n()])*(k==1.)
        for kv,a,b,ax_,ay_ in K:h=p@kv;p=p+np.c_[ax_*np.sin(h+a),ay_*np.sin(h+b)]
        if k==1.:
            y=p[:,1]+.36;p[:,0]=.5+(p[:,0]-.5)*(1-q['top']*y);p[:,1]=y*q['tall']-.36+.10*(1-q['tall'])
        else:p[:,1]*=.5+.5*q['tall']
        r.append(p)
    return r
def shuffle(S):
    """左右/上下部件各自挪动、缩放"""
    for ax in (0,1):
        lo=np.array([p[:,ax].min() for p in S]);hi=np.array([p[:,ax].max() for p in S])
        a0,a1=lo.min(),hi.max();best=None
        for t in np.linspace(a0+.28*(a1-a0),a0+.72*(a1-a0),12):
            L=hi<=t+.015;Q=lo>=t-.015
            if np.all(L|Q) and L.any() and (~L).any():best=L;break
        if best is None:continue
        k=(.34+.30*FAT if Y.b else .5+.65*FAT)*min(1.9,Y.SH);T=[(1+N(.045)*k,np.array([N(.018),N(.030)])*k) for _ in (0,1)]
        cs=[np.mean([p.mean(0) for p,l in zip(S,best) if l==f],axis=0) for f in (True,False)]
        return [(p-cs[0 if l else 1])*T[0 if l else 1][0]+cs[0 if l else 1]+T[0 if l else 1][1] for p,l in zip(S,best)]
    return S
def warp(S,s,cjk,k=None):
    """S: em 坐标笔画 -> mm，带个体差异（整个字一起算）"""
    if not S:return []
    k=((HURRY if cjk else 1.05+.45*FAT) if k is None else k)*min(2.0,Y.SH);J=Y.J
    if cjk:tilt=Y.tilt+.02*FAT*(not Y.b)+N(.018+.012*FAT)*J;sl=Y.sl+Y.SL+N(.022+.02*FAT)*J
    else:tilt=N(.022)*J;sl=SLA+Y.SL+N(.032+.02*FAT)*J
    n=len(S);c=np.array([len(p) for p in S]);o=np.concatenate(([0],np.cumsum(c)));P=np.concatenate(S);x,y=P[:,0],P[:,1];a,b=o[:-1],o[1:]-1;f=1./c
    cx,cy=(x.min()+x.max())/2,(y.min()+y.max())/2;dx,dy=np.diff(x),np.diff(y);h=np.sqrt(dx*dx+dy*dy);h[o[1:-1]-1]=0;g=np.concatenate(([0],np.cumsum(h)));L=g[b]-g[a]
    z=np.clip(R.standard_normal((n,5)),-2,2);mx,my=np.add.reduceat(x,a)*f,np.add.reduceat(y,a)*f;th=z[:,0]*(.030 if cjk else .014)*k;e=1+z[:,1]*(.045*k if cjk else .015);co,si=np.cos(th)*e,np.sin(th)*e
    ex,ey=x[b]-x[a],y[b]-y[a];nn=np.sqrt(ex*ex+ey*ey);w=np.where((c>3)&(L>.15)&(nn>.1),z[:,2]*.013*k*np.minimum(1,L*1.5)/np.maximum(nn,1e-6),0.);v=(.0125 if cjk else .005)*k
    q=lambda u:np.repeat(u,c);mX,mY=q(mx),q(my);u=x-mX;x_=y-mY;t=(np.arange(len(x))-q(a))*q(1./np.maximum(1,c-1));B=np.sin(np.pi*t)*q(w);C,D=q(co),q(si)
    X=u*C-x_*D-B*q(ey)+mX+q(z[:,3]*v);Y_=u*D+x_*C+B*q(ex)+mY+q(z[:,4]*v)
    A=(.0125 if cjk else .010)*k;r=R.random((3,4))*6.2832;m=np.clip(R.standard_normal((3,2)),-2,2)*A
    for i in range(3):
        kv=3+4*r[i,1]/6.2832;p=X*(kv*math.cos(r[i,0]))+Y_*(kv*math.sin(r[i,0]));X=X+m[i,0]*np.sin(p+r[i,2]);Y_=Y_+m[i,1]*np.sin(p+r[i,3])
    if Y.TR:                                                    # 手抖
        l=q(L)*t;r=R.random((n,4));E=Y.TR*np.minimum(1,q(L)*2);X=X+E*np.sin(l*q(9+10*r[:,0])+q(6*r[:,1]));Y_=Y_+E*np.sin(l*q(9+10*r[:,2])+q(6*r[:,3]))
    X=(X-cx)*(1+N(.035)*Y.SH);Y_=(Y_-cy)*(1+N(.035)*Y.SH);O=np.empty((len(X),2));O[:,0]=(X-sl*Y_+cx)*s;O[:,1]=(Y_-tilt*X+cy)*s
    return [O[o[i]:o[i+1]] for i in range(n)]
def dot(x,y,s):
    r=.022*s;a=R.uniform(0,6);return st([[x,y],[x+r*math.cos(a)+r,y+r*math.sin(a)+r]],1.15)
def _el(cx,cy,rx,ry):
    t=np.linspace(-1.9,4.6,30);return np.c_[cx+rx*np.cos(t),cy+ry*np.sin(t)]
CUST={'ε':[([(.34,-.36),(.22,-.43),(.09,-.35),(.23,-.23),(.07,-.12),(.17,.01),(.35,-.07)],1)],'γ':[([(.03,-.34),(.10,-.42),(.17,-.33),(.22,-.10),(.22,.12),(.17,.20),(.14,.10),(.22,-.08),(.38,-.42)],1)],
'ω':[([(.13,-.41),(.05,-.25),(.07,-.04),(.17,-.01),(.25,-.13),(.26,-.27),(.27,-.12),(.35,0),(.46,-.06),(.49,-.25),(.41,-.41)],1)],
'φ':[(_el(.23,-.20,.18,.18),0),([(.31,-.56),(.25,-.2),(.18,.20)],0)],
'Φ':[(_el(.26,-.32,.22,.17),0),([(.27,-.66),(.25,.01)],0),([(.17,-.66),(.37,-.67)],0),([(.15,.01),(.35,0)],0)],
'ψ':[([(.04,-.41),(.08,-.2),(.14,-.05),(.24,-.02),(.36,-.10),(.44,-.41)],1),([(.30,-.58),(.19,.20)],0)],
'Λ':[([(.03,0),(.25,-.63),(.46,0)],0)],'Γ':[([(.42,-.62),(.11,-.63),(.10,0)],0)],'Δ':[([(.26,-.62),(.04,0),(.48,-.01),(.25,-.62)],0)],
'ℱ':[([(.06,-.50),(.12,-.61),(.30,-.58),(.48,-.62),(.60,-.60)],1),([(.38,-.60),(.33,-.35),(.26,-.09),(.15,.01),(.05,-.05),(.09,-.13)],1),([(.20,-.32),(.44,-.35)],0)],
'I':[([(.17,-.61),(.15,0)],0),([(.06,-.61),(.29,-.62)],0),([(.04,0),(.27,-.01)],0)]}
SPA=set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
GRK=set('λμσπθαβρτωδ')
FULL={'！':'!','？':'?','％':'%','＋':'+','＝':'=','－':'-','／':'/','＜':'<','＞':'>','～':'~','“':'“','：':'：','\u3000':' ','‘':'“','’':"'",'–':'-','‐':'-','•':'·','➝':'→','⟶':'→','✓':'√','✔':'√'}
def cjk(c):return '\u3400'<=c<='\u9fff'
def ch(c,s=None):
    """写一个字符"""
    global SLA
    s=S0 if s is None else s;c=FULL.get(c,c)
    if c==' ':return Box(.28*s)
    if cjk(c):
        n=len(G(Y.main,c)[1]);S=pick(c)
        if not S:return Box(.8*s,.86*s,.14*s)
        J=Y.J;plain=NEAT or c in '一二三';S=S if plain else shuffle(S);s=s*wave();z=cplx(n)*(1+N(.028+.025*FAT)*min(1.6,.5*(J+Y.SH)))
        if not NEAT:
            r=(.15+1.6*Y.LK)*(.6+.9*FAT)
            if r>.3:S=[glyph.smooth(p,.3+r*R.random(),math.hypot(*(p[0]-p[-1]))<.03) for p in S]
        S=[(p-(.5,-.36))*(z*Y.narrow,z)-(0,.36) for p in S]
        T=warp(S,s,True,.8 if c in '一二三' else None);x=np.vstack(T)
        x0,x1=x[:,0].min(),x[:,0].max();gap=(Y.gap-.018*FAT*(not Y.b)+Y.CG/2+N(.022+.018*FAT)*J)*s
        T=[t-np.array([x0-gap,-N(.022+.022*FAT)*J*s]) for t in T]
        dw=min(1.02,max(.80,1.02-.013*max(0,n-7)-.16*max(0,1-s/S0)))   # 笔画密、字小时下笔轻
        b=Box(x1-x0+2*gap,.86*s,.14*s,[st(t,dw) for t in T]);ns=[]
        # 牵丝：上一横末端 -> 下一横起笔
        if c not in '二三' and Y.LK>.02:
            lk=min(.95,Y.LK*(.75+.6*FAT));mx=.5+.35*Y.LK
            for i in range(1,len(T)):
                if R.random()>=lk:continue
                p,t=T[i-1],T[i];d=p[-1]-p[0];g=t[0]-p[-1]
                if (abs(d[0])>1.5*abs(d[1]) and g[0]<0 and .05*s<g[1]<.34*s and abs(g[0])<mx*s) or (Y.LK>.6 and math.hypot(*g)<.30*s and g[1]>-.05*s):
                    m=(p[-1]+t[0])/2+np.array([.04*s,-.01*s]);u=np.linspace(0,1,8)[:,None];ns.append(st((1-u)**2*p[-1]+2*u*(1-u)*m+u*u*t[0],.5))
        b.s+=ns;return b
    if c in '，,':
        P=[[.10*s,-.07*s+N(.02)*s],[.0*s+N(.02)*s,.13*s]] if Y.b else [[.07*s,-.06*s+N(.01)*s],[.11*s,-.01*s],[.03*s+N(.01)*s,.13*s]]
        return Box((.42 if c=='，' else .24)*s,.1*s,.2*s,[st(rs(P,.3))])
    if c=='。':
        if Y.b:return Box(.42*s,.1*s,.05*s,[dot(.08*s,-.03*s,s)])
        r=.062*s*(1+N(.12));a0=R.uniform(3.5,5.5);t=np.linspace(0,6.1+N(.25),16);return Box(.44*s,.1*s,.1*s,[st(np.c_[.15*s+r*np.cos(a0-t),-.04*s+r*1.05*np.sin(a0-t)])])
    if c=='、':return Box(.36*s,.1*s,.1*s,[st(rs([[.07*s,-.1*s],[.17*s,.02*s]],.3))])
    if c=='.':return Box(.2*s,.1*s,0,[dot(.07*s,-.03*s,s)])
    if c=='·':return Box(.24*s,.4*s,0,[dot(.10*s,-.27*s,s)],'bin')
    if c=='…':return Box(.55*s,.3*s,0,[dot((.08+.16*i)*s,-.10*s+N(.01)*s,s) for i in range(3)])
    if c=='—':return Box(.92*s,.4*s,0,[ln(0,-.30*s+N(.01)*s,.93*s,-.31*s+N(.01)*s)])
    if c in '：:':return Box((.36 if c=='：' else .22)*s,.4*s,0,[dot(.10*s,-.34*s,s),dot(.095*s,-.05*s,s)])
    if c in '；;':
        b=ch('，',s);b.s.append(dot(.09*s,-.34*s,s));return b
    if c in '（）()':return delim('(' if c in '（(' else ')',.62*s,.16*s,s)
    if c in '[]{}|【】［］':return delim({'【':'[','】':']','［':'[','］':']'}.get(c,c),.64*s,.16*s,s)
    if c in '“”"':
        o=[]
        for i in (0,1):
            x=(.08+.1*i)*s;d=.05*s*(-1 if c=='“' else 1);o.append(st([[x+d*.5,-.74*s],[x-d*.5,-.62*s]]))
        return Box(.3*s,.75*s,0,o)
    if c=="'":return Box(.16*s,.75*s,0,[st([[.10*s,-.74*s],[.06*s,-.62*s]])])
    if c in '《》':
        L=[[.34,-.52],[.10,-.24],[.34,.03]] if c=='《' else [[.06,-.52],[.30,-.24],[.06,.03]];o=[st(rs(np.array(L)*s+[i*.13*s+N(.01)*s,N(.01)*s],.4)) for i in(0,1)];return Box(.55*s,.55*s,.05*s,o)
    if c in '+-−=<>≤≥≠±×→⇒⇔←∈≈≡∼~/':return oper(c,s)
    if c in '∴∵':
        P=[(.10,-.08),(.36,-.08),(.24,-.42)] if c=='∴' else [(.10,-.42),(.36,-.42),(.22,-.08)];return Box(.5*s,.45*s,0,[dot(x*s,y*s,s) for x,y in P],'rel')
    if c=='√':
        q=np.vstack([ln(.04*s,-.24*s,.15*s,-.02*s)[0],ln(.15*s,-.02*s,.48*s,-.62*s)[0][1:]]);return Box(.55*s,.6*s,0,[st(q)])
    if c in '★☆※':
        r=.30*s;a=np.array([-90+144*k for k in range(6)])*np.pi/180+N(.1);p=np.c_[.34*s+r*np.cos(a),-.30*s+r*np.sin(a)];return Box(.68*s,.62*s,0,[st(np.vstack([rs(p[k:k+2],.4)[(1 if k else 0):] for k in range(5)]))])
    if c=='1':
        if Y.b:h=.60*s*(1+N(.05));e=N(.02)*s;return Box(.36*s,h,0,[st(ln(.20*s+e,-h,.13*s+e,N(.02)*s)[0])])
        h=.60*s*(1+N(.04));e=N(.02)*s;p=ln(.17*s+.03*s+e,-h,.17*s-.03*s+e,N(.01)*s)[0]
        if R.random()<.3:p=np.vstack([[[.09*s+e,-h+.12*s]],p])
        return Box(.31*s,h,0,[st(p)])
    if c=='7' and Y.b:
        h=.56*s*(1+N(.04));q=np.vstack([ln(.06*s,-h+.04*s,.40*s,-h)[0],ln(.40*s,-h,.17*s,.02*s)[0][1:]]);return Box(.46*s,h,.02*s,[st(q),ln(.14*s,-h*.5,.36*s,-h*.53)])
    if c=='q' and not Y.b:
        t=np.linspace(-.35,-6.0,22);r=.165*s;p=np.c_[.24*s+r*np.cos(t)*1.05,-.20*s+r*1.12*np.sin(t)]
        x=.24*s+r*1.05;v=np.array([[x+.01*s,-.37*s],[x-.01*s,-.1*s],[x-.03*s,.18*s],[x-.01*s,.235*s],[x+.11*s,.10*s+N(.02)*s]])
        return Box(.52*s,.38*s,.24*s,[st(p),st(glyph.smooth(rs(v,.2),1.2))])
    if c in CUST and not (c=='ε' and not Y.b):
        k=1+N(.03);L=[];SLA=.03
        for pts,sm in CUST[c]:
            q=rs(np.array(pts,float)*s*.96*k,.035*s);q=glyph.smooth(q,2.2) if sm else q;L.append(q/s)
        T=warp(L,s,False,.8);x=np.vstack(T);x0,x1=x[:,0].min(),x[:,0].max();g=.05*s
        return Box(x1-x0+2*g,max(.3*s,-x[:,1].min()),max(0,x[:,1].max()),[st(t-np.array([x0-g,0])) for t in T])
    k=Y.lat
    if c in SPA or c in '!?%&@#':
        if k=='sp' and c in 'PNEBSTVsekmad234567' and R.random()<.28:k='ink'
        if k=='mv':k='ss' if c=='p' or (c in 'hkxme' and R.random()<.25) else 'mv'
    elif c in GRK:k='sp' if k=='sp' and c in 'λμσπθ' else 'xl' if k=='sp' else 'ss' if c=='λ' else 'cm'
    else:k='xl'
    s=s*(wave() if c.isalpha() and k!='xl' else 1);SLA={'mv':0.,'ss':.04 if Y.b else .0,'sp':0.,'ink':0.,'cm':.02}.get(k,.16 if Y.b else 0.)+(.6*Y.sl if Y.q else 0)
    if k!='xl' and not glyph.path(k):k='xl'
    adv,S=G(k,c)
    if Y.q and S:S=deform(c,k,S,.5)
    z={'sp':.90,'ink':1.0,'mv':.98,'ss':.88,'cm':.88}.get(k,.86)
    if c in 'αβδελξρτΩη' and k=='xl' or c in 'ξΩη':z=1.0
    if c.isdigit():z*=.94
    T=warp(S,s*z*(1+N(.022)*Y.J),False)
    if not T:return Box((adv or .5)*s*z)
    x=np.vstack(T);x0,x1=x[:,0].min(),x[:,0].max();y0,y1=x[:,1].min(),x[:,1].max();g=(.045+N(.012)*Y.J+Y.CG*.3)*s
    if c in 'fjgy':g*=.75
    return Box(x1-x0+2*g,max(.3*s,-y0),max(0,y1),[st(t-np.array([x0-g,0])) for t in T])
def ln(x0,y0,x1,y1,w=1.0,k=1.0,c=None):
    """手画直线"""
    L=math.hypot(x1-x0,y1-y0);n=max(4,int(L/1.0));t=np.linspace(0,1,n)
    nx,ny=-(y1-y0)/(L+1e-9),(x1-x0)/(L+1e-9)
    A=min(.35,.012*L+.02)*k
    off=A*(N(.8)*np.sin(np.pi*t)+N(.35)*np.sin(2*np.pi*t+R.uniform(0,6))+N(.15)*np.sin(5*np.pi*t+R.uniform(0,6)))
    return st(np.c_[x0+(x1-x0)*t+nx*off,y0+(y1-y0)*t+ny*off],w,c)
def oper(c,s):
    a,w=(-.25*s,.36*s*(1+N(.11)*Y.J)) if Y.b else (-.27*s,.42*s*(1+N(.07)*Y.J));g=.09*s;x=g
    j=lambda:N(.012)*s
    L=[];kind='rel'
    if c in '+±':
        kind='bin';w*=.92;dy=.03*s if c=='±' else 0
        L=[ln(x,a-dy+j(),x+w,a-dy+j()-.02*s),ln(x+w/2+j(),a-dy-w*.48,x+w/2+j(),a-dy+w*.48)]
        if c=='±':L.append(ln(x,a+w*.62,x+w,a+w*.6))
    elif c in '-−':kind='bin';w*=.85;L=[ln(x,a+j(),x+w,a+j()-.015*s)]
    elif c=='=' and Y.b:L=[ln(x,a-.045*s+j(),x+w*1.05,a-.045*s+j()),ln(x-.02*s+j(),a+.065*s+j(),x+w*.92+j(),a+.075*s+j())]
    elif c=='=':L=[ln(x,a-.055*s+j(),x+w,a-.075*s+j()),ln(x+j(),a+.07*s+j(),x+w+j(),a+.05*s+j())]
    elif c in '≡':L=[ln(x,a+d*s+j(),x+w,a+d*s+j()) for d in(-.11,0,.11)]
    elif c=='≠':L=oper('=',s).s+[ln(x+w*.68,a-.2*s,x+w*.3,a+.2*s)]
    elif c in '<≤':
        dy=.05*s if c=='≤' else 0;L=[st(np.vstack([ln(x+w*.9,a-.17*s-dy,x+j(),a-dy).__getitem__(0),ln(x,a-dy,x+w*.92,a+.15*s-dy)[0]]))]
        if c=='≤':L.append(ln(x+j(),a+.17*s,x+w*.95,a+.16*s))
    elif c in '>≥':
        dy=.05*s if c=='≥' else 0;L=[st(np.vstack([ln(x+j(),a-.17*s-dy,x+w*.9,a-dy)[0],ln(x+w*.9,a-dy,x+j(),a+.15*s-dy)[0]]))]
        if c=='≥':L.append(ln(x+j(),a+.17*s,x+w*.95,a+.16*s))
    elif c=='×':kind='bin';w*=.72;L=[ln(x,a-w/2,x+w,a+w/2),ln(x+w,a-w/2,x+j(),a+w/2)]
    elif c=='/':kind='ord';return Box(.36*s,.7*s,.1*s,[ln(.30*s,-.68*s,.05*s,.1*s)])
    elif c in '→←':
        w=.62*s;h=.11*s;e=x+w
        L=[ln(x,a+j(),e,a+j()),st([[e-h*1.4,a-h*1.1],[e+j(),a],[e-h*1.5,a+h]])]
        if c=='←':L=[(np.c_[2*x+w-p[:,0],p[:,1]],q,r) for p,q,r in L]
    elif c in '⇒⇔':
        w=.62*s;h=.17*s;e=x+w
        L=[ln(x,a-.06*s+j(),e-.05*s,a-.06*s),ln(x,a+.06*s+j(),e-.05*s,a+.06*s),st([[e-h*.9,a-h],[e+j(),a],[e-h,a+h]])]
        if c=='⇔':L.append(st([[x+h*.8,a-h],[x-.04*s,a],[x+h*.8,a+h]]))
    elif c=='∈':
        t=np.linspace(-.42*np.pi,-1.58*np.pi,18);r=.17*s
        L=[st(np.c_[x+.2*s+r*1.25*np.cos(t),a+r*np.sin(t)]),ln(x+.0*s,a+j(),x+.27*s,a+j())];w=.3*s
    elif c in '∼~≈':
        t=np.linspace(0,1,14)
        f=lambda y:st(np.c_[x+w*t,y-.045*s*np.sin(2*np.pi*t)*(1+N(.1))])
        L=[f(a)] if c!='≈' else [f(a-.06*s),f(a+.07*s)]
    return Box(w+2*g,.45*s,0,L,kind)
def delim(c,h,d,s):
    """可伸缩括号，h 上 d 下"""
    H=h+d;j=lambda k=.02:N(k)*min(s,H*.3)
    y0,y1=-h+j(),d+j()
    if c in '()':
        b=min(.17*s+.035*H,.30*s);t=np.linspace(0,1,16);x=.05*s+b*(1-np.sin(np.pi*t)**.8)
        if c==')':x=b+.10*s-x
        return Box(b+.12*s,h,d,[st(np.c_[x+N(.01)*s,y0+(y1-y0)*t])],'open' if c=='(' else 'close')
    if c in '[]':
        b=.15*s;p=[[.06*s+b,y0],[.06*s+j(),y0+j()],[.06*s+j(),y1],[.06*s+b,y1+j()]]
        p=np.array(p,float)
        if c==']':p[:,0]=b+.12*s-p[:,0]
        q=np.vstack([rs(p[:2],.5),rs(p[1:3],.8)[1:],rs(p[2:],.5)[1:]])
        return Box(b+.12*s,h,d,[st(q)],'open' if c=='[' else 'close')
    if c in '{}':
        b=min(.13*s+.02*H,.24*s);m=(y0+y1)/2
        k=[(2*b,y0),(1.25*b,y0+.05*H),(b,y0+.16*H),(1.02*b,m-.13*H),(.8*b,m-.04*H),(.05*b,m+j()),(.8*b,m+.04*H),(1.02*b,m+.13*H),(b,y1-.16*H),(1.25*b,y1-.05*H),(2*b,y1)]
        p=glyph.smooth(rs(np.array(k),H/34),1.1)
        if c=='}':p[:,0]=2*b-p[:,0]
        p=p+np.array([.05*s,0]);return Box(2*b+.1*s,h,d,[st(p)],'open' if c=='{' else 'close')
    if c=='|':return Box(.16*s,h,d,[ln(.08*s+j(),y0,.08*s+j(),y1)])
    if c=='‖':return Box(.24*s,h,d,[ln(.07*s,y0,.07*s,y1),ln(.17*s,y0,.17*s,y1)])
    return Box(0,h,d)
def hb(L):
    b=Box()
    for x in L:
        b.put(x,b.w,0);b.w+=x.w;b.h=max(b.h,x.h);b.d=max(b.d,x.d)
    return b
def txt(t,s=None):return hb([ch(c,s) for c in t])
# ---------- 公式 ----------
SYM={'Theta':'Θ','Sigma':'Σ','Psi':'Ψ','Xi':'Ξ','zeta':'ζ','kappa':'κ','iota':'ι','chi':'χ','upsilon':'υ','vartheta':'θ','leq':'≤','geq':'≥','neq':'≠','rightarrow':'→','leftarrow':'←','longrightarrow':'→','implies':'⇒','iff':'⇔','Leftarrow':'←','because':'∵','therefore':'∴','triangle':'△','angle':'∠','perp':'⊥','parallel':'∥','propto':'∝','nabla':'∇','circ':'°','degree':'°','div':'÷','uparrow':'↑','downarrow':'↓','land':'∧','lor':'∨','neg':'¬','supset':'⊃','subseteq':'⊆','ast':'*','star':'☆','prime':"'",'square':'□','oplus':'⊕','otimes':'⊗','lbrace':'{','rbrace':'}','langle':'<','rangle':'>','colon':':','alpha':'α','beta':'β','gamma':'γ','delta':'δ','epsilon':'ε','varepsilon':'ε','theta':'θ','lambda':'λ','mu':'μ','nu':'ν','xi':'ξ','pi':'π','rho':'ρ','sigma':'σ','tau':'τ','phi':'φ','varphi':'φ','psi':'ψ','omega':'ω','eta':'η','Gamma':'Γ','Delta':'Δ','Phi':'Φ','Lambda':'Λ','Omega':'Ω','Pi':'Π',
'le':'≤','ge':'≥','ne':'≠','to':'→','Rightarrow':'⇒','Leftrightarrow':'⇔','leftrightarrow':'⇔','in':'∈','infty':'∞','cdot':'·','times':'×','pm':'±','approx':'≈','sim':'∼','equiv':'≡','partial':'∂','cup':'∪','cap':'∩','forall':'∀','exists':'∃','emptyset':'∅','subset':'⊂','gets':'←'}
FN={'tan','cot','sec','csc','arcsin','arccos','arctan','sinh','cosh','tanh','det','dim','ker','rank','sgn','arg','deg','Pr','lg','mod','argmin','argmax','tr','lim','max','min','sup','inf','log','ln','exp','Var','Cov','sin','cos','lcm','gcd'}
def tok(s):return re.findall(r'\\[a-zA-Z]+|\\.|\s+|.',s)
class TeX:
    def __init__(s,src,z,disp):s.t=tok(src);s.i=0;s.z=z;s.disp=disp
    def pk(s):return s.t[s.i] if s.i<len(s.t) else None
    def nx(s):
        c=s.pk();s.i+=1;return c
    def ws(s):
        while s.pk() is not None and s.pk().isspace():s.i+=1
    def peek(s):s.ws();return s.pk()
    def raw(s):
        s.ws()
        if s.pk()!='{':return s.nx() or ''
        s.nx();k=1;o=''
        while True:
            c=s.nx()
            if c is None:raise ValueError('少了一个 }')
            if c=='{':k+=1
            if c=='}':
                k-=1
                if k==0:return o
            o+=c
    def arg(s,z):
        s.ws()
        if s.pk()=='{':src=s.raw()
        else:src=s.nx()
        return tex(src,z,False)
    def atoms(s,stop=()):
        out=[]
        while True:
            s.ws()
            c=s.pk()
            if c is None or c in stop:return out
            a=s.atom()
            if a is not None:out.append(a)
    def atom(s):
        z=s.z;c=s.nx();lim=False
        if c=='{':
            s.i-=1;b=hbm(TeX(s.raw(),z,s.disp).atoms(),z)
        elif c[0]=='\\' and len(c)>1:
            n=c[1:]
            if n in SYM:
                b=ch(SYM[n],z) if SYM[n]!='⊂' else subset(z)
                if n=='in':b.kind='rel'
                if n in('cup','cap'):b.kind='bin'
            elif n in FN:b=txt(n,z*.95);b.kind='fn';lim=n in('lim','max','min','sup','inf')
            elif n in('sum','prod'):b=bigop(n,z*(1.0 if s.disp else .86));lim=s.disp or not Y.b
            elif n in('int','oint'):b=bigop('int',z*(1 if s.disp else .85))
            elif n in('frac','dfrac','tfrac','cfrac'):
                q=z*(.92 if s.disp and z>S0*.9 else .74 if z>S0*.8 else .8);b=frac(s.arg(q),s.arg(q),z)
            elif n=='binom':
                q=z*.72;a,bb=s.arg(q),s.arg(q);w=max(a.w,bb.w);m=Box(w)
                m.put(a,(w-a.w)/2,-.36*z-a.d);m.put(bb,(w-bb.w)/2,bb.h-.16*z);m.h=.36*z+a.d+a.h;m.d=bb.h-.16*z+bb.d;b=wrap('(',m,')',z)
            elif n=='sqrt':b=root(s.arg(z),z)
            elif n in('bar','hat','tilde','overline','dot','vec','widehat','widetilde','ddot'):n={'widehat':'hat','widetilde':'tilde'}.get(n,n);b=acc(n,s.arg(z),z)
            elif n=='text':b=txt(s.raw(),z*(.98 if z>S0*.8 else 1.12))
            elif n in('mathcal','cal'):
                q=s.raw();b=ch('ℱ',z) if q=='F' else txt(q,z)
            elif n=='begin':b=s.env(s.raw())
            elif n=='left':
                s.ws();l=s.nx();l=l[1:] if l[0]=='\\' else l
                a=TeX('',z,s.disp);a.t=s.t;a.i=s.i;L=a.atoms(('\\right',));s.i=a.i+1;s.ws();r=s.nx();r=r[1:] if r[0]=='\\' else r
                b=wrap(l,hbm(L,z),r,z)
            elif n in('red','blue'):b=hbm(TeX(s.raw(),z,s.disp).atoms(),z).color(RED if n=='red' else BLU)
            elif n=='boxed':
                b=frame(hbm(TeX(s.raw(),z,s.disp).atoms(),z),z)
            elif n in('overset','xrightarrow'):
                a=s.arg(z*.66)
                if n=='xrightarrow':
                    w=a.w+.5*z;q=oper('→',z);b=Box(w+.2*z,.4*z,0,[ln(.1*z,-.27*z,.1*z+w,-.27*z),st([[w-.05*z,-.39*z],[.1*z+w,-.27*z],[w-.05*z,-.16*z]])],'rel')
                else:
                    b=s.arg(z);b.kind='rel'
                w=max(a.w,b.w);m=Box(w,0,b.d,None,'rel');m.put(b,(w-b.w)/2,0);y=-min(b.h,.40*z)-.08*z-a.d;m.put(a,(w-a.w)/2,y);m.h=-y+a.h;b=m
            elif n in('quad','qquad'):return Box(z*(1. if n=='quad' else 1.8),kind='sp')
            elif n=='!':return None
            elif n in(',',';',' ',':'):return Box(z*(.16 if n==',' else .3),kind='sp')
            elif n in('ldots','cdots','dots'):
                y=-.03*z if n!='cdots' else -.27*z;b=Box(.62*z,.3*z,0,[dot((.1+.17*i)*z,y+N(.01)*z,z) for i in range(3)])
            elif n=='vdots':b=Box(.3*z,.6*z,.05*z,[dot(.12*z,-.5*z+.2*z*i,z) for i in range(3)])
            elif n=='mid':b=delim('|',.62*z,.14*z,z);b.kind='rel1'
            elif n in('{','}'):b=ch(n,z)
            elif n in('%','&','#','$','_'):b=ch(n,z)
            elif n=='|':b=delim('‖',.62*z,.14*z,z)
            elif n in('operatorname','mathrm','mathbf','mathbb','mathit','textbf','mathsf','boldsymbol','bm','rm'):b=txt(s.raw(),z*.97) if s.peek()=='{' else Box()
            elif n in('displaystyle','limits','nolimits','textstyle','big','Big','bigg','Bigg','bigl','bigr','Bigl','Bigr'):return None
            else:
                if n not in WARN:WARN.append(n)
                b=txt(n,z*.9)
        elif c=="'":return prime(z)
        elif c in '∑∏∫':b=bigop({'∑':'sum','∏':'prod','∫':'int'}[c],z*(1. if s.disp else .86));lim=c!='∫' and (s.disp or not Y.b)
        elif c=='-':b=ch('-',z)
        elif c in '^_':s.i-=1;b=Box(0,.4*z,0)
        else:
            b=ch(c,z)
            if c==',':b.kind='punct'
        # 上下标
        sub=sup=None;pr=0
        while True:
            s.ws();c=s.pk()
            if c=="'":s.nx();pr+=1
            elif c in('^','_'):
                s.nx();q=max(z*.60,S0*.44);a=s.arg(q)
                if c=='^':sup=a
                else:sub=a
            else:break
        for _ in range(pr):
            p=prime(z);k=b.kind;b=hb([b,p]);b.kind=k
        if sub or sup:
            k=b.kind
            if lim:
                w=max(x.w for x in(b,sub,sup) if x);m=Box(w,b.h,b.d);m.put(b,(w-b.w)/2,0)
                if sup:y=-b.h-.08*z-sup.d;m.put(sup,(w-sup.w)/2+N(.03)*z,y);m.h=-y+sup.h
                if sub:y=b.d+.10*z+sub.h;m.put(sub,(w-sub.w)/2+N(.03)*z,y);m.d=y+sub.d
                b=m
            else:
                m=Box(b.w,b.h,b.d);m.put(b,0,0);dx=-.03*z
                if sup:
                    y=-max(b.h-.34*sup.h,.42*z)+N(.015)*z-sup.d*.5
                    e=.06*z if k=='int' else (.085*z if Y.b else .03*z);m.put(sup,b.w+dx+e,y);m.h=max(m.h,-y+sup.h)
                if sub:
                    y=(b.d if b.d>.5*z else min(b.d,.03*z))+.02*z+sub.h*(.55 if k!='int' else .2)+N(.015)*z;m.put(sub,b.w+dx-(.12*z if k=='int' else 0),y);m.d=max(m.d,y+sub.d)
                m.w=b.w+dx+max((sub.w if sub else 0),(sup.w+e if sup else 0))+.03*z;b=m
            b.kind=k if k!='punct' else 'ord'
        return b
    def env(s,n):
        z=s.z;rows=[[]];cur=TeX('',z,False);cell=''
        k=0
        while True:
            c=s.nx()
            if c is None:raise ValueError('\\begin 没有对应的 \\end')
            if c=='\\end' and k==0:
                s.raw();rows[-1].append(cell);break
            if c=='\\begin':k+=1
            if c=='\\end':k-=1
            if c=='&' and k==0:rows[-1].append(cell);cell='';continue
            if c=='\\\\' and k==0:rows[-1].append(cell);rows.append([]);cell='';continue
            cell+=c
        q=z*(.86 if n in('pmatrix','vmatrix','bmatrix','matrix') else .95)
        B=[[tex(c,q,n=='aligned') for c in r] for r in rows if any(x.strip() for x in r)]
        nc=max(map(len,B));W=[max(r[j].w if j<len(r) else 0 for r in B) for j in range(nc)]
        gx=.42*z if n!='aligned' else 0;gy=.30*z if n in('pmatrix','vmatrix','bmatrix','matrix') else .34*z
        m=Box();y=0;Hs=[(max(b.h for b in r),max(b.d for b in r)) for r in B];tot=sum(h+d for h,d in Hs)+gy*(len(B)-1)
        y=-tot/2-.27*z;m.h=-y;m.d=tot+y
        for r,(h,d) in zip(B,Hs):
            x=0
            for j,b in enumerate(r):
                o=(W[j]-b.w)/2 if n in('pmatrix','vmatrix','bmatrix','matrix') else (W[j]-b.w if n=='aligned' and j==0 else 0)
                m.put(b,x+o+N(.03)*z,y+h+N(.02)*z);x+=W[j]+gx
            y+=h+d+gy
        m.w=sum(W)+gx*(nc-1)
        if n=='pmatrix':return wrap('(',m,')',z,0)
        if n=='bmatrix':return wrap('[',m,']',z,0)
        if n=='vmatrix':return wrap('|',m,'|',z,0)
        if n=='cases':return wrap('{',m,'',z,0)
        return m
def subset(z):
    t=np.linspace(-.5*np.pi,-1.5*np.pi,14);r=.15*z
    p=np.c_[.25*z+r*np.cos(t),-.27*z+r*np.sin(t)];p=np.vstack([[.47*z,p[0][1]],p,[.47*z,p[-1][1]]])
    return Box(.56*z,.45*z,0,[st(p)],'rel')
def prime(z):return Box(.13*z,.72*z,0,[st([[.09*z,-.74*z],[.04*z,-.56*z]])])
def hbm(L,z):
    """按类别加间距"""
    b=Box();pv=None
    for i,x in enumerate(L):
        g=0;k=x.kind
        if k=='bin' and (pv is None or pv in('rel','bin','open','punct','sp')):k='ord'
        if k=='rel':g=.10*z
        if pv=='rel':g=.10*z
        if k=='bin' or pv=='bin':g=.045*z
        if pv=='punct':g=.10*z
        if pv=='fn' and k!='open':g=.10*z
        if k=='fn' and pv not in(None,'open'):g=.08*z
        if pv is None:g=0
        g+=N(.010)*z
        b.put(x,b.w+g,0);b.w+=x.w+g;b.h=max(b.h,x.h);b.d=max(b.d,x.d);pv=k
    b.w=max(b.w,0);return b
def tex(src,z=None,disp=True):
    z=S0 if z is None else z;return hbm(TeX(src,z,disp).atoms(),z)
def wrap(l,m,r,z,pad=0):
    h=max(.62*z,m.h+.05*z);d=max(.16*z,m.d+.05*z)
    L=[]
    if l and l!='.':L.append(delim(l,h,d,z))
    m.kind='ord';L.append(m)
    if r and r!='.':L.append(delim(r,h,d,z))
    b=hb(L);return b
def frac(a,b,z):
    w=max(a.w,b.w)+.16*z;m=Box(w+.14*z);ax=-.27*z;g=.12*z
    y=ax-g-a.d;m.put(a,.07*z+(w-a.w)/2+N(.03)*z,y);m.h=-y+a.h
    y=ax+g+b.h;m.put(b,.07*z+(w-b.w)/2+N(.03)*z,y);m.d=y+b.d
    m.s.append(ln(.05*z+N(.02)*z,ax+.02*z,.09*z+w+N(.03)*z,ax-.012*w+N(.01)*z));return m
def root(a,z):
    h=a.h+.12*z;d=a.d+.02*z;x=.34*z;m=Box(x+a.w+.1*z,h+.06*z,d)
    p=[[.03*z,-.2*z],[.10*z,-.27*z],[.20*z,d],[x-.02*z,-h],[x+a.w+.08*z,-h-.02*a.w]]
    m.put(a,x+.02*z,0);q=[rs([p[i],p[i+1]],.5) for i in range(4)];m.s.append(st(np.vstack([q[0]]+[t[1:] for t in q[1:]])));return m
def acc(n,a,z):
    m=Box(a.w,a.h+.16*z,a.d,None,a.kind);m.put(a,0,0);y=-a.h-.07*z;c=a.w/2+.04*z;w=min(a.w*.8,.3*z) if n!='overline' else a.w*.95
    if n in('bar','overline'):m.s.append(ln(c-w/2,y,c+w/2,y-.02*z))
    elif n=='hat':m.s.append(st([[c-w/2,y+.03*z],[c,y-.10*z],[c+w/2,y+.02*z]]))
    elif n=='tilde':t=np.linspace(0,1,12);m.s.append(st(np.c_[c-w/2+w*t,y-.04*z*np.sin(2*np.pi*t)]))
    elif n=='vec':m.s+=[ln(c-w/2,y,c+w/2,y),st([[c+w/2-.08*z,y-.06*z],[c+w/2,y],[c+w/2-.08*z,y+.06*z]])]
    elif n=='ddot':m.s+=[dot(c-.08*z,y,z),dot(c+.06*z,y,z)]
    else:m.s.append(dot(c,y,z))
    return m
def bigop(n,z):
    if n=='int':
        H=1.35*z;t=np.linspace(0,1,24);y=-.27*z-H/2+H*t
        x=.26*z-.17*z*(t-.5)*1.3+np.where(t<.16,.11*z*np.sin((.16-t)/.16*1.7),0)-np.where(t>.84,.11*z*np.sin((t-.84)/.16*1.7),0)
        yy=y+np.where(t<.16,.10*z*((.16-t)/.16)**2*1.2,0)-np.where(t>.84,.10*z*((t-.84)/.16)**2*1.2,0)
        return Box(.52*z,-yy.min(),yy.max(),[st(np.c_[x+N(.01)*z,yy])],'int')
    if n=='sum':
        w,h=.68*z,.86*z;y0=-.27*z-h/2;j=lambda:N(.02)*z
        p=np.array([[.08*z+w+j(),y0+.04*z+j()],[.10*z+j(),y0+j()],[.08*z+w*.58+j(),-.27*z+j()],[.07*z+j(),y0+h+j()],[.10*z+w+j(),y0+h-.03*z+j()]])
        q=np.vstack([rs(p[i:i+2],.4)[(1 if i else 0):] for i in range(4)]);q=glyph.smooth(q,1.7) if Y.b else q;return Box(w+.18*z,-y0,y0+h,[st(q)],'op')
    w,h=.62*z,.8*z;y0=-.27*z-h/2
    return Box(w+.2*z,-y0,y0+h,[ln(.04*z,y0,.16*z+w,y0-.02*z),ln(.2*z,y0,.17*z,y0+h),ln(w,y0,w+.03*z,y0+h)],'op')
def circle(b,z,c=RED):
    """随手圈一圈"""
    p=.42*z;m=Box(b.w+2*p,b.h+.30*z,b.d+.30*z,None,'ord');m.put(b,p,0);cx=m.w/2;cy=(b.d-b.h)/2;rx=m.w/2+.05*z;ry=(b.h+b.d)/2+.34*z
    t0=R.uniform(-2.6,-1.6);t=np.linspace(0,6.28+R.uniform(.15,.55),90);g=np.linspace(-.05,.05,90)*R.choice([-1,1])
    sg=lambda v:np.sign(v)*np.abs(v)**.62
    q=np.c_[cx+rx*(1+g)*sg(np.cos(t0+t)),cy+ry*(1+g*1.6+.03*np.sin(2*t+1))*sg(np.sin(t0+t))];m.s.append(st(glyph.smooth(q,2.2),1,c));return m
def frame(b,z,c=RED,pad=.20):
    if Y.b:return circle(b,z,c)
    p=pad*z;m=Box(b.w+2*p+.1*z,b.h+p,b.d+p,None,'ord');m.put(b,p+.05*z,0)
    m.s+=rectst(.03*z,-b.h-p,b.w+2*p+.07*z,b.d+p,c);return m
def rectst(x0,y0,x1,y1,c):
    j=lambda:N(.22);A=ln(x0+j(),y0+j(),x1+j(),y0+j(),1,1.2,c);x=A[0]
    a=[x0+j()*.6,y0+j()];
    return [st(np.vstack([ln(x0+N(.1),y0+N(.2),x0+j()*.5,y1,1)[0],ln(x0,y1,x1+j(),y1+j()*.5,1)[0][1:]]),1,c),
            st(np.vstack([ln(x0-.2+N(.2),y0+N(.15),x1,y0+j()*.6,1)[0],ln(x1,y0,x1+j()*.5,y1+N(.35),1)[0][1:]]),1,c)]
