import sys
from PIL import Image
S=sys.argv[1]
L=[('melon_slice',None),('glistering_melon_slice',None),('wheat',None),('cake',None),('shears',None)]
W=Image.new('RGB',(5*132+4*132,132),(120,120,120))
for i,(n,_) in enumerate(L):
    im=Image.open(f'{S}/new/{n}.png'); W.paste(im,(i*132,2),im)
# composite layers
def comp(lower,upper,tint):
    l=Image.open(f'{S}/new/{lower}.png').convert('RGBA'); r,g,b,a=l.split()
    r=r.point(lambda v:v*tint[0]//255); g=g.point(lambda v:v*tint[1]//255); b=b.point(lambda v:v*tint[2]//255)
    o=Image.merge('RGBA',(r,g,b,a)); o.alpha_composite(Image.open(f'{S}/new/{upper}.png').convert('RGBA')); return o
for i,(lo,up,t) in enumerate((('potion_overlay','splash_potion',(255,70,110)),('tipped_arrow_head','tipped_arrow_base',(80,200,90)),('leather_helmet','leather_helmet_overlay',(160,101,64)),('leather_chestplate','leather_chestplate_overlay',(60,120,220)))):
    im=comp(lo,up,t)
    if lo=='tipped_arrow_head':
        im=comp(up,lo,(255,255,255)) if False else im
    W.paste(im,(5*132+i*132,2),im)
W.save(f'{S}/chk.png')
