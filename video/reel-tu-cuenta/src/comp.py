"""Une 3D + texto. comp.py stills f1,f2,.. salida | comp.py video a b salida.mp4"""
import sys,os,subprocess;from multiprocessing import Pool
import numpy as np;from PIL import Image
os.environ.setdefault('OMP_NUM_THREADS','1')
def one(a):
    f,ov=a;import film
    p=f'../build/fr/{f:05d}.npy'
    if os.path.exists(p): o=np.load(p).astype(np.float32)
    else: return None
    fade=min(1.,max(0.,(1440-f)/10))
    im=film.grade(o,f,fade).astype(np.float32);t=np.asarray(Image.open(f'../build/{ov}/{f:05d}.png').convert('RGBA')).astype(np.float32)
    al=t[...,3:]/255*fade**.5;return (im*(1-al)+t[...,:3]*al+.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='stills':
        fs=[int(x) for x in sys.argv[2].split(',')];ims=[x for x in map(one,[(f,'ovs') for f in fs]) if x is not None]
        n=len(ims);c=min(6,n);w,h=(360,640) if n>4 else (540,960);sh=Image.new('RGB',(c*w,-(-n//c)*h))
        for i,m in enumerate(ims): sh.paste(Image.fromarray(m).resize((w,h),Image.LANCZOS),(i%c*w,i//c*h))
        sh.save(sys.argv[3],quality=92);print(n)
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3])
        ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','19','-maxrate','24M','-bufsize','48M','-profile:v','high','-g','48','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',sys.argv[4]],stdin=subprocess.PIPE)
        with Pool(4) as p:
            for im in p.imap(one,[(f,'ov') for f in range(a,b)],chunksize=4): ff.stdin.write(im.tobytes())
        ff.stdin.close();ff.wait();print('ok',a,b)
