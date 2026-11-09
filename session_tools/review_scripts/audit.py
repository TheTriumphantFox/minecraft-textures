import zipfile,os,io,json,collections,hashlib,re,struct
from PIL import Image
import numpy as np
Z=zipfile.ZipFile('OnePiece-Style-Full-128.zip')
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
print('zip test',Z.testzip(),'entries',len(Z.namelist()),'root',sorted({n.split('/')[0] for n in Z.namelist()}), 'pack.png' in Z.namelist())
print(Z.read('pack.mcmeta').decode())
pngs=[n for n in Z.namelist() if n.endswith('.png') and n.startswith('assets/')]
pi=Image.open(io.BytesIO(Z.read('pack.png')));print('pack.png',pi.size,pi.mode)
modes=collections.Counter();blank=[];bad=[];hashes=collections.defaultdict(list);nonpow=collections.Counter()
SC={"block":8,"item":8,"entity":4,"particle":4,"painting":4,"mob_effect":4,"gui":4,"environment":4,"colormap":1}
sizebad=[];notinjar=[]
for n in pngs:
    b=Z.read(n)
    try: im=Image.open(io.BytesIO(b)); im.load()
    except Exception as e: bad.append((n,str(e))); continue
    modes[im.mode]+=1
    a=np.array(im.convert('RGBA'))
    if a[...,3].max()==0: blank.append(n)
    hashes[hashlib.md5(a.tobytes()).hexdigest()].append(n)
    cat=n.split('/')[3]
    if n not in J.namelist(): notinjar.append(n); continue
    v=Image.open(io.BytesIO(J.read(n)))
    if im.size!=(v.width*SC[cat],v.height*SC[cat]): sizebad.append((n,im.size,v.size))
    if a.dtype!=np.uint8: bad.append(n)
print('png',len(pngs),'modes',modes,'unreadable',bad[:5],'fully transparent',len(blank),[b.split('textures/')[1] for b in blank][:30])
print('not in jar',notinjar[:5],'size mismatch',len(sizebad),sizebad[:8])
# blank in pack but not vanilla
reallyblank=[b for b in blank if np.array(Image.open(io.BytesIO(J.read(b))).convert('RGBA'))[...,3].max()>0] if blank else []
print('blank that vanilla draws',reallyblank[:20])
dups=[v for v in hashes.values() if len(v)>1]
items_d=[[x.split('item/')[1][:-4] for x in v] for v in dups if all('/item/' in x for x in v)]
print('dup groups',len(dups),'item-only',len(items_d)); print(items_d[:40])
# items vs vanilla: footprint
rows=[]
TEX='assets/minecraft/textures/item/'
for n in pngs:
    if not n.startswith(TEX): continue
    name=n[len(TEX):-4]
    v=np.array(Image.open(io.BytesIO(J.read(n))).convert('RGBA'))[...,3]>0
    o=Image.open(io.BytesIO(Z.read(n))).convert('RGBA')
    A=np.array(o)[...,3]
    aa=np.array(Image.fromarray(A).resize(v.shape[::-1],Image.BOX))>127
    iou=(v&aa).sum()/max(1,(v|aa).sum())
    def cm(m):
        y,x=np.nonzero(m); return (x.mean()/m.shape[1],y.mean()/m.shape[0]) if len(x) else (.5,.5)
    cv,co=cm(v),cm(aa)
    shift=np.hypot(cv[0]-co[0],cv[1]-co[1])
    edge=(A[0]>0).sum()+(A[-1]>0).sum()+(A[:,0]>0).sum()+(A[:,-1]>0).sum()
    vedge=v[0].sum()+v[-1].sum()+v[:,0].sum()+v[:,-1].sum()
    rows.append((name,iou,shift,edge,vedge,v.mean(),aa.mean()))
rows.sort(key=lambda r:r[1])
print('lowest overlap with vanilla silhouette (name iou shift cover_v cover_new):')
print(' '.join(f"{r[0]}:{r[1]:.2f}/{r[2]:.2f}" for r in rows[:60]))
print('largest centre shift:',' '.join(f"{r[0]}:{r[2]:.2f}" for r in sorted(rows,key=lambda r:-r[2])[:30]))
clip=sorted([r for r in rows if r[3]>6],key=lambda r:-r[3])
print('touching texture edge >6px:',len(clip),' '.join(f"{r[0]}:{r[3]}" for r in clip[:50]))
# layered alignment and trim
for piece in ('helmet','chestplate','leggings','boots'):
    t=np.array(Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/trims/items/{piece}_trim.png'))).convert('RGBA'))[...,3]>0
    out={}
    for mat in ('leather','chainmail','copper','iron','golden','diamond','netherite','turtle'):
        if mat=='turtle' and piece!='helmet': continue
        A=Image.open(io.BytesIO(Z.read(f'{TEX}{mat}_{piece}.png'))).convert('RGBA').getchannel('A').resize((16,16),Image.BOX)
        out[mat]=int((t&~(np.array(A)>127)).sum())
    print('trim outside',piece,int(t.sum()),out)
# block models etc. that borrow item textures
use=collections.defaultdict(set)
for n in J.namelist():
    if n.startswith('assets/minecraft/models/') and not n.startswith('assets/minecraft/models/item/') and n.endswith('.json'):
        for m in re.findall(r'"(?:minecraft:)?(item/[a-z0-9_/]+)"',J.read(n).decode()): use[m].add(n.split('/')[-1])
print('non-item models using item textures',{k:sorted(v)[:3] for k,v in list(use.items())[:30]})
# atlas-like totals
tot=collections.Counter()
for n in pngs:
    w,h=struct.unpack('>II',Z.read(n)[16:24]); tot[n.split('/')[3]]+=w*h
print('megapixels',{k:round(v/1e6,1) for k,v in tot.items()},'zip MB',round(os.path.getsize('OnePiece-Style-Full-128.zip')/1e6,1))
