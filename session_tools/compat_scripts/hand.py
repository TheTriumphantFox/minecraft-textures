import zipfile,os,sys,collections
S=sys.argv[1]
pack=zipfile.ZipFile('/home/hm/Projects/minecraft-textures/one_piece_sample/OnePiece-Style-Full-128.zip')
names=[n for n in pack.namelist() if n.startswith('assets/') and n.endswith('.png')]
cur=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
hand=[f'assets/minecraft/textures/entity/{f}/{f}_{b}{s}.png' for f in('cow','chicken') for b in('temperate','warm','cold') for s in('','_baby')]
for v in sys.argv[2:]:
    z=zipfile.ZipFile(f'{S}/oldjars/{v}/client.jar'); js=set(z.namelist())
    hit=[n for n in names if n in js]
    same=[n for n in hit if z.read(n)==cur.read(n)]
    chg=[n for n in hit if n not in set(same)]
    print(f"\n{v}: hand cow/chicken paths found {sum(n in js for n in hand)}/12; identical vanilla pixels {len(same)}/{len(hit)}")
    print("  changed by cat",dict(collections.Counter(n.split('/')[3] for n in chg)))
    print("  changed sample",[n.split('textures/')[1] for n in sorted(chg)[:10]])
    print("  old cow/chicken names",sorted(n.split('entity/')[1] for n in js if n.startswith('assets/minecraft/textures/entity/') and ('/cow' in n or 'chicken' in n) and n.endswith('.png'))[:14])
