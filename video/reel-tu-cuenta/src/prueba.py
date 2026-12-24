import os;os.environ.update(W='432',H='768',SPP='4')
import film,numpy as np,sys;from PIL import Image
fs=[int(x) for x in sys.argv[1].split(',')];sh=Image.new('RGB',(7*360,-(-len(fs)//7)*640))
for i,f in enumerate(fs):
    o,_=film.frame(f);im=film.grade(o,f).astype(float);t=np.asarray(Image.open(f'../build/ovs/{f:05d}.png').convert('RGBA')).astype(float);a=t[...,3:]/255
    sh.paste(Image.fromarray((im*(1-a)+t[...,:3]*a).astype(np.uint8)).resize((360,640),Image.LANCZOS),(i%7*360,i//7*640))
sh.save('../build/prueba.jpg',quality=92)
