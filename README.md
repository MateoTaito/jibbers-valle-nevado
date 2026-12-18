# Valle Nevado para Jibbers

Recreación jugable y editable del centro de esquí **Valle Nevado** (Chile) para
**Jibbers**, construida de forma reproducible a partir de datos de elevación,
cartografía abierta, el plano oficial de pistas y fotografías de referencia. El
proyecto produce mapas `.jbrmap` compatibles con **Jibbers Map Tools 0.5.0**,
listos para jugar y para seguir editando en Unity.

![Plano general de Valle Nevado 2.1](output/valle-2.1/preview.png)

*Valle Nevado 2.1: pistas por dificultad, remontes y 16 salidas sobre un único
terreno continuo de 5,5 × 5,5 km.*

## Qué ofrece el proyecto

- **Un mapa continuo del centro:** Valle Nevado 2.1 amplía el sector Prado a
  5,5 × 5,5 km con 38 pistas (43 tramos, 38,9 km), 15 andariveles y 16 salidas.
- **Un sector base muy trabajado:** Prado 1.8 conserva el relieve afinado,
  el snowpark, los edificios y la señalización del sector Prado / Vaivén /
  Bajo Cero.
- **Relieve real y pistas niveladas:** DTM GEM-15 de 15 m, corrección con una
  imagen de alturas y DEM Copernicus para los bordes y el horizonte.
- **Nieve con lógica propia:** las pistas quedan 0,60 m por debajo de la nieve
  circundante, que sube 0,75 m fuera de pista; el shader añade una capa visual
  de nieve profunda sobre el relieve físico.
- **Señalización fiel al plano:** carteles de doble cara con nombre, color y
  símbolo de dificultad, y miles de balizas de bambú a lo largo de los bordes.
- **Construcción paramétrica:** pistas, remontes, edificios y señalización se
  generan desde scripts versionados; cada versión se valida en Python y en
  Unity, y se puede regenerar.

## Mapas disponibles

### Valle Nevado 2.1 — correcciones de pistas y saltos naturales

[Mapa](output/valle-2.1/valle-nevado-21.jbrmap) · [14 correcciones sobre el terreno](output/valle-2.1/correcciones.png) · [señalización](output/valle-2.1/pistas.png) · [cordillera](output/valle-2.1/cordillera.png) · [laderas](output/valle-2.1/laderas.png) · [datos](output/valle-2.1/base_info.json)

- **Camino Bajo** incorpora un medio tubo natural de 506,5 m con cuatro saltos en sus paredes. Las 38 pistas tienen uno o dos saltos laterales cada una, 42 en total, modelados en el propio terreno.
- **Andes** suma un arrastre T de 69 m y una salida a 18 km/h. Se trasladaron el refugio Bajo Cero y el embarque de Vaivén.
- **15 edificios** al doble de ancho, fondo y altura, con seis en el hotel y tres refugios nuevos. Las colisiones y las terrazas siguen la escala de cada edificio.
- **111 grupos de rocas** en laderas pronunciadas, incluidos 14 a menos de 58 m de la nieve pisada. Una de las 16 salidas da acceso directo al snowpark.

Las [notas de revisión por versión](docs/REVISION-INTERNA.md) incluyen los puntos que conviene probar en Jibbers.


### Valle Nevado 2.0 — primera cobertura del centro

[Mapa](output/valle-2.0/valle-nevado-20.jbrmap) · [plano](output/valle-2.0/preview.png) · [señalización](output/valle-2.0/pistas.png) · [cordillera](output/valle-2.0/cordillera.png) · [laderas](output/valle-2.0/laderas.png) · [datos de generación](output/valle-2.0/base_info.json)

| Aspecto | Implementación |
|---|---|
| Terreno | 5.500 × 5.500 m en un solo chunk; heightmap 4097² (≈1,34 m por muestra); rango de juego 2.226–4.000 m |
| Pistas | 38 pistas en 43 tramos, 38,7 km; 4 verdes, 12 azules, 17 rojas y 5 negras; anchos de 14 a 32 m |
| Remontes | 14: 5 sillas, 1 góndola, 7 arrastres T y 1 telecuerda; 353 torres |
| Salidas | 15: una por cada estación superior y una entrada al snowpark |
| Edificios | 9: los 6 del sector Prado y 3 casetas de socorro aproximadas; 121 partes, 14 colisiones |
| Señalización | 43 carteles de doble cara y 7.430 balizas de bambú en 342 lotes |
| Horizonte | Cordillera de baja resolución basada en Copernicus hasta 14,6 km por lado y 68 afloramientos rocosos |
| Archivo | 49,4 MB, formato `.jbrmap` 0.5 |

La ampliación añade los andariveles **Andes Express, Mirador, Embalse,
Escondida, Ballicas, Tres Puntas, Valle del Inca y Ancla** a los seis de Prado.
La cordillera y las rocas son mallas visuales; la colisión del esquiador sigue
realizándose sobre el terreno. La correspondencia de pistas es una primera
revisión: consulta [Alcance y limitaciones](#alcance-y-limitaciones).

### Prado 1.8 — sector base

[Mapa](output/prado-1.8/valle-nevado-prado-18.jbrmap) · [vista general](output/prado-1.8/preview.png) · [edificios y carteles](output/prado-1.8/edificios.png) · [plano de balizas](output/prado-1.8/pistas.png) · [datos](output/prado-1.8/base_info.json)

Sector de 2.200 × 2.200 m (4,84 km²) con heightmap 2049² (≈1,07 m por muestra),
12 pistas en 15 tramos (7,7 km), seis remontes y siete salidas contando el
snowpark. Incluye los seis edificios redimensionados y la señalización
completa con 15 carteles y 1.475 balizas. Es la referencia del relieve, el
snowpark, las velocidades de salida y los edificios del sector original.

### Historial de mapas publicados

| Versión | Aporte principal |
|---|---|
| [Valle Nevado 2.1](output/valle-2.1/valle-nevado-21.jbrmap) | Correcciones c_1218, medio tubo, saltos, arrastre Andes, hotel y rocas |
| [Valle Nevado 2.0](output/valle-2.0/valle-nevado-20.jbrmap) | Terreno continuo de 5,5 × 5,5 km, 8 remontes nuevos, pistas y señalización del centro, cordillera y rocas |
| [Prado 1.8](output/prado-1.8/valle-nevado-prado-18.jbrmap) | 6 edificios redimensionados y señalización completa de las 12 pistas locales |
| [Prado 1.7](output/prado-1.7/valle-nevado-prado-17.jbrmap) | Edificios detallados con fachadas procedurales |
| [Prado 1.6](output/prado-1.6/valle-nevado-prado-16.jbrmap) | Salidas con dirección y velocidad iniciales reales |
| [Prado 1.5](output/prado-1.5/valle-nevado-prado-15.jbrmap) | Primeros 9 edificios simples de óxido |
| [Prado 1.4](output/prado-1.4/valle-nevado-prado-14.jbrmap) | Snowpark de 5 saltos y 14 rieles, salida propia y Prado top corregido |
| [Prado 1.3](output/prado-1.3/valle-nevado-prado-13.jbrmap) | Pistas niveladas transversalmente y salidas junto a las estaciones |
| [Prado 1.2](output/prado-1.2/valle-nevado-prado-12.jbrmap) | GEM-15, corrección de pendientes, rebaje de pistas y nieve fuera de pista |
| [Base 1.1](output/valle-nevado-prado.jbrmap) | Primer sector Prado jugable desde Copernicus y OSM |

El detalle de cambios está en [`CHANGELOG.md`](CHANGELOG.md). Las pruebas
manuales, notas de entorno y pasos por versión se guardan aparte en
[`docs/REVISION-INTERNA.md`](docs/REVISION-INTERNA.md).

## Las pistas

La dificultad, el nombre y las conexiones salen del plano de referencia
`resources/Formas/3MAPA_compressed.pdf`; la geometría procede de vías de
OpenStreetMap contrastadas con el relieve. Las pistas siguen el mismo código
visual que el plano:

| Dificultad | Símbolo y color | Pistas en 2.0 |
|---|---|---|
| Principiante (`novice`) | Círculo verde | Cuando, Cuncuna, Camino Bajo, Camino Puntilla |
| Fácil (`easy`) | Cuadrado azul | Polka, Tap I, Tap II, Fox Trot, Retorno Bajo, Lazo, Vals, La Felicidad, Camino Alto, Camino El Trote, Camino del Inca, Camino a Tres Puntas |
| Intermedio (`intermediate`) | Triángulo rojo | Sol I, Sol II, Sol, Diablada, Cancán, Retorno Alto, Retorno Medio, Luna, Samba, Tango I, Tango II, Milonga, El Beso, Pirca, A Todo Pulmón, La Oficina, Twist |
| Avanzado (`advanced`) | Rombo negro | Eclipse, Momia, Shake, Adrenalina, Cascada |

Cada pista está definida por un eje, un ancho y sus enlaces con otras pistas o
con las estaciones. El proceso de modelado busca que se esquíe bien sin perder
el relieve real:

1. **Trazado:** se parte de los nodos OSM, fusionando vías cuando corresponde y
   sustituyendo puntos concretos donde el plano o las correcciones lo indican.
   Los anchos van de 14 a 32 m.
2. **Perfil longitudinal:** se eliminan lomas artificiales con un ajuste
   monótono decreciente. El generador rechaza cualquier tramo que suba más de
   0,5 m; en 2.0 el máximo es 0,43 m.
3. **Nivelación transversal:** se tiende una plataforma a lo ancho del eje sin
   aplanar la pendiente de bajada. En 2.0, sobre 38.591 cortes, la inclinación
   lateral mediana es 0,63° y el percentil 90 es 2,22°. En Prado 1.8 son 0,61° y
   3,06°.
4. **Rebaje y transición:** la pista baja 0,60 m y el terreno fuera de pista
   sube 0,75 m. Entre ambos hay una transición suavizada de 5 m que sirve de
   tope visual y físico. Las estaciones, salidas, carriles de arrastre y el
   snowpark quedan despejados.
5. **Escala de pendientes:** sobre el relieve corregido se aplica un factor
   ×1,20 respecto de la cota 2.950 m, igual que en las versiones anteriores,
   para que las bajadas tengan la inclinación de juego esperada.
6. **Salidas:** cada salida se coloca al costado de la estación superior,
   apoyada sobre la nieve y orientada cuesta abajo. En el sector Prado
   (1.6–1.8) y en 2.0 los esquís quedan ajustados a la superficie del terreno
   y las salidas llevan velocidad inicial real.

El **snowpark** de Prado tiene cinco saltos esculpidos en el terreno (rampa,
meseta y recepción) y 14 rieles de modelos distintos del catálogo de Jibbers,
incluido un riel en C. Su salida propia está entre Tap I y Tap II.

## Del dato al mapa

Cada aspecto del mapa tiene un proceso reproducible:

### Relieve y terreno

- **Fuente base:** DTM **GEM-15 v1.1.0** de Google a 15 m para el área esquiable
  (en 2.0, una ventana de 400 × 400 muestras; en Prado, 174 × 174) y
  **Copernicus DEM GLO-30** para bordes y horizonte.
- **Corrección de alturas:** `tools/height_reference.py` alinea la imagen
  `resources/Formas/Height_map_gondola.png` con ocho estaciones de remonte y lee su
  escala de color. Aplica el 40 % de la diferencia suavizada y calibrada
  respecto al DTM, acotada a ±4 m, para corregir pendientes amplias.
- **Conversión a Jibbers:** las alturas se normalizan a 16 bits con el rango
  vertical del chunk. El validador vuelve a leer ese mismo R16 para comprobar
  todo lo demás. Las salidas se ajustan a la cuantización del
  `TerrainCollider` de Unity para que las suelas no floten ni atraviesen la
  nieve.
- **2.0 en un solo terreno:** 4097² muestras cubren los 5,5 km con 1,34 m por
  muestra, sin costuras entre sectores.

### Nieve pisada y nieve profunda

`shape_snow` rasteriza la unión de todas las pistas, enlaces, estaciones y
carriles, aplica distancia a la zona despejada y suaviza el borde. A partir de
esa misma máscara se modifica el relieve físico y se generan dos texturas:

- `_SnowMask`: canal A = profundidad de nieve profunda (0 = pisada, 1 = powder).
- `_SnowMask2`: dirección de la pendiente para orientar el corrugado visual.

El shader `BasicSnowTerrain` suma su capa de nieve sobre el terreno; por eso las
pistas se ven y se sienten más bajas que la nieve que las rodea.

### Andariveles y salidas

- Cada remonte es un `MapObject` nativo del catálogo (`chairlift`, `gondola`,
  `tbar` o `ropetow`) con su bloque `lift` de estación superior y torres.
- Las torres se separan unos 42 m (30 m en Andes Express; hasta 32 m o 22 m en
  arrastres) y se desplazan de los cruces para no invadir pistas. En 2.0 hay
  **353 torres**.
- Las plataformas de góndola miden 28 × 40 m y quedan niveladas; las
  telecuerdas se perfilan con cable a más de 1 m de la nieve. El validador mide
  el despeje cable-nieve cada 50 cm con la misma ecuación de catenaria del SDK.
- Cada estación superior tiene su salida. Jibbers deduce dirección y velocidad
  inicial del vector `velocity` 3D del spawn; en Unity se exponen como
  **Forward Velocity** y `Speed (kph)` editables.
- Los tipos con `platter` o `t-bar` en OSM se exportan como `tbar` con anclas T
  configuradas (separación 12 m, extensión 5 m). En total 2.0 tiene 5 sillas,
  1 góndola, 7 arrastres T y 1 telecuerda.

### Edificios

Los edificios son aproximaciones paramétricas a partir de las fotografías de
referencia `resources/Fotos/Hotel_vista_*.png` y `resources/Fotos/Vista_*.png`:

- **Prado 1.8** conserva seis edificios: refugio de Bajo Cero con terraza,
  chalet, torre de 30,5 m y ala larga del hotel, pabellón de la plaza y nave de
  servicio. Se retiró la pantalla LED de la plaza.
- **2.0** añade tres casetas de socorro junto a los accesos de Andes, Mirador y
  Tres Puntas, basadas en los símbolos del plano.
- `tools/buildings_v2.py` compone los volúmenes con cuatro mallas compartidas
  (`BuildingWall`, `GableRoof`, `GableWall`, `SlopedTower`) y texturas PNG
  procedurales de fachadas, madera, vidrio, nieve y hojalata. Cada huella se
  apoya en la nieve mínima de su base, con cimientos enterrados y colisiones
  `BoxCollider`. En 2.0 son 121 partes visuales, 14 colisiones, 20 texturas y
  24 materiales.

### Señalización y bambúes

![Plano de señalización de Valle Nevado 2.0](output/valle-2.0/pistas.png)

- **Carteles:** 43 carteles de doble cara en 2.0 (15 en Prado 1.8), uno por
  tramo, con el nombre de la pista y el símbolo y color de su dificultad. Son
  visuales, sin colisión, y se agrupan por lotes.
- **Balizas:** `tools/piste_markings.py` recorre los contornos reales de la
  nieve pisada, no simples desplazamientos del eje, y mide la separación sobre
  la pendiente en 3D. En 2.0 hay 7.430 balizas (1.475 en Prado 1.8) de 1,60 m de
  altura y 5,5 cm de diámetro, con una banda reflectante blanca. La separación
  mediana entre vecinas es 10,00 m.
- Se abren huecos automáticamente en cruces, estaciones, salidas, rieles y
  edificios. Entre Tap I y Tap II se marcan también los bordes interiores sobre
  la explanada compartida. Las balizas se empaquetan en mallas por tramo para
  aprovechar el descarte por distancia.

### Cordillera y rocas

![Cordillera y afloramientos rocosos de Valle Nevado 2.0](output/valle-2.0/cordillera.png)

Para rodear el dominio esquiable con la montaña real:

- `tools/range_mesh.py` construye un horizonte de baja resolución desde
  Copernicus DEM hasta **14,6 km por lado** desde el centro (muestras cada
  145 m). Los anillos exteriores se densifican a 12, 36 y 80 m del borde, y los
  vértices interiores se hunden hasta 35 m para que no asomen por el terreno de
  juego; la iluminación se resuelve con colores de vértice de nieve y roca.
- La cordillera ocupa 167.872 triángulos en 9 lotes y usa
  `disable-distance-culling`; se desactiva `allow-background-mountains` para no
  duplicar montañas de fondo.
- En 2.0 los afloramientos rocosos se generan donde la pendiente supera 39°, la zona
  está a más de 58 m de la nieve pisada y el grupo tiene al menos 20 muestras
  conectadas. En 2.0 hay 68 grupos (103.394 triángulos en 13 lotes), elevados
  entre 1,3 y 3,05 m sobre el terreno, que emergen de la nieve como crestas.
- En 2.1 el umbral baja a 36° y cuatro muestras conectadas. Se elimina el margen de 58 m y se excluyen los triángulos sobre nieve pisada.
- Rocas y cordillera son **solo visuales**; la física del esquiador sigue
  apoyada en el terreno.

### Validación

El proyecto comprueba cada mapa en tres capas:

1. **Generación:** `tools/build_base.py` falla si un tramo sube más de 0,5 m, si
   la pendiente transversal es excesiva (percentil 90 > 4°), si una huella
   invade una pista o remonte, o si el R16 se sale de rango.
2. **Validador Python:** `tools/validate_jbrmap.py` relee el `.jbrmap` y
   comprueba R16 y máscaras, anclajes y cables de remontes, distancias entre
   torres, despeje de cables, nivelación de plataformas, contacto de esquís,
   dirección y velocidad de salidas, snowpark, edificios, colisiones,
   señalización y píxeles de texturas.
3. **Unity 6000.3.12f1 + Map Tools 0.5.0:** `ValleNevadoTools.cs` importa desde
   cero, guarda y reabre la escena, reconstruye los cables con `LiftGeometry`,
   mide el contacto con `TerrainCollider` y, si se pide, exporta una copia para
   volver a pasar el validador. El auditor externo
   `auditar_jbrmap.py` revisa estructura, referencias y recuentos.

En la revisión de 2.0 se importó, guardó, reabrió, comprobó y reexportó el mapa
en una copia aislada de Unity 6000.3.12f1. El mapa generado y el reexportado
pasan el validador y la auditoría con **416 objetos propios, 528 partes, 14
colisiones, 369 mallas y 64 texturas**. Las versiones históricas se conservan:
Prado 1.8 regenera byte a byte igual tras estos cambios. Los resultados
detallados están en [`docs/REVISION-INTERNA.md`](docs/REVISION-INTERNA.md).

## Estructura del repositorio

```text
tools/                  generadores, configuraciones y validadores
  build_base.py         orquestador principal: terreno, pistas, nieve y mapa
  sector.py             geometría de terreno, remontes y nivelación de pistas
  december.py / valle21.json  correcciones y saltos de diciembre
  valle.py / valle20.json   ampliación a todo Valle Nevado
  height_reference.py   calibración de pendientes con imagen de alturas
  snowpark.py           saltos y rieles del snowpark
  buildings.py          edificios simples de óxido
  buildings_v2.py       edificios detallados con texturas procedurales
  piste_markings.py     carteles, bambúes y plano de señalización
  range_mesh.py         cordillera de fondo y afloramientos rocosos
  relief_review.py      vistas de relieve en Blender
  validate_jbrmap.py    validación del .jbrmap generado o reexportado
  prado12.json … prado18.json, config.json   configuraciones por versión
output/                 mapas .jbrmap, planos, renders y base_info.json
UnityProject/           proyecto Unity 6000.3.12f1 (URP + Map Tools 0.5.0)
  Assets/Editor/ValleNevadoTools.cs   importación, comprobación y exportación
  Packages/fun.jibbers.map-tools/     SDK vendorizado
resources/              imágenes de referencia, alturas y correcciones
data/processed/         extracto OSM de Valle Nevado
docs/REVISION-INTERNA.md   pruebas por versión y notas internas
```

Las entradas grandes (`data/raw/`, el PDF local, `.venv/` y las cachés de Unity)
no se versionan; se pueden volver a obtener con las instrucciones siguientes.

## Regenerar y comprobar

Requisitos: Python 3.14 (probado con las versiones de `requirements.txt`),
Blender opcional para las vistas de relieve y Unity 6000.3.12f1 para el ciclo de
importación/exportación.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Valle Nevado 2.1: descarga la ventana GEM-15 si falta y genera el mapa
.venv/bin/python tools/fetch_valle.py
.venv/bin/python tools/build_base.py --config tools/valle21.json
.venv/bin/python tools/validate_jbrmap.py output/valle-2.1/valle-nevado-21.jbrmap
.venv/bin/python tools/review_december.py

# Vistas de relieve en Blender
blender --background --factory-startup --python "$PWD/tools/relief_review.py"

# Sector Prado 1.8
.venv/bin/python tools/build_base.py --config tools/prado18.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.8/valle-nevado-prado-18.jbrmap
```

Para generar la base 1.1 y las versiones 1.2–1.8 se usa `tools/config.json` o
`tools/prado12.json` … `tools/prado18.json` con el mismo comando. Las
dependencias de datos están documentadas en
[Créditos, datos y licencias](#créditos-datos-y-licencias).

**Unity:** `./abrir-unity.sh` abre directamente **Valle Nevado 2.1** y genera su
escena la primera vez si falta; las demás versiones se importan desde **Jibbers
→ Valle Nevado → Importar…**. Los argumentos adicionales se pasan a Unity y el
modo sin interfaz conserva `-projectPath`. Definir `VN_CHECK_EXPORT_DIR` hace
que, tras reabrir y comprobar la escena, Unity exporte una copia para volver a
validarla con Python. El flujo completo, el entorno local y los respaldos están
en [`docs/REVISION-INTERNA.md`](docs/REVISION-INTERNA.md).

## Créditos, datos y licencias

- **GEM-15 v1.1.0** — *This dataset is produced by Google*, CC BY 4.0.
  Recorte e interpolación para el juego. Fuente:
  <https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/m40_m80/wm71sm34/dtm/zall/mosaic.tif>.
  `data/raw/gem15-prado.tif` y `data/raw/gem15-valle.tif` son entradas locales.
- **Copernicus DEM GLO-30** — © ESA / Copernicus. Tile
  `Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif` en `data/raw/`.
- **OpenStreetMap** — © OpenStreetMap contributors, ODbL 1.0. El extracto ya
  procesado está en `data/processed/osm_valle_nevado.json`; se regenera desde
  el PBF de Geofabrik con `tools/extract_osm.py`.
- **Plano de pistas** — `resources/Formas/3MAPA_compressed.pdf` es la referencia local
  de nombres, dificultades y enlaces; no se distribuye en git.
- **Jibbers Map Tools 0.5.0** — MIT; copia vendorizada en
  `UnityProject/Packages/fun.jibbers.map-tools/` con su propia licencia.
- **TessaDEM** — descarga opcional mediante `tools/fetch_tessadem.py`, ODbL 1.0;
  no se usa para generar los mapas publicados.
- **Código y textos de este repositorio** — MIT, consulta [`LICENSE`](LICENSE).

## Alcance y limitaciones

- **Valle Nevado 2.0 es una primera correspondencia del centro.** Los recorridos
  se cotejaron con OSM y el plano, pero conviene revisar las entradas y curvas
  en terreno. Quedan sin marcar Rock & Roll, Camino Ostra, Charlestón, El
  Plomo, El Dedo, Cerro Amarillo, La Ola y el circuito de Boarder Cross por no
  tener un eje fiable. Tampoco se añadieron pistas de centros vecinos.
- Los remontes con `platter` se representan con el objeto `tbar` del catálogo;
  la góndola usa la geometría de silla como previsualización en Unity.
- GEM-15 y Copernicus describen lomas y quebradas, no microrelieve. Los
  edificios, las casetas y la señalización son aproximaciones.
- **Falta prueba dentro de Jibbers:** el aspecto final, el rendimiento con
  4097² muestras, 369 mallas y 49 MB de mapa, y la física de salidas y rieles
  deben confirmarse en el juego. Las vistas de Blender y las validaciones de
  Unity comprueban datos y geometría, no la experiencia final.
- Las rocas y la cordillera no tienen colisión. La superficie de juego sigue
  siendo el terreno.
