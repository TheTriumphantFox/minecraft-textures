import zipfile,os,io,sys
from PIL import Image,ImageDraw
S=sys.argv[1]
T='pack/assets/minecraft/textures/'
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
van=lambda r:Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/{r}.png'))).convert('RGBA')
new=lambda r:Image.open(T+r+'.png').convert('RGBA')
BG=(90,120,170)
def pairs(names,out,c=120,cols=8,bg=BG,fit=Image.NEAREST):
    rows=(len(names)+cols-1)//cols
    W=Image.new('RGB',(cols*(2*c+6),rows*(c+12)),bg);d=ImageDraw.Draw(W)
    for i,n in enumerate(names):
        x,y=(i%cols)*(2*c+6),(i//cols)*(c+12)
        v=van(n);o=new(n)
        if v.height>v.width: v=v.crop((0,0,v.width,v.width));o=o.crop((0,0,o.width,o.width))
        v=v.resize((c,c),Image.NEAREST);o=o.resize((c,c),Image.BOX)
        W.paste(v,(x,y),v);W.paste(o,(x+c,y),o);d.text((x,y+c),n.split('/',1)[1][:34],fill=(255,255,255))
    W.save(f'{S}/{out}')
pairs(['item/'+n for n in 'brush goat_horn sulfur_spike mangrove_propagule shears name_tag spider_eye wolf_armor'.split()],'z_items.png')
pairs(['environment/celestial/sun','environment/celestial/moon/full_moon','environment/celestial/moon/waxing_crescent','environment/celestial/moon/new_moon','gui/sprites/hud/hotbar','gui/sprites/hud/heart/full','gui/sprites/hud/food_full','gui/sprites/hud/armor_full'],'z_sky.png')
# what the player sees: blocks at 64px, vanilla vs pack
pairs(['block/'+n for n in 'crafting_table_front furnace_front oak_door_bottom iron_door_top anvil oak_trapdoor dispenser_front observer_front rail poppy oak_sapling tnt_side bookshelf jack_o_lantern glass ladder'.split()],'z_blocks.png',c=96)
pairs(['mob_effect/'+n for n in 'strength speed regeneration'.split()]+['particle/'+n for n in 'flame heart critical_hit damage'.split() if ('assets/minecraft/textures/particle/'+n+'.png') in J.namelist()]+['painting/kebab'],'z_fx.png',c=96)
