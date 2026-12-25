"""排版：文字内容 -> 每页的笔画。单位 mm。

内容写法（一行一段）：
  # 大标题        ## 小标题        ---  分隔线        ===  换页
  $行内公式$      $$独立公式$$     $$公式$$ 框 // 旁注
  ==下划线==      ~=波浪线=~       **描粗**   ~~写错划掉~~   ^^漏字补写^^   {红|换颜色}
  ★ / !! / △ 开头：页边标记       | 表 | 格 |     > 斜着写的旁注     [图:名字]
行首空格是缩进（两个空格约一个字）。"""
import math,re,json,os
import numpy as np,glyph,hand as H
from hand import Box,N,ln,rs,tok,tex,txt,ch,hb
SIZES={'A4':(210.,297.),'B5':(176.,250.),'A5':(148.,210.),'16K':(195.,270.)}
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from params import pageP
def psize(P):
    """纸的大小 mm；IMG 是跟着底图的比例走"""
    if P.get('wh'):return P['wh']
    if P['page']=='IMG':
        r=min(3.,max(.33,float(P.get('ar') or 1.414)));return (210.,210.*r) if r>=1 else (297.,297.*r)
    return SIZES.get(P['page'],SIZES['A4'])
NOSTART=set('，。、；：！？）”》】’…,.;:!?)%');NOEND=set('（([{“《【‘')
CHAL='r红b蓝g绿k黑';COLS={'红':'r','蓝':'b','绿':'g','黑':'k'}
class Atom:
    __slots__=('b','sty','brk','sp','zero')
    def __init__(s,b,sty,brk=True,sp=False,zero=False):s.b,s.sty,s.brk,s.sp,s.zero=b,sty,brk,sp,zero
def split_top(src):
    """长公式允许在顶层关系符处断行"""
    out=[];k=0;cur=''
    for c in tok(src):
        if c in('{','\\left','\\begin'):k+=1
        if c in('}','\\right','\\end'):k-=1
        if k==0 and c in('=','\\le','\\leq','\\ge','\\geq','\\Rightarrow','\\Leftrightarrow','\\to','\\approx','\\sim') and cur.strip() and len(cur)>3:out.append(cur);cur=''
        cur+=c+(' ' if c[0]=='\\' and len(c)>1 and c[1].isalpha() else '')
        if k==0 and c==',' and len(cur)>10:out.append(cur);cur=''
    if cur.strip():out.append(cur)
    return out
MARK=[('==','==','u'),('~=','=~','w'),('**','**','B'),('~~','~~','x'),('^^','^^','^')]
class Doc:
    def __init__(s,P,text):
        s.P=P;s.multi=bool(P.get('pages'));s.marks=bool(re.search(r'(?m)^\s*(★|☆|!!|△|※)',text));s.warn=[];s.lines=text.replace('\r','').split('\n');s.S=float(P['size']);s.u=s.S/5
        s.W,s.Ht=psize(P);s.al=P.get('align','left');s.rule=P['rule'] in('line','grid','dot');s.pitch=float(P['pitch'])
        s.ml,s.mr,s.mt,s.mb=(float(P[k]) for k in('ml','mr','mt','mb'));s.neat=P['neat']/100;s.tir=P['tired']/100
        s.y0=s.mt+(0 if s.rule else s.S*.86);s.NL=(s.Ht-s.mb-s.y0)/s.pitch
        s.done=[];s.c0=1;s.l0=0.;s.mist=P['mistake']/100;s.cjk=[c for c in text if '\u4e00'<=c<='\u9fff'] or ['的']
        fz=P.get('font');H.configure(P['hand'],fz,P['beauty']/100,s.neat,P['link']/100,P['gap']/100,P['slant']/100,s.S);s.J=H.Y.J;s.start(1)
    # ---------- 页 ----------
    def region(s,i):
        """换到这一页的第 i 个写字区"""
        s.reg=i;a=s.PP['areas'][i];p0=float(s.PP['pitch'])*(a['size'] or s.PP['size'])/s.PP['size'];s.S=a['size'] or float(s.PP['size']);s.u=s.S/5
        rl=s.PP['rule'] in('line','grid','dot');s.rule=rl or a['pitch']>0;s.pitch=a['pitch'] or (float(s.PP['pitch']) if rl else p0)
        s.ml=a['x'];s.mr=s.W-a['x']-a['w'];y=a['y'];b=a['y']+a['h'];e=min(1.,a['w']/110)
        if rl and not a['pitch']:m=float(s.PP['mt']);y=m+math.ceil((y-m)/s.pitch-.15)*s.pitch
        s.y0=y+(0 if s.rule else s.S*.86);s.NL=(b-s.y0)/s.pitch+(.12 if s.rule else 0);s.left=s.ml+(.5+N(.5)*s.J)*e+(.75*s.S if s.marks and a['w']>12*s.S else 0);s.right=s.ml+a['w']+N(.4)*s.J*e;s.tilt=0. if s.rule else N(.0022,-.0015)*s.J
        s.slope=s.tilt;s.line=0.;s.pd=0.;s.lasty=s.y0;s.fl=None;s.first=True;s.fy=None;s.drift=N(.12)*s.J
    def start(s,no):
        if s.multi:
            s.PP=pageP(s.P,no)
            while s.PP['skip']:s.done.append([]);no+=1;s.PP=pageP(s.P,no)
            P=s.PP;s.W,s.Ht=psize(P);s.S=float(P['size']);s.u=s.S/5;s.rule=P['rule'] in('line','grid','dot');s.pitch=float(P['pitch']);s.ml,s.mr,s.mt,s.mb=(float(P[k]) for k in('ml','mr','mt','mb'));s.y0=s.mt+(0 if s.rule else s.S*.86);s.NL=(s.Ht-s.mb-s.y0)/s.pitch;s.reg=0
        H.seed(int(s.P['seed'])*1000+no);J=s.J;s.drift=N(.12)*J;s.no=no;s.ink=[];s.line=0.;s.pd=0.
        e=min(1.,(s.W-s.ml-s.mr)/110);s.left=s.ml+N(.9)*J*e;s.right=s.W-s.mr+N(.6)*J*e;s.mg=N(.06)*J;s.tilt=0. if s.rule else N(.0026,-.0030)*J;s.slope=s.tilt;s.lasty=0;s.fl=None;s.first=True;s.fy=None
        pn=(s.PP if s.multi else s.P)['pageno']
        if pn!='none':
            b=txt(str(no),s.S*.92);top=pn=='top'
            s.add(b,(s.W-14-b.w if top else (s.W-b.w)/2)+N(1.)*J,(max(8.,s.mt-4.5) if top else s.Ht-max(6.5,s.mb*.45))+N(.5)*J)
        if s.multi and s.PP['areas']:s.region(0)
    def flip(s,page=False):
        if s.multi and not page and s.reg+1<len(s.PP['areas']):return s.region(s.reg+1)
        s.done.append(s.ink);s.start(s.no+1)
    def fits(s,h,extra=0.,d=1.):
        """下一行还放不放得下（各页宽窄不同时，要先知道再断行）"""
        if s.first or not s.multi:return True
        n=max(1,math.ceil((s.pd+h-1.2*s.u)/s.pitch))+round(extra) if s.rule else max(1+.07*s.J,(s.pd+h+1.5*s.u)/s.pitch)+extra
        return s.line+n+max(0,(d-2.2*s.u)/s.pitch)<=s.NL
    def need(s,n):
        if s.line+n>s.NL and not s.first:s.flip()
    def yb(s,l):return s.y0+s.pitch*l-(1.05 if s.rule else 0)
    def add(s,b,x,y,c='k',sl=0.,bold=False):
        for p,w,cc in b.s:
            q=p+np.array([x,y]);q[:,1]+=p[:,0]*sl;s.ink.append((q,w,cc or c))
            if bold:s.ink.append((q+np.array([N(.03,.05),N(.04)]),w,cc or c))
    def pen(s,q,w=1.,c='k'):s.ink.append((np.asarray(q,float),w,c))
    def adv(s,h,extra=0.,d=1.):
        """往下走到放得下 h 的位置，返回基线 y"""
        u=s.u
        def cnt():
            if s.rule:return max(1,math.ceil((s.pd+h-(1.2*u if not s.first else 2.2*u))/s.pitch))
            if s.first:return max(0.,(h-4.6*u)/s.pitch)
            return max(1+N(.022)*s.J,(s.pd+h+1.5*u)/s.pitch)
        n=cnt()+(0 if s.first else (round(extra) if s.rule else extra))
        if s.line+n+max(0,(d-2.2*u)/s.pitch)>s.NL and not (s.first and s.line==0):s.flip();n=cnt()
        s.first=False;s.line+=n;J=s.J
        s.drift=.75*s.drift+N(.13+.22*H.FAT)*J*(.6 if s.rule else 1);s.slope=s.tilt+.72*(s.slope-s.tilt)+N(.0012+.0016*H.FAT)*J*(.6 if s.rule else 1)
        s.left+=s.mg*min(1,8/s.pitch);s.lasty=s.yb(s.line)+s.drift;return s.lasty
    def tired(s):
        """越写越乱：每个大标题后重新工整"""
        q=(s.no-s.c0)*s.NL+s.line-s.l0
        H.FAT=min(.95,max(0.,(1-s.neat)*.42+s.tir*(.12+.75*min(1,q/62))+N(.05)*s.J));H.HURRY=1.+.45*H.FAT
    # ---------- 行内 ----------
    def parse(s,t,z,sty=(),mist=True):
        A=[];i=0
        while i<len(t):
            c=t[i]
            if c=='\\' and i+1<len(t) and t[i+1] in '$=~*^{|\\#-':A.append(Atom(ch(t[i+1],z),sty));i+=2;continue
            if c=='$':
                j=t.find('$',i+1)
                if j>i+1:
                    try:
                        for k,p in enumerate(split_top(t[i+1:j])):
                            b=tex(p,z*.98,False);pad=.10*z;m=Box(b.w+(pad if k==0 else 0)+pad*.9,b.h,b.d);m.put(b,pad if k==0 else .04*z,0);A.append(Atom(m,sty))
                    except Exception as e:
                        s.bad(t[i:j+1],e);A+=[Atom(ch(q,z*.93),sty) for q in t[i+1:j]]
                    i=j+1;continue
            hit=False
            for a,b,k in MARK:
                if t.startswith(a,i):
                    j=t.find(b,i+2)
                    if j>i+2:
                        q=s.parse(t[i+2:j],z,sty+((k,int(H.R.integers(1<<40))),),False)
                        if k in'x^' and q:q=[Atom(hb([a_.b for a_ in q]),q[0].sty,brk=k!='^')]
                        A+=q;i=j+2;hit=True;break
            if hit:continue
            if c=='{' and i+2<len(t) and t[i+1] in COLS and t[i+2]=='|':
                j=t.find('}',i)
                if j>0:A+=s.parse(t[i+3:j],z,sty+(('C'+COLS[t[i+1]],0),),mist);i=j+1;continue
            if c in ' \t':A.append(Atom(Box(.26*z),sty,sp=True));i+=1;continue
            if c.isascii() and c.isalnum():
                j=i+(re.match(r"\d+(?:[.:]\d+)*|[A-Za-z][A-Za-z'\-]*",t[i:]).end());A.append(Atom(txt(t[i:j],z*.93),sty));i=j;continue
            if mist and s.mist and H.cjk(c) and H.R.random()<s.mist*.02:
                e=s.cjk[int(H.R.integers(len(s.cjk)))] if H.R.random()<.6 else c        # 写错一个字，划掉重写
                A.append(Atom(ch(e,z),sty+(('x',int(H.R.integers(1<<40))),)))
            A.append(Atom(ch(c,z),sty,brk=H.FULL.get(c,c) not in NOSTART and c not in NOSTART,zero=c in NOEND));i+=1
        return A
    def bad(s,src,e):s.warn.append(f'第 {s.ln} 行的公式没看懂（{e}）：{src[:40]}')
    # ---------- 块 ----------
    def para(s,t,indent=0.,hang=None,z=None,gap=0.,c='k'):
        s.tired();s.fy=None;z=(z or s.S)*(1+N(.018)*max(0,s.J-.6));A=s.parse(t,z);hang=indent if hang is None else hang;first=True;S=s.S
        while A:
            A0=A;off=(indent if first else hang)*S+N(.32+.8*H.FAT)*s.J*min(1.,s.W/90);W=max(1.3*S,s.right-s.left-off)
            if s.fl and s.fl[1]<=s.line+1<s.fl[2]:W=max(4*S,min(W,s.fl[0]-s.left-off))
            cur=[];w=0;k=0
            while k<len(A):
                a=A[k]
                if w+a.b.w>W+N(.5)*s.J and cur and a.brk:break
                cur.append(a);w+=a.b.w;k+=1
            if k<len(A):
                while len(cur)>1 and (cur[-1].sp or cur[-1].zero):
                    if cur[-1].zero:k-=1
                    cur.pop()
            A=A[k:]
            while A and A[0].sp:A.pop(0)
            h=max(7.4*s.u if any(q=='^' for q,_ in a.sty) else a.b.h for a in cur);d=max(a.b.d for a in cur)
            if not s.fits(h,gap if first else 0,d):
                s.flip();A=A0
                if s.S!=S:
                    f=s.S/S;S=s.S
                    for a in A:b=a.b;a.b=Box(b.w*f,b.h*f,b.d*f,[(p*f,w,q) for p,w,q in b.s],b.kind)
                continue
            y=s.adv(h,gap if first else 0,d);s.pd=d
            if s.fy is None:s.fy=(s.no,y)
            if s.al!='left':
                while len(cur)>1 and cur[-1].sp:cur.pop()
                off+=max(0.,W-sum(a.b.w for a in cur if not any(k=='^' for k,_ in a.sty)))*(.5 if s.al=='center' else 1)
            s.setline(cur,s.left+off,y,c);first=False
    def setline(s,cur,x,y,c='k',flat=False):
        J=s.J*(.45 if s.rule else 1)*(0 if flat else 1);x0=x;run={};cv=N(.36+.6*H.FAT)*J;am=(.09+.16*H.FAT)*J;sl=0 if flat else s.slope;R=H.R
        by=lambda X:y+(X-x0)*sl+cv*((X-x0)/170)**2+am*math.sin((X-x0)/23+y)
        for a in cur:
            col=c;up=None;bold=False;tags=[]
            for k,i in a.sty:
                if k[0]=='C':col=k[1]
                elif k=='^':up=(k,i)
                elif k=='B':bold=True;col='m' if col=='k' else col
                else:tags.append((k,i))
            if up:run.setdefault(up,[x,x,0,0,[]])[4].append((a.b,col));continue
            s.add(a.b,x,by(x),col,sl,bold)
            for t in tags:
                r=run.setdefault(t,[x,x,0,0,[],col]);r[1]=x+a.b.w;r[2]=max(r[2],a.b.h);r[3]=max(r[3],a.b.d)
            x+=a.b.w
        z=s.S
        for (k,i),r in run.items():
            a,b,h,d=r[:4];ya,yb=by(a),by(b)
            if k=='u':s.pen(ln(a,ya+d*.6+.15*z,b+N(.4)*s.J,yb+d*.6+.12*z+N(.12)*s.J)[0],1,'m')
            if k=='w':
                n=max(12,int((b-a)*4));t=np.linspace(0,1,n);s.pen(np.c_[a+(b-a)*t,ya+(yb-ya)*t+d*.6+.20*z+.066*z*np.sin((b-a)*t*14.5/z+N(1))*(1+.25*np.sin(t*9))],1,'m')
            if k=='x':
                if b-a>1.4*z and R.random()<.45:
                    for dy in(-.26*z,-.44*z):s.pen(ln(a-.2+N(.4),ya+dy+N(.2),b+.2+N(.4),yb+dy-.3+N(.2),1.05)[0],1,r[5])
                    continue
                W=max(1.,b-a-1.);n=int(W*13/z)+6;t=np.linspace(0,1,n*3);s.pen(np.c_[a+.5+W*t+.1*z*np.sin(t*n*1.1),ya-.34*z+.25*z*np.sin(t*n*1.75+1)*(1+.2*np.sin(9*t))],1,r[5]);s.pen(ln(a,ya-.32*z,b+.1,yb-.38*z)[0],1,r[5])
            if k=='^':
                ex=r[4];w=sum(q.w for q,_ in ex)*.78;xx=a-w/2;s.pen([[a-.2*z,ya+.2*z],[a+N(.1),ya-.1*z],[a+.2*z,ya+.22*z]],.95,ex[0][1])
                for q,cc in ex:
                    for p,ww,c3 in q.s:s.ink.append((p*.78+np.array([xx,ya-.86*z]),ww,c3 or cc))
                    xx+=q.w*.78
        s.lastx=x
    def disp(s,src,box=False,note=None,indent=2.0):
        s.tired();z=s.S*1.02
        try:
            b=tex(src,z,True)
            if box:b=H.frame(b,z)
        except Exception as e:s.bad(src,e);return s.para(src,indent)
        avail=s.right-s.left-indent*s.S
        if b.w>s.right-s.left:      # 太宽：缩小
            f=max(.55,(s.right-s.left)/b.w);z*=f;indent=0;b=tex(src,z,True);b=H.frame(b,z) if box else b
        elif b.w>avail:indent=max(0,(s.right-s.left-b.w)/s.S)
        if not s.fits(b.h+1.4*s.u,0,b.d):s.flip();return s.disp(src,box,note,2.0)
        y=s.adv(b.h+((2.8 if box else .9)*s.u if s.rule else 1.4*s.u if box and H.Y.b else 0),0,b.d);s.fy=(s.no,y);s.pd=b.d+(.5*s.u if box else 0);x=s.left+indent*s.S+N(.9)*s.J if s.al=='left' else s.left+max(0.,s.right-s.left-b.w)*(.5 if s.al=='center' else 1);s.add(b,x,y,'k',s.slope);x0=x;x+=b.w
        if note:
            A=s.parse(note,z*.86,(),False);w=sum(a.b.w for a in A)
            if x+3+w<=s.right+2:s.setline(A,x+3.,y+(x+3-x0)*s.slope+N(.2)*s.J,'n')
            else:s.para(note,indent+1,z=s.S*.88,c='n')
    def head(s,t,z=1.18,keep=3.2):
        s.tired();s.need(keep);A=s.parse(t,s.S*z,(),False);w=sum(a.b.w for a in A);f=(s.right-s.left)/max(w,1)
        if s.multi and f<1:
            if f<.7:return s.para(t,z=s.S*1.05)
            A=s.parse(t,s.S*z*f*.97,(),False)
        y=s.adv(max(a.b.h for a in A),0 if s.first else .12);s.fy=(s.no,y);s.pd=1.*s.u;s.setline(A,s.left+N(.5)*s.J,y,'m' if s.P['headcolor'] else 'k')
    def title(s,t,z=1.72):
        if not s.first:
            if s.line>s.NL-(5 if s.multi else 8):s.flip()
            else:s.line+=1 if s.rule else .8;s.fl=None
        s.c0,s.l0=s.no,s.line;H.NEAT=True;H.FAT=.05;H.HURRY=1.
        try:A=s.parse(t,s.S*z,(),False)
        finally:H.NEAT=False
        w=sum(a.b.w for a in A);z=min(1.,(s.right-s.left)/max(w,1))
        if z<1:A=s.parse(t,s.S*1.72*z*.97,(),False);w=sum(a.b.w for a in A)
        h=max(a.b.h for a in A);y=s.adv(h)+.5*s.u;s.fy=(s.no,y);s.pd=(2.4 if not s.rule else 2.0)*s.u;x=(s.left+s.right-w)/2+N(1.8)*s.J;s.setline(A,x,y,'k')
        s.pen(ln(x-2,y+2.*s.u,x+w+2+N(1.),y+2.*s.u+w*s.slope)[0],1.1,'m')
    def margin(s,t):
        """页边标记：★ 画星，其他照写"""
        y=(s.fy[1] if s.fy and s.fy[0]==s.no else s.lasty);z=s.S
        if t[0] in '★☆':
            for i in range(len(t)):
                r=.27*z;x=max(3.,s.left-.55*z-i*.62*z);a=np.array([-90+144*k for k in range(6)])*np.pi/180+N(.1)
                p=np.c_[x+r*np.cos(a)*(1+H.R.normal(0,.09,6)),y-.34*z+r*np.sin(a)*(1+H.R.normal(0,.09,6))];s.pen(np.vstack([rs(p[k:k+2],.4)[(1 if k else 0):] for k in range(5)]),1,'m')
        else:
            A=[Atom(ch(q,z*.95),()) for q in t];w=sum(a.b.w for a in A);s.setline(A,max(2.5,s.left-w-.6*z),y+N(.4),'m',True)
    def hr(s):
        s.need(3)
        if s.first:return
        s.line+=.55 if not s.rule else 1+math.ceil(max(0,(s.pd-2.5)/s.pitch));y=s.yb(s.line)+(max(0,s.pd-1)+.5 if not s.rule else -.35*s.pitch);s.pen(ln(s.left+N(2),y,s.left+min(H.R.uniform(45,max(60,s.right-s.left-10)),s.right-s.left if s.multi else 999),y+N(1.)*s.J,1,1.6)[0]);s.pd=max(0.,s.pd-1) if not s.rule else 0.
    def side(s,t):
        """右侧斜着写的小字旁注，不占行"""
        n=len(s.ink);A=s.parse(t,s.S*.8,(),False);w=sum(a.b.w for a in A);a=math.radians(H.R.uniform(3,9));s.setline(A,0,0,'n',True);M=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
        x=min(s.right-w-1,max(s.left+s.S*8,s.right-w-H.R.uniform(2,18)));y=s.lasty+N(1.);s.ink[n:]=[(p@M+np.array([x,y]),k,c) for p,k,c in s.ink[n:]]
    def table(s,rows):
        s.tired();z=s.S*.92;nc=max(map(len,rows));rows=[r+['']*(nc-len(r)) for r in rows];full=s.right-s.left-2
        for _ in range(3):
            B=[[s.parse(c.strip(),z,(),False) for c in r] for r in rows];W=[max(sum(a.b.w for a in r[j]) for r in B)+1.5*z for j in range(nc)]
            if sum(W)<=full:break
            z*=max(.6,full/sum(W))*.98
        k=min(1.25,full/sum(W));W=[w*k for w in W] if k>1 else W;Hs=[]
        for r in B:
            h=max([a.b.h for c in r for a in c] or [z*.8]);d=max([a.b.d for c in r for a in c] or [0]);n=(h+d+2.4*s.u)/s.pitch;Hs.append((h,d,max(1,math.ceil(n-.12) if s.rule else n)))
        if s.multi and not s.first and s.line+min(s.NL-1,sum(q[2] for q in Hs)+.6)>s.NL:s.flip();return s.table(rows)
        s.need(min(s.NL-1,sum(q[2] for q in Hs)+.6));x=s.left+max(0,(full-sum(W))/2)*.6;X=[x+sum(W[:j]) for j in range(nc+1)]
        if not s.first:s.line+=1+math.ceil(max(0,(s.pd-2.5)/s.pitch)) if s.rule else max(0,(s.pd-.6)/s.pitch)+.12
        off=1.05 if s.rule else 1.9*s.u;yt=s.yb(s.line)+off;yy=yt;s.pen(ln(X[0],yy,X[-1],yy-.3*s.J)[0]);tops=yt
        for ri,(r,(h,d,n)) in enumerate(zip(B,Hs)):
            if s.line+n>s.NL+.3 and not (s.multi and ri==0):
                for v in X:s.pen(ln(v,tops,v+N(.2)*s.J,yy)[0])
                s.flip()
                if s.multi:return s.table(rows[ri:])
                s.first=False;yy=tops=s.yb(0)+off-(0 if s.rule else s.S*.8);s.pen(ln(X[0],yy,X[-1],yy)[0])
            s.line+=n;yb=yy+n*s.pitch;mid=(yy+yb)/2+(h-d)/2
            for j,c in enumerate(r):
                w=sum(a.b.w for a in c);s.setline(c,X[j]+max(.6,(W[j]-w)/2)+N(.4)*s.J,mid+N(.15)*s.J,'k',True)
            yy=yb;s.pen(ln(X[0]+N(.3)*s.J,yy,X[-1]+N(.4)*s.J,yy+(-.2+N(.15))*s.J)[0])
        for v in X:s.pen(ln(v+N(.15)*s.J,tops+N(.3)*s.J,v+N(.2)*s.J,yy+N(.3)*s.J)[0])
        s.pd=2.6*s.u;s.first=False
    # ---------- 图 ----------
    def fig(s,name):
        f=os.path.join(HERE,'范例','图',os.path.basename(name)+'.json')
        if not os.path.exists(f):s.warn.append(f'第 {s.ln} 行：没有叫“{name}”的图');return
        g=json.load(open(f));w,h=g['w'],g['h'];s.fz=1.
        if s.multi:
            if not s.first and s.line+(h+1.5)/s.pitch+1>s.NL:s.flip()
            s.fz=max(.3,min(1.,(s.right-s.left)/w,s.NL*s.pitch/(h+4)));w*=s.fz;h*=s.fz
        n=(h+1.5)/s.pitch;n=math.ceil(n) if s.rule else n
        if g['float'] and w<.55*(s.right-s.left):
            s.need(n+1);l=s.line+1+max(0,(s.pd-1.6*s.u)/s.pitch);s.play(g,s.right-w,s.yb(l+n-1)+1);s.fl=(s.right-w-3,s.line,l+n+.2)
        else:
            s.need(n+1);l=s.line+1+max(0,(s.pd-1.6*s.u)/s.pitch);l=math.ceil(l) if s.rule else l;s.play(g,(s.left+s.right-w)/2,s.yb(l+n-1)+1);s.line=l+n-1;s.pd=.8;s.first=False
    def play(s,g,x,y):
        F=Fig(s,x,y);i=len(s.ink)
        for m,a,k in g['ops']:getattr(F,m)(*a,**k)
        if s.fz!=1:o=np.array([x,y]);s.ink[i:]=[(o+(q-o)*s.fz,w,c) for q,w,c in s.ink[i:]]
    def clear(s):
        if s.fl and s.line<s.fl[2]-1:s.line=math.ceil(s.fl[2]-1) if s.rule else s.fl[2]-1;s.pd=.5
        s.fl=None
    # ---------- 逐行读 ----------
    def pages(s):
        """边排边交出写完的页"""
        L=s.lines;i=0;blank=False
        yield from list(s.done)
        while i<len(L):
            t=L[i];s.ln=i+1;i+=1;r=t.strip();n=len(s.done)
            if not r:
                if not s.first and not blank:s.line+=0 if s.rule else .35
                blank=True
            else:
                blank=False
                try:i=s.block(t,r,i)
                except Exception as e:s.warn.append(f'第 {s.ln} 行没排好（{type(e).__name__}: {e}）：{r[:30]}')
            while n<len(s.done):yield s.done[n];n+=1
        s.warn+=[f'不认识的公式命令 \\{w}，照原样写出来了' for w in dict.fromkeys(H.WARN)];yield s.ink
    def block(s,t,r,i):
        L=s.lines
        m=re.fullmatch(r'={3,}\s*(\d{0,3})',r)
        if m:
            if m[1]:
                k=int(m[1])
                if k<=s.no and not(k==s.no and s.first):s.warn.append(f'第 {s.ln} 行：已经写到第 {s.no} 页了，回不到第 {k} 页')
                while s.no<min(k,300):s.flip(True)
            else:s.flip(True)
            return i
        if re.fullmatch(r'\+{3,}',r):s.flip();return i
        if re.fullmatch(r'-{3,}|—{3,}',r):s.hr();return i
        m=re.match(r'(#{1,3})\s*(.+)',r)
        if m:
            s.clear();k=len(m[1]);s.title(m[2]) if k==1 else s.head(m[2],1.18 if k==2 else 1.06);return i
        if r.startswith('|') and r.count('|')>1:
            rows=[]
            while True:
                if not re.fullmatch(r'[|\s:\-]+',r) or not '-' in r:rows.append(s.cells(r))
                if i<len(L) and L[i].strip().startswith('|'):r=L[i].strip();i+=1
                else:break
            s.clear();s.table(rows);return i
        m=re.fullmatch(r'\[图[:：]\s*(.+?)\]',r)
        if m:s.fig(m[1]);return i
        if r in('[图完]','[图结束]'):s.clear();return i
        if r.startswith('>'):s.side(r[1:].strip());return i
        mk=None;m=re.match(r'(★+|☆+|!!|△|※)\s*',r)
        if m:mk=m[1];r=r[m.end():]
        if r.startswith('$$'):
            src=r[2:]
            while '$$' not in src and i<len(L):src+='\n'+L[i];i+=1
            src,_,rest=src.partition('$$');rest=rest.strip();box=rest.startswith('框');rest=rest[1:].strip() if box else rest;note=rest[2:].strip() if rest.startswith('//') else rest
            s.disp(src.strip(),box,note or None)
        elif r:
            lead=t[:len(t)-len(t.lstrip(' \t\u3000'))] if not mk else '';ind=sum(1. if q=='\u3000' else 2. if q=='\t' else .5 for q in lead)
            if s.P['indent2'] and not ind and not mk and not re.match(r'[（(]?\d+[）)、.．]|[①-⑩]',r):s.para(r,2.,0.)
            else:s.para(r,ind)
        if mk:s.margin(mk)
        return i
    @staticmethod
    def cells(r):
        o=[''];m=False
        for q in r.strip().strip('|') if not r.strip().endswith('\\|') else r.strip()[1:]:
            if q=='$':m=not m
            if q=='|' and not m:o.append('')
            else:o[-1]+=q
        return o
def box_ink(P,b):
    """纸上的一个框：在框里排字。返回 (笔画, 实际字号, 内容高, 提醒)；坐标以框的左上角为原点"""
    w,h=float(b['w']),float(b['h']);auto=not b['size'];z=float(b['size'] or P['size']);r=P['pitch']/P['size'];r=min(1.75,max(1.35,r)) if P['rule']=='none' else r;t=b['text'].rstrip()
    for k in range(7):
        Q=dict(P,pages={},wh=(w,4000.),size=z,pitch=z*r,ml=0.,mr=0.,mt=0.,mb=0.,pageno='none',rule='none',indent2=False,tired=0.,align=b['align'],hand=b['hand'] or P['hand'],font=b['font'] if b['hand'] else P['font'],seed=int(P['seed'])*13+int(b['id'],36)%9973)
        D=Doc(Q,t);D.mist=0 if len(t)<8 else D.mist;I=[p for g in D.pages() for p in g]
        if not I:return [],z,0.,D.warn
        A=np.vstack([q for q,_,_ in I]);y0,y1=float(A[:,1].min()),float(A[:,1].max());x1=float(A[:,0].max());H_=max(y1,z);over=max((y1-min(0,y0)-.25*z)/h,(x1-.15*z)/w)
        if not auto or over<=1.02 or z<=1.8:break
        z=max(1.8,z*max(.62,min(.96,over**-.55)))
    dy=0.
    if (h<2.6*z or b['mid']) and y1-y0<h*1.15:dy=(h-(y1-y0))/2-y0        # 填空那种矮框：上下居中
    elif y0<0:dy=-y0*.6
    f=min(1.25,max(.62,(z/P['size'])**.6))                  # 字小下笔轻，字大下笔重
    I=[(q+np.array([0,dy]),k*f,c) for q,k,c in I]
    if over>1.08:D.warn=['框太小，字超出去了']+D.warn
    return I,z,y1+dy,D.warn
class Fig:
    """原点左下，y 向上"""
    def __init__(s,p,x,y):s.p,s.x,s.y=p,x,y
    def P(s,x,y):return s.x+x,s.y-y
    def line(s,x0,y0,x1,y1,c='k',w=1,k=1):s.p.pen(ln(*s.P(x0,y0),*s.P(x1,y1),1,k)[0],w,c)
    def arrow(s,x0,y0,x1,y1,c='k',k=1,h=1.7):s.line(x0,y0,x1,y1,c,1,k);s.tip(x0,y0,x1,y1,c,h)
    def tip(s,x0,y0,x1,y1,c='k',h=1.7):
        a=math.atan2(y1-y0,x1-x0);q=[s.P(x1-h*math.cos(a+d),y1-h*math.sin(a+d)) for d in(.42+N(.05),-.42+N(.05))];s.p.pen([q[0],s.P(x1,y1),q[1]],1,c)
    def curve(s,pts,c='k',w=1,sm=1.5,step=.7):q=rs(np.array([s.P(*p) for p in pts],float),step);s.p.pen(glyph.smooth(q,sm) if sm else q,w,c)
    def dash(s,x0,y0,x1,y1,c='k',d=.95):
        n=max(1,int(math.hypot(x1-x0,y1-y0)/(d*1.7)))
        for i in range(n):a=(i+N(.06))/n;b=a+.58/n;s.line(x0+(x1-x0)*a,y0+(y1-y0)*a,x0+(x1-x0)*b,y0+(y1-y0)*b,c)
    def circ(s,x,y,r,c='k',ry=None):
        t0=H.R.uniform(1.2,2.4);t=np.linspace(0,6.53+N(.1),40);ry=ry or r;k=1+.04*np.sin(t+H.R.uniform(0,6));s.p.pen([s.P(x+r*q*math.cos(t0+a),y+ry*q*math.sin(t0+a)) for a,q in zip(t,k)],1,c)
    def dot(s,x,y,c='k',r=.45):t=np.linspace(0,14,30);s.p.pen([s.P(x+r*.6*a/14*math.cos(a),y+r*.6*a/14*math.sin(a)) for a in t],1.1,c)
    def odot(s,x,y,c='k',r=.55):s.circ(x,y,r,c)
    def lab(s,t,x,y,c='k',z=.8,al='c'):
        A=s.p.parse(t,s.p.S*z,(),False);w=sum(a.b.w for a in A);X,Y=s.P(x,y);s.p.setline(A,X-(w/2 if al=='c' else w if al=='r' else 0),Y,c,True)
    def arc(s,x0,y0,x1,y1,b,c='k',tip=True,h=1.7):
        t=np.linspace(0,1,24);L=math.hypot(x1-x0,y1-y0);nx,ny=-(y1-y0)/L,(x1-x0)/L;o=4*b*t*(1-t);P=np.c_[x0+(x1-x0)*t+nx*o,y0+(y1-y0)*t+ny*o]+H.R.normal(0,.04,(24,2));s.curve(P,c,sm=2)
        if tip:s.tip(*P[-4],*P[-1],c,h)
    def loop(s,x,y,Rn,r,ang=90,c='k'):
        a=math.radians(ang);D=Rn+.72*r;al=math.acos((D*D+r*r-Rn*Rn)/(2*D*r));t=np.linspace(-math.pi+al,math.pi-al,30);cx,cy=x+D*math.cos(a),y+D*math.sin(a);P=[(cx+r*math.cos(a+u),cy+r*math.sin(a+u)) for u in t];s.curve(P,c,sm=1);s.tip(*P[-4],*P[-1],c,1.5)
def chars(text):
    """用到哪些字符"""
    return {H.FULL.get(c,c) for c in text if c.strip()}
