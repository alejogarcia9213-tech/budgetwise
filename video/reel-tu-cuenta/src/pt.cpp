// Trazador de caminos compacto (Embree 4 + OIDN) para el reel. Se usa desde Python con ctypes.
#include <embree4/rtcore.h>
#include <OpenImageDenoise/oidn.h>
#include <omp.h>
#include <cmath>
#include <cstring>
#include <vector>
#include <algorithm>
#include <cstdint>
using std::vector;
struct V{float x,y,z;};
static inline V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline V operator*(V a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V norm(V a){float l=sqrtf(dot(a,a));return l>0?a*(1/l):a;}
static inline float mx(V a){return std::max(a.x,std::max(a.y,a.z));}
static inline float clampf(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline float sstep(float a,float b,float x){x=clampf((x-a)/(b-a),0,1);return x*x*(3-2*x);}
static inline V mixv(V a,V b,float t){return a*(1-t)+b*t;}

struct Mesh{RTCScene sc;vector<float>n,uv;vector<uint32_t>ix;};
struct Mat{V base;float metal;float rough;float f0;V emit;float type;float noise;float tex;float coat;float r0,r1,r2;}; // 16 f
struct Inst{float mesh,mat;float a[12],b[12];};           // 26 f, fila mayor 3x4
struct Light{float type;V p,u,v,c;float soft;float r;float pad;}; // 16 f  type0 rect (centro,u,v semiejes) type1 esfera
struct Cam{V p,t;float fov,roll,ap,foc;};                  // 10 f
struct Env{V low,high,glow,gdir;float gpow;V fog;float fogd;float amb;float pad;}; // 18 f
struct Tex{int w,h;vector<float>d;};
static RTCDevice dev;static vector<Mesh*>meshes;static vector<Tex>texs;
static OIDNDevice od;static OIDNFilter of;static int W,H;static vector<float>col,alb,nrm,outb;

static inline uint32_t hsh(uint32_t x){x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;}
struct Rng{uint32_t base;int s;int d;
 float n(){static const float A[8]={0.6180339887f,0.7548776662f,0.5698402910f,0.8191725134f,0.6710436067f,0.5497004779f,0.8566748839f,0.7338918566f};
  uint32_t h=hsh(base+d*0x9e3779b9U);float u=h*2.3283064e-10f+s*A[d&7];d++;u-=floorf(u);return u>=1?0.9999999f:u;}};
static void basis(V n,V&t,V&b){float s=copysignf(1.f,n.z),a=-1/(s+n.z),c=n.x*n.y*a;t={1+s*n.x*n.x*a,s*c,-s*n.x};b={c,s+n.y*n.y*a,-n.y};}

static float vnoise(float x,float y){int xi=floorf(x),yi=floorf(y);float fx=x-xi,fy=y-yi;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
 auto h=[](int a,int b){return hsh(a*73856093u^b*19349663u)*2.3283064e-10f;};
 return (h(xi,yi)*(1-fx)+h(xi+1,yi)*fx)*(1-fy)+(h(xi,yi+1)*(1-fx)+h(xi+1,yi+1)*fx)*fy;}

extern "C"{
void pt_init(int w,int h){W=w;H=h;dev=rtcNewDevice(nullptr);od=oidnNewDevice(OIDN_DEVICE_TYPE_CPU);oidnCommitDevice(od);
 size_t n=(size_t)w*h*3;col.assign(n,0);alb.assign(n,0);nrm.assign(n,0);outb.assign(n,0);
 of=oidnNewFilter(od,"RT");
 oidnSetSharedFilterImage(of,"color",col.data(),OIDN_FORMAT_FLOAT3,w,h,0,0,0);
 oidnSetSharedFilterImage(of,"albedo",alb.data(),OIDN_FORMAT_FLOAT3,w,h,0,0,0);
 oidnSetSharedFilterImage(of,"normal",nrm.data(),OIDN_FORMAT_FLOAT3,w,h,0,0,0);
 oidnSetSharedFilterImage(of,"output",outb.data(),OIDN_FORMAT_FLOAT3,w,h,0,0,0);
 oidnSetFilterBool(of,"hdr",true);oidnSetFilterInt(of,"quality",OIDN_QUALITY_BALANCED);oidnCommitFilter(of);}
int pt_mesh(int nv,const float*p,const float*n,const float*uv,int nt,const uint32_t*ix){
 Mesh*m=new Mesh;m->n.assign(n,n+nv*3);if(uv)m->uv.assign(uv,uv+nv*2);m->ix.assign(ix,ix+nt*3);
 RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
 memcpy(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,12,nv),p,nv*12);
 memcpy(rtcSetNewGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,nt),ix,nt*12);
 rtcSetGeometryMask(g,0xffffffff);rtcCommitGeometry(g);m->sc=rtcNewScene(dev);rtcAttachGeometry(m->sc,g);rtcReleaseGeometry(g);rtcCommitScene(m->sc);
 meshes.push_back(m);return meshes.size()-1;}
int pt_tex(int w,int h,const float*d){Tex t;t.w=w;t.h=h;t.d.assign(d,d+w*h*3);texs.push_back(t);return texs.size()-1;}

struct Ctx{RTCScene sc;const Inst*I;const Mat*M;const Light*L;int nL;const Env*E;};
static V envc(const Env&E,V d,bool prim){float t=clampf(d.y*.5f+.5f,0,1);V c=mixv(E.low,E.high,t*t);
 float g=powf(std::max(0.f,dot(d,E.gdir)),E.gpow);c=c+E.glow*g;if(prim)return c;float k=powf(t,1.6f);return c*E.amb+V{1.f,1.f,.96f}*(E.pad*k);}
static V lightLe(const Light&l,float a,float b){float s=l.soft;float w=s>0?sstep(1,1-s,fabsf(a))*sstep(1,1-s,fabsf(b)):1;return l.c*w;}

static V trace(const Ctx&C,V o,V d,float time,Rng&R,V&A,V&N0,int maxd){
 V L{0,0,0},T{1,1,1};bool spec=true,prim=true;int pass=0;bool aux=false;
 for(int dep=0;dep<maxd;){
  RTCRayHit rh;rh.ray={o.x,o.y,o.z,1e-3f,d.x,d.y,d.z,time,1e9f,0xffffffffu,0,0};rh.hit.geomID=RTC_INVALID_GEOMETRY_ID;rh.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;
  rtcIntersect1(C.sc,&rh,nullptr);float th=rh.ray.tfar;
  if(spec&&!prim){int best=-1;float ba=0,bb=0;for(int i=0;i<C.nL;i++){const Light&l=C.L[i];if(l.type!=0)continue;V n=cross(l.u,l.v);float dn=dot(d,n);if(dn>=0)continue;
    float t=dot(l.p-o,n)/dn;if(t<=1e-3f||t>=th)continue;V q=o+d*t-l.p;float a=dot(q,l.u)/dot(l.u,l.u),b=dot(q,l.v)/dot(l.v,l.v);if(fabsf(a)>1||fabsf(b)>1)continue;th=t;best=i;ba=a;bb=b;}
   if(best>=0){V e=lightLe(C.L[best],ba,bb);L=L+T*e;return L;}}
  if(rh.hit.geomID==RTC_INVALID_GEOMETRY_ID){V e=envc(*C.E,d,prim);L=L+T*e;if(!aux){A=A+V{.02f,.03f,.02f};aux=true;}return L;}
  const Inst&I=C.I[rh.hit.instID[0]];const Mat&m=C.M[(int)I.mat];const Mesh&me=*meshes[(int)I.mesh];
  const uint32_t*ix=&me.ix[rh.hit.primID*3];float u=rh.hit.u,v=rh.hit.v,w=1-u-v;
  auto gn=[&](uint32_t k){return V{me.n[k*3],me.n[k*3+1],me.n[k*3+2]};};
  V ln=gn(ix[0])*w+gn(ix[1])*u+gn(ix[2])*v;float M[12];for(int k=0;k<12;k++)M[k]=I.a[k]*(1-time)+I.b[k]*time;
  V r0{M[0],M[1],M[2]},r1{M[4],M[5],M[6]},r2{M[8],M[9],M[10]};
  V c0=cross(r1,r2),c1=cross(r2,r0),c2=cross(r0,r1);
  auto xf=[&](V q){return norm(V{dot(c0,q),dot(c1,q),dot(c2,q)});};
  V n=xf(ln),ng=xf(V{rh.hit.Ng_x,rh.hit.Ng_y,rh.hit.Ng_z});V p=o+d*th;
  if(dot(ng,d)>0)ng=ng*-1.f;if(dot(n,ng)<0)n=n*-1.f;float cv=-dot(n,d);if(cv<0.02f){n=norm(n+d*(-(cv)+-0.02f)*1.f);n=norm(n-d*0.03f);cv=std::max(0.02f,-dot(n,d));}
  if(prim){float f=1-expf(-powf(th/C.E->fogd,2.2f));V hd=d;hd.y=std::max(hd.y,0.f);V bg=envc(*C.E,norm(hd),true);L=L+T*bg*f;T=T*(1-f);}
  V base=m.base;
  if(m.tex>=0&&me.uv.size()){const Tex&t=texs[(int)m.tex];float tu=me.uv[ix[0]*2]*w+me.uv[ix[1]*2]*u+me.uv[ix[2]*2]*v,tv=me.uv[ix[0]*2+1]*w+me.uv[ix[1]*2+1]*u+me.uv[ix[2]*2+1]*v;
   float fx=clampf(tu*t.w-.5f,0,t.w-1.001f),fy=clampf(tv*t.h-.5f,0,t.h-1.001f);int x=fx,y=fy;fx-=x;fy-=y;auto g=[&](int a,int b){const float*q=&t.d[(b*t.w+a)*3];return V{q[0],q[1],q[2]};};
   base=base*((g(x,y)*(1-fx)+g(x+1,y)*fx)*(1-fy)+(g(x,y+1)*(1-fx)+g(x+1,y+1)*fx)*fy);}
  if(spec||m.type!=2)L=L+T*m.emit*(m.type==2||m.tex<0?V{1,1,1}:base);
  if(m.type==2){if(!aux){A=A+V{1,1,1};N0=N0+n;}return L;}
  if(m.type==1){ // vidrio de pared fina
   float F=m.f0+(1-m.f0)*powf(1-cv,5);F=clampf(F*1.6f,0,1);V r=d+n*(2*cv);
   if(prim&&pass<3){ // reflejo aparte, sin azar
    V aa,nn;Rng R2=R;R2.base=hsh(R.base+77+pass);V Lr{0,0,0};
    RTCRayHit q;V ro=p+ng*1e-3f;q.ray={ro.x,ro.y,ro.z,1e-3f,r.x,r.y,r.z,time,1e9f,0xffffffffu,0,0};
    {bool hitL=false;float tb=1e9f;for(int i=0;i<C.nL;i++){const Light&l=C.L[i];if(l.type!=0)continue;V ln2=cross(l.u,l.v);float dn=dot(r,ln2);if(dn>=0)continue;float t=dot(l.p-ro,ln2)/dn;if(t<=0||t>=tb)continue;V qq=ro+r*t-l.p;float a=dot(qq,l.u)/dot(l.u,l.u),b=dot(qq,l.v)/dot(l.v,l.v);if(fabsf(a)>1||fabsf(b)>1)continue;tb=t;Lr=lightLe(l,a,b);hitL=true;}
     if(!hitL)Lr=envc(*C.E,r,false);}
    L=L+T*Lr*F;T=T*(1-F);}
   else if(!prim&&R.n()<F){o=p+ng*1e-3f;d=r;dep++;continue;}
   V tint=m.base;float k=std::min(4.f,1/std::max(.15f,cv));T=T*V{powf(tint.x,k),powf(tint.y,k),powf(tint.z,k)};
   o=p-ng*1e-3f;if(++pass>10)return L;continue;}
  if(!aux){A=A+base;N0=N0+n;aux=true;}
  float rough=m.rough;if(m.noise>0){float q=vnoise(p.x*.9f,p.z*.9f)*.6f+vnoise(p.x*3.7f,p.z*3.7f)*.4f;rough*=1-m.noise*.5f+m.noise*q;}
  if(!prim)rough=std::max(rough,.08f);
  float a=rough*rough;V F0=mixv(V{m.f0,m.f0,m.f0},base,m.metal);
  float Fd=m.f0+(1-m.f0)*powf(1-cv,5);float ps=m.metal>.5f?1.f:clampf(std::max(Fd,.22f),0,.95f);
  V tt,bb;basis(n,tt,bb);prim=false;
  if(R.n()<ps){ // GGX VNDF
   V vl{-dot(d,tt),-dot(d,bb),cv};V vh=norm(V{a*vl.x,a*vl.y,vl.z});float l2=vh.x*vh.x+vh.y*vh.y;V T1=l2>0?V{-vh.y,vh.x,0}*(1/sqrtf(l2)):V{1,0,0},T2=cross(vh,T1);
   float r=sqrtf(R.n()),ph=6.2831853f*R.n(),t1=r*cosf(ph),t2=r*sinf(ph),s=.5f*(1+vh.z);t2=(1-s)*sqrtf(1-t1*t1)+s*t2;
   V nh=T1*t1+T2*t2+vh*sqrtf(std::max(0.f,1-t1*t1-t2*t2));V hl=norm(V{a*nh.x,a*nh.y,std::max(0.f,nh.z)});
   V h=tt*hl.x+bb*hl.y+n*hl.z;float vhd=std::max(0.f,-dot(d,h));V r3=norm(d+h*(2*vhd));float cl=dot(r3,n);if(cl<=0||dot(r3,ng)<=0){r3=norm(r3+ng*(2*std::max(0.f,-dot(r3,ng))+.02f));cl=std::max(.02f,dot(r3,n));}
   float g1=2*cl/(cl+sqrtf(a*a+(1-a*a)*cl*cl));V F=F0+(V{1,1,1}-F0)*powf(1-vhd,5);T=T*F*(g1/ps);
   o=p+ng*1e-3f;d=r3;spec=true;
  }else{T=T*base*((1-Fd)/(1-ps));
   if(C.nL){int i=std::min(C.nL-1,(int)(R.n()*C.nL));const Light&l=C.L[i];V q,le;float gterm;V wi;float dist;float r1=R.n(),r2=R.n();
    if(l.type==0){float aa=r1*2-1,ab=r2*2-1;q=l.p+l.u*aa+l.v*ab;wi=q-p;float d2=dot(wi,wi);dist=sqrtf(d2);wi=wi*(1/dist);V ln2=cross(l.u,l.v);float ar=4*sqrtf(dot(ln2,ln2));float cl=-dot(wi,norm(ln2));le=lightLe(l,aa,ab);gterm=cl>0?cl*ar/d2:0;}
    else{float z=r1*2-1,ph=6.2831853f*r2,rr=sqrtf(1-z*z);q=l.p+V{rr*cosf(ph),rr*sinf(ph),z}*l.r;wi=q-p;float d2=dot(wi,wi);dist=sqrtf(d2);wi=wi*(1/dist);le=l.c;gterm=1/(d2+.02f);}
    float cs=dot(wi,n);if(cs>0&&gterm>0&&dot(wi,ng)>0){RTCRay sr={p.x+ng.x*1e-3f,p.y+ng.y*1e-3f,p.z+ng.z*1e-3f,1e-3f,wi.x,wi.y,wi.z,time,dist-2e-3f,1u,0,0};
     rtcOccluded1(C.sc,&sr,nullptr);if(sr.tfar>0)L=L+T*le*(cs*gterm*C.nL*.31830989f);}}
   float r=sqrtf(R.n()),ph=6.2831853f*R.n();float rx=r*cosf(ph),ry=r*sinf(ph);d=norm(tt*rx+bb*ry+n*sqrtf(std::max(0.f,1-r*r)));o=p+ng*1e-3f;spec=false;}
  dep++;if(dep>=2){float q=std::min(.95f,mx(T));if(R.n()>q)return L;T=T*(1/q);}
 }return L;}

void pt_render(int nI,const float*inst,const float*mats,int nL,const float*lights,const float*cam,const float*env,int spp,int maxd,int seed,float clampv,float*out){
 const Inst*I=(const Inst*)inst;const Mat*M=(const Mat*)mats;RTCScene sc=rtcNewScene(dev);rtcSetSceneBuildQuality(sc,RTC_BUILD_QUALITY_MEDIUM);
 for(int i=0;i<nI;i++){RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_INSTANCE);rtcSetGeometryInstancedScene(g,meshes[(int)I[i].mesh]->sc);
  bool mv=memcmp(I[i].a,I[i].b,48)!=0;rtcSetGeometryTimeStepCount(g,mv?2:1);rtcSetGeometryTransform(g,0,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,I[i].a);if(mv)rtcSetGeometryTransform(g,1,RTC_FORMAT_FLOAT3X4_ROW_MAJOR,I[i].b);
  int ty=(int)M[(int)I[i].mat].type;rtcSetGeometryMask(g,ty==0?1u:2u);rtcCommitGeometry(g);rtcAttachGeometryByID(sc,g,i);rtcReleaseGeometry(g);}
 rtcCommitScene(sc);const Cam*K=(const Cam*)cam;Ctx C{sc,I,M,(const Light*)lights,nL,(const Env*)env};
 #pragma omp parallel for schedule(dynamic,1) collapse(2)
 for(int ty=0;ty<(H+31)/32;ty++)for(int tx=0;tx<(W+31)/32;tx++)
 for(int y=ty*32;y<std::min(H,ty*32+32);y++)for(int x=tx*32;x<std::min(W,tx*32+32);x++){
  V c{0,0,0},A{0,0,0},N{0,0,0};uint32_t b=hsh(hsh(x+y*7919)+seed*1000003);
  for(int s=0;s<spp;s++){Rng R{b,s,0};float jx=R.n(),jy=R.n(),l1=R.n(),l2=R.n(),tm=R.n();
   auto lp=[&](const float a,const float bb){return a*(1-tm)+bb*tm;};
   V P=mixv(K[0].p,K[1].p,tm),Q=mixv(K[0].t,K[1].t,tm);float fov=lp(K[0].fov,K[1].fov),ro=lp(K[0].roll,K[1].roll),ap=lp(K[0].ap,K[1].ap),fo=lp(K[0].foc,K[1].foc);
   V f=norm(Q-P),r=norm(cross(f,V{0,1,0})),u=cross(r,f);V r2=r*cosf(ro)+u*sinf(ro),u2=u*cosf(ro)-r*sinf(ro);
   float k=tanf(fov*.5f);float sx=((x+jx)/W*2-1)*k*W/H,sy=(1-(y+jy)/H*2)*k;V dir=f+r2*sx+u2*sy;V fp=P+dir*fo;
   float rr=sqrtf(l1)*ap,ph=6.2831853f*l2;V o=P+r2*(rr*cosf(ph))+u2*(rr*sinf(ph));V d=norm(fp-o);
   V Lr=trace(C,o,d,tm,R,A,N,maxd);if(!(Lr.x==Lr.x&&Lr.y==Lr.y&&Lr.z==Lr.z))Lr={0,0,0};float m=mx(Lr);if(m>clampv)Lr=Lr*(clampv/m);c=c+Lr;}
  float q=1.f/spp;size_t i=((size_t)y*W+x)*3;col[i]=c.x*q;col[i+1]=c.y*q;col[i+2]=c.z*q;alb[i]=std::min(1.f,A.x*q);alb[i+1]=std::min(1.f,A.y*q);alb[i+2]=std::min(1.f,A.z*q);nrm[i]=N.x*q;nrm[i+1]=N.y*q;nrm[i+2]=N.z*q;}
 rtcReleaseScene(sc);oidnExecuteFilter(of);memcpy(out,outb.data(),outb.size()*4);}

// ---------- revelado: bloom, viñeta, curva filmica, escalado, grano ----------
static void blur(vector<float>&a,int w,int h,float s){int r=std::max(1,(int)ceilf(s*2.5f));vector<float>k(r+1);float t=0;for(int i=0;i<=r;i++){k[i]=expf(-.5f*i*i/(s*s));t+=i?2*k[i]:k[i];}for(auto&v:k)v/=t;vector<float>b(a.size());
 #pragma omp parallel for
 for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int c=0;c<3;c++){float v=0;for(int i=-r;i<=r;i++)v+=k[abs(i)]*a[(y*w+std::min(w-1,std::max(0,x+i)))*3+c];b[(y*w+x)*3+c]=v;}
 #pragma omp parallel for
 for(int y=0;y<h;y++)for(int x=0;x<w;x++)for(int c=0;c<3;c++){float v=0;for(int i=-r;i<=r;i++)v+=k[abs(i)]*b[(std::min(h-1,std::max(0,y+i))*w+x)*3+c];a[(y*w+x)*3+c]=v;}}
static float cub(float x){x=fabsf(x);const float a=-.6f;return x<1?((a+2)*x-(a+3))*x*x+1:x<2?a*(((x-5)*x+8)*x-4):0;}
void pt_grade(const float*in,int w,int h,int ow,int oh,float expo,float bloom,float vig,float grain,int seed,float fade,uint8_t*out){
 int bw=w/4,bh=h/4;vector<float>s(bw*bh*3);
 #pragma omp parallel for
 for(int y=0;y<bh;y++)for(int x=0;x<bw;x++)for(int c=0;c<3;c++){float v=0;for(int j=0;j<4;j++)for(int i=0;i<4;i++)v+=in[((y*4+j)*w+x*4+i)*3+c];s[(y*bw+x)*3+c]=v/16;}
 vector<float>b1=s,b2=s;blur(b1,bw,bh,2.2f);blur(b2,bw,bh,11);
 #pragma omp parallel for
 for(int y=0;y<oh;y++){float sy=(y+.5f)*h/oh-.5f;int y0=floorf(sy);float wy[4];for(int j=0;j<4;j++)wy[j]=cub(sy-(y0-1+j));
  for(int x=0;x<ow;x++){float sx=(x+.5f)*w/ow-.5f;int x0=floorf(sx);float wx[4];for(int i=0;i<4;i++)wx[i]=cub(sx-(x0-1+i));
   float c[3]={0,0,0};float lo[3]={1e9,1e9,1e9},hi[3]={-1e9,-1e9,-1e9};
   for(int j=0;j<4;j++)for(int i=0;i<4;i++){const float*q=&in[(std::min(h-1,std::max(0,y0-1+j))*w+std::min(w-1,std::max(0,x0-1+i)))*3];float ww=wx[i]*wy[j];for(int k=0;k<3;k++){float v=q[k]/(1+q[k]);c[k]+=v*ww;if(i>0&&i<3&&j>0&&j<3){lo[k]=std::min(lo[k],v);hi[k]=std::max(hi[k],v);}}}
   float bx=(x+.5f)*bw/ow-.5f,by=(y+.5f)*bh/oh-.5f;int ix=clampf(floorf(bx),0,bw-2),iy=clampf(floorf(by),0,bh-2);float fx=clampf(bx-ix,0,1),fy=clampf(by-iy,0,1);
   float nx=(x+.5f)/ow*2-1,ny=(y+.5f)/oh*2-1;float vg=1-vig*sstep(.35f,1.5f,sqrtf(nx*nx*.75f+ny*ny*.8f));float o[3];
   for(int k=0;k<3;k++){float v=clampf(c[k],lo[k]-.03f,hi[k]+.03f);v=clampf(v,0,.9995f);v=v/(1-v);auto g=[&](vector<float>&B){return (B[(iy*bw+ix)*3+k]*(1-fx)+B[(iy*bw+ix+1)*3+k]*fx)*(1-fy)+(B[((iy+1)*bw+ix)*3+k]*(1-fx)+B[((iy+1)*bw+ix+1)*3+k]*fx)*fy;};
    v=v*(1-bloom)+bloom*(.55f*g(b1)+.45f*g(b2))*1.6f;o[k]=v*expo*vg*fade;}
   float lum=.2126f*o[0]+.7152f*o[1]+.0722f*o[2];float ds=sstep(1.2f,7.f,lum)*.55f;
   uint32_t hh=hsh(hsh(x+y*10007)+seed*7919u);float g1=(hh&0xffff)/65535.f+(hh>>16)/65535.f-1.f;
   for(int k=0;k<3;k++){float v=o[k]*(1-ds)+lum*ds;v=(v*(2.51f*v+.03f))/(v*(2.43f*v+.59f)+.14f);v=clampf(v,0,1);v=v*(.80f+.20f*sstep(0,.32f,v));v=v<=.0031308f?12.92f*v:1.055f*powf(v,1/2.4f)-.055f;
    v+=g1*grain*(.45f+.55f*(1-v));out[(y*ow+x)*3+k]=(uint8_t)clampf(v*255+.5f,0,255);}}}}
}
