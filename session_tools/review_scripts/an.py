import zipfile,os,json,io,re,math,collections
from PIL import Image
import numpy as np
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
tinted=collections.defaultdict(set)
def walk(o):
    if isinstance(o,dict):
        if o.get('type') in('minecraft:model','model') and 'model' in o:
            yield o.get('model'),o.get('tints') or []
        for v in o.values(): yield from walk(v)
    elif isinstance(o,list):
        for v in o: yield from walk(v)
def model(m):
    n='assets/minecraft/models/'+m.split(':')[-1]+'.json'
    return json.loads(J.read(n)) if n in J.namelist() else None
custom=collections.defaultdict(set)
for n in J.namelist():
    if not re.match(r'assets/minecraft/items/.*\.json',n): continue
    d=json.loads(J.read(n))
    for m,t in walk(d):
        md=model(m)
        if not md: continue
        tx=md.get('textures',{}); parent=md.get('parent','')
        if 'elements' in md or (parent and 'generated' not in parent and 'handheld' not in parent and 'layer0' not in tx):
            for v in tx.values():
                if isinstance(v,str) and 'item/' in v: custom[v.split(':')[-1]].add(m)
        for i,_ in enumerate(t):
            v=tx.get(f'layer{i}')
            if v: tinted[v.split(':')[-1]].add(n.split('/')[-1])
print('TINTED',sorted(k[5:] for k in tinted if k.startswith('item/')))
print('CUSTOM',dict(list(custom.items())[:20]))
def top(f):
    return Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{f}.png'))).convert('RGBA')
def ang(f,pred):
    a=np.array(top(f)).astype(int); m=pred(a); ys,xs=np.nonzero(m)
    if not len(xs): return None
    return round(math.degrees(math.atan2(xs.mean()-7.5,-(ys.mean()-7.5)))%360)
red=lambda a:(a[...,0]>170)&(a[...,1]<80)&(a[...,2]<80)&(a[...,3]>0)
print('compass',[ang(f'compass_{i:02}',red) for i in range(0,32,4)])
cy=lambda a:(a[...,1]>180)&(a[...,0]<120)&(a[...,2]>150)
print('recovery',[ang(f'recovery_compass_{i:02}',cy) for i in range(0,32,4)])
yl=lambda a:(a[...,0]>230)&(a[...,1]>200)&(a[...,2]<120)&(np.hypot(*np.indices(a.shape[:2])-7.5)<6)
print('clock sun',[ang(f'clock_{i:02}',yl) for i in range(0,64,8)])
for n in ['bundle_open_back','bundle_open_front','spyglass_model','filled_map','firework_star_overlay','black_cushion']:
    im=top(n);print(n,im.size)
for f in ('assets/minecraft/items/bundle.json','assets/minecraft/models/item/bundle_open_front.json','assets/minecraft/models/item/bundle_open_back.json','assets/minecraft/models/item/filled_map.json','assets/minecraft/models/item/black_cushion.json','assets/minecraft/models/item/spyglass_in_hand.json'):
    if f in J.namelist(): print(f,J.read(f).decode().replace('\n','').replace(' ','')[:300])
