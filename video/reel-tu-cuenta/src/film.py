"""Pelicula: 60 s a 24 fps. Compas = 60 cuadros (96 bpm), negra = 15.
Uso: film.py stills f1,f2,...  |  film.py render a b [paso]   (salida en ../build/fr)"""
import sys,os,time,json,math
from geo import *; from datos import *
from PIL import Image
FPS=24;BAR=60;BEAT=15;NF=1440
W,H,SPP=int(os.environ.get('W',720)),int(os.environ.get('H',1280)),int(os.environ.get('SPP',8))
pi=math.pi;sin,cos=math.sin,math.cos
cl=lambda x,a=0.,b=1.:min(b,max(a,x))
def ss(a,b,x): x=cl((x-a)/(b-a));return x*x*x*(x*(6*x-15)+10)
def eo(a,b,x,p=3): x=cl((x-a)/(b-a));return 1-(1-x)**p
def lerp(a,b,t): return np.array(a,float)*(1-t)+np.array(b,float)*t
def hz(*k): # azar fijo
    x=sin(sum((i+1)*12.9898*v+78.233*v*v*.01 for i,v in enumerate(k))+4.1)*43758.5453;return x-math.floor(x)
L.pt_init(W,H)
T3=text3d('../build/text3d.json')
q=400;ME=dict(floor=mesh([[-q,0,-q],[q,0,-q],[q,0,q],[-q,0,q]],[[0,1,0]]*4,[[0,2,1],[0,3,2]]),coin=mesh(*coin()),
 box=mesh(*rbox(3.6,2.0,3.6,.09,top=False)),lid=mesh(*rbox(3.6,.09,3.6,.044)),plate=mesh(*rbox(3.9,.16,3.9,.05)),rim=mesh(*rbox(3.72,.07,.07,.02)),
 bar=mesh(*rbox(.62,14,.62,.05)),cap=mesh(*rbox(1,1,1,.12)),ball=mesh(*lathe([(arc(0,0,1,pi/2,-pi/2,24),False)],48)),
 mi=mesh(*T3['mi'][:3]),tu=mesh(*T3['tu'][:3]),mill=mesh(*T3['mill'][:3]),
 n1=mesh(*T3['n1'][:3]),n2=mesh(*T3['n2'][:3]),n3=mesh(*T3['n3'][:3]))
_bd,_br=coin(True);ME['coinb'],ME['bars']=mesh(*_bd),mesh(*_br)
# tarjeta retrato
def load_photo():
    p='../assets/foto.jpg'
    if not os.path.exists(p): return 0
    im=np.asarray(Image.open(p).convert('RGB'),float)/255;im=np.where(im<=.04045,im/12.92,((im+.055)/1.055)**2.4);return tex(im)
TX=load_photo()
def card():
    w,h=.742,1.;r=.05;pts=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,pi/2),(-w/2+r,-h/2+r,pi),(w/2-r,-h/2+r,1.5*pi)): pts+=arc(cx,cy,r,a,a+pi/2,10)
    pts=np.array(pts);n=len(pts);p=np.c_[np.r_[[[0,0]],pts],np.zeros(n+1)];uv=np.c_[p[:,0]/w+.5,.5-p[:,1]/h]
    ix=np.c_[np.zeros(n,int),1+np.arange(n),1+(np.arange(n)+1)%n];front=mesh(p+[0,0,.0135],np.tile([0,0,1.],(n+1,1)),ix,uv)
    return front,mesh(*rbox(w+.012,h+.012,.026,.0125))
ME['photo'],ME['cardb']=card()

SILVER=(.90,.92,.885);GREEN=(.006,.50,.035);GREENL=(.0065,.565,.037);GRAPH=(.10,.125,.11);INK=(.006,.011,.008)
class S:
    def __init__(s): s.I=[];s.M=[];s.k={};s.L=[];s.trk={}
    def mat(s,b,metal=1,rough=.22,f0=.045,emit=(0,0,0),type=0,noise=0,tex=-1):
        t=(*[round(float(v),4) for v in b],metal,round(rough,3),f0,*[round(float(v),4) for v in emit],type,noise,tex,0,0,0,0)
        if t not in s.k: s.k[t]=len(s.M);s.M.append(t)
        return s.k[t]
    def add(s,m,mt,X): s.I.append((ME[m],mt,X))
    def floor(s,rough=.2,b=INK,noise=.7): s.add('floor',s.mat(b,0,rough,.05,noise=noise),np.eye(4))
    def rect(s,p,u,v,c,soft=.5): s.L.append([0,*p,*u,*v,*c,soft,0,0])
    def point(s,p,c,r=.1): s.L.append([1,*p,0,0,0,0,0,0,*c,0,r,0])
    def light_to(s,p,tgt,w,h,c,soft=.6):
        p=np.array(p,float);d=np.array(tgt,float)-p;d/=np.linalg.norm(d);u=np.cross(d,[0,1,0.001]);u/=np.linalg.norm(u);v=np.cross(u,d) # u x v = normal hacia -d... se corrige
        n=np.cross(u,v)
        if n@d<0: u=-u
        s.rect(p,u*w,v*h,c,soft)
    def cam(s,p,t,fov=.5,ap=.03,foc=None,roll=0):
        p=np.array(p,float);t=np.array(t,float);f=(t-p)/np.linalg.norm(t-p);foc=t if foc is None else np.array(foc,float);s.C=[*p,*t,fov,roll,ap,float((foc-p)@f)]
    def env(s,glow=(.008,.05,.026),gd=(0,.02,-1),gp=5,low=(.0012,.004,.0026),high=(.004,.013,.009),fog=(.0022,.0085,.0052),fogd=24,amb=.9,fill=.10): 
        g=np.array(gd,float);g/=np.linalg.norm(g);s.E=[*low,*high,*glow,*g,gp,*fog,fogd,amb,fill]
WARM=np.array([1.,.97,.88]);COOL=np.array([.80,1.,.90])
def coinM(x,y,z,yaw=0,tilt=0,ty=0,sc=1.): # y = centro
    return T_(x,y,z)@R_('y',ty)@R_('x',tilt)@R_('y',-ty+yaw)@S_(sc)
def drop(t,h=6.,g=150.): # altura sobre el reposo; t en s, aterriza en 0
    if t<0: return .5*g*t*t if .5*g*t*t<h else 99.
    v=math.sqrt(2*g*h)*.10;T=2*v/g
    if t<T: return v*t-.5*g*t*t
    return 0.

LIT=.14
def hero(s,X,body=SILVER,lit=LIT): # moneda de marca: cuerpo plateado y las tres barras encendidas en verde
    s.add('coinb',s.mat(body,rough=.19),X)
    if body is SILVER: s.add('bars',s.mat(GREENL,1,.24,emit=np.array(GREENL)*lit+[0,0,.004]),X)
    else: s.add('bars',s.mat(SILVER,rough=.19),X)
# ---------- A: el millon cae y luego queda una moneda ----------
EM=2.05;ROW=.80*EM;HIT=3
def slow(f): # segundos de simulacion desde el golpe: explosion, tiempo casi detenido, y suelta
    t=0.;x=HIT
    while x<f:
        d=min(.25,f-x);v=1-.90*ss(HIT+4,HIT+12,x)+.75*ss(42,54,x);t+=d*v/FPS;x+=d
    return t
def A1(s,f):
    s.floor(.16);t=slow(f);top=.75*(1-(f/HIT)**2) if f<HIT else 0.;g=max(0,f-HIT);jo=.10*math.exp(-g/3.)*sin(g*1.9) if f>=HIT else 0.
    m=s.mat((.80,.86,.82),0,.32,.06,emit=(.03,.05,.036));mg=s.mat((.010,.62,.05),0,.26,.07,emit=np.array(GREENL)*.20)
    s.add('n1',mg,T_(0,2*ROW+top+jo,-.25)@R_('y',.0)@S_(EM));s.add('n2',m,T_(.06,ROW+jo*.6,-.25)@S_(EM));s.add('n3',m,T_(-.16,.03,-.25)@S_(EM))
    for k in range(54): # monedas que salen disparadas con el golpe
        a=hz(k,1)*2*pi;sg=1 if k%2 else -1;sc=.26+.24*hz(k,2);x0=sg*(.7+1.7*hz(k,3));y0=[.2,ROW,2*ROW][k%3]+.2*hz(k,4);z0=.55+.5*hz(k,5)
        vx=sg*(.6+4.2*hz(k,6));vy=2.2+6.0*hz(k,7);vz=-1.+6.*hz(k,8)
        y=y0+vy*t-6.5*t*t;w=t*(5+9*hz(k,9));y=max(y,.1*sc)
        sc*=max(.02,ss(0,.06,t))
        hero(s,T_(x0+vx*t,y,z0+vz*t)@R_('y',a+w*.5)@R_('x',a*2+w)@S_(sc))
    for k in range(46): # monedas en la mesa
        a=(hz(k,11)-.5)*2.9;r=2.5+3.2*hz(k,12);sc=.40;hero(s,coinM(r*sin(a),TH/2*sc+max(0,sin(pi*cl(g/9)))*.5*hz(k,15)*(1 if g<9 else 0),r*cos(a)*.62-.1,yaw=hz(k,13)*6.28,tilt=.0,sc=sc))
    e=f/BAR;sh=.16*math.exp(-g/4.) if f>=HIT else 0.;an=-.34+.60*ss(-10,64,f);R=12.7-1.6*e-.7*eo(HIT,HIT+10,f)
    c=np.array([R*sin(an)+sh*sin(g*2.7),1.7+.5*e+sh*cos(g*3.3),R*cos(an)]);tg=np.array([0,3.30,0.]);s.cam(c,tg,.80,.05,(0,2.4,.2))
    h=ss(38,60,f);d=tg-c;d/=np.linalg.norm(d);p0=np.array([2.3,3.9,2.5]);p1=c+d*1.0+np.array([0,-.05,0]);p=lerp(p0,p1,h**1.6);ap=ss(HIT,HIT+8,f) # la moneda que se viene a camara
    hero(s,T_(p[0],p[1],p[2])@R_('y',an+.5-.5*h)@R_('x',pi/2+(1-h)*2.2+t*1.5)@S_(.52*max(.01,ap)))
    s.light_to((-6+5*e,6.5,10),(0,2.6,0),2.4,3.6,WARM*6);s.light_to((7.5,5,-3),(0,2.5,0),1.,4,COOL*12);s.light_to((-8,4.5,-2.5),(0,2.5,0),.9,4,COOL*9);s.rect((0,11,-1),(3.5,0,0),(0,0,2.),WARM*4);panel(s,3.4)
    s.env(glow=(.009,.060,.030),gd=(0,.02,-1),gp=13)
# ---------- la moneda ----------
# disco de Euler precalculado
_eu=[];_ph=0.;_sp=0.
for i in range(61*8):
    a=1.28*max(0.,1-i/8/47)**.62;_ph+=(2.3/math.sqrt(max(.02,sin(a)+.001)))*(1/8/24)*2.2*(1 if a>0 else 0);_eu.append((a,_ph))
def A(s,f):
    if f<BAR: A1(s,f)
    else:
        g=f-BAR;i=min(len(_eu)-1,int(g*8));a,ph=_eu[i];s.floor(.16);y=sin(a)+cos(a)*TH/2
        hero(s,coinM(0,y,0,yaw=.35*ph*.3+.5,tilt=a,ty=ph))
        e=g/BAR;s.cam((2.2-1.*e,3.6+.7*e,7.2-.5*e),(0,1.55-.35*e,0),.55,.055,(0,.3,.3));stackL(s);s.env(glow=(.008,.046,.024),gd=(0,-.12,-1),gp=12)
def stackL(s,y=0):
    s.light_to((-4.5,5+y,6),(0,.6+y,0),2.4,2.2,WARM*6);s.light_to((6.5,3.5+y,-3),(0,1+y,0),.8,3,COOL*13);s.light_to((-6.5,3+y,-3.5),(0,1+y,0),.5,3,COOL*10);s.rect((0,10+y,-1.5),(3,0,0),(0,0,2.4),WARM*5)
# ---------- B: doce meses ----------
LAND=[-20,15,30,45]+[60+7.5*k for k in range(8)]
def B(s,f):
    s.floor(.16)
    for k,l in enumerate(LAND):
        d=drop((f-l)/FPS,h=9.)
        if d>90: continue
        yw=hz(k,3)*6.28 if k else _eu[-1][1]*.105+.5;ox,oz=((hz(k,1)-.5)*.09,(hz(k,2)-.5)*.09) if k else (0,0)
        hero(s,coinM(ox,TH/2+k*TH+d,oz,yaw=yw+(min(0,f-l))*.10*(1 if k%2 else -1),tilt=min(.5,d*.05),ty=yw))
    n=sum(1 for l in LAND if f>=l);top=0.
    for k,l in enumerate(LAND):
        if k: top+=TH*eo(l-2,l+14,f)
    e=f/120;y=top
    s.cam((1.2-2.9*e,4.3-1.5*ss(0,100,f)+y*.55,6.7+1.6*e),(0,1.2+y*.62,0),.55+.02*e,.05,(0,.2+y,.6));stackL(s,y*.4);s.env(glow=(.008,.046,.024),gd=(0,-.12,-1),gp=12)
    panel(s,.9);    s.trk['mes']=(1.12,TH/2+(n-1)*TH,.3)
# ---------- Bovedas ----------
N5=5;SPC=.62;CR=.27
HT=[[7+int(hz(i,j,7)*11)+(4 if (i,j) in((3,4),(1,3)) else 0) for j in range(5)] for i in range(5)]
BUY=[(3,4),(1,3)]   # 2 de 25 pilas = 8 %
def vault(s,X,label,lid=0.,on=0.,hop=None,rise=None,glow=0.,extra=None,lit=1.):
    s.add('plate',s.mat((.035,.075,.052),1,.3),X@T_(0,.08,0));s.add('box',s.mat((.975,.992,.982),0,0,.05,type=1),X@T_(0,.17+1.0,0))
    LX=X@T_(0,2.25,0)@T_(0,0,-1.8)@R_('x',-1.15*lid)@T_(0,0,1.8);s.add('lid',s.mat((.97,.99,.98),0,0,.06,type=1),LX)
    rm=s.mat((.55,.66,.58),1,.25)
    for a in range(4): s.add('rim',rm,X@T_(0,2.17,0)@R_('y',a*pi/2)@T_(0,0,1.8))
    if label: s.add(label,s.mat((.80,.95,.85),1,.24,emit=(.05,.085,.065)),X@T_(0,.0,2.75)@S_(.66))
    sc=CR
    for i in range(5):
        for j in range(5):
            x,z=(i-2)*SPC,(j-2)*SPC;b=(i,j) in BUY;g=on if b else 0.
            dy=(hop[i][j] if hop is not None else 0.)
            col=lerp(SILVER,GREENL,g);em=np.array(GREENL)*(.16*g*glow)
            for k in range(HT[i][j]):
                yy=.16+(k+.5)*TH*sc+dy*(1+.10*k);r=None;ex=0
                if rise is not None:
                    r=rise(i,j,k)
                    if r is not None: yy+=r[0];ex=r[1]
                s.add('coin',s.mat(col,1,.2,emit=em),X@coinM(x+(hz(i,j,k)-.5)*.03,yy,z+(hz(j,i,k,2)-.5)*.03,yaw=hz(i,j,k,5)*6+ex,tilt=min(1.2,ex*.35),ty=hz(i,k,j)*6,sc=sc))
VM=T_(-.35,0,-7.4)@R_('y',.16);VT=T_(.35,0,1.2)@R_('y',.16)@S_(.72)
def vlights(s,k=1.):
    s.rect((0,11,.5),(4.2,0,0),(0,0,3.6),WARM*5*k,.6);s.light_to((-9,6,8),(0,1,-1),2.2,3.2,WARM*4.5*k);s.light_to((11,5,2),(0,1,-2),1.2,3.4,COOL*6*k)
    s.env(glow=(.007,.045,.024),gd=(0,.0,-1),gp=13,fogd=25)
def hcam(s,e): s.cam((4.6-2.6*e,8.2-.7*e,12.6-.5*e),(.05,1.0,-2.7),.70,.03,(0,.4,-2.))
def C(s,f): # f 0..180
    s.floor(.17);vlights(s);vault(s,VM,'mi');vault(s,VT,'tu')
    if f<60: e=f/60;s.cam((3.4-1.*e,2.5,13.2-.7*e),(.35,2.0,1.2),.56,.07,(.35,.8,2.4))
    elif f<120: e=(f-60)/60;s.cam((-2.4+1.1*e,2.4+.15*e,12.9-.4*e),(.98,1.75,1.2),.53,.07,(.35,.7,2.3))
    else: e=(f-120)/120;hcam(s,e)
    panel(s,1.6)
PA=np.array([.08,.035,-4.25]);PB=np.array([.32,.035,2.45-2.75+.0]);PB[2]=-.22
def pulse(s,u,I=1.,line=1.):
    d=PB-PA;l=np.linalg.norm(d);yaw=math.atan2(d[0],d[2])
    def seg(a,b,w,em): 
        c=PA+d*(a+b)/2;s.add('cap',s.mat((0,0,0),0,.5,emit=em,type=2),T_(c[0],w*.35,c[2])@R_('y',yaw)@S_(w,w*.6,max(.001,(b-a)*l)))
    if line>0: seg(0,1,.03,np.array(GREENL)*.55*line)
    if u is not None and -.15<u<1.15:
        a,b=cl(u-.13),cl(u)
        if b>a: 
            seg(a,b,.07,np.array([.25,1.6,.42])*3.2*I);c=PA+d*b;s.point((c[0],.32,c[2]),np.array([.10,1.,.22])*5.5*I,.12)
def pump(t,amp=.55): # salto suave de una pila, t en cuadros
    return 0. if t<0 or t>16 else amp*sin(pi*(t/16)**.8)*(1-t/22)
def D(s,f): # 0..240
    s.floor(.17);vlights(s,.8);z5=lambda:[[0.]*5 for _ in range(5)]
    if f<60: # viaja la orden
        u=ss(10,44,f)*1.1 if f>10 else None;vault(s,VM,'mi');vault(s,VT,'tu');pulse(s,u,line=ss(0,10,f))
        hcam(s,.5+f/120);panel(s,1.6)
    elif f<120: # mi cuenta compra
        g=f-60;on=ss(14,24,g);h=z5()
        for i,j in BUY:h[i][j]=pump(g-14,.75)
        vault(s,VM,'mi',on=on,hop=h,glow=1);pulse(s,None)
        if on>0:
            for i,j in BUY: c=(VM@np.array([(i-2)*SPC,1.6,(j-2)*SPC,1]))[:3];s.point(c,np.array([.1,1,.2])*1.6*on,.2)
        e=g/60;s.cam((2.6-1.1*e,3.2-.1*e,8.9-.8*e),(-.3,2.3,-7.0),.58,.06,(-.3,.9,-6.0));panel(s,1.6)
    elif f<180: # la tuya repite
        g=f-120;on=ss(15,25,g);h=z5()
        for i,j in BUY:h[i][j]=pump(g-15,.75)
        vault(s,VM,'mi',on=1,glow=1);vault(s,VT,'tu',on=on,hop=h,glow=1);pulse(s,cl(g/15,0,1.2)*1.1 if g<17 else None)
        if on>0:
            for i,j in BUY: c=(VT@np.array([(i-2)*SPC,1.6,(j-2)*SPC,1]))[:3];s.point(c,np.array([.1,1,.2])*1.2*on,.2)
        e=g/60;s.cam((-2.3+.9*e,3.0,13.4-.5*e),(.75,1.95,.8),.58,.06,(.35,.8,2.1));panel(s,1.6)
    else: # sincronia
        g=f-180;hm,ht=z5(),z5()
        for b in range(8):
            t0=b*7.5
            for q_ in range(4):
                i,j=int(hz(b,q_,1)*5),int(hz(b,q_,2)*5);hm[i][j]+=pump(g-t0,.7);ht[i][j]+=pump(g-t0-3.75,.7)
        vault(s,VM,'mi',on=1,hop=hm,glow=.8);vault(s,VT,'tu',on=1,hop=ht,glow=.8);pulse(s,None);pulse(s,((g%7.5)/7.5)*1.1,.9,0)
        e=g/60;s.cam((-3.6+1.7*e,7.6-.4*e,13.2),(.95,1.05,-2.6),.70,.025,(.2,.6,-.6));panel(s,1.6)
def Ec(s,f): # control 0..120
    s.floor(.17);vlights(s,.9);op=ss(4,30,f)*(1-ss(100,119,f)*0)
    def rise(i,j,k):
        n=HT[i][j]
        if k<n-4 or (i+j)%2: return None
        t=(f-24-(n-1-k)*7-hz(i,j)*20)/40
        if t<=0: return None
        return ((3.0+.9*hz(i,j,k,4))*(1-math.exp(-t*t*.75)),t*1.1)
    vault(s,VT,'tu',lid=op,on=0.,rise=rise);vault(s,VM,'mi',on=0)
    e=f/120;s.cam((2.6-3.0*e,2.9+.9*e,12.9+.8*e),(.38,2.0+.5*e,1.),.57+.02*e,.06,(.35,1.2,1.9));panel(s,1.6)
# ---------- F: la curva real ----------
BH=(IDX-.62)*5.2
def F(s,f): # 0..180
    s.floor(.15);sp=.86;n=57
    pos=lerp([0],[1],0)[0]
    # recorrido de camara por meses
    if f<60: m=-1.2+7.6*ss(-25,72,f)
    elif f<120: m=8.2+22*ss(-8,66,f-60)
    else: m=36+17*eo(0,58,f-120,2.2)
    for i in range(n):
        lead=8. if f<120 else 14.
        g=eo(0,1,cl((m+lead-i)/5.),3) if f<120 else 1.
        up=IDX[i]>=1;col=(.006,.19,.024) if up else (.23,.024,.016)
        top=BH[i]*g;
        if g<=0.01: continue
        s.add('bar',s.mat(col,0,.22,.085),T_(i*sp,top-7,0))
    # aporte mensual que cae sobre cada mes
    for i in range(n):
        t=(m+1.2-i)/2.2 if f<120 else 9
        if t>-1:
            d=drop(cl(t,-1,1)*.32,h=6) if t<1 else 0.
            if d<90: s.add('coin',s.mat(SILVER,1,.2),coinM(i*sp,BH[i]+.055+d,0,yaw=i,sc=.27))
    x=m*sp
    if f<60: e=f/60;s.cam((x-3.6+.6*e,3.4,9.2),(x+1.9,1.75,-.3),.60,.05,(x+.3,1.2,.3))
    elif f<120: e=(f-60)/60;s.cam((x-3.2-1.5*e,3.6+1.0*e,9.6),(x+1.4,2.6+.5*e,0),.62,.04,(x+.4,1.6,.3))
    else: e=(f-120)/60;s.cam((x+7.0,3.6+2.5*e,8.6+2.6*e),(x-3.6,4.5+.2*e,0),.66,.035,(x-1.2,2.6,.3))
    s.light_to((x-6,7,8),(x+1,1.5,0),2.4,2.4,WARM*7);s.rect((x+1,11,-2),(7,0,0),(0,0,1.6),WARM*6);s.light_to((x+12,7,3),(x+1,1.5,0),1.2,3.4,COOL*9);panel(s,2.6)
    s.env(glow=(.007,.040,.021),gd=(.1,.04,-1),gp=16,fogd=26)
    for y,(g,e) in YEARS.items(): s.trk[f'y{y}']=(e*sp-(2.5 if y>2022 else 1.2)*sp,max(BH[max(0,e-6):e+1])+.75,0)
# ---------- G: treinta anios ----------
UNIT=10000;RR=11.6;CS=.86
ANG=[.95-i*(4.55/29) for i in range(30)] # rad; 0 = frente (+z), positivo = derecha
CP=[(RR*sin(a),RR*cos(a)) for a in ANG];NC=[max(1,round(v/UNIT)) for v in VAL];NS=[max(1,round(v/UNIT)) for v in PUESTO]
STEP=TH*CS
def yearF(f): # anio (continuo) que se esta construyendo
    if f<60: return 1.2+3.6*(f/60)
    if f<120: return 4.8+13.7*ss(-10,64,f-60)**1.05
    return 18.5+14.7*eo(0,50,f-120,1.6)
def G(s,f): # 0..240
    s.floor(.15);Y=yearF(f)
    for i in range(30):
        g=(Y-i)/ (1.6 if f<60 else 2.6)
        if g<=0: continue
        n=NC[i];x,z=CP[i]
        for k in range(n):
            t=(g*1.0-k/n*.80)/.20
            if t<=0: continue
            d=(1-cl(t))**2*5.;c=SILVER if k<NS[i] else GREEN
            s.add('coin',s.mat(c,1,.2),coinM(x+(hz(i,k)-.5)*.07,(k+.5)*STEP+d,z+(hz(k,i,3)-.5)*.07,yaw=hz(i,k,9)*6.28,sc=CS))
    aa=0.
    if f<60: # rasante sobre los primeros anios
        e=f/60;aa=ANG[0]+.10-.42*e;Rc=RR+9.4;at=ANG[0]-.12-.36*e;s.cam((Rc*sin(aa),2.3+.2*e,Rc*cos(aa)),(RR*sin(at),1.45,RR*cos(at)),.56,.06,(RR*sin(at),.3,RR*cos(at)))
    elif f<120:
        e=ss(-12,72,f-60);a=.45-2.1*e;aa=a;R=RR+9.5+4.5*e;at=a+.10;i=int(cl(Y-2,0,29));h=NC[i]*STEP
        s.cam((R*sin(a),2.6+2.4*e,R*cos(a)),(RR*.9*sin(at),2.0+2.3*e,RR*.9*cos(at)),.62,.05,(RR*sin(at),1,RR*cos(at)))
    else:
        e=eo(0,118,f-120,2.6);p=lerp((-25.5,5.0,-2.),(2.5,13.,64),e);p[0]+=-12*sin(pi*e);aa=math.atan2(p[0],p[2]);s.cam(p,lerp((-10,4.4,.3),(-.3,9.3,0),e),.66-.10*e,.05*(1-e)+.02,lerp((-8,4,-3),(0,2,2),e))
    m=ss(172,196,f)
    if m>0:
        s.add('mill',s.mat((.80,.95,.84),1,.2,emit=(.02,.10,.035)),T_(-.1,.0-3.2*(1-m),16.2)@S_(2.45,2.45,3.2))
        s.rect((0,5.5,15),(6,0,0),(0,-.8,-.0001),WARM*0)
    s.rect((0,30,2),(13,0,0),(0,0,11),WARM*3.4,.7);s.light_to((-30,18,24),(0,5,0),7,8,WARM*4.5);s.light_to((34,24,-8),(0,7,0),4,10,COOL*8)
    panel(s,1.9,5)
    if f<120:
        a=ANG[1] if f<60 else .55-2.35*ss(-12,72,f-60);s.light_to(((RR+9)*sin(a+.5),7.5,(RR+9)*cos(a+.5)),(RR*sin(a),1,RR*cos(a)),2,2,WARM*4)
    gd=(-sin(aa),.05,-cos(aa));s.env(glow=(.0065,.037,.0195),gd=gd,gp=16,fogd=90 if f>=120 else 34,fill=.13)
# ---------- H: cierre ----------
def Hh(s,f): # 0..240
    s.floor(.15)
    if f<60: # dos monedas que se encuentran
        e=eo(-14,30,f,3);gap=1.02+1.6*(1-e);y1=-1.5*(1-e);bob=0
        for sg,cc in((-1,SILVER),(1,GREEN)):
            hero(s,T_(sg*gap,1,0)@R_('y',sg*(.30+1.9*(1-e))-.12*f/60)@R_('x',pi/2)@R_('y',sg*(1-e)*2.),cc)
        t=f/60;s.cam((-1.2+1.9*t,1.3,13.4-.8*t),(0,2.15,0),.60,.06,(0,1,.6))
        s.light_to((-5+6*t,4,10),(0,1,0),3.2,3.,WARM*6);s.light_to((6.5,4,-3),(0,1,0),.8,3,COOL*12);s.light_to((-7,3,-3),(0,1,0),.7,3,COOL*10);s.rect((0,9,-1),(3.5,0,0),(0,0,2.),WARM*4)
    else: # retrato
        g=f-60;e=eo(0,46,g,3.2);t=g/180;yaw=-.95*(1-e)+.20-.34*t
        X=T_(0,2.17,0)@R_('y',yaw)@S_(4.2);s.add('cardb',s.mat((.45,.56,.49),1,.24),X)
        s.add('photo',s.mat((.42,.42,.42),0,.14,.025,emit=(.66,.66,.66),tex=TX),X)
        hero(s,T_(1.55,.62,1.75)@R_('y',-.5-.8*t)@R_('x',pi/2)@S_(.62),GREEN);hero(s,coinM(-1.75,TH*.31,1.5,yaw=.7,sc=.62));hero(s,coinM(-1.72,TH*.93,1.47,yaw=2.7,sc=.62))
        s.cam((.5-.8*t,2.25,14.4-1.0*t),(0,.72,0),.66,.05,(0,2,.2))
        s.light_to((-7,5.5,7.),(0,2,0),1.6,2.6,WARM*5);s.light_to((7,4,-3),(0,2,0),.9,3.4,COOL*13);s.light_to((-7.5,3,-4),(0,2,0),.8,3.4,COOL*11);s.rect((0,10,-1.5),(3.5,0,0),(0,0,2.),WARM*5)
    panel(s,1.3);s.env(glow=(.007,.041,.0215),gd=(0,.06,-1),gp=18)
SC=[(0,A),(120,B),(240,C),(420,D),(660,Ec),(780,F),(960,G),(1200,Hh)]
def state(fi,f):
    st,fn=[x for x in SC if x[0]<=fi][-1];s=S();fn(s,f-st)
    d=np.array(s.C[3:6])-np.array(s.C[:3]);g=np.array([d[0],0,d[2]]);g/=np.linalg.norm(g);g=g+[0,.03 if d[1]>-3 else -.10,0];g/=np.linalg.norm(g);s.E[9:12]=list(g)
    for i in range(6,9): s.E[i]*=.80
    return s
def panel(s,k=1.,h=3.2):   # gran difusor frontal que acompania a la camara
    p=np.array(s.C[:3]);t=np.array(s.C[3:6]);d=t-p;d[1]=0;L_=np.linalg.norm(d);d/=L_;r_=np.array([-d[2],0,d[0]]);c=p-d*4-r_*L_*.38;c[1]=h+L_*.20
    s.light_to(c,t*np.array([1,.3,1]),L_*.55,L_*.34,WARM*k,1.)
def frame(f,spp=SPP):
    a,b=state(f,f),state(f,f+.5)
    if len(a.I)!=len(b.I) or any(x[0]!=y[0] for x,y in zip(a.I,b.I)): b=a
    I=np.array([[x[0],x[1],*x[2][:3].ravel(),*y[2][:3].ravel()] for x,y in zip(a.I,b.I)],f32);M=np.array(a.M,f32);Li=np.array(a.L,f32);Cm=np.array([a.C,b.C],f32);E=np.array(a.E,f32)
    o=np.zeros((H,W,3),f32);L.pt_render(len(I),P(I),P(M),len(Li),P(Li),P(Cm),P(E),spp,5,f+1,9.,P(o));return o,a
import ctypes;C_u8=ctypes.POINTER(ctypes.c_uint8)
def grade(o,f,fade=1.):
    im=np.zeros((1920,1080,3),np.uint8);L.pt_grade(P(np.ascontiguousarray(o,f32)),o.shape[1],o.shape[0],1080,1920,1.30,.11,.50,.022,f,fade,im.ctypes.data_as(C_u8));return im
def project(s,p):
    c=s.C;o=np.array(c[:3]);t=np.array(c[3:6]);d=t-o;d/=np.linalg.norm(d);r=np.cross(d,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,d);v=np.array(p)-o;z=v@d;k=math.tan(c[6]/2)
    return [round(float((v@r/z/(k*9/16)+1)*540),1),round(float((1-v@u/z/k)*960),1),round(float(z),2)]
if __name__=='__main__':
    if sys.argv[1]=='stills':
        fs=[int(x) for x in sys.argv[2].split(',')];ims=[]
        for f in fs:
            t=time.time();o,s=frame(f);ims.append(Image.fromarray(grade(o,f)));print(f,len(s.I),round(time.time()-t,2),flush=True)
        cols=min(6,len(ims));w,h=(360,640) if len(ims)>3 else (540,960);sh=Image.new('RGB',(cols*w,-(-len(ims)//cols)*h))
        for i,m in enumerate(ims): sh.paste(m.resize((w,h),Image.LANCZOS),(i%cols*w,i//cols*h))
        sh.save(sys.argv[3] if len(sys.argv)>3 else '../build/stills.jpg',quality=90)
    elif sys.argv[1]=='tracks':
        o={}
        for f in range(NF):
            s=state(f,f+.25)
            for k,p in s.trk.items(): o.setdefault(k,{})[f]=project(s,p)
        json.dump(o,open('../build/tracks.json','w'));print({k:len(v) for k,v in o.items()})
    else:
        os.makedirs('../build/fr',exist_ok=True);a,b=int(sys.argv[2]),int(sys.argv[3]);t=time.time();n=0
        for f in range(a,b):
            p=f'../build/fr/{f:05d}.npy'
            if os.path.exists(p) and (not os.environ.get('FORCE') or np.load(p,mmap_mode='r').shape[1]==W): continue
            o,_=frame(f);np.save(p+'.tmp.npy',o.astype(np.float16));os.replace(p+'.tmp.npy',p);n+=1
            if n%60==0: print(f,round((time.time()-t)/n,2),'s/cuadro',flush=True)
        print('listo',a,b,flush=True)
