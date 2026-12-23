# Catálogo de rasgos · ElClub Nebula

> La fuente de verdad son `config/traits.yaml` y `config/palettes.yaml`; este documento los explica.

## 1. Concepto

En algún lugar del cielo hay una región llamada **la Nebulosa ElClub**. Un viejo terminal de observatorio, el **ECN Survey Terminal**, la recorre, cataloga cada galaxia que encuentra y la transcribe en **braille**. Cada carácter es una celda de 2×4 puntos, así que el cielo entero se podría leer con los dedos.

Todas las piezas comparten esta técnica. La rareza sale de la galaxia en sí: su tipo, su paleta, su núcleo y los fenómenos que la rodean.

Cada galaxia tiene su ficha en el catálogo: designación, nombre propio, coordenadas, distancia y edad.

## 2. Identidad de cada galaxia

| Campo | Formato | Ejemplo |
|---|---|---|
| Designación | `GX-` + id con 4 cifras | `GX-0042` |
| Nombre propio | Sílabas generadas con la semilla de la galaxia | `Velathra`, `Orinuxa`, `Kaselmir` |
| Coordenadas | RA/Dec ficticias, solo en la descripción | `RA 14h 22m 07s · Dec +38° 12′ 44″` |

**Descripción** (en inglés; plantilla y frases en `config/descriptions.yaml`). Ejemplo real, la galaxia #468:

> *GX-0468 · Liuxla. A colossal, face-on spiral galaxy with five arms and a quasar core, adrift in the deep void. Relativistic jets erupt from its core. Transcribed in Braille by the ECN Survey Terminal. RA 13h 54m 48s · Dec +33° 56′ 24″ · 212 million light-years away · 11.0 billion years old · 722 billion stars · apparent magnitude 10.6.*

Los cuatro datos científicos van también como números en los JSON (`output/metadata/`).

**Descripción del catálogo:**

> *ElClub Nebula is a survey of 1,000 galaxies in a fictional corner of the universe, catalogued by an old observatory terminal that transcribes the sky in Braille. Every galaxy is generated from a single seed and drawn dot by dot.*

## 3. Técnica de render: braille

**Todas las galaxias se dibujan en braille.**

| Parámetro | Valor inicial | Nota |
|---|---|---|
| Caracteres | `⠁⠃⠇⡇⣇⣧⣷⣿` (2×4 puntos por carácter) | 256 combinaciones posibles por celda |
| Columnas | 192, es decir, 384 puntos de ancho a 2048 px | Fijada |
| Encendido de puntos | Tramado ordenado (Bayer 4×4) según la densidad | Transiciones suaves sin ruido aleatorio |
| Estrellas brillantes | Pequeñas cruces de puntos en el color de acento | |
| Post-procesado | *Glow* aditivo y viñeta, sin grano | Sin *scanlines* ni aberración cromática, salvo en Amber CRT (efecto de monitor CRT exclusivo). |

## 4. Paletas

Se interpolan en OKLab, desde los brazos exteriores (izquierda) hasta el núcleo (derecha).

| Paleta | Peso | Gradiente (hex) | Acento | Nota |
|---|---|---|---|---|
| Andromeda Blue | 16 % | `0A1633 → 1B4A8A → 3A8BDB → 9DD2FF → F3FBFF` | `FFD59E` | Espiral clásica, azul frío |
| Terminal Green | 14 % | `021407 → 06501B → 12A23A → 59F57A → E4FFE9` | `F2FFF4` | Fósforo verde, sin tinte estelar |
| Solar Gold | 13 % | `1E1204 → 6A460A → D9A11C → FFD447 → FFF7D6` | `8FE3FF` | Oro amarillo de luz solar, con estrellas azules |
| Crimson Nebula | 11 % | `22050D → 661030 → C2244B → FF6B7A → FFE4E7` | `FFF0C2` | Hidrógeno ionizado |
| Emerald Void | 10 % | `02191A → 0A5246 → 179C78 → 6CF0C0 → E8FFF7` | `D6B4FF` | Esmeralda con estrellas violeta |
| **Amber CRT** | 9 % | `160A1E → 4A1630 → B3440A → FF9A1A → FFE0A0` | `7FF4FF` | Monitor ámbar: sombras ciruela, detalles cian `2FE0CF` y efecto CRT (desconvergencia RGB y *scanlines* finas) |
| Ultraviolet | 8 % | `12082A → 431A85 → 8538F5 → C79CFF → F6EEFF` | `7DF9FF` | Violeta con estrellas cian |
| **Neon Synapse** | 7 % | `12031F → 6A0F5C → FF2E97 → 2EE6FF → EFFFFF` | `FFF35C` | Dúo magenta-cian ciberpunk |
| Monochrome | 6 % | `101215 → 383D45 → 7B838E → C4CAD2 → FFFFFF` | `FFFFFF` | Blanco y negro |
| Prismatic | 4 % | `FF3D7F → FF9F1C → F7F052 → 2EC4B6 → 5B5FEF → B14AED` | `FFFFFF` | El color gira con el ángulo |
| Antimatter | 2 % | `C9C3B8 → 8A8296 → 4B3F6B → 1E1338 → 07030F` | `D4004C` | Invertida, sobre fondo papel `ECE8DF` |

## 5. Rasgos y frecuencia esperada

Las frecuencias son aproximadas y ya tienen en cuenta las reglas de la sección 6. `python -m galaxy_generator rarity` las mide con una simulación.

**Galaxy Type**: Spiral 30 % · Barred Spiral 22 % · Elliptical 16 % · Lenticular 10 % · Irregular 10 % · Ring 6 % · Dwarf 4 % · Merger 2 %

**Arms** (solo en las ≈520 espirales): 2 → 40 % · 3 → 25 % · 4 → 20 % · 5 → 10 % · 6 → 5 %. En los demás tipos el atributo no aparece.

**Size**: Compact 20 % · Medium 40 % · Large 28 % · Colossal 12 %

**Inclination** (solo en espirales, barradas, lenticulares y anulares, ≈68 % de la colección): Face-On 50 % · Tilted 38 % · Edge-On 12 %. En elípticas, irregulares y enanas la orientación apenas se nota, y en una fusión cada galaxia tiene la suya: en esos tipos el atributo no aparece.

**Core**: Faint 28 % · Bright 47 % · Quasar 18 % · Double Nucleus 7 %

**Star Density**: Sparse 20 % · Normal 45 % · Dense 25 % · Saturated 10 %

**Background**: Deep Void ≈31 % · Starfield ≈34 % · Nebular Dust ≈18 % · Cosmic Web ≈12 % · Microwave Background ≈5 %

**Phenomenon**:

| Valor | Esperado (≈) | Real (semilla 20261104) | Cómo se ve |
|---|---|---|---|
| None | 749 | 721 | — |
| Supernova | 58 | 58 | Una retícula: estrella blanca con cruz de difracción larga, picos diagonales y una cáscara en anillo |
| Satellite Galaxy | 53 | 54 | Galaxia compañera, con brazos o esferoidal, junto a la principal |
| Globular Cluster | 52 | 61 | De 5 a 10 cúmulos densos y esféricos en el halo |
| Comet | 36 | 54 | Cometa en primer plano: cabeza brillante, cola de iones recta y cola de polvo curvada |
| Pulsar | 21 | 17 | Estrella de neutrones con dos haces opuestos y pulsos concéntricos |
| Relativistic Jets | 15 | 20 | Dos chorros que salen del núcleo, con nudos y lóbulos (solo con núcleo Quasar) |
| Einstein Ring | **12 (cuota)** | 12 | Anillo de luz de una galaxia de fondo, curvado por la masa de esta, con arcos más brillantes |
| Anomaly | **3 (cuota)** | 3 | El terminal falla: bandas de celdas desplazadas, bloques corruptos, filas sin señal y colores cruzados. También se corrompe el texto braille |

**Rarity Tier**: se calcula después de generar (sección 8).

## 6. Reglas de compatibilidad

| Regla | Motivo |
|---|---|
| Dwarf ✗ Large / Colossal | Una enana es pequeña por definición |
| Dwarf ✗ Quasar / Double Nucleus | Núcleos demasiado extremos para una enana |
| Dwarf ✗ Einstein Ring | No tiene masa suficiente para hacer de lente |
| Merger ✗ Compact | Hace falta espacio para dos galaxias y sus colas de marea |
| Merger ✗ Satellite Galaxy | La segunda galaxia ya hace ese papel |
| Ring ✗ Edge-On | Vista de canto, el anillo queda reducido a una línea |
| Relativistic Jets → solo con Core = Quasar | Los chorros los produce un núcleo activo |
| Antimatter → Background = Deep Void | Los fondos con textura no se leen bien invertidos |

## 7. Atributos numéricos

**No cuentan para la rareza.** Van en la descripción de cada galaxia y, como números, en los JSON.

| Atributo | Rango | Coherencia |
|---|---|---|
| Distance (Mly) | 8 – 4.200 | Distribución logarítmica |
| Age (Gyr) | 0,8 – 13,4 | Según el tipo: elípticas viejas (9–13,4), irregulares jóvenes (0,8–6) |
| Star Count (Billions) | 0,01 – 2.000 | Según el tamaño; las enanas, entre 0,01 y 5 |
| Apparent Magnitude | calculada | Cuantas más estrellas y más cerca, más brillante (magnitud menor): m = M + 5·log₁₀(d / 10 pc) |

## 8. Niveles de rareza

Puntuación por contenido de información: `score = Σ −log₂(frecuencia real de cada valor)`. Un rasgo que la galaxia no tiene (Arms en una elíptica, Inclination en una fusión) cuenta como el valor «No aplica», con su propia frecuencia. Se ordena del 1 al 1.000 (en los empates gana el número de galaxia más bajo) y se asignan los niveles por puesto:

| Nivel | Proporción | Piezas |
|---|---|---|
| Common | 50 % | 500 |
| Uncommon | 25 % | 250 |
| Rare | 15 % | 150 |
| Epic | 7 % | 70 |
| Legendary | 3 % | 30 |

Para que lo raro también **se vea** raro, los valores poco frecuentes (Prismatic, Antimatter, Merger, Einstein Ring, Anomaly…) tienen que ser visualmente los más espectaculares.
