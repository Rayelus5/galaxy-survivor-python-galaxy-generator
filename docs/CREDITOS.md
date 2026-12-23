# Créditos y licencias

## La obra

**Autor:** Raimundo Palma Méndez.

Las imágenes, los textos braille y los metadatos de las galaxias se publican bajo **CC0 1.0 Universal** (dominio público). El texto legal completo está en [`LICENSE`](../LICENSE).

El arte no usa fuentes tipográficas ni recursos de terceros: cada punto braille se dibuja directamente con código, a partir de la semilla de cada galaxia.

## Software

Librerías con las que se genera la colección (versiones fijadas en `requirements.txt`):

| Librería | Uso | Licencia |
|---|---|---|
| [NumPy](https://numpy.org) | Cálculo de campos, ruido y color | BSD-3-Clause |
| [SciPy](https://scipy.org) | Desenfoque gaussiano del *glow* | BSD-3-Clause |
| [Pillow](https://python-pillow.org) | Lectura y escritura de imágenes | MIT-CMU (HPND) |
| [PyYAML](https://pyyaml.org) | Lectura de la configuración | MIT |
| [pytest](https://pytest.org) | Tests (solo desarrollo) | MIT |

Los mosaicos de revisión (`contact_sheet.png`) usan la fuente por defecto de Pillow. Esos mosaicos no forman parte de la colección.

## Referencias técnicas

- Braille Unicode (bloque U+2800–U+28FF).
- OKLab, el espacio de color perceptual de Björn Ottosson, para interpolar las paletas.
- Aproximación del color de cuerpo negro de Tanner Helland.
