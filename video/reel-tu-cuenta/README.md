# Reel "Tu cuenta, tu dinero"

Corto 3D vertical (1080×1920, 24 fps, 60 s) sobre cómo funciona copiar a Alejandro en eToro (cierre con su usuario de Instagram, @AlejandroGarciaOProInvestor). Sin voz; con banda sonora original.

| Archivo | Qué es |
|---|---|
| `reel-instagram.mp4` | Reel final |
| `portada.jpg` | Portada para Instagram |
| `audio/banda-sonora.wav` | Música y efectos por separado, para bajarla cuando entre la voz |
| `guion-voz.md` | Frases con su segundo exacto, listas para locutar |
| `src/pt.cpp` | Trazador de rayos propio (Embree 4 + Open Image Denoise) |
| `src/film.py` | Escenas, cámaras y luces, en función del cuadro |
| `src/datos.py` | Rentabilidades reales (API de eToro, 24 dic 2026) y simulación |
| `src/overlay.html` | Todos los textos en pantalla |
| `src/audio.py` | Banda sonora sintetizada; no usa muestras ajenas |

## Volver a generar

```bash
apt install libembree-dev; pip install numpy scipy pillow; npm i
# descargar OIDN 2.3.3 (github.com/RenderKit/oidn/releases) y apuntar OIDN=/ruta
cd src && OIDN=/ruta sh build.sh && node text3d.mjs && python3 film.py render 0 1440   # ~50 min con 4 núcleos
node overlay.cjs && python3 audio.py && bash master.sh && bash montar.sh
```

Cambiar solo un texto no exige repetir el 3D: basta `node overlay.cjs` y `bash montar.sh`.

## Cifras en pantalla

- Broadcom: compra real del 23 dic 2026, 8,17 % de la cartera (posición pública en eToro).
- Por año: 2022 −16,79 (abril a diciembre), 2023 +26,08, 2024 +10,88, 2025 +22,98, 2026 +7,28. Total +52 % desde abril de 2022.
- Las barras de la escena de caídas son los 57 meses reales.
- Simulación: $600 al mes, 30 años, 9 % anual efectivo hipotético → $1.021.268; aportado $216.000.
