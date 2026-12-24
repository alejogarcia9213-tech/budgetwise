"""Banda sonora original sintetizada (sin muestras ni licencias). 96 bpm, golpes en cuadros a 24 fps."""
import numpy as np
from scipy.signal import fftconvolve,butter,sosfilt
from scipy.io import wavfile
SR=48000;N=SR*60;rng=np.random.default_rng(7);S=lambda f:int(f/24*SR)
dry=np.zeros((N+SR*4,2));wet=np.zeros_like(dry);mus=np.zeros_like(dry)
def put(b,x,f,g=1.,pan=0.):
    i=S(f);x=x[:max(0,len(b)-i)];l,r=np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4);b[i:i+len(x),0]+=x*g*l*1.2;b[i:i+len(x),1]+=x*g*r*1.2
T=lambda d:np.arange(int(d*SR))/SR
bp=lambda x,a,b,o=2:sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x);lp=lambda x,a,o=2:sosfilt(butter(o,a,'low',fs=SR,output='sos'),x);hp=lambda x,a,o=2:sosfilt(butter(o,a,'high',fs=SR,output='sos'),x)
hz=lambda n:440*2**((n-69)/12)
def coin(f0=3100,d=.5,br=1.):
    t=T(d);x=sum(a*np.sin(2*np.pi*f0*r*t+p)*np.exp(-t/(q*d)) for r,a,q,p in((1,.6,.30,0),(1.006,.4,.28,1),(1.51,.5*br,.20,2),(2.03,.35*br,.13,.5),(2.74,.25*br,.08,3),(3.6,.15*br,.05,1)) if f0*r<18000)
    c=rng.normal(size=len(t))*np.exp(-t/.0025);return x*.5+hp(c,2500)*.35
def thud(f=70,d=.45): t=T(d);return np.sin(2*np.pi*(f*t+f*.9*.03*(1-np.exp(-t/.03))))*np.exp(-t/(d*.28))
def whoosh(d=.7,a=300,b=2600,pk=.65):
    t=T(d);n=rng.normal(size=len(t));u=t/d;e=np.where(u<pk,(u/pk)**2.4,((1-u)/(1-pk))**1.6);return (bp(n,a,b)*e+bp(n,a*.4,a)*e*.8)*.6
def bell(n,d=1.6,b=1.6): t=T(d);f=hz(n);return np.sin(2*np.pi*f*t+b*np.exp(-t/.12)*np.sin(2*np.pi*f*2*t))*np.exp(-t/(d*.24))*np.minimum(1,t/.003)
def pad(ns,d,cut=900,g=1.):
    t=T(d+1.2);x=np.zeros((len(t),2))
    for n in ns:
        for c,dt in((0,-.07),(1,.07),(0,.02),(1,-.03)):
            f=hz(n+dt);ph=rng.random()*6.28;x[:,c]+=sum(np.sin(2*np.pi*f*k*t+ph*k)/k**1.25*np.exp(-(f*k/cut)**2) for k in range(1,9))
    e=np.minimum(1,t/.7)*np.minimum(1,np.maximum(0,(d+1.2-t)/1.2));lfo=1+.10*np.sin(2*np.pi*.19*t);return x*(e*lfo)[:,None]*g/len(ns)*.5
# ---- armonia: un acorde por compas (60 cuadros)
Dm=[50,57,60,64,65];Bb=[46,53,57,62,65];F_=[41,53,57,60,67];C_=[48,55,59,64,67];Gm=[43,55,58,62,65];A7=[45,55,57,61,64]
prog=[Dm,Dm,Bb,F_, Dm,Bb,Gm, Gm,Dm,Bb,F_, C_,F_, Dm,Bb,F_, Dm,Bb,F_,C_, Bb,F_,F_,F_]
lvl =[.5,.6,.75,.8,.6,.6,.45,.55,.8,.9,1.,.85,.9,.6,.8,1.05,.7,.85,1.,1.15,.9,.95,1.,1.]
cut =[500,600,800,900,600,700,520,700,900,1000,1200,1000,1200,520,900,1500,800,1100,1500,2100,1100,1300,1500,1500]
for i,c in enumerate(prog):
    x=pad(c,2.5,cut[i],lvl[i]);a=S(i*60);x=x[:len(mus)-a];mus[a:a+len(x)]+=x*.62
    b=T(2.6);f=hz(c[0]-12 if c[0]>43 else c[0]);sb=np.sin(2*np.pi*f*b)*np.minimum(1,b/.05)*np.minimum(1,(2.6-b)/.2)
    if i not in(0,6): put(mus,sb,i*60,.17*lvl[i])
# pulso grave (corazon) y arpegio
for f in range(120,1320,15):
    b=(f//15)%4;sec=f//60
    if 268<=f<300 or 360<=f<420 or 1140<=f<1155: continue
    if b in(0,2) : put(mus,thud(52,.38),f,.42 if b==0 else .26)
    if f>=480: put(mus,hp(rng.normal(size=int(.05*SR))*np.exp(-T(.05)/.010),7000),f+7.5,.035,.3)
for k in range(int((1320-420)/7.5)):
    f=420+k*7.5;i=int(f//60);c=prog[i]
    if 780<=f<840: continue
    n=c[1:][[0,2,1,3,2,3,1,2][k%8]]+12;g=.085*(1 if f<960 else 1.25 if f>=1080 else 1.);put(mus,bell(n,1.1),f,g,.45*np.sin(k*1.7))
for i,(f,n) in enumerate([(0,74),(30,81),(60,77),(90,81),(120,82),(150,77),(180,84),(210,81),(1260,81),(1290,84),(1320,89),(1335,84),(1350,81),(1380,77)]): put(mus,bell(n,2.4,1.1),f,.11,.3*(-1)**i)
# ---- efectos
def fx(x,f,g=1.,pan=0.,w=.35): put(dry,x,f,g,pan);put(wet,x,f,g*w,pan)
# golpe del millon: impacto en el cuadro 3, monedas al aire, tiempo casi detenido y suelta
fx(thud(41,2.2),3,1.15,0,.8);fx(thud(95,.3),3,.55);fx(hp(rng.normal(size=int(.5*SR))*np.exp(-T(.5)/.05),700),3,.16,0,.7);fx(coin(2350,2.2,.8),3,.30,0,1.)
for k in range(26): fx(coin(rng.uniform(2500,5200),.4),3.5+k*.42+rng.random(),.13*(1-k/40),rng.uniform(-.8,.8),.6)
t=T(1.9);fr=1400*np.exp(-t/.5)+180;sd=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t/.7)*np.minimum(1,t/.05);fx(sd,8,.07,0,1.)
t=T(1.7);sh=sum(np.sin(2*np.pi*q*t+i)*a_ for i,(q,a_) in enumerate(((3150,.5),(4712,.3),(6380,.2))))*(.5+.5*np.sin(2*np.pi*5*t))*np.sin(np.pi*t/1.7)**2;fx(sh,12,.045,0,1.)
fx(whoosh(.85,250,5000,.86),42,.30,0,.4);fx(thud(60,.5),60,.35)
# disco de Euler: golpes cada vez mas rapidos
a=1.28;ph=0.;last=0
for i in range(47*24):
    g=i/24;a=1.28*max(0,1-g/47)**.62
    if a<=0: break
    ph+=(2.3/np.sqrt(max(.02,np.sin(a)+.001)))*2.2/576
    if int(ph/np.pi*1.)!=last: last=int(ph/np.pi*1.);fx(coin(2500+300*rng.random(),.16,.7),60+g,.16*(.35+a),.25*np.sin(ph),.4)
fx(coin(2300,1.2,.6),107,.26,0,.7)
LAND=[15,30,45]+[60+7.5*k for k in range(8)]
for k,l in enumerate(LAND): fx(coin(2500+k*105,.75,.9),120+l,.34,.12*(-1)**k,.5);fx(thud(110,.12),120+l,.22)
for f in (240,300,420,480,540,660,780,900,960,1080,1200,1260): fx(whoosh(.62),f-11,.17,0,.5)
fx(thud(44,1.4),270,.85,0,.7);fx(bell(38,2.2,3),270,.22,0,.8)            # "No."
fx(whoosh(2.2,120,500,.5),362,.16,0,.9)
def zap(d,a=420,b=1500): t=T(d);f=a*(b/a)**(t/d);return np.sin(2*np.pi*np.cumsum(f)/SR+1.5*np.sin(2*np.pi*31*t))*np.sin(np.pi*np.minimum(1,t/d))**.8
fx(zap(1.35),432,.075,0,1.);fx(bell(86,1.8),461,.16,0,1.)
def spill(f,n,sp,g,lo=2700,hi=4600):
    for k in range(n): fx(coin(rng.uniform(lo,hi),.35),f+k*sp+rng.random()*1.2,g*(.6+.4*rng.random()),rng.uniform(-.6,.6),.45)
fx(bell(77,1.6),494,.2,0,.8);spill(504,9,1.1,.10);fx(zap(.6,500,1700),541,.075,0,1.);fx(bell(77,1.6),555,.17,-.2,.8);fx(bell(84,1.6),557,.12,.2,.8);spill(565,9,1.1,.10)
for b in range(8): fx(coin(2900+90*b,.3),600+b*7.5+8,.13,-.5,.4);fx(coin(3500+90*b,.3),603.75+b*7.5+8,.13,.5,.4)
t=T(1.6);fx((np.sin(2*np.pi*1244*t)+.6*np.sin(2*np.pi*1871*t)+.4*np.sin(2*np.pi*3110*t))*np.exp(-t/.5)*np.minimum(1,t/.02),665,.10,0,1.)
for f in(660,675,690): fx(thud(80,.25),f,.35);fx(coin(2100,.6),f,.16)
spill(688,34,2.0,.075,3000,6200)
fx(thud(40,1.8),795,.8,0,.6)
for k in range(9): fx(coin(2300-40*k,.5,.6),784+k*6.2,.13,.2*(-1)**k,.5)
for k in range(24): fx(coin(2300+75*k,.4),846+k*2.4,.10,.3*(-1)**k,.4)
fx(thud(46,1.6),900,.8,0,.6);spill(905,12,1.6,.06)
for k in range(8): fx(coin(2500+60*k,.5),964+k*7,.17,.25*(-1)**k,.45)
f=1020.;gp=5.
while f<1136: fx(coin(2500+(f-1020)*22+rng.uniform(-120,120),.28),f,.055+.05*(f-1020)/116,rng.uniform(-.7,.7),.35);f+=gp;gp=max(.65,gp*.945)
t=T(4.6);n=rng.normal(size=len(t));u=t/4.6;r=bp(n,500,5000)*u**2.6*.30+np.sin(2*np.pi*np.cumsum(110*2**(u*2))/SR)*u**2*.10;fx(r[:int(4.5*SR)]*np.minimum(1,(4.5-t[:int(4.5*SR)])/.05),1038,.42,0,.4)
fx(thud(42,2.4),1147,1.05,0,.7);fx(coin(2350,2.2,.8),1147,.30,0,1.)
for i,n_ in enumerate((65,72,77,81,84)): fx(bell(n_,3.),1147+i*1.2,.13,(i-2)*.25,1.)
fx(coin(2350,1.4),1212,.26,-.35,.8);fx(coin(2800,1.4),1218,.26,.35,.8)
fx(thud(50,1.),1260,.4);fx(thud(46,1.4),1320,.6,0,.6)
for f in(1368,1428): fx(thud(150,.07),f+4,.16);fx(coin(4200,.12),f+4,.05)
# sala
L=int(2.6*SR);tt=np.arange(L)/SR
def ir(): x=rng.normal(size=L)*np.exp(-tt/.52);x[:int(.012*SR)]*=.2;return lp(hp(x,250),6500)
A,B=ir(),ir();k=1/np.sqrt((A**2).sum());rv=np.stack([fftconvolve(wet[:,0]+mus[:,0]*.22,A)[:len(wet)],fftconvolve(wet[:,1]+mus[:,1]*.22,B)[:len(wet)]],1)*k*.75
mix=(mus*.66+dry*.95+rv*.80)[:N]
e=np.ones(N);e[:int(.01*SR)]=np.linspace(0,1,int(.01*SR));n=int(1.3*SR);e[-n:]=np.cos(np.linspace(0,np.pi/2,n))**1.2;mix*=e[:,None]
mix=np.stack([hp(mix[:,c],28) for c in(0,1)],1);mix/=np.abs(mix).max();mix=np.tanh(mix*1.7)/np.tanh(1.7)
wavfile.write('../build/banda_cruda.wav',SR,(mix*.8*32767).astype(np.int16));print('rms',np.sqrt((mix**2).mean()))
for i in range(24): print(i,round(20*np.log10(np.sqrt((mix[S(i*60):S(i*60+60)]**2).mean())),1),end=' | ')
