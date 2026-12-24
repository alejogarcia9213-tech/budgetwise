#!/bin/sh
# compila el trazador. OIDN 2.3.3: https://github.com/RenderKit/oidn/releases ; Embree: apt install libembree-dev
O=${OIDN:-/tmp/claude-0/s/661133303406/scratchpad/oidn/oidn-2.3.3.x86_64.linux}
g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -shared -fPIC pt.cpp -o libpt.so -I$O/include -L$O/lib -lOpenImageDenoise -lembree4 -Wl,-rpath,$O/lib
