#!/bin/bash
# tras la cadena en alta, rehace 960-1200 (barras de color y cifra final)
while ! grep -q "CADENA LISTA" ../build/cadena.log; do sleep 5; done
W=768 H=1366 SPP=7 FORCE=1 python3 film.py render 960 1200; echo G2 LISTO
