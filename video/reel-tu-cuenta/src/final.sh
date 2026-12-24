#!/bin/bash
# termina el Reel; se puede relanzar: salta los cuadros ya hechos a cada resolucion
set -e; cd "$(dirname "$0")"
W=900 H=1600 SPP=10 FORCE=1 python3 film.py render 1200 1440
W=900 H=1600 SPP=10 FORCE=1 python3 film.py render 0 240
W=768 H=1366 SPP=7 FORCE=1 python3 film.py render 960 1200
ls ../build/fr/*.npy | wc -l
bash montar.sh; echo REEL LISTO
