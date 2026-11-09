import zipfile,io,os,sys,json
from PIL import Image,ImageDraw
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
r=json.load(open('op_routes.json'))
left=sorted(k[5:] for k,v in r.items() if k.startswith('item/') and v!='hand')
def is_rep(n):
    import re
    if re.match(r'(clock|compass|recovery_compass)_\d+',n): return n.endswith('_00') or n.endswith('_08') or n.endswith('_16') or n.endswith('_32')
    if re.match(r'light_\d+',n): return n in('light_00','light_08','light_15')
    return True
reps=[n for n in left if is_rep(n)]
c=56;cols=22
for pg,start in enumerate(range(0,len(reps),264)):
    L=reps[start:start+264];rows=(len(L)+cols-1)//cols
    W=Image.new('RGB',(cols*(c+4),rows*(c+12)),(70,110,170));d=ImageDraw.Draw(W)
    for i,n in enumerate(L):
        im=Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA')
        if im.size!=(16,16): print(n,im.size)
        x,y=(i%cols)*(c+4),(i//cols)*(c+12)
        t=im.crop((0,0,im.width,im.width)).resize((c,c),Image.NEAREST); W.paste(t,(x,y),t); d.text((x,y+c),n[:10],fill=(255,255,255))
    W.save(f'{sys.argv[1]}/v{pg}.png'); print(pg,W.size,len(L))
for n in left:
    if f'assets/minecraft/textures/item/{n}.png.mcmeta' in J.namelist(): print('META',n,J.read(f'assets/minecraft/textures/item/{n}.png.mcmeta').decode().replace('\n','')[:90])
