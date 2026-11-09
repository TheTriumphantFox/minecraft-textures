import sys,os,json,glob
from PIL import Image,ImageDraw
S=sys.argv[1]; names=sys.argv[3:] ; out=sys.argv[2]
c=128;cols=12;rows=(len(names)+cols-1)//cols
W=Image.new('RGB',(cols*(c+4),rows*(c+14)),(120,120,120));d=ImageDraw.Draw(W)
for i,n in enumerate(names):
    p=f'{S}/new/{n}.png'
    if not os.path.exists(p): print('none',n); continue
    im=Image.open(p).convert('RGBA'); im=im.resize((c,c),Image.BOX if im.width>c else Image.NEAREST)
    x,y=(i%cols)*(c+4),(i//cols)*(c+14)
    W.paste(im,(x,y),im); d.text((x,y+c),n[:22],fill=(255,255,255))
W.save(out); print(W.size)
