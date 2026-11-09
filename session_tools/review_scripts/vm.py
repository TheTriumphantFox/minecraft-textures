import zipfile,os,io,sys
from PIL import Image,ImageDraw
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
L='''furnace_front furnace_front_on furnace_side furnace_top blast_furnace_front blast_furnace_front_on blast_furnace_side blast_furnace_top smoker_front smoker_front_on smoker_side smoker_top smoker_bottom dispenser_front dispenser_front_vertical dropper_front dropper_front_vertical crafting_table_front crafting_table_side crafting_table_top anvil anvil_top chipped_anvil_top damaged_anvil_top bookshelf jack_o_lantern carved_pumpkin pumpkin_side pumpkin_top tnt_side tnt_top tnt_bottom observer_front observer_back observer_back_on observer_side observer_top note_block jukebox_side jukebox_top barrel_side barrel_top barrel_top_open barrel_bottom loom_front loom_side loom_top loom_bottom cartography_table_side1 cartography_table_side2 cartography_table_side3 cartography_table_top fletching_table_front fletching_table_side fletching_table_top smithing_table_front smithing_table_side smithing_table_top smithing_table_bottom beehive_front beehive_front_honey beehive_side beehive_end bee_nest_front bee_nest_front_honey bee_nest_side bee_nest_top bee_nest_bottom piston_side piston_top piston_top_sticky piston_bottom piston_inner crafter_north crafter_north_crafting crafter_east crafter_east_crafting crafter_east_triggered crafter_south crafter_south_triggered crafter_west crafter_west_crafting crafter_west_triggered crafter_top crafter_top_crafting crafter_top_triggered crafter_bottom redstone_lamp redstone_lamp_on target_side target_top lodestone_side lodestone_top'''.split()
for n in L:
    p=f'assets/minecraft/textures/block/{n}.png'
    if p not in J.namelist(): print('MISSING',n); continue
    im=Image.open(io.BytesIO(J.read(p)))
    if im.size!=(16,16): print(n,im.size,(J.read(p+'.mcmeta').decode().replace('\n','').replace(' ','')[:70] if p+'.mcmeta' in J.namelist() else ''))
c=64;cols=18;rows=(len(L)+cols-1)//cols
W=Image.new('RGB',(cols*(c+4),rows*(c+10)),(40,110,200));d=ImageDraw.Draw(W)
for i,n in enumerate(L):
    p=f'assets/minecraft/textures/block/{n}.png'
    if p not in J.namelist(): continue
    im=Image.open(io.BytesIO(J.read(p))).convert('RGBA'); im=im.crop((0,0,16,16)).resize((c,c),Image.NEAREST)
    x,y=(i%cols)*(c+4),(i//cols)*(c+10);W.paste(im,(x,y),im);d.text((x,y+c-1),n[:11],fill=(255,255,255))
W.save(sys.argv[1]);print(len(L),W.size)
