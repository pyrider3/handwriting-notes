"""上墨：笔画 -> 有粗细、有轻重的墨迹"""
import math,numpy as np,cairo
from PIL import Image,ImageFilter
def noise(h,w,cell,rng):
    cell=max(1.,cell);a=rng.standard_normal((int(h/cell)+3,int(w/cell)+3),dtype=np.float32)
    return np.asarray(Image.fromarray(a).resize((w,h),Image.BICUBIC,box=(.5,.5,.5+w/cell,.5+h/cell)))
def blur(a,r):
    if r<=.15:return a
    return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),np.float32)/255
def prepare(ink,seed):
    """重采样并算好每个点的相对线宽；一页只算一次，和纸张、颜色、粗细无关"""
    rng=np.random.default_rng(seed);n=len(ink)
    if not n:return None
    P=[np.asarray(p,np.float64) for p,_,_ in ink];ln=np.array([len(p) for p in P]);Q=np.vstack(P);st=np.r_[0,np.cumsum(ln)]
    d=np.hypot(*np.diff(Q,axis=0).T);jump=np.zeros(len(d),bool);jump[st[1:-1]-1]=True;d=np.where(jump,1.,d+1e-7);G=np.r_[0,np.cumsum(d)]
    L=G[st[1:]-1]-G[st[:-1]];m=np.maximum(2,np.ceil(L/.22).astype(int)+1);o=np.r_[0,np.cumsum(m)];ix=np.repeat(np.arange(n),m);j=np.arange(o[-1])-o[ix]
    u=j/(m[ix]-1);s=u*L[ix];t=G[st[:-1]][ix]+s;X=np.interp(t,G,Q[:,0]);Y=np.interp(t,G,Q[:,1])
    a=np.maximum(np.arange(len(X))-1,o[ix]);b=np.minimum(np.arange(len(X))+1,o[ix+1]-1);gx,gy=X[b]-X[a],Y[b]-Y[a];h=np.hypot(gx,gy)+1e-9;gx/=h;gy/=h
    f=rng.uniform(0,6.28,6);e=lambda lo,hi:rng.uniform(lo,hi,n)[ix];Li=L[ix]
    v=np.array([w for _,w,_ in ink])[ix]*(1+.045*np.sin(X/19+Y/31+f[0])+.035*np.sin(X/7.3-Y/11+f[1]))*(1+np.clip(rng.standard_normal(n),-2,2)[ix]*.05)*(1+.045*np.sin(s*e(.8,2)+e(0,6)))
    v*=(.955+.10*np.abs(gy))*(1+e(.03,.20)*np.exp(-s/.32));v*=np.where(Li>.9,1-e(.10,.48)*np.exp(-(Li-s)/e(.28,.75)),1.)
    den=np.clip(rng.normal(1.,.07,n)-.14*np.minimum(1,L/9),.6,1.15)       # 写得快的长笔画淡一点
    return dict(X=X,Y=Y,nx=-gy,ny=gx,v=v,o=o,den=den,col=[c for _,_,c in ink])
def _draw(c,q,ids,k,pen,lo):
    r=np.maximum(q['v']*pen*k,lo)/2;X,Y=q['X']*k,q['Y']*k;ax,ay=(X+q['nx']*r).tolist(),(Y+q['ny']*r).tolist();bx,by=(X-q['nx']*r).tolist(),(Y-q['ny']*r).tolist();r2=(2*np.minimum.reduceat(r,q['o'][:-1])*.97).tolist();rl=r.tolist();X=X.tolist();Y=Y.tolist();o=q['o'].tolist()
    mv,lt=c.move_to,c.line_to;c.set_line_cap(1);c.set_line_join(1)
    for i in ids:
        a,b=o[i],o[i+1];mv(ax[a],ay[a])
        for j in range(a+1,b):lt(ax[j],ay[j])
        for j in range(b-1,a-1,-1):lt(bx[j],by[j])
        c.close_path();c.new_sub_path();c.arc(X[a],Y[a],rl[a],0,6.2832);c.new_sub_path();c.arc(X[b-1],Y[b-1],rl[b-1],0,6.2832);c.fill()
        c.set_line_width(r2[i]);mv(X[a],Y[a])
        for j in range(a+1,b):lt(X[j],Y[j])
        c.stroke()
def coverage(q,W,H,k,pen,ids,den=None):
    s=cairo.ImageSurface(cairo.FORMAT_A8,W,H);c=cairo.Context(s);c.set_tolerance(.2 if k>8 else .35)
    if den is None:c.set_source_rgba(0,0,0,1);_draw(c,q,ids,k,pen,.55 if k<8 else 1.1)
    else:                                   # 分三档浓度，够看出差别又快
        for lo,hi,a in((0,.86,.74),(.86,1.0,.87),(1.0,9,1.)):
            g=[i for i in ids if lo<=den[i]<hi]
            if g:c.set_source_rgba(0,0,0,a);_draw(c,q,g,k,pen,.55 if k<8 else 1.1)
    s.flush();return np.ndarray((H,s.get_stride()),np.uint8,s.get_data())[:,:W].astype(np.float32)/255
def apply(img,q,k,pen,pal,vary,rng):
    """在 HxWx3（0~1）的纸面上写字；pal: 标签 -> rgb；vary 0~1 深浅变化"""
    if q is None:return img
    H,W=img.shape[:2];by={};dark=float(img[::17,::17].mean())<.35
    for i,c in enumerate(q['col']):by.setdefault(tint(pal,c),[]).append(i)
    F=None
    if vary>.02:
        F=1+vary*(.20*noise(H,W,5.*k,rng)+.13*noise(H,W,1.7*k,rng))
        if k>8:F=F+vary*.09*noise(H,W,.30*k,rng)
        F=np.clip(F,.45,1.6)
    for col,ids in by.items():
        if vary>.02:
            a=coverage(q,W,H,k,pen,ids[::2],q['den'])+coverage(q,W,H,k,pen,ids[1::2],q['den'])       # 两层相加：交叉处更深
            if k>8:a=blur(np.minimum(a,1),.45)*np.maximum(a,1) if a.max()>1 else blur(a,.45)
            D=a*F*(1+.10*vary)
        else:D=np.minimum(1,coverage(q,W,H,k,pen,ids))
        if dark and sum(col)<=1.65 and max(col)-min(col)>.15:col=tuple(.42+.58*v/max(col) for v in col)      # 深色纸上的彩笔要亮一些才看得见
        if sum(col)>1.65:                     # 浅色笔（白笔）是盖上去的，不是染上去的
            m=np.clip(D,0,1)[...,None]*.95;img=img*(1-m)+np.array(col,np.float32)*m
        else:img=img*np.exp(-D[...,None]*-np.log(np.clip(np.array(col,np.float32),.035,.999)))
    return img
def merge(q,L):
    """把框里的字并到这一页上。L: [(笔画, x, y, 角度, 颜色)]，绕框的左上角转"""
    A=[q] if q else []
    for b,x,y,r,col in L:
        if not b:continue
        c,s=math.cos(math.radians(r)),math.sin(math.radians(r));X,Y,n,m=b['X'],b['Y'],b['nx'],b['ny']
        A.append(dict(b,X=x+X*c-Y*s,Y=y+X*s+Y*c,nx=n*c-m*s,ny=n*s+m*c,col=[col if col and i in('k','m','n') else i for i in b['col']]))
    if len(A)<2:return A[0] if A else None
    C=[c for a in A for c in a['col']]
    f=[A[0]['o']]
    for a in A[1:]:f.append(a['o'][1:]+f[-1][-1])
    return dict({k:np.concatenate([a[k] for a in A]) for k in('X','Y','nx','ny','v','den')},o=np.concatenate(f),col=C)
def tint(pal,c):
    if c in pal:return tuple(pal[c])
    return tuple(int(c[i:i+2],16)/255 for i in(1,3,5)) if c[:1]=='#' and len(c)==7 else tuple(pal['k'])
def solid(q,W,H,k,pen,seed,rough=True):
    """只有黑白两色：给激光打印机，边缘略毛、偶有露白，不会印出网点"""
    a=coverage(q,W,H,k,pen,range(len(q['den'])),q['den']) if q else np.zeros((H,W),np.float32)
    if not rough:return a<.45
    rng=np.random.default_rng(seed);a=blur(a,.5);return ~((a+.085*noise(H,W,1.7,rng)+.06*noise(H,W,24,rng)>.45)&(a>.2))
