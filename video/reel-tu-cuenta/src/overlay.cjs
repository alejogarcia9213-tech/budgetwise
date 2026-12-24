// node overlay.cjs [a b] -> ../build/ov/NNNNN.png  |  node overlay.cjs stills 10,100,... -> ../build/ovs
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');const root=path.join(__dirname,'..');
const MT={'.html':'text/html','.json':'application/json','.png':'image/png'};
const sv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':MT[path.extname(f)]||'text/plain'});r.end(d)})});
sv.listen(0,async()=>{
 const b=await chromium.launch(),av=process.argv,list=av[2]=='stills'?av[3].split(',').map(Number):null,O=root+'/build/'+(list?'ovs':'ov');fs.mkdirSync(O,{recursive:true});
 const A=list?0:+(av[2]||0),B=list?0:+(av[3]||1440),K=list?1:3,n=Math.ceil((B-A)/K);
 await Promise.all([...Array(K).keys()].map(async k=>{const p=await b.newPage({viewport:{width:1080,height:1920}});await p.goto(`http://127.0.0.1:${sv.address().port}/src/overlay.html`);
  const wide=await p.evaluate(()=>init());if(!k)console.log('lineas muy anchas:',JSON.stringify(wide));
  const fr=list||[...Array(n).keys()].map(i=>A+k*n+i).filter(f=>f<B);let last='',lp='';
  for(const f of fr){const s=await p.evaluate(f=>seek(f),f),o=`${O}/${String(f).padStart(5,'0')}.png`;if(s===last)fs.copyFileSync(lp,o);else await p.screenshot({path:o,omitBackground:true});last=s;lp=o}}));
 await b.close();sv.close()});
