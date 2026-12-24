#!/bin/bash
# nivela a -15 LUFS con limitador (conserva silencios y golpes)
I=$(ffmpeg -hide_banner -i ../build/banda_cruda.wav -af ebur128 -f null - 2>&1 | grep 'I:' | tail -1 | grep -oE '\-[0-9.]+'); G=$(python3 -c "print(-14.6-($I))")
ffmpeg -v error -y -i ../build/banda_cruda.wav -af "volume=${G}dB,alimiter=limit=0.82:attack=3:release=80:level=false" -ar 48000 ../audio/banda-sonora.wav
ffmpeg -hide_banner -i ../audio/banda-sonora.wav -af ebur128=peak=true -f null - 2>&1 | grep -E 'I:|LRA:|Peak:' | tail -3
