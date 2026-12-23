<div align="center">

<img src="docs/img/banner.png" alt="Galaxy Survivor, Python Galaxy Generator v1.0" width="100%">

# Galaxy Survivor | Python Galaxy Generator

**Una semilla entra. Una galaxia única sale, dibujada punto a punto en braille.**

[![Versión](https://img.shields.io/badge/versión-1.0.0-8538F5?style=for-the-badge)](https://github.com/Rayelus5/galaxy-survivor-python-galaxy-generator/releases)
[![Python](https://img.shields.io/badge/Python-3.11+-3A8BDB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org)
[![Jugar](https://img.shields.io/badge/Jugar-galaxysurvivor.es-FF2E97?style=for-the-badge)](https://galaxysurvivor.es)

[Galería](#galería) · [Empezar](#empezar) · [Cómo funciona](#cómo-funciona) · [Configuración](#configuración) · [El juego](#el-juego)

</div>

---

En el rincón del cielo llamado **ElClub Nebula**, un viejo terminal cataloga galaxias y las transcribe en braille. Este es el motor que las dibuja y con el que nacieron las galaxias de **[Galaxy Survivor](https://galaxysurvivor.es)**, un roguelite de hordas gratis en el navegador donde rescatas galaxias únicas.

No usa IA de imágenes, texturas ni fuentes. Solo matemáticas: campos de densidad, ruido, tramado y una rejilla de **384 × 384 puntos**. Cada galaxia sale como PNG de 2048 × 2048 y también como texto que puedes copiar y pegar:

```text
⠀⠀⠀⠀⠀⠀⠀⠀⠄⠀⠀⠀⠁⠄⠀⠄⠀⠄⠀⠠⠀⠀⠁⠀⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠄⠀⠀⠀⠀⢄⠁⠅⡁⠄⠁⠄⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⢀⠀⠀⠁⠄⠕⠉⠋⠄⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠁⠅⠁⢕⠅⠄⠐⠀⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠁⠁⢑⢅⠁⠀⠀⠀⠀⠀⠀⠀⠁⡀⢀⢄⢔⢄⢅⢄⢅⢄⢅⠄⠄⠄⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡀⠀⠀
⠀⠀⠙⢅⠕⠕⠕⠅⠀⠀⠀⠀⠀⢀⢉⢿⢕⢽⢟⢝⢝⠕⠝⠝⠝⢵⢕⢅⢅⠄⠄⠀⠀⠀⢀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⡁⢅⠕⢅⠅⠅⠀⠀⠁⠄⠀⢵⣽⢽⠝⠕⠕⠅⠅⠀⠁⢄⠁⠁⠕⠅⠟⢵⢕⠅⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠌⠋⢍⠕⠅⠅⠄⠀⠄⠁⠀⠕⢕⠝⠅⠁⠅⢁⣅⢅⣄⢅⠄⠁⠀⠁⠁⠁⢅⠝⢕⠅⢄⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠅⢕⢅⠅⠄⠀⠀⠐⠄⢝⢕⠕⠅⠅⢵⢿⢿⢝⢝⠝⢿⢷⣅⠅⠅⠁⠄⠑⠕⣕⢕⠕⠅⠀⠀⠀⠀⠀⠀
⠀⠀⠁⠄⠝⢅⠍⠄⠀⠁⠁⠄⢟⣵⢕⠅⢝⣿⢽⣿⣿⣿⢿⠅⠕⢽⢷⢅⠁⠿⠂⠅⠁⠅⠕⠅⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠕⠕⠕⠅⠀⠀⠁⠀⠀⢽⢟⢕⢝⢽⢿⣿⣿⣿⢽⣷⠕⢕⢝⢕⠅⠀⠀⠀⠁⠅⠑⢅⠁⠀⠁⠀⠀⠀
⠀⠀⠀⠀⠑⠥⢽⠤⠁⠄⠀⠀⠀⠅⠝⢽⢕⣵⢝⣝⢝⣽⢿⠕⠵⠅⢽⢕⠅⠀⠀⠀⠁⠅⠁⣄⠕⠄⠀⠀⠀⠀
⠀⠀⠀⠀⠁⠄⠙⢅⠅⠄⠅⠄⠁⠀⠁⠄⠙⠝⠝⠝⠟⠝⠅⠄⠅⢕⢽⢕⠁⠀⠀⠄⠀⠀⠁⢕⠅⠅⠁⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠁⠁⠑⠕⠕⢄⠕⠄⠁⠁⠥⠁⠁⠀⠁⠁⠁⠅⢕⢵⢟⠅⡁⠄⠀⠀⠀⠃⠕⠄⠕⠅⠁⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠁⠕⢵⠗⢕⠅⢄⢅⠅⠁⢕⢑⢅⢵⢵⠟⠝⠅⠉⠋⠀⠀⠀⠀⠄⠁⣔⠵⠅⠁⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠁⠀⠁⠁⠕⠕⠙⠕⠕⢕⠕⠝⠝⠅⠁⠁⠁⠀⠀⠀⠀⠀⠁⠅⠅⠕⠕⠅⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠄⠀⠁⠀⠁⠀⠁⠀⠁⠀⠀⠀⠀⠀⠀⠀⠀⡄⠐⠅⠅⠁⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠁⠀⠀⠀⠀⠀⠁⠀⠀⠀⠁⠄⠀⠅⠁⠅⠀⠀⠀⠀⠀⠀
⠈⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⡈⠀⠀⠀⠀⠀⠀⠀⠄⠀⠄⠕⠅⠁⠀⠁⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠄⠁⠄⠀⠀⠀⠀⠀⠅⠅⠄⠑⠅⠁⠅⠀⠀⠀⠀⠀⠀⠀⠀
⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠅⠀⠁⠅⠑⠗⡡⡀⠁⠁⠁⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀⠀
```

## Galería

Todas las imágenes de esta página las ha dibujado el motor.

### 8 tipos de galaxia

<table>
<tr>
<td align="center"><img src="docs/img/type_spiral.jpg" alt="Galaxia espiral verde de cuatro brazos"><br><b>Espiral</b></td>
<td align="center"><img src="docs/img/type_barred_spiral.jpg" alt="Galaxia espiral barrada de colores prismáticos"><br><b>Barrada</b></td>
<td align="center"><img src="docs/img/type_elliptical.jpg" alt="Galaxia elíptica dorada sobre una red cósmica"><br><b>Elíptica</b></td>
<td align="center"><img src="docs/img/type_lenticular.jpg" alt="Galaxia lenticular en blanco y negro"><br><b>Lenticular</b></td>
</tr>
<tr>
<td align="center"><img src="docs/img/type_irregular.jpg" alt="Galaxia irregular esmeralda"><br><b>Irregular</b></td>
<td align="center"><img src="docs/img/type_ring.jpg" alt="Galaxia anular carmesí"><br><b>Anular</b></td>
<td align="center"><img src="docs/img/type_dwarf.jpg" alt="Galaxia enana violeta"><br><b>Enana</b></td>
<td align="center"><img src="docs/img/type_merger.jpg" alt="Dos galaxias magenta y cian en plena fusión"><br><b>Fusión</b></td>
</tr>
</table>

### 8 fenómenos cósmicos

<table>
<tr>
<td align="center"><img src="docs/img/phenomenon_supernova.jpg" alt="Supernova en el brazo de una espiral azul"><br><b>Supernova</b></td>
<td align="center"><img src="docs/img/phenomenon_satellite.jpg" alt="Galaxia satélite junto a una espiral esmeralda"><br><b>Galaxia satélite</b></td>
<td align="center"><img src="docs/img/phenomenon_globular.jpg" alt="Cúmulos globulares alrededor de una espiral"><br><b>Cúmulos globulares</b></td>
<td align="center"><img src="docs/img/phenomenon_comet.jpg" alt="Cometa delante de una espiral verde"><br><b>Cometa</b></td>
</tr>
<tr>
<td align="center"><img src="docs/img/phenomenon_jets.jpg" alt="Chorros relativistas saliendo del núcleo"><br><b>Chorros relativistas</b></td>
<td align="center"><img src="docs/img/phenomenon_pulsar.jpg" alt="Púlsar con pulsos concéntricos"><br><b>Púlsar</b></td>
<td align="center"><img src="docs/img/phenomenon_einstein.jpg" alt="Anillo de Einstein sobre una espiral barrada"><br><b>Anillo de Einstein</b></td>
<td align="center"><img src="docs/img/phenomenon_anomaly.jpg" alt="Anomalía: la imagen de la galaxia se corrompe"><br><b>Anomalía</b></td>
</tr>
</table>

A esto se suman **11 paletas**, 4 núcleos, 5 fondos, 4 tamaños, 4 densidades de estrellas, 3 inclinaciones y de 2 a 6 brazos. El catálogo completo, con sus probabilidades, está en [`docs/TRAITS.md`](docs/TRAITS.md).

## Empezar

Necesitas Python 3.11 o superior. Las versiones fijadas en `requirements.txt` se han probado con Python 3.13 en Windows 11.

```powershell
git clone https://github.com/Rayelus5/galaxy-survivor-python-galaxy-generator.git
cd galaxy-survivor-python-galaxy-generator

python -m venv .venv
.\.venv\Scripts\Activate.ps1        # en Linux y macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e . --no-deps
```

Dibuja tu primera galaxia:

```powershell
python -m galaxy_generator render --id 17
```

La tendrás en `output/previews/galaxies/0017.png`.

### Más comandos

| Comando | Qué hace |
|---|---|
| `python -m galaxy_generator preview --showcase` | 16 muestras con todos los tipos y paletas |
| `python -m galaxy_generator preview --phenomena` | Dos ejemplos de cada fenómeno |
| `python -m galaxy_generator preview --count 16 --seed 7` | Las 16 primeras galaxias de otro universo |
| `python -m galaxy_generator preview --rarest 20` | Las 20 más raras del catálogo |
| `python -m galaxy_generator rarity` | Informe de rareza en CSV, JSON y HTML |
| `python -m galaxy_generator generate` | El catálogo completo: 1.000 galaxias (se puede reanudar) |
| `python -m galaxy_generator validate` | Comprueba el catálogo generado |
| `python -m pytest` | Los tests |

Cada `preview` guarda los PNG, su versión en texto braille y un mosaico con los nombres y rasgos.

## Cómo funciona

```mermaid
flowchart LR
    A([Semilla]) --> B[Rasgos y nombre]
    B --> C[Geometría]
    C --> D[Campo de densidad]
    D --> E[Fenómeno]
    E --> F[Tramado Bayer 4×4]
    F --> G[Estrellas]
    G --> H[Glow y viñeta]
    H --> I([PNG])
    G --> J([Texto braille])
```

- **Determinista.** Con la misma semilla, configuración y entorno, el PNG sale idéntico byte a byte.
- **Azar aislado.** Rasgos, geometría, fondo y estrellas usan subsemillas propias (SHA-256 y PCG64). Tocar una parte no altera las demás.
- **Color perceptual.** Las paletas se interpolan en OKLab, así que los degradados no se ensucian a medio camino.
- **Reglas con sentido.** Una enana no puede ser colosal y los chorros relativistas exigen un cuásar.
- **Rareza medible.** La puntuación suma la información de cada rasgo, `−log₂(frecuencia)`, y reparte cinco niveles, de Common a Legendary.

## Configuración

Puedes crear tu propio universo editando los YAML de `config/`, sin tocar el código:

| Archivo | Qué controla |
|---|---|
| [`collection.yaml`](config/collection.yaml) | Semillas, tamaño del catálogo, resolución, rejilla braille y rareza |
| [`traits.yaml`](config/traits.yaml) | Rasgos, probabilidades y reglas de compatibilidad |
| [`palettes.yaml`](config/palettes.yaml) | Las 11 paletas y el efecto CRT de Amber CRT |
| [`visuals.yaml`](config/visuals.yaml) | Cómo se traduce cada rasgo a la imagen |
| [`descriptions.yaml`](config/descriptions.yaml) | Los textos de cada galaxia |
| [`showcase.yaml`](config/showcase.yaml) | Las muestras fijas de la galería |

<details>
<summary><b>Estructura del código</b></summary>

```text
src/galaxy_generator/
├── cli.py            línea de comandos
├── rng.py            semillas deterministas
├── traits.py         sorteo de rasgos con reglas
├── plan.py           catálogo sin repeticiones
├── naming.py         nombres propios
├── geometry/         las formas de las galaxias
├── fields.py         rasgos → densidad y color
├── noise.py          ruido de valor, fBm y celular
├── background.py     fondos
├── phenomena.py      los 8 fenómenos
├── stars.py          estrellas y destellos
├── color.py          OKLab, paletas y cuerpo negro
├── render/           rejilla braille y posprocesado
├── pipeline.py       una galaxia de principio a fin
├── rarity.py         puntuación y niveles
└── validate.py       comprobaciones
```

</details>

## El juego

<div align="center">

### [▶ Juega gratis en galaxysurvivor.es](https://galaxysurvivor.es)

</div>

En **Galaxy Survivor** pilotas una sonda contra la Estática, sobrevives a hordas y Núcleos y rescatas galaxias, solo o en grupo de hasta cuatro.

El juego dibuja sus galaxias en el navegador con un port de este motor a TypeScript y WebGL2, comprobado contra las imágenes de Python. Desde entonces el port ha evolucionado por su cuenta (por ejemplo, en el polvo de los fondos), así que una misma semilla puede verse algo distinta en el juego.

## Licencia

Autor: **Raimundo Palma Méndez**.

Las imágenes, los textos braille y los metadatos generados son **CC0 1.0** (dominio público). Esa cesión **no incluye el código fuente**. Tienes los detalles en [`LICENSE`](LICENSE) y las librerías usadas en [`docs/CREDITOS.md`](docs/CREDITOS.md).

---

<div align="center">

Creado por **[Raimundo Palma Méndez](https://github.com/Rayelus5)**

⠛⠁⠇⠁⠭⠽ ⠎⠥⠗⠧⠊⠧⠕⠗

</div>
