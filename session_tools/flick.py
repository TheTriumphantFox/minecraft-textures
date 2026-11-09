# how much do neighbouring frames of an animated strip differ, against vanilla?
import io,zipfile,sys
from pathlib import Path
import numpy as np
from PIL import Image
z=zipfile.ZipFile(Path.home()/'.minecraft/versions/26.3/26.3.jar')
T=Path('/home/hm/Projects/minecraft-textures/one_piece_sample/pack/assets/minecraft/textures')
for rel in ['block/lava_still','block/water_flow','block/nether_portal','block/fire_0','block/sea_lantern','block/prismarine','block/magma']:
    o=np.asarray(Image.open(T/f'{rel}.png').convert('RGBA'),np.float32); v=np.asarray(Image.open(io.BytesIO(z.read(f'assets/minecraft/textures/{rel}.png'))).convert('RGBA'),np.float32)
    def d(a):
        s=a.shape[1]; f=a.shape[0]//s
        return f,np.mean([np.abs(a[i*s:(i+1)*s]-a[(i+1)*s:(i+2)*s]).mean() for i in range(f-1)]) if f>1 else 0
    # seam: does the first row of a frame continue the last row of the one above, which only a single tall image would do
    s=o.shape[1]; f=o.shape[0]//s
    seam=np.mean([np.abs(o[i*s-1]-o[i*s]).mean() for i in range(1,f)]) if f>1 else 0
    inner=np.mean([np.abs(o[i*s+s//2-1]-o[i*s+s//2]).mean() for i in range(f)])
    print(rel,'frames',f,'frame-to-frame vanilla %.1f pack %.1f'%(d(v)[1],d(o)[1]),'row step at frame seam %.1f vs mid-frame %.1f'%(seam,inner))
