import zipfile,io,json,sys,collections
from PIL import Image
P='assets/minecraft/textures/'
SCALE={"block":8,"item":8,"entity":4,"particle":4,"painting":4,"mob_effect":4,"gui":4,"environment":4,"colormap":1}
jar=zipfile.ZipFile(sys.argv[1]); pk=zipfile.ZipFile(sys.argv[2]); js=set(jar.namelist())
print(json.loads(pk.read('pack.mcmeta')))
bad=collections.defaultdict(list); n=0
for e in pk.namelist():
    if e.endswith('/') or not e.startswith(P): continue
    if e not in js: bad['not in 1.21.1'].append(e); continue
    if e.endswith('.mcmeta'): json.loads(pk.read(e)); continue
    n+=1
    a=Image.open(io.BytesIO(pk.read(e))); b=Image.open(io.BytesIO(jar.read(e)))
    s=SCALE[e[len(P):].split('/')[0]]
    if a.size!=(b.size[0]*s,b.size[1]*s) and not ('/sprites/hud/' in e and a.size==(b.size[0]*8,b.size[1]*8)): bad['size'].append((e,a.size,b.size))
    if a.mode!='RGBA': bad['mode'].append((e,a.mode))
    # vanilla animation present but pack lacks mcmeta
    if e+'.mcmeta' in js and e+'.mcmeta' not in pk.namelist(): bad['missing mcmeta'].append(e)
print(n,'pngs checked'); 
for k,v in bad.items(): print(k,len(v),v[:5])
cats=('block','item','entity','particle','painting','mob_effect','gui')
miss=[x for x in js if x.startswith(P) and x.endswith('.png') and x.split('/')[3] in cats and x not in set(pk.namelist()) and '/title/background/' not in x]
print('uncovered vanilla:',len(miss),sorted(miss)[:10])
