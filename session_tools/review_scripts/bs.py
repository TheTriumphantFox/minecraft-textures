import sys,os
from PIL import Image,ImageDraw
R=sys.argv[1]; S=R+'/bnew'
def sheet(names,out,c=96,cols=16,bg=(90,120,170)):
    rows=(len(names)+cols-1)//cols
    W=Image.new('RGB',(cols*(c+4),rows*(c+11)),bg);d=ImageDraw.Draw(W)
    for i,n in enumerate(names):
        im=Image.open(n).convert('RGBA'); im=im.crop((0,0,im.width,im.width)).resize((c,c),Image.BOX)
        x,y=(i%cols)*(c+4),(i//cols)*(c+11);W.paste(im,(x,y),im);d.text((x,y+c),os.path.basename(n)[:-4][:15],fill=(255,255,255))
    W.save(R+'/'+out);print(out,W.size,len(names))
b=sorted(f for f in os.listdir(S+'/block'))
doors=[f'{S}/block/{f}' for f in b if 'door' in f]; mach=[f'{S}/block/{f}' for f in b if 'door' not in f]
sheet(doors,'s_doors.png',c=80,cols=18)
sheet(mach,'s_mach.png',c=88,cols=16)
H=S+'/gui/sprites/hud'
h=[f'{H}/heart/{f}' for f in sorted(os.listdir(H+'/heart')) if 'blinking' not in f]+[f'{H}/{f}' for f in sorted(os.listdir(H)) if f.endswith('.png')]+[f'{S}/environment/celestial/moon/{f}' for f in sorted(os.listdir(S+'/environment/celestial/moon'))]
sheet(h,'s_hud.png',c=72,cols=18)
# hud at real size, layered like the game
def L(n): return Image.open(f'{H}/{n}.png').convert('RGBA')
M=Image.new('RGB',(620,150),(120,170,230))
for sc,y in ((18,4),(27,50),(36,100)):
    step=int(sc*8/9)
    for i in range(10):
        c=L('heart/container').resize((sc,sc),Image.BOX);f=L('heart/full' if i<7 else ('heart/half' if i==7 else 'heart/container')).resize((sc,sc),Image.BOX)
        M.paste(c,(6+i*step,y),c)
        if i<8: M.paste(f,(6+i*step,y),f)
        c=L('food_empty').resize((sc,sc),Image.BOX);M.paste(c,(600-sc-i*step,y),c)
        if i<8:
            f=L('food_full' if i<7 else 'food_half').resize((sc,sc),Image.BOX);M.paste(f,(600-sc-i*step,y),f)
    for i in range(10):
        pass
    a=[L('armor_full'),L('armor_full'),L('armor_full'),L('armor_half'),L('armor_empty')]
    for i,im in enumerate(a):
        t=im.resize((sc,sc),Image.BOX);M.paste(t,(6+11*step+i*step-40,y),t)
M.save(R+'/s_real.png')
