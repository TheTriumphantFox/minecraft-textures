import zipfile,io,os,sys
from PIL import Image,ImageDraw
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
L='''wooden_sword stone_sword copper_sword wooden_axe iron_axe iron_shovel iron_hoe iron_spear iron_spear_in_hand mace trident bow_pulling_0 bow_pulling_1 bow_pulling_2 crossbow_standby crossbow_pulling_0 crossbow_pulling_1 crossbow_pulling_2 crossbow_arrow crossbow_firework fishing_rod fishing_rod_cast shears flint_and_steel brush arrow spectral_arrow tipped_arrow_base tipped_arrow_head iron_helmet iron_chestplate iron_leggings iron_boots chainmail_helmet chainmail_chestplate leather_helmet leather_helmet_overlay leather_chestplate leather_chestplate_overlay leather_leggings leather_leggings_overlay leather_boots leather_boots_overlay turtle_helmet iron_horse_armor leather_horse_armor leather_horse_armor_overlay iron_nautilus_armor wolf_armor wolf_armor_overlay elytra elytra_broken golden_apple baked_potato beef beetroot beetroot_soup cake chicken chorus_fruit cod cooked_chicken cooked_cod cooked_mutton cooked_porkchop cooked_rabbit cooked_salmon cookie dried_kelp glow_berries glistering_melon_slice honey_bottle melon_slice milk_bucket mushroom_stew mutton poisonous_potato popped_chorus_fruit porkchop potato pufferfish pumpkin_pie rabbit rabbit_stew rotten_flesh salmon spider_eye suspicious_stew sweet_berries tropical_fish golden_carrot iron_nugget raw_iron emerald coal charcoal lapis_lazuli redstone quartz amethyst_shard netherite_scrap stick string feather leather flint bone bone_meal gunpowder paper sugar wheat wheat_seeds clay_ball brick nether_brick slime_ball ender_pearl ender_eye blaze_rod blaze_powder egg snowball bucket water_bucket lava_bucket bowl glass_bottle splash_potion lingering_potion'''.split()
c=72;cols=16;rows=(len(L)+cols-1)//cols
W=Image.new('RGB',(cols*(c+6),rows*(c+16)),(70,110,170));d=ImageDraw.Draw(W)
for i,n in enumerate(L):
    try: im=Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA')
    except KeyError: print('MISSING',n); continue
    if im.size!=(16,16): print(n,im.size)
    x,y=(i%cols)*(c+6),(i//cols)*(c+16)
    t=im.resize((c,c),Image.NEAREST); W.paste(t,(x,y),t); d.text((x,y+c+1),n[:13],fill=(255,255,255))
W.save(sys.argv[1]); print(len(L))
