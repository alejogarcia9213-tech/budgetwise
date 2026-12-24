"""Cifras del reel. Rentabilidades: API de eToro, perfil @AlejandroGarciaO, 24 dic 2026."""
import numpy as np
GAINS=[-3.22,-3.54,-10.77,1.24,1.55,-1.66,-2.38,4.72,-3.35, 11.68,-4.44,6.48,-.22,-1.96,4.32,3.47,-4.6,-4.07,-3.8,11.71,6.84, -2.91,8.73,2.59,-6.78,3.39,2.53,2.67,.51,.58,-.34,2.56,-2.33, 1.27,-.16,-3.08,1.99,6.76,5.99,-.21,3.55,5.71,3.38,-4.24,.57, 2.67,-5.92,-4.47,14.67,20.04,-3.92,-13.81,12.77,4.44,-13.11,-2.16,1.87]
IDX=np.cumprod(1+np.array(GAINS)/100)            # abril 2022 = 1
YEARS={2022:(-16.79,8),2023:(26.08,20),2024:(10.88,32),2025:(22.98,44),2026:(7.28,56)}  # % y posicion del ultimo mes
APORTE=600; TASA=.09; r=(1+TASA)**(1/12)-1       # 9 % anual efectivo, hipotetico
VAL=[]; v=0
for m in range(360):
    v=v*(1+r)+APORTE
    if m%12==11: VAL.append(v)
VAL=np.array(VAL); PUESTO=APORTE*12*np.arange(1,31)
if __name__=='__main__':
    print(len(GAINS),'indice',IDX[-1].round(4),'min',IDX.min().round(3),'max',IDX.max().round(3))
    c=1
    for y,(g,e) in YEARS.items(): print(y,g,round((IDX[e]/c-1)*100,2)); c=IDX[e]
    for y in (1,5,10,15,20,25,29,30): print(y,round(VAL[y-1]),PUESTO[y-1],f'{1-PUESTO[y-1]/VAL[y-1]:.0%}')
    print('anualizado propio',round((IDX[-1]**(12/56.3)-1)*100,2))
