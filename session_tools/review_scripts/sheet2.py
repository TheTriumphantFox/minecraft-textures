import sys,os,re
from PIL import Image,ImageDraw
S=sys.argv[1]; out=sys.argv[2]; names=sys.argv[3:]
c=88;cols=16;rows=(len(names)+cols-1)//cols
W=Image.new('RGB',(cols*(c+4),rows*(c+11)),(120,120,120));d=ImageDraw.Draw(W)
for i,n in enumerate(names):
    im=Image.open(f'{S}/new/{n}.png').convert('RGBA').resize((c,c),Image.BOX)
    x,y=(i%cols)*(c+4),(i//cols)*(c+11)
    W.paste(im,(x,y),im); d.text((x,y+c),n.replace('_spawn_egg','')[:15],fill=(255,255,255))
W.save(f'{S}/{out}'); print(out,W.size)
