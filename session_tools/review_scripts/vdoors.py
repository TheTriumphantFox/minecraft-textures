import zipfile,os,io,sys,json
from PIL import Image,ImageDraw
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
rec=json.load(open('tools/op_recipes.json'))
L=sorted(k for k,v in rec.items() if (v[0] if isinstance(v,list) else v)=='door' and 'waxed' not in k)
c=64;cols=18;rows=(len(L)+cols-1)//cols
W=Image.new('RGB',(cols*(c+4),rows*(c+10)),(40,110,200));d=ImageDraw.Draw(W)
for i,n in enumerate(L):
    im=Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/block/{n}.png'))).convert('RGBA').resize((c,c),Image.NEAREST)
    x,y=(i%cols)*(c+4),(i//cols)*(c+10);W.paste(im,(x,y),im);d.text((x,y+c-1),n.replace('_door','_d').replace('trapdoor','tr').replace('_bottom','_b').replace('_top','_t')[:11],fill=(255,255,255))
W.save(sys.argv[1]);print(len(L),W.size)
