import sys,zipfile,os
sys.path.insert(0,'/home/hm/Projects/minecraft-textures/session_tools/mob')
sys.dont_write_bytecode=True
import preview as PV
from PIL import Image,ImageDraw
S=sys.argv[1]
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
T='pack/assets/minecraft/textures/'
import json
for f in ('more.json','models.json'):
    PV.M.update(json.load(open('/home/hm/Projects/minecraft-textures/session_tools/mob/'+f)))
keys=set(PV.M)
print(sorted(keys))
want=[]
for key,rel in (('CreeperModel','entity/creeper/creeper'),('ZombieModel','entity/zombie/zombie'),('SkeletonModel','entity/skeleton/skeleton'),('HumanoidModel','entity/zombie/zombie'),('VillagerModel','entity/villager/villager'),('PigModel','entity/pig/pig_temperate'),('SheepModel','entity/sheep/sheep'),('SpiderModel','entity/spider/spider'),('WolfModel','entity/wolf/wolf'),('IronGolemModel','entity/iron_golem/iron_golem'),('EndermanModel','entity/enderman/enderman'),('PlayerModel','entity/player/wide/steve')):
    if key in keys and f'assets/minecraft/textures/{rel}.png' in J.namelist(): want.append((key,rel))
print(want)
if not want: sys.exit()
sz=210
W=Image.new('RGB',(len(want)*sz,2*sz),(143,182,255))
for i,(k,rel) in enumerate(want):
    vp=f'{S}/v/{rel.replace("/","_")}.png'; open(vp,'wb').write(J.read(f'assets/minecraft/textures/{rel}.png'))
    for r,p in enumerate((vp,T+rel+'.png')):
        try:
            im=PV.render(k,p,35,size=sz); W.paste(im,(i*sz,r*sz),im)
        except Exception as e: print(k,e)
W.save(S+'/m_review.png'); print(W.size)
