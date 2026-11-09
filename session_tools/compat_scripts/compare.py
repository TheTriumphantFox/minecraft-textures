import json,os,sys,hashlib,urllib.request,zipfile,io,struct,collections
S=sys.argv[1]
m=json.load(open(os.path.expanduser('~/.minecraft/versions/version_manifest_v2.json')))
by={v['id']:v for v in m['versions']}
pack=zipfile.ZipFile('/home/hm/Projects/minecraft-textures/one_piece_sample/OnePiece-Style-Full-128.zip')
names=[n for n in pack.namelist() if n.startswith('assets/') and n.endswith('.png')]
cur=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
def dims(z,n):
    h=z.open(n).read(24); return struct.unpack('>II',h[16:24])
for v in sys.argv[2:]:
    d=os.path.join(S,'oldjars',v); os.makedirs(d,exist_ok=True); p=os.path.join(d,'client.jar')
    if not os.path.exists(p):
        vj=json.load(urllib.request.urlopen(by[v]['url'],timeout=60))
        c=vj['downloads']['client']; b=urllib.request.urlopen(c['url'],timeout=300).read()
        assert hashlib.sha1(b).hexdigest()==c['sha1'],'sha1'
        open(p,'wb').write(b)
    z=zipfile.ZipFile(p); js=set(z.namelist())
    pv=json.load(z.open('version.json'))['pack_version']
    old=[n for n in js if n.startswith('assets/minecraft/textures/') and n.endswith('.png')]
    hit=[n for n in names if n in js]; miss=[n for n in names if n not in js]
    resized=[n for n in hit if dims(z,n)!=dims(cur,n)]
    # textures this old version wants that the pack has nothing for, in the categories we cover
    cov=('block','item','entity','particle','painting','mob_effect','gui','environment')
    unc=[n for n in old if n not in set(names) and n.split('/')[3] in cov]
    print(f"\n{v}: resource format {pv}")
    print(f"  pack textures with same path: {len(hit)}/{len(names)}; different size from 26.3 vanilla: {len(resized)}")
    print("  no longer used, by cat:",dict(collections.Counter(n.split('/')[3] for n in miss)))
    print("  old game textures in covered cats with no pack file:",len(unc),dict(collections.Counter(n.split('/')[3] for n in unc)))
    print("  sample unused:",sorted(miss)[:6])
    print("  sample resized:",sorted(resized)[:6])
    print("  sample uncovered:",sorted(unc)[:6])
