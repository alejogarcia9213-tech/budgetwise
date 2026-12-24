"""Prueba rapida en baja: W=432 H=768 SPP=4 python3 previa.py a b salida.mp4 (no toca build/fr)"""
import sys,subprocess,film,numpy as np;from PIL import Image
a,b=int(sys.argv[1]),int(sys.argv[2]);ff=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','24','-i','-','-ss',str(a/24),'-i','../audio/banda-sonora.wav','-map','0:v','-map','1:a','-shortest','-pix_fmt','yuv420p','-c:v','libx264','-crf','20','-c:a','aac','-b:a','192k','-movflags','+faststart',sys.argv[3]],stdin=subprocess.PIPE)
for f in range(a,b):
    im=film.grade(film.frame(f)[0],f).astype(np.float32);t=np.asarray(Image.open(f'../build/ov/{f:05d}.png').convert('RGBA')).astype(np.float32);al=t[...,3:]/255;ff.stdin.write((im*(1-al)+t[...,:3]*al+.5).astype(np.uint8).tobytes())
ff.stdin.close();ff.wait();print('listo')
