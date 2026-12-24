#!/bin/bash
# espera a que el render base llegue a 1200, lo corta y rehace gancho y cierre a 900x1600
while [ ! -f ../build/fr/01199.npy ]; do sleep 5; done
pkill -f "film.py render 0 1440"; sleep 1
export W=900 H=1600 SPP=10 FORCE=1
python3 film.py render 1200 1440; python3 film.py render 0 240; echo CADENA LISTA
