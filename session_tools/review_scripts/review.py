import zipfile,os,io,sys,json,re
from PIL import Image,ImageDraw
S=sys.argv[1]
T='pack/assets/minecraft/textures/'
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
van=lambda rel:Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/{rel}.png'))).convert('RGBA')
new=lambda rel:Image.open(T+rel+'.png').convert('RGBA')
BG=(90,120,170)
def label(d,x,y,t): d.text((x,y),t,fill=(255,255,255))
# 1 orientation pairs
P='iron_sword iron_pickaxe iron_axe iron_shovel iron_hoe iron_spear iron_spear_in_hand mace trident bow bow_pulling_2 crossbow_standby crossbow_arrow fishing_rod fishing_rod_cast carrot_on_a_stick warped_fungus_on_a_stick shears flint_and_steel brush arrow feather goat_horn spider_eye name_tag sulfur_spike mangrove_propagule leather_boots lingering_potion splash_potion nether_sprouts stick blaze_rod breeze_rod bone torchflower_seeds saddle lead wolf_armor iron_horse_armor iron_nautilus_armor elytra pointed_dripstone sea_pickle pitcher_plant kelp bamboo sugar_cane'.split()
c=64
W=Image.new('RGB',(12*(2*c+6),((len(P)+11)//12)*(c+12)),BG);d=ImageDraw.Draw(W)
for i,n in enumerate(P):
    x,y=(i%12)*(2*c+6),(i//12)*(c+12)
    v=van('item/'+n).resize((c,c),Image.NEAREST);o=new('item/'+n).resize((c,c),Image.BOX)
    W.paste(v,(x,y),v);W.paste(o,(x+c,y),o);label(d,x,y+c,n[:20])
W.save(S+'/r_pairs.png')
# 2 edge clip zoom at native 128
E_=['bow','bow_pulling_0','oak_sign','oak_hanging_sign','name_tag','ender_dragon_spawn_egg','allay_spawn_egg','axolotl_spawn_egg','spider_spawn_egg','ghast_spawn_egg','tadpole_spawn_egg','iron_sword','apple','iron_helmet','iron_axe','diamond_pickaxe']
W=Image.new('RGB',(8*132,2*132),BG)
for i,n in enumerate(E_):
    im=new('item/'+n);W.paste(im,((i%8)*132+2,(i//8)*132+2),im)
W.save(S+'/r_edge.png')
# 3 every item, by name, skipping frames shown elsewhere
names=sorted(f[:-4] for f in os.listdir(T+'item'))
names=[n for n in names if not re.match(r'(clock|compass|recovery_compass|light)_\d+$',n)]
c=68;cols=22;per=cols*9
for pg,start in enumerate(range(0,len(names),per)):
    L=names[start:start+per];rows=(len(L)+cols-1)//cols
    W=Image.new('RGB',(cols*(c+3),rows*(c+10)),(118,120,126));d=ImageDraw.Draw(W)
    for i,n in enumerate(L):
        im=new('item/'+n).resize((c,c),Image.BOX);x,y=(i%cols)*(c+3),(i//cols)*(c+10)
        W.paste(im,(x,y),im);d.text((x,y+c-1),n.replace('_spawn_egg','').replace('_armor_trim_smithing_template','').replace('_pottery_sherd','')[:11],fill=(255,255,255))
    W.save(f'{S}/r_all{pg}.png');print('page',pg,len(L))
# 4 animated dials
W=Image.new('RGB',(32*34,4*34+4),(139,139,139))
for i in range(64):
    im=new(f'item/clock_{i:02}').resize((32,32),Image.BOX);W.paste(im,((i%32)*34,(i//32)*34),im)
for i in range(32):
    im=new(f'item/compass_{i:02}').resize((32,32),Image.BOX);W.paste(im,(i*34,68),im)
    im=new(f'item/recovery_compass_{i:02}').resize((32,32),Image.BOX);W.paste(im,(i*34,102),im)
W.save(S+'/r_dials.png')
# 5 HUD mock at the size the game draws it (scale 2): hearts, food, hotbar, xp, inventory
G='gui/sprites/hud/'
gs=lambda p,sz:new(p).resize(sz,Image.BOX)
M=Image.new('RGB',(760,520),(120,170,230))
hb=new(G+'hotbar');M.paste(hb.resize((364,44),Image.BOX),(20,300),hb.resize((364,44),Image.BOX))
for i,n in enumerate('iron_sword iron_pickaxe bread cooked_beef water_bucket compass_16 clock_00 torch'.split()):
    p='item/'+n
    if not os.path.exists(T+p+'.png'): p='block/torch'
    im=new(p).resize((32,32),Image.BOX);M.paste(im,(26+i*40,306),im)
for i in range(10):
    x=20+i*16
    for name,yy in (('heart/container',270),('heart/full',270)):
        im=new(G+name).resize((18,18),Image.BOX);M.paste(im,(x,yy),im)
    for name,yy in (('food_empty',270),('food_full',270)):
        im=new(G+name).resize((18,18),Image.BOX);M.paste(im,(x+200,yy),im)
for name in ('experience_bar_background',):
    im=new(G+name).resize((364,10),Image.BOX);M.paste(im,(20,288),im)
inv=new('gui/container/inventory');iw=inv.crop((0,0,176*4,166*4)).resize((352,332),Image.BOX);M.paste(iw,(400,10),iw)
cr=new('gui/container/crafting_table');cw=cr.crop((0,0,176*4,166*4)).resize((352,332),Image.BOX);M.paste(cw,(400,350) if False else (20,10) if False else (400,350),cw)
b=new('gui/sprites/widget/button');bb=b.resize((360,40),Image.BOX);M.paste(bb,(20,360),bb)
b=new('gui/sprites/widget/button_highlighted');bb=b.resize((360,40),Image.BOX);M.paste(bb,(20,410),bb)
M.save(S+'/r_hud.png')
