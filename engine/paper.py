"""纸张、桌面，以及扫描 / 拍照效果"""
import math,os,functools,numpy as np,cairo
from PIL import Image,ImageFilter,ImageDraw,ImageFont,ImageOps
import ink as I,glyph
from ink import noise,blur
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));UP=HERE+'/data/uploads/'
PAPERS={'white':(1.,1.,1.),'natural':(.972,.968,.952),'cream':(.972,.945,.868),'old':(.918,.858,.728),'kraft':(.776,.640,.474),'blue':(.905,.935,.955),'pink':(.975,.918,.912),'black':(.135,.138,.150)}
RULE={'black':(.42,.44,.48),'kraft':(.45,.33,.22),'old':(.62,.50,.38),'cream':(.60,.66,.62)}
rgb=lambda h:tuple(int(h[i:i+2],16)/255 for i in(1,3,5)) if isinstance(h,str) and len(h)==7 else (.13,.13,.17)
def upload(name):
    p=UP+os.path.basename(name or '');return p if name and os.path.isfile(p) else None
def base(P,Rr,W,H,k,seed,flat=False):
    """空白纸面，含格线。flat=True 时白纸保持纯色（适合打印）"""
    rng=np.random.default_rng(seed);f=upload(Rr['bg'])
    if f:
        im=ImageOps.fit(ImageOps.exif_transpose(Image.open(f)).convert('RGB'),(W,H),Image.LANCZOS);return np.asarray(im,np.float32)/255
    n=Rr['paper'];c=np.array(rgb(Rr['papercolor']) if n=='custom' else PAPERS.get(n,(1,1,1)),np.float32);img=np.ones((H,W,3),np.float32)*c;t=Rr['texture']/100
    if t>0 and not(flat and n=='white'):
        f=.006*noise(H,W,.17*k,rng)+.006*noise(H,W,.6*k,rng)+.010*noise(H,W,9*k,rng)
        if n=='kraft':
            f=f*1.8+.035*noise(H,W,.35*k,rng);g=np.asarray(Image.fromarray(rng.standard_normal((int(H/(.35*k))+2,int(W/(2.2*k))+2),dtype=np.float32)).resize((W,H),Image.BICUBIC));f=f+.03*g-.10*np.clip(noise(H,W,.5*k,rng)-2.1,0,1)
        if n=='old':
            u,v=np.meshgrid(np.linspace(-1,1,W,dtype=np.float32),np.linspace(-1,1,H,dtype=np.float32));e=np.maximum(np.abs(u),np.abs(v));f=f*1.6+.045*noise(H,W,34*k,rng)+.03*noise(H,W,11*k,rng)-.16*np.clip(e-.72+.05*noise(H,W,16*k,rng),0,1)**1.3*2
            img*=1+np.array([0,-.10,-.22],np.float32)*np.clip(e-.70,0,1)[...,None]
        img*=(1+f*t*2.2)[...,None]
    if P['rule'] in('line','grid','dot'):img=rules(img,P,k,RULE.get(n,(.47,.62,.76)))
    return np.clip(img,0,1)
def rules(img,P,k,col):
    H,W=img.shape[:2];s=cairo.ImageSurface(cairo.FORMAT_A8,W,H);c=cairo.Context(s);c.scale(k,k);pt=P['pitch'];y0=P['mt'];w,h=W/k,H/k
    if P['rule']=='line':
        c.set_source_rgba(0,0,0,.62);n=int((h-P['mb']-y0)/pt+1e-6)
        for i in range(n+1):c.set_line_width(max(.14,.6/k)*(1.8 if i in(0,n) else 1));c.move_to(0,y0+i*pt);c.line_to(w,y0+i*pt);c.stroke()
    else:
        g=pt/max(1,round(pt/5.));oy=y0%g;ox=(w%g)/2
        if P['rule']=='grid':
            c.set_source_rgba(0,0,0,.44);c.set_line_width(max(.12,.5/k))
            for i in range(int(h/g)+2):c.move_to(0,oy+i*g);c.line_to(w,oy+i*g)
            for i in range(int(w/g)+2):c.move_to(ox+i*g,0);c.line_to(ox+i*g,h)
            c.stroke()
        else:
            c.set_source_rgba(0,0,0,.75)
            for i in range(int(h/g)+2):
                for j in range(int(w/g)+2):c.arc(ox+j*g,oy+i*g,.22,0,6.29);c.fill()
    s.flush();a=np.ndarray((H,s.get_stride()),np.uint8,s.get_data())[:,:W].astype(np.float32)[...,None]/255;c_=np.array(col,np.float32);return img*(1-a*.8)+c_*a*.8 if col[0]<.5 and img.mean()<.3 else img*(1-a*(1-c_))
def holes(W,H,k,no):
    """活页孔：返回遮罩，1 是纸"""
    m=Image.new('L',(W,H),255);S=2 if W<1500 else 1;m=m.resize((W*S,H*S)) if S>1 else m;d=ImageDraw.Draw(m);K=k*S;x=(6.3 if no%2 else W/k-6.3)*K;n=int((H/k-12)/9.5);y0=(H/k-(n-1)*9.5)/2
    for i in range(n):y=(y0+9.5*i)*K;r=2.8*K;d.ellipse([x-r,y-r,x+r,y+r],fill=0)
    return np.asarray(m.resize((W,H),Image.LANCZOS),np.float32)/255
def stamp(img,text,pos,k,rng):
    H,W=img.shape[:2];n=len(text);z=11.*k if n<=4 else 11*k*4/n**.9;f=ImageFont.truetype(glyph.path('kai') or glyph.path('xl'),max(8,int(z)));w,h=int(z*n*1.06+9*k),int(z*1.62);m=Image.new('L',(w,h),0);d=ImageDraw.Draw(m)
    a=max(1,int(.75*k));d.rounded_rectangle([a,a,w-a,h-a],radius=int(1.8*k),outline=255,width=max(1,int(.8*k)));d.rounded_rectangle([int(2.1*k),int(2.1*k),w-int(2.1*k),h-int(2.1*k)],radius=int(1.1*k),outline=255,width=max(1,int(.3*k)))
    b=d.textbbox((0,0),text,font=f,stroke_width=max(1,int(.18*k)));d.text(((w-b[2]-b[0])/2,(h-b[3]-b[1])/2),text,font=f,fill=255,stroke_width=max(1,int(.18*k)),stroke_fill=255)
    q=np.asarray(m,np.float32)/255*np.clip(1+.30*noise(h,w,.28*k,rng)+.22*noise(h,w,4*k,rng),.25,1);m=Image.fromarray((np.clip(q,0,1)*255).astype(np.uint8)).rotate(rng.uniform(7,15)*(1 if pos!='bl' else -1),expand=True,resample=Image.BICUBIC)
    cx,cy={'br':(.74,.86),'tr':(.76,.11),'c':(.5,.5),'bl':(.27,.86)}.get(pos,(.74,.86));o=Image.new('L',(W,H),0);o.paste(m,(int(cx*W-m.width/2),int(cy*H-m.height/2)));s=np.asarray(o,np.float32)[...,None]/255
    return img*(1-s*.80*(1-np.array([.84,.17,.17],np.float32)))
# ---------- 桌面 ----------
def _wood(w,h,rng,pal,planks):
    y,x=np.mgrid[0:h,0:w].astype(np.float32);u=x/w;v=y/w
    lo=lambda cy,cx:np.asarray(Image.fromarray(rng.standard_normal((max(3,int(h/w*cy)+3),cx+3),dtype=np.float32)).resize((w,h),Image.BICUBIC))
    r=u*7+.55*lo(2,5)+.10*lo(5,14);g=.5+.5*np.sin(6.283*r*2.2);g=g**2.4;f=.55*lo(5,260)+.45*lo(12,520)+.25*lo(3,60);t=.42+.26*(g-.4)+.105*f+.10*lo(2,3)
    pr=lo(60,700);t-=.16*np.clip(pr-1.5,0,1)                               # 棕眼
    if planks:
        n=planks;q=u*n;i=np.floor(q).astype(int);sh=rng.normal(0,.075,n+2).astype(np.float32);t+=sh[i];e=np.abs(q-np.round(q))*w/n;t-=.42*np.exp(-(e/(w*.0016))**2)
    t=np.clip(t,0,1);X=np.linspace(0,1,len(pal));return np.stack([np.interp(t,X,[p[c] for p in pal]) for c in range(3)],-1).astype(np.float32)
@functools.lru_cache(6)
def _desk(kind,w,h,seed):
    rng=np.random.default_rng(seed)
    if kind=='wood':return _wood(w,h,rng,[(.36,.22,.12),(.60,.41,.25),(.76,.57,.38),(.87,.71,.52)],3)
    if kind=='walnut':return _wood(w,h,rng,[(.09,.055,.04),(.22,.135,.09),(.36,.24,.165),(.48,.345,.25)],0)
    if kind=='light':return _wood(w,h,rng,[(.66,.56,.45),(.80,.71,.60),(.88,.81,.71),(.94,.89,.81)],0)
    b={'white':(.875,.870,.855),'dark':(.150,.155,.170),'mat':(.115,.305,.265),'cloth':(.70,.735,.775)}.get(kind,(.5,.5,.5));a=np.ones((h,w,3),np.float32)*np.array(b,np.float32)
    if kind=='white':a*=(1+.010*noise(h,w,w/6,rng)+.006*noise(h,w,2.,rng))[...,None]
    if kind=='dark':a*=(1+.10*noise(h,w,1.6,rng)+.05*noise(h,w,w/5,rng))[...,None]
    if kind=='mat':
        a*=(1+.035*noise(h,w,1.6,rng)+.04*noise(h,w,w/5,rng))[...,None];y,x=np.mgrid[0:h,0:w].astype(np.float32);g=w/17.;ang=.035;X,Y=x+ang*y,y-ang*x
        for s,o in((g,.34),(g/5,.10)):
            l=np.minimum(np.abs((X/s+.5)%1-.5),np.abs((Y/s+.5)%1-.5))*s;m=np.exp(-(l/(w*.0009))**2)[...,None]*o;a=a*(1-m)+m*np.array([.80,.86,.70],np.float32)
    if kind=='cloth':
        y,x=np.mgrid[0:h,0:w].astype(np.float32);p=max(2.6,w/420);a*=(1+.045*np.sin(6.283*x/p)*np.sin(6.283*y/p)+.05*noise(h,w,2.,rng))[...,None];s=w/9.;q=((x+.06*y)/s%1<.5).astype(np.float32)+((y-.06*x)/s%1<.5);a*=(1-.13*q)[...,None]
        f=noise(h,w,w/3.2,rng);a*=(1+.09*np.gradient(blur(f*.2+.5,w/70),axis=1)*w/14)[...,None]
    return np.clip(a,0,1)
def desk(Rr,w,h,seed):
    f=upload(Rr['deskimg']) if Rr['desk']=='custom' else None
    if f:return np.asarray(ImageOps.fit(ImageOps.exif_transpose(Image.open(f)).convert('RGB'),(w,h),Image.LANCZOS),np.float32)/255
    q=1 if w<=1300 else 2;a=_desk(Rr['desk'] if Rr['desk']!='custom' else 'wood',w//q,h//q,seed%3)
    return a if q==1 else np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((w,h),Image.BICUBIC),np.float32)/255
# ---------- 整页 ----------
GEOM=None      # 刚画完的这页，纸的四个角在图里的位置（0~1，左上起顺时针）
def palette(Rr):
    k=rgb(Rr['ink']);D={'blue':(.12,.25,.62),'red':(.78,.14,.16),'pencil':(.42,.42,.44)};g=lambda v:D.get(v) or (rgb(v) if v.startswith('#') else k)
    return {'k':k,'m':g(Rr['mark']),'n':g(Rr['note']),'r':(.80,.13,.15),'b':(.12,.27,.66),'g':(.10,.45,.26)}
def sheet(P,Rr,q,back,W,H,k,seed):
    eff=Rr['effect'];rng=np.random.default_rng(seed+11);a=base(P,Rr,W,H,k,seed,flat=eff=='none')
    if eff!='none' and back is not None and Rr['back']>0:
        kk=min(k,3.2);w,h=int(W*kk/k),int(H*kk/k);b=blur(I.coverage(back,w,h,kk,Rr['pen'],range(len(back['den']))),1.6)[:,::-1];b=np.asarray(Image.fromarray(b).resize((W,H),Image.BILINEAR));a=a*(1-.0028*Rr['back']*b)[...,None]
    a=I.apply(a,q,k,Rr['pen'],palette(Rr),Rr['vary']/100,rng)
    return stamp(a,Rr['stamp'],Rr['stamppos'],k,rng) if Rr['stamp'].strip() else a
def page(P,Rr,q,back,no,width,seed):
    """一页成品：返回 PIL 图。width 是输出宽度（像素）"""
    from layout import psize
    global GEOM
    pw,ph=psize(P);eff=Rr['effect'];sd=int(seed)*97+no;GEOM=[0,0,1,0,1,1,0,1]
    if eff=='photo':return photo(P,Rr,q,back,no,width,sd,pw,ph)
    k=width/pw;W,H=width,int(round(ph*k));a=sheet(P,Rr,q,back,W,H,k,sd);m=holes(W,H,k,no)[...,None] if Rr['holes'] else None
    if eff=='scan':a=scan(a,m,P,Rr,k,no,sd)
    elif m is not None:a=a*m+(1-m)*np.array([.80,.80,.79],np.float32)
    return Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
def scan(a,m,P,Rr,k,no,sd):
    H,W=a.shape[:2];rng=np.random.default_rng(sd+5);c=Rr['clean']/100
    if m is not None:a=a*m+(1-m)*.62
    n=Rr['paper'];pc=np.array(rgb(Rr['papercolor']) if n=='custom' else PAPERS.get(n,(1,1,1)),np.float32) if not upload(Rr['bg']) else np.percentile(a[::9,::9].reshape(-1,3),88,axis=0).astype(np.float32)
    u=(np.arange(W,dtype=np.float32)/W)[None];v=(np.arange(H,dtype=np.float32)/H)[:,None];t=rng.uniform(0,6.28);a=a*(.975+.03*((u-.5)*math.cos(t)+(v-.5)*math.sin(t))+.006*noise(H,W,40*k,rng))[...,None]
    e=u if no%2 else 1-u;a=a*(1-.30*(1-c)*np.exp(-e/.018)-.06*(1-c)*np.exp(-v/.012))[...,None]          # 装订侧的暗边
    a=a/(1-c+c*pc*.945);a=(a-.05*c)/(1-.05*c);a=np.clip(a,0,1)
    d=Rr['dust']/100
    if d>0:
        im=Image.fromarray((a*255).astype(np.uint8));g=ImageDraw.Draw(im)
        for _ in range(rng.poisson(26*d)):
            x,y,r=rng.uniform(0,W),rng.uniform(0,H),rng.uniform(.03,.13)*k;v_=int(rng.uniform(90,200));g.ellipse([x-r,y-r,x+r,y+r],fill=(v_,)*3)
        for _ in range(rng.poisson(2.2*d)):
            x,y=rng.uniform(0,W),rng.uniform(0,H);s=rng.uniform(0,6.28);b=rng.uniform(-.4,.4);p=[(x,y)]
            for _ in range(14):s+=b*.5;x+=math.cos(s)*.45*k;y+=math.sin(s)*.45*k;p.append((x,y))
            g.line(p,fill=(150,)*3,width=max(1,int(.05*k)))
        a=np.asarray(im,np.float32)/255
    g=Rr['skew']/100*1.5*rng.uniform(.45,1)*rng.choice([-1,1]);im=Image.fromarray((a*255+.5).astype(np.uint8))
    if abs(g)>.02:
        global GEOM
        q=math.radians(g);GEOM=[v for x,y in((-1,-1),(1,-1),(1,1),(-1,1)) for v in(.5+(x*W/2*math.cos(q)+y*H/2*math.sin(q))/W,.5+(-x*W/2*math.sin(q)+y*H/2*math.cos(q))/H)]
        f=tuple(int(255*v) for v in (np.clip(pc*(1-c)+c,0,1)*(.80+.20*c)));im=im.rotate(g,Image.BICUBIC,fillcolor=f)
    im=im.filter(ImageFilter.GaussianBlur((.25+.004*Rr['blur'])*max(1,k/7)));a=np.asarray(im,np.float32)/255;s=.0002*Rr['noise']*(1-.7*c)
    return a+s*rng.standard_normal((H,W,1),dtype=np.float32) if s>0 else a
def photo(P,Rr,q,back,no,width,sd,pw,ph):
    OW=width;OH=int(round(OW*(4/3 if ph>=pw else 3/4)));rng=np.random.default_rng(sd+9);ang=Rr['angle']/100;k=OW*.93/pw
    if ph*k>OH*.955:k=OH*.955/ph
    W,H=int(pw*k),int(ph*k);a=sheet(P,Rr,q,back,W,H,k,sd);m=holes(W,H,k,no) if Rr['holes'] else np.ones((H,W),np.float32)
    # 纸角在照片里的位置：歪一点、近大远小
    cx,cy=OW/2+rng.normal(0,.006)*OW*(1+ang),OH/2+rng.normal(0,.004)*OH;f=1-.055*ang;w2,h2=W/2*f,H/2*f;th=rng.normal(0,.5)*.05*ang+rng.choice([-1,1])*.012*ang;pr=(.02+.13*ang)*rng.uniform(.6,1.1)*.5;px=rng.normal(0,.035)*ang
    c=np.array([[-w2*(1-pr),-h2*(1-.25*pr)*(1+px)],[w2*(1-pr),-h2*(1-.25*pr)*(1-px)],[w2*(1+pr*.35),h2*(1+px)],[-w2*(1+pr*.35),h2*(1-px)]]);R=np.array([[math.cos(th),math.sin(th)],[-math.sin(th),math.cos(th)]]);Q=c@R+[cx,cy]
    global GEOM
    GEOM=[float(v) for a_,b_ in Q for v in(a_/OW,b_/OH)]
    S=np.array([[0,0],[W,0],[W,H],[0,H]],float);A=[];B=[]
    for(u,v),(x,y) in zip(Q,S):A+=[[u,v,1,0,0,0,-u*x,-v*x],[0,0,0,u,v,1,-u*y,-v*y]];B+=[x,y]
    h=np.linalg.solve(np.array(A),np.array(B));wv=Rr['wave']/100;p=rng.uniform(0,6.28,5);pad=12
    def back_(u,v):
        z=h[6]*u+h[7]*v+1;x,y=(h[0]*u+h[1]*v+h[2])/z,(h[3]*u+h[4]*v+h[5])/z;X,Y=x/W,y/H
        return x+wv*W*(.0035*math.sin(3.1*Y+p[0]+1.3*X)),y+wv*H*(.0050*math.sin(3.6*X+p[1]+.8*Y)+.0016*math.sin(6*X+p[2]))
    nx,ny=18,24;M=[]
    for i in range(nx):
        for j in range(ny):
            b=(OW*i//nx,OH*j//ny,OW*(i+1)//nx,OH*(j+1)//ny);z=[back_(b[0],b[1]),back_(b[0],b[3]),back_(b[2],b[3]),back_(b[2],b[1])];M.append((b,tuple(v+pad for t in z for v in t)))
    a8=np.pad((np.clip(a,0,1)*255+.5).astype(np.uint8),((pad,pad),(pad,pad),(0,0)),mode='edge');m8=np.pad((m*255).astype(np.uint8),pad)
    pg=np.asarray(Image.fromarray(a8).transform((OW,OH),Image.MESH,M,Image.BICUBIC),np.float32)/255;mk=Image.fromarray(m8).transform((OW,OH),Image.MESH,M,Image.BILINEAR);ma=np.asarray(mk,np.float32)/255
    dk=desk(Rr,OW,OH,sd).astype(np.float32);sh=Rr['shadow']/100;lt=rng.uniform(3.5,4.3);lx,ly=math.cos(lt),math.sin(lt);g=OW/1000
    sm=mk.resize((max(1,OW//6),max(1,OH//6)));o=lambda d,r:np.asarray(Image.fromarray(np.asarray(sm.transform(sm.size,Image.AFFINE,(1,0,lx*d*g/6,0,1,ly*d*g/6)).filter(ImageFilter.GaussianBlur(r*g/6)))).resize((OW,OH),Image.BICUBIC),np.float32)/255
    dk*=(1-(.30+.35*sh)*o(5,3.2)-(.05+.28*sh)*o(16,14))[...,None]
    z=max(1,round(OW/420));h_,w0=OH//z+2,OW//z+2;v,u=np.mgrid[0:h_,0:w0].astype(np.float32);u=u*z/OW-.5;v=v*z/OH-.5       # 光影很平缓：小图算完再放大
    up=lambda a:np.asarray(Image.fromarray(a.astype(np.float32)).resize((OW,OH),Image.BICUBIC,box=(0,0,OW/z,OH/z)))
    w_=up(1+wv*(.030*np.sin(7.2*u+p[1]+1.6*v+.9)+.022*np.sin(9*v+p[3]+2.2*u)+.012*np.sin(15*u+p[4])))
    L=.965+(.07+.16*sh)*(u*lx+v*ly)-(.05+.10*sh)*(u*u+v*v)*1.6+.010*noise(h_,w0,w0/2.5,rng)
    if sh>.15:                                          # 手机和手挡住的影子
        d=(u*math.cos(lt+2.6)+v*math.sin(lt+2.6))+.09*np.sin(3.2*(v*math.cos(lt)-u*math.sin(lt))+p[0]);L=L*(1-.42*(sh-.15)*np.clip((d-.10)/.34,0,1)**1.1)
    L=up(L);m1=ma[...,None];im=dk;im*=1-m1;pg=pg*(w_*ma)[...,None];im+=pg
    t=(Rr['warm']-50)/50;im*=L[...,None];im*=np.array([1+.07*t,1+.008*t,1-.14*t],np.float32);np.clip(im,0,1,out=im);im*=.94+.06*im           # 轻微曲线
    o8=Image.fromarray((im*255+.5).astype(np.uint8)).filter(ImageFilter.GaussianBlur((.10+.013*Rr['blur'])*g+.12))
    if OW>1500:o8=o8.filter(ImageFilter.UnsharpMask(1.6,40,2))
    n=Rr['noise']*.055*min(1.,.55+g*.2)
    if n>0:x=np.asarray(o8,np.float32)+n*rng.standard_normal((OH,OW,1),dtype=np.float32);x+=n*.5*rng.standard_normal((OH,OW,3),dtype=np.float32);o8=Image.fromarray(np.clip(x,0,255).astype(np.uint8))
    return o8
