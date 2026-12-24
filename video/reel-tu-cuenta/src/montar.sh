#!/bin/bash
# compone 3D + texto en 4 partes a la vez y une con el audio
set -e; cd "$(dirname "$0")"
python3 comp.py video 0 1440 ../build/mudo.mp4
ffmpeg -v error -y -i ../build/mudo.mp4 -i ../audio/banda-sonora.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -ar 48000 -t 60 -movflags +faststart ../reel-tu-cuenta.mp4
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of compact ../reel-tu-cuenta.mp4
