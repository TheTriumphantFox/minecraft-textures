import json,sys,io,zipfile
from pathlib import Path
from PIL import Image,ImageDraw
sys.dont_write_bytecode=True
import preview as P
P.M.update(json.load(open('/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/more.json')))
for p in P.M['VillagerModel']['parts']:
    print(p['part'],[round(x,2) for x in p['pose'][:3]],[(c['o'],c['d'],c['uv'],c['grow']) for c in p['cubes']])
z=zipfile.ZipFile(Path.home()/'.minecraft/versions/26.3/26.3.jar')
def van(p): return Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/entity/{p}.png'))).convert('RGBA')
T=Path('/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures/entity')
def mine(p): return Image.open(T/(p+'.png')).convert('RGBA')
def stack(fn,ps):
    b=None
    for p in ps:
        im=fn(p); b=im if b is None else Image.alpha_composite(b,im)
    return b
L=['villager/villager','villager/type/plains','villager/profession/farmer']
stack(van,L).save('c_v.png'); stack(mine,L).save('c_m.png')
van('creeper/creeper').save('c_cv.png'); mine('creeper/creeper').save('c_cm.png')
E=[('VillagerModel','c_v.png',0,'VANILLA farmer'),('VillagerModel','c_m.png',0,'pack farmer'),('VillagerModel','c_v.png',40,'VANILLA farmer'),('VillagerModel','c_m.png',40,'pack farmer'),('CreeperModel','c_cv.png',0,'VANILLA creeper'),('CreeperModel','c_cm.png',0,'pack creeper')]
S=320
s=Image.new('RGBA',(6*S,S+18),(143,182,255,255)); d=ImageDraw.Draw(s)
for i,(m,t,y,l) in enumerate(E):
    s.alpha_composite(P.render(m,t,y,size=S),(i*S,18)); d.text((i*S+6,3),l,fill=(16,32,58,255))
s.convert('RGB').save('ctl.png')
