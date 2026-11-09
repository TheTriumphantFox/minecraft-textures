import zipfile,io,sys,os,glob,collections
from PIL import Image,ImageDraw
import numpy as np
P='/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures/item/'
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
names=['iron_sword','diamond_pickaxe','apple','bread','iron_ingot','diamond','stick','cooked_beef','potion','bow','golden_axe','book','ender_pearl','coal','iron_helmet','compass_00','pig_spawn_egg','fishing_rod','wheat','carrot']
cell=256
W=Image.new('RGB',(cell*5*2+10,(cell+18)*4),(70,110,170))
d=ImageDraw.Draw(W)
for i,n in enumerate(names):
    v=Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA')
    p=Image.open(P+n+'.png').convert('RGBA')
    x=(i%5)*(cell*2+2); y=(i//5)*(cell+18)
    # each pair: vanilla nearest, pack at 256
    if i<10:
        pass
    pair=Image.new('RGBA',(cell,cell),(70,110,170,255))
    vv=v.resize((cell//2,cell//2),Image.NEAREST); pp=p.resize((cell//2,cell//2),Image.BOX)
    pair.alpha_composite(vv,(0,0)); pair.alpha_composite(pp,(cell//2,0))
    # zoom of pack at native
    z=p.resize((cell,cell//2*2),Image.NEAREST).crop((0,0,cell,cell//2))
    W.paste(pair.convert('RGB'),(x,y)); d.text((x+3,y+cell+2),n,fill=(255,255,255))
W.save(sys.argv[1]+'/pairs.png')
# native-size crops
C=Image.new('RGB',(128*6,128*2),(70,110,170))
for i,n in enumerate(['iron_sword','apple','diamond','bread','cooked_beef','ender_pearl','iron_ingot','book','iron_helmet','wheat','bow','pig_spawn_egg']):
    p=Image.open(P+n+'.png').convert('RGBA'); t=Image.new('RGBA',p.size,(70,110,170,255)); t.alpha_composite(p); C.paste(t.convert('RGB').resize((128,128)),((i%6)*128,(i//6)*128))
C.save(sys.argv[1]+'/native.png')
print({n:Image.open(P+n+'.png').size for n in names[:6]})
# How blocky: fraction of 8x8 grid cells that are one solid colour in the pack, and how many distinct colours
for n in names:
    p=np.array(Image.open(P+n+'.png').convert('RGBA'))
    h,w=p.shape[:2]; s=w//16
    same=0;tot=0
    for yy in range(0,h,s):
        for xx in range(0,w,s):
            b=p[yy:yy+s,xx:xx+s]; tot+=1; same+= (np.abs(b-b[0,0]).max()<=8)
    print(f"{n:18} solid {same/tot:.2f} colours {len(np.unique(p.reshape(-1,4),axis=0))}")
