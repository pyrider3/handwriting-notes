"""在子进程里跑的活：渲染一页、拼导出文件"""
import io,zlib,time,os
import numpy as np,cairo
from PIL import Image,PngImagePlugin
import ink as I,paper
NAME='手写笔记生成器';TAG='Handwriting Generator (computer-generated)'
def _enc(im,fmt,q,dpi=None):
    b=io.BytesIO();kw={'dpi':(dpi,dpi)} if dpi else {}
    if fmt=='png':
        t=PngImagePlugin.PngInfo();t.add_text('Software',TAG);im.save(b,'PNG',pnginfo=t,compress_level=5,**kw)
    else:
        e=Image.Exif();e[0x0131]=TAG;im.save(b,'JPEG',quality=q,subsampling=0 if q>=90 else 2,exif=e,**kw)
    return b.getvalue()
def preview(P,R,q,back,no,width,seed):b=_enc(paper.page(P,R,q,back,no,width,seed),'jpg',88);return b,paper.GEOM
def box(P,b):
    """排好一个框里的字"""
    from layout import box_ink
    i,z,h,w=box_ink(P,b);return I.prepare(i,int(P['seed'])*7+int(b['id'],36)%997),z,h,w
def full(P,R,q,back,no,dpi,seed,fmt):
    """导出一页：返回 (图片数据, 宽, 高, 页宽mm, 页高mm)"""
    from layout import psize
    w,h=psize(P)
    if fmt=='bw':
        k=600/25.4;W,H=int(w*k),int(h*k);m=I.solid(q,W,H,k,R['pen'],seed+no);im=Image.fromarray((m*255).astype(np.uint8)).convert('1');return zlib.compress(im.tobytes(),6),W,H,w,h
    if R['effect']=='photo':
        W=int(w/25.4*dpi/.93);W=min(W,3024)&~1;im=paper.page(P,R,q,back,no,W,seed);return _enc(im,fmt,92),im.width,im.height,*((210.,280.) if h>=w else (280.,210.))
    im=paper.page(P,R,q,back,no,int(round(w/25.4*dpi)),seed);return _enc(im,fmt,93,dpi),im.width,im.height,w,h
def pdf(items,bw=False):
    n=len(items);t=lambda s:b'<'+b'\xfe\xff'.hex().encode()+s.encode('utf-16-be').hex().encode()+b'>'
    ob=[b'<</Type/Catalog/Pages 2 0 R>>',b'<</Type/Pages/Count %d/Kids[%s]>>'%(n,b' '.join(b'%d 0 R'%(4+3*i) for i in range(n))),b'<</Producer'+t(NAME)+b'/Creator'+t(NAME+'（电脑生成）')+b'>>']
    for i,(d,w,h,mw,mh) in enumerate(items):
        x,y=mw*72/25.4,mh*72/25.4;s=b'q %.4f 0 0 %.4f 0 0 cm /I Do Q'%(x,y);a=4+3*i;cs=b'/DeviceGray/BitsPerComponent 1/Filter/FlateDecode' if bw else b'/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode'
        ob+=[b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.4f %.4f]/Resources<</XObject<</I %d 0 R>>>>/Contents %d 0 R>>'%(x,y,a+2,a+1),b'<</Length %d>>stream\n'%len(s)+s+b'\nendstream',b'<</Type/XObject/Subtype/Image/Width %d/Height %d/ColorSpace'%(w,h)+cs+b'/Length %d>>stream\n'%len(d)+d+b'\nendstream']
    f=bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n');off=[]
    for i,x in enumerate(ob):off.append(len(f));f+=b'%d 0 obj'%(i+1)+x+b'\nendobj\n'
    z=len(f);f+=b'xref\n0 %d\n0000000000 65535 f \n'%(len(ob)+1)+b''.join(b'%010d 00000 n \n'%a for a in off)+b'trailer<</Size %d/Root 1 0 R/Info 3 0 R>>\nstartxref\n%d\n%%%%EOF\n'%(len(ob)+1,z);return bytes(f)
def vector(pages):
    """矢量 PDF：每一笔都是平滑轮廓，放多大都不糊。pages: [(排版设置, 画面设置, 笔画)]"""
    from layout import psize
    u=72/25.4;b=io.BytesIO();s=cairo.PDFSurface(b,595,842);s.set_metadata(cairo.PDF_METADATA_CREATOR,NAME+'（电脑生成）');c=cairo.Context(s);BG={};k=8.
    for P,R,q in pages:
        w,h=psize(P);s.set_size(w*u,h*u);pal=paper.palette(R);pc=paper.rgb(R['papercolor']) if R['paper']=='custom' else paper.PAPERS.get(R['paper'],(1,1,1));bg=None
        if paper.upload(R['bg']):                     # 底图也放进去
            bg=BG.get((R['bg'],w,h))
            if not bg:
                a=paper.base(P,dict(R,texture=0),int(w*k),int(h*k),k,1);m=(np.dstack([a[...,::-1],np.ones(a.shape[:2],np.float32)])*255).astype(np.uint8).copy();bg=BG[R['bg'],w,h]=cairo.ImageSurface.create_for_data(m,cairo.FORMAT_RGB24,m.shape[1],m.shape[0]);j=io.BytesIO();Image.fromarray((a*255).astype(np.uint8)).save(j,'JPEG',quality=90);bg.set_mime_data('image/jpeg',j.getvalue())
            c.save();c.scale(u/k,u/k);c.set_source_surface(bg,0,0);c.paint();c.restore()
        elif tuple(pc)!=(1.,1.,1.):c.set_source_rgb(*pc);c.paint()
        c.save();c.scale(u,u)
        if P['rule']!='none' and not bg:
            rc=paper.RULE.get(R['paper'],(.47,.62,.76));c.set_source_rgb(*([.6*v for v in rc] if R['paper']=='black' else [1-.45*(1-v) for v in rc]));pt=P['pitch'];y0=P['mt']
            if P['rule']=='line':
                for i in range(int((h-P['mb']-y0)/pt+1e-6)+1):c.set_line_width(.15);c.move_to(0,y0+i*pt);c.line_to(w,y0+i*pt);c.stroke()
            else:
                g=pt/max(1,round(pt/5.));oy=y0%g;ox=(w%g)/2;c.set_line_width(.12)
                for i in range(int(h/g)+2):
                    if P['rule']=='grid':c.move_to(0,oy+i*g);c.line_to(w,oy+i*g)
                    else:
                        for j in range(int(w/g)+2):c.new_sub_path();c.arc(ox+j*g,oy+i*g,.22,0,6.29)
                if P['rule']=='grid':
                    for j in range(int(w/g)+2):c.move_to(ox+j*g,0);c.line_to(ox+j*g,h)
                    c.stroke()
                else:c.fill()
        c.restore()
        if q:
            by={}
            for i,cc in enumerate(q['col']):by.setdefault(I.tint(pal,cc),[]).append(i)
            for col,ids in by.items():c.set_source_rgb(*col);I._draw(c,q,ids,u,R['pen'],.3)
        c.show_page()
    s.finish();return b.getvalue()
def sample(hand,font,text,w,h):
    """字迹小样：透明底"""
    import hand as H
    H.configure(hand,font,.72,.72,.25,0,0,5.);H.seed(12);H.FAT=.1;H.HURRY=1.04;b=H.txt(text);q=I.prepare(b.s,3);k=min(w/(b.w+1),h/7.2);s=cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h);c=cairo.Context(s);c.translate((w-b.w*k)/2,h*.5+2.1*k);c.set_source_rgb(.11,.14,.19);I._draw(c,q,range(len(q['den'])),k,.36,1.);o=io.BytesIO();s.write_to_png(o);return o.getvalue()
def swatch(kind,k):
    if kind=='desk':return _enc(Image.fromarray((paper.desk(dict(desk=k,deskimg=None),300,300,1)[60:200,40:240]*255).astype(np.uint8)),'jpg',85)
    R=dict(paper=k,papercolor='#ffffff',texture=70,bg=None);P=dict(rule='none');return _enc(Image.fromarray((paper.base(P,R,200,140,5.,3)*255).astype(np.uint8)),'jpg',88)

def blank(f):
    """在底图上找最大的空白处，返回 0~1 的位置；纸上印着等距横线就带上行距"""
    im=Image.open(f).convert('L');W=900;H=max(60,round(im.height*W/im.width));im=im.resize((W,H),Image.BOX);from PIL import ImageFilter
    g=np.asarray(im,np.float32);m=np.asarray(im.filter(ImageFilter.BoxBlur(22)),np.float32)-g>12
    def lines(a):                                     # 横贯纸面的线：位置（像素），是不是等距
        n=a.shape[1];q=np.where(a[:,n//10:-n//10].mean(1)>.55)[0];C=[]
        for y in q:
            if C and y-C[-1][-1]<=3:C[-1].append(y)
            else:C.append([y])
        C=[float(np.mean(x)) for x in C];d=np.diff(C)
        return C,len(C)>=6 and float(np.mean(abs(d-np.median(d))<.13*np.median(d)))>.75
    Y,ry=lines(m);X,rx=lines(m.T);ruled=ry and (len(X)<=2 or rx);pitch=0.;m=m.copy()
    if ruled:
        for y in Y:m[max(0,int(y)-3):int(y)+4]=False
        if rx:
            for x in X:m[:,max(0,int(x)-3):int(x)+4]=False
        pitch=float(np.median(np.diff(Y)))
    z=9;h,w=H//z,W//z;G=m[:h*z,:w*z].reshape(h,z,w,z).mean((1,3))>.03;e=max(2,round(w*.045));G[:e]=G[-e:]=True;G[:,:e]=G[:,-e:]=True
    best=(0,0,0,0,0);ht=np.zeros(w+1,int)
    for y in range(h):
        ht[:w]=np.where(G[y],0,ht[:w]+1);st=[]
        for x in range(w+1):
            a=x
            while st and st[-1][1]>=ht[x]:
                a,t=st.pop();s_=t*(x-a)
                if s_>best[0]:best=(s_,a,y-t+1,x-a,t)
            st.append((a,ht[x]))
    s_,x,y,w_,h_=best
    if s_<.07*w*h or w_<12 or h_<4:return None
    x0,y0,x1,y1=(x+.6)*z,(y+.6)*z,(x+w_-.6)*z,(y+h_-.6)*z
    if ruled:
        q=[v for v in Y if y0-pitch*.6<=v<=y1+pitch*.6]
        if len(q)>=3:y0,y1=q[0],q[-1]
        else:pitch=0.
    return {k:float(v) for k,v in dict(x=x0/W,y=y0/H,w=(x1-x0)/W,h=(y1-y0)/H,pitch=pitch/W).items()}
