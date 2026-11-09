import zipfile,os,io,sys
from PIL import Image
J=zipfile.ZipFile(os.path.expanduser('~/Projects/minecraft-reference/26.3/client.jar'))
L=['clock_00','clock_08','clock_16','clock_24','clock_32','clock_40','clock_48','clock_56','compass_00','compass_08','recovery_compass_00','recovery_compass_08','light_00','light_07','light_15','bundle_open_back','bundle_open_front','bundle','item_frame','armor_stand','comparator','repeater','saddle']
W=Image.new('RGB',(12*100,2*100),(70,110,170))
for i,n in enumerate(L):
    im=Image.open(io.BytesIO(J.read(f'assets/minecraft/textures/item/{n}.png'))).convert('RGBA').resize((96,96),Image.NEAREST)
    W.paste(im,((i%12)*100,(i//12)*100),im)
W.save(sys.argv[1])
