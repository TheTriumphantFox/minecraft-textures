import zipfile,io,sys,os
from PIL import Image,ImageDraw
S=sys.argv[1]
P='/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures/item/'
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
names=['iron_sword','diamond_pickaxe','apple','bread','diamond','iron_ingot','potion','cooked_beef','book','bow','pig_spawn_egg','carrot']
TINT=(70,150,255,255)
def load(src,n):
    if src=='v': o=lambda m:Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{m}.png'))).convert('RGBA')
    elif src=='c': o=lambda m:Image.open(P+m+'.png').convert('RGBA')
    else: o=lambda m:Image.open(f'{S}/new/{m}.png').convert('RGBA')
    im=o(n)
    if n=='potion':
        l=o('potion_overlay'); t=Image.new('RGBA',l.size,(0,0,0,0))
        px=l.load(); q=t.load()
        for y in range(l.height):
            for x in range(l.width):
                r,g,b,a=px[x,y]; q[x,y]=(r*TINT[0]//255,g*TINT[1]//255,b*TINT[2]//255,a)
        t.alpha_composite(im); im=t
    return im
BG=(139,139,139,255)
c=128;g=6
W=Image.new('RGB',(len(names)*(c+g)+70,c*3+3*g+64+g+40+g),(40,44,52))
d=ImageDraw.Draw(W)
for i,n in enumerate(names):
    x=70+i*(c+g)
    for r,src in enumerate('vcn'):
        im=load(src,n).resize((c,c),Image.NEAREST); t=Image.new('RGBA',(c,c),BG); t.alpha_composite(im); W.paste(t.convert('RGB'),(x,r*(c+g)))
    y=3*(c+g)
    for k,(src,sz) in enumerate((('c',48),('n',48))):
        t=Image.new('RGBA',(60,60),BG); t.alpha_composite(load(src,n).resize((48,48),Image.BOX),(6,6)); W.paste(t.convert('RGB'),(x+k*66,y))
    y2=y+66
    for k,src in enumerate('cn'):
        t=Image.new('RGBA',(40,40),BG); t.alpha_composite(load(src,n).resize((32,32),Image.BOX),(4,4)); W.paste(t.convert('RGB'),(x+k*66,y2))
for r,l in enumerate(('vanilla','current','new')): d.text((6,r*(c+g)+60),l,fill=(255,255,255))
d.text((4,3*(c+g)+20),'48px',fill=(255,255,255)); d.text((4,3*(c+g)+80),'32px',fill=(255,255,255))
W.save(f'{S}/cmp.png'); print(W.size)
