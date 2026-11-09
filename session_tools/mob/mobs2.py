import json,sys
from pathlib import Path
from PIL import Image,ImageDraw
sys.dont_write_bytecode=True
import preview as P
P.M.update(json.load(open('/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/more.json')))
T=Path('/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures/entity')
def layered(paths,out):
    base=None
    for p in paths:
        im=Image.open(T/(p+'.png')).convert('RGBA')
        base=im if base is None else Image.alpha_composite(base,im)
    base.save(out); return out
def v(prof,typ='plains',name=None):
    return layered(['villager/villager','villager/type/'+typ,'villager/profession/'+prof],'/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/l_%s_%s.png'%(prof,typ))
def zv(prof):
    return layered(['zombie_villager/zombie_villager','zombie_villager/type/plains','zombie_villager/profession/'+prof],'/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/z_%s.png'%prof)
import glob
E=[('VillagerModel',layered(['villager/villager'],'/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/l_base.png'),0,'villager base'),('VillagerModel',v('farmer'),0,'farmer, front'),('VillagerModel',v('farmer'),40,'farmer, angle'),('VillagerModel',v('librarian'),40,'librarian'),
('VillagerModel',v('armorer','desert'),40,'armorer, desert'),('VillagerModel',v('weaponsmith','snow'),40,'weaponsmith, snow'),('ZombieVillagerModel',zv('farmer'),40,'zombie villager'),('IronGolemModel',T/'iron_golem/iron_golem.png',40,'iron golem'),
('CreeperModel',T/'creeper/creeper.png',30,'creeper'),('PigModel',T/'pig/pig_temperate.png',40,'pig'),('SkeletonModel',T/'skeleton/skeleton.png',30,'skeleton'),('AdultWolfModel',T/'wolf/wolf.png',40,'wolf')]
S=330
s=Image.new('RGBA',(4*S,3*(S+18)),(143,182,255,255)); d=ImageDraw.Draw(s)
for i,(m,t,y,l) in enumerate(E):
    try:
        im=P.render(m,t,y,size=S)
        s.alpha_composite(im,((i%4)*S,(i//4)*(S+18)+18))
    except Exception as e:
        l+=' ERR '+str(e)[:50]
    d.text(((i%4)*S+6,(i//4)*(S+18)+3),l,fill=(16,32,58,255))
s.convert('RGB').save('/tmp/claude-1000/-home-hm-Projects-minecraft-textures/46c36e32-55f4-4c4b-b0ca-92cb938cbe35/scratchpad/mob/mobs2.png')
