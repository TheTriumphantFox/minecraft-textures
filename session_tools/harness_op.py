SP='/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/'
h=open(SP+'onepiece-preview.html').read()
HEAD='<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><style>[hidden]{display:none!important}</style>'
open(SP+'local.html','w').write(HEAD+h)
marker='<script>\nconst TEX ='
assert h.count(marker)==1
# real WebGL, real three.js: wrap the renderer only to reach it from the test
wrap='''<script>window.__errs=[];addEventListener('error',e=>__errs.push(e.message||String(e)));
const R0=THREE.WebGLRenderer;THREE.WebGLRenderer=function(o){const r=new R0(o);window.__r=r;const f=r.render.bind(r);r.render=(s,c)=>{window.__s=s;window.__c=c;f(s,c)};return r};</script>
'''
report='''<script>
addEventListener('load',()=>{
 const R={errs:__errs};
 const box=document.createElement('div');box.style.cssText='position:fixed;inset:0;z-index:99;background:#8fb6ff;color:#000;font:15px/1.4 monospace;padding:10px;overflow:hidden';
 const pre=document.createElement('pre');pre.style.cssText='white-space:pre-wrap;margin:0';box.append(pre);
 if(!window.__r){R.webgl='renderer failed, fallback path';R.posterShown=!document.getElementById('poster').hidden;R.posterLoaded=document.getElementById('poster').naturalWidth;}
 else{
  const gl=__r.getContext();R.webgl=gl.getParameter(gl.VERSION);
  const snap=()=>{__r.render(__s,__c);const c=document.createElement('canvas');c.width=__r.domElement.width;c.height=__r.domElement.height;const x=c.getContext('2d');x.drawImage(__r.domElement,0,0);const d=x.getImageData(0,0,c.width,c.height).data;let n=0,s=0;for(let i=0;i<d.length;i+=4){if(d[i+3]>0){n++;s=(s*31+d[i]+d[i+1]*7+d[i+2]*13)|0}}let semi=0;for(let i=3;i<d.length;i+=4){if(d[i]>0&&d[i]<255)semi++}c.style.cssText='width:48%;margin:4px;border:1px solid #000';box.append(c);return{drawn:n,semi,hash:s}};
  R.loaded=__s.children.filter(m=>m.material.map.image&&m.material.map.image.complete).length+'/'+__s.children.length;
  const o=snap();document.getElementById('set-anime').click();const a=snap();document.getElementById('set-vanilla').click();const v=snap();document.getElementById('set-onepiece').click();const o2=snap();
  R.onepiece=o;R.anime=a;R.vanilla=v;R.allDifferent=new Set([o.hash,a.hash,v.hash]).size===3;R.backToSamePicture=o.hash===o2.hash;
  R.pressed=document.getElementById('set-onepiece').getAttribute('aria-pressed');
  document.getElementById('cam-ore').click();R.ore=document.getElementById('cam-ore').getAttribute('aria-pressed');
  R.errsAfter=__errs;
 }
 R.broken=[...document.images].filter(i=>i.src&&i.complete&&!i.naturalWidth).length;
 pre.textContent=JSON.stringify(R);document.body.append(box);
});
</script>'''
open(SP+'gltest.html','w').write(HEAD+h.replace(marker,wrap+marker)+report)
