# Valle Nevado para Jibbers — base editable

Este proyecto genera una **base jugable y editable** del sector **Prado / Vaivén / Bajo Cero** de Valle Nevado (Chile) para Jibbers, a partir de:

- **Relieve:** Google GEM-15 (15 m) y referencias de altura desde Prado 1.2; Copernicus DEM GLO-30 (30 m) para cubrir huecos y para la base 1.1.
- **Pistas y remontes:** OpenStreetMap (© OpenStreetMap contributors, ODbL).
- **Selección de pistas y enlaces:** plano de Valle Nevado `3MAPA_compressed.pdf`.
- **Formato de mapa:** `.jbrmap` compatible con **Jibbers Map Tools 0.5.0** (`fun.jibbers.map-tools`, MIT).

## Estado actual

- **Prado 1.8:** [mapa](output/prado-1.8/valle-nevado-prado-18.jbrmap) · [vista general](output/prado-1.8/preview.png) · [edificios y carteles](output/prado-1.8/edificios.png) · [plano de balizas](output/prado-1.8/pistas.png) · [datos de generación](output/prado-1.8/base_info.json).
- **Prado 1.7:** [mapa](output/prado-1.7/valle-nevado-prado-17.jbrmap) · [vista general](output/prado-1.7/preview.png) · [vistas de los edificios](output/prado-1.7/edificios.png) · [datos de generación](output/prado-1.7/base_info.json).
- **Prado 1.6:** [mapa](output/prado-1.6/valle-nevado-prado-16.jbrmap) · [vista general](output/prado-1.6/preview.png) · [datos de generación](output/prado-1.6/base_info.json).
- **Prado 1.5:** [mapa](output/prado-1.5/valle-nevado-prado-15.jbrmap) · [vista general](output/prado-1.5/preview.png) · [vistas de los edificios](output/prado-1.5/edificios.png) · [datos de generación](output/prado-1.5/base_info.json).
- **Prado 1.4:** [mapa](output/prado-1.4/valle-nevado-prado-14.jbrmap) · [vista general](output/prado-1.4/preview.png) · [Prado top antes y después](output/prado-1.4/prado-top.png) · [plano del snowpark](output/prado-1.4/snowpark.png) · [datos de generación](output/prado-1.4/base_info.json).
- **Prado 1.3:** [mapa](output/prado-1.3/valle-nevado-prado-13.jbrmap) · [vista general](output/prado-1.3/preview.png) · [cortes transversales](output/prado-1.3/cortes.png) · [datos de generación](output/prado-1.3/base_info.json).
- **Prado 1.2:** [mapa](output/prado-1.2/valle-nevado-prado-12.jbrmap) · [vista general](output/prado-1.2/preview.png) · [comparación con 1.1](output/prado-1.2/comparacion.png) · [datos de generación](output/prado-1.2/base_info.json).
- **Base 1.1:** `output/valle-nevado-prado.jbrmap`. Las ocho versiones usan formato 0.5 y se pueden instalar juntas en `~/.config/Jibbers/Maps/`.
- **Proyecto Unity listo:** `UnityProject/` (URP + `fun.jibbers.map-tools` + script de importación).
- **Editor Unity instalado:** `~/Unity/Hub/Editor/6000.3.12f1/Editor/Unity` (`6000.3.12f1`, la misma versión que reporta Jibbers).
- **Unity Hub (Flatpak):** `com.unity.UnityHub`.
- **Lanzador con librerías compatibles:** `./abrir-unity.sh` o `~/.local/bin/unity-editor`.
- **Licencia Unity Personal:** activada desde Unity Hub (Flatpak). La licencia se copió de `~/.var/app/com.unity.UnityHub/config/unity3d/Unity/licenses/UnityEntitlementLicense.xml` a `~/.config/unity3d/Unity/licenses/` para que el editor nativo la reconozca. El editor ya abre el proyecto y la escena correctamente.
- **Repositorio:** público en GitHub — <https://github.com/MateoTaito/jibbers-valle-nevado> (primera publicación: 2026-12-17). Se versiona el código, el proyecto Unity, la salida 1.1 y los datos procesados; las entradas locales grandes o descargables quedan fuera de git (qué incluye y cómo reobtenerlas: sección «Repositorio» más abajo). Historial de versiones en [`CHANGELOG.md`](CHANGELOG.md).

La escena importada está en `UnityProject/Assets/Scenes/valle-nevado-prado_base.unity`. Los respaldos de la versión inicial y de la corrección a la 1.1, con herramientas, salidas y assets de Unity, están en `backups/antes-correccion-prado-1.0.tar.gz` y `backups/antes-correccion-prado-1.1.tar.gz` (locales, no versionados en git).

### Probar Prado 1.8

Abre **Valle Nevado - Prado 1.8** en Jibbers. Desde **Prado top** se ven los carteles de Cuando y Polka. Los **15 accesos** de los 12 recorridos locales tienen carteles de doble cara con el nombre y el símbolo de dificultad de `resources/3MAPA_compressed.pdf`. Cuando tiene tres tramos señalizados y Tap I tiene dos, incluido el enlace hacia Sol.

| Símbolo y color del plano | Pistas | Balizas |
|---|---|---:|
| Círculo verde | Cuando, Cuncuna | 378 |
| Cuadrado azul | Polka, Tap I, Tap II, Fox Trot, Retorno Bajo | 579 |
| Triángulo rojo | Sol I, Sol II, Sol, Diablada, Cancán | 518 |

Los **1.475 palos de bambú** sobresalen 1,60 m de la nieve, miden 5,5 cm de diámetro en la base y tienen una banda blanca cerca de la punta. `tools/piste_markings.py` sigue ambos contornos de la nieve pisada y mide la separación sobre la pendiente (objetivo 10 m; mediana al vecino más próximo: 9,98 m). Deja aberturas en cruces, estaciones, salidas y módulos del parque. Entre Tap I y II usa también el ancho de cada pista para marcar los bordes interiores sobre la explanada compartida. Agrupa los palos en 69 mallas por tramo. Los carteles y las balizas son visuales, sin colisión.

Quedan **seis edificios**. Bajo Cero es un solo refugio con techo oscuro y terraza. El hotel tiene una torre de 30,5 m, un ala de 34 m de largo y un chalet con el balcón por encima de la ladera. En la plaza se acercaron el pabellón y la nave de servicio a la estación y se retiraron la pantalla, su marco y la textura del mapa. Se conservan el relieve, las máscaras, el snowpark, los remontes y las siete salidas de 1.7.

Para regenerar la señalización se necesita la fuente `DejaVuSans-Bold.ttf`. Los nombres, colores y símbolos del plano están en `tools/prado18.json`. Las posiciones por tramo y lado se guardan en `base_info.json`, en `piste_markings.entries`.

```bash
.venv/bin/python tools/build_base.py --config tools/prado18.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.8/valle-nevado-prado-18.jbrmap
install -Dm644 output/prado-1.8/valle-nevado-prado-18.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-18.jbrmap
```

Escena editable: `UnityProject/Assets/Scenes/valle-nevado-prado-18_base.unity`. Reimportación: **Jibbers → Valle Nevado → Importar Prado 1.8** o `ImportPrado18Batch`. Se comprobaron la importación, el guardado, la reapertura y la reexportación en Unity con Map Tools 0.5.0. El mapa generado y el reexportado pasan el validador y la auditoría. Las vistas son renders de Blender; falta la prueba en Jibbers.

### Probar Prado 1.7

Abre **Valle Nevado - Prado 1.7** en Jibbers o `UnityProject/Assets/Scenes/valle-nevado-prado-17_base.unity` en Unity. Sustituye los nueve volúmenes de óxido por composiciones aproximadas a partir de las ocho imágenes de referencia `resources/Hotel_vista_*.png` y `resources/Vista_*.png`:

- **Bajo Cero:** refugio de madera con cubierta de nieve, ventanal mirador, chimeneas, terraza con barandilla, banderines azules y kiosco naranja; anexo bajo y cabaña con porche.
- **Hotel Vaivén:** torre central de 21,5 m con techo inclinado, podio acristalado, franja de escalera y antenas; ala oeste abuhardillada y chalet de entrada con balcón, chimenea y ventanal en el hastial.
- **Plaza de la Góndola:** pabellón con zócalo blanco de escaparates, bay central a dos aguas, pantalla LED emisiva y ala baja de ventanas pequeñas; nave de servicio con portal oscuro, panel naranja y cartel azul; anexo A-frame con balcón y hastial de madera.

Los nueve edificios usan cuatro mallas compartidas (`BuildingWall`, `GableRoof`, `GableWall` y `SlopedTower`), 23 texturas PNG procedurales (fachadas, vidrio, nieve, hojalata oscura, pantalla y carteles) y 27 materiales `Custom/CustomObjectLit`; suman 133 partes visuales y 13 `BoxCollider`. La pantalla LED es el único material emisivo. `tools/buildings_v2.py` apoya cada edificio sobre la nieve mínima de su huella, ampliada con terrazas, balcones, porches y el bay: las bases quedan de 0,38 a 0,71 m bajo la nieve mínima y los muros libres de 1,4 a 14,7 m sobre la nieve más alta. Ninguna huella invade pistas, remontes, salidas ni el snowpark.

`tools/prado17.json` hereda de `tools/prado16.json` y conserva las siete velocidades de salida. Para generar, comprobar e instalar esta versión:

```bash
.venv/bin/python tools/build_base.py --config tools/prado17.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.7/valle-nevado-prado-17.jbrmap
install -Dm644 output/prado-1.7/valle-nevado-prado-17.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-17.jbrmap
```

La importación, guardado, reapertura y reexportación con Unity 6000.3.12f1 y Map Tools 0.5.0 conservan las 4 mallas, 23 texturas (persistidas como PNG sRGB en `Assets/ValleNevado/Generated/`), 27 materiales, 133 partes y 13 colliders; el mapa reexportado vuelve a pasar el validador. Vistas ilustrativas en `output/prado-1.7/edificios.png` y vista general en `output/prado-1.7/preview.png`. Falta probar el aspecto y la colisión dentro de Jibbers. Para reimportar: **Jibbers → Valle Nevado → Importar Prado 1.7** o `ImportPrado17Batch`.

### Probar Prado 1.6

Abre **Valle Nevado - Prado 1.6** en Jibbers o `UnityProject/Assets/Scenes/valle-nevado-prado-16_base.unity` en Unity. Las siete salidas tienen ahora velocidad inicial real y dirección alineada con su rumbo y pendiente, como en los mapas oficiales:

| Salida | Velocidad inicial | Rumbo | Pendiente |
|---|---:|---:|---:|
| Prado | 36,0 km/h (10,0 m/s) | 100,5° | 3,8° |
| Vaivén | 36,0 km/h (10,0 m/s) | 257,9° | 9,5° |
| Candonga | 36,0 km/h (10,0 m/s) | 247,1° | 15,8° |
| Bajo Cero | 12,6 km/h (3,5 m/s) | 124,8° | 0,0° |
| Carrusel | 36,0 km/h (10,0 m/s) | 234,6° | 15,3° |
| Baby | 30,0 km/h (8,3 m/s) | 223,5° | 5,1° |
| Snowpark | 25,2 km/h (7,0 m/s) | 256,6° | 10,7° |

Jibbers calcula la dirección y la velocidad de partida a partir del vector `velocity` de cada spawn. Todos parten ya con movimiento real; los esquís siguen apoyados sobre la nieve (0–2 cm). En la escena de Unity, los `MapSpawnPoint` de 1.6 usan **Forward Velocity** con la velocidad en km/h editable, de modo que al cambiar `Speed (kph)` y reexportar se actualiza el vector.

`tools/prado16.json` hereda de `tools/prado15.json`. Para generar, comprobar e instalar esta versión:

```bash
.venv/bin/python tools/build_base.py --config tools/prado16.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.6/valle-nevado-prado-16.jbrmap
install -Dm644 output/prado-1.6/valle-nevado-prado-16.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-16.jbrmap
```

Para reimportar: **Jibbers → Valle Nevado → Importar Prado 1.6** o `ImportPrado16Batch`. El validador comprueba módulo, dirección y sentido de las siete velocidades; falta confirmar las salidas dentro de Jibbers.

### Probar Prado 1.5

Abre **Valle Nevado - Prado 1.5** en Jibbers o `UnityProject/Assets/Scenes/valle-nevado-prado-15_base.unity` en Unity. Añade nueve edificios simples de óxido en las tres zonas:

- **Bajo Cero:** refugio, anexo y cabaña al norte de la plataforma superior de la góndola.
- **Hotel Vaivén:** tres alas escalonadas en la ladera sureste del extremo superior de Vaivén.
- **Plaza de la Góndola:** pabellón sur, ala oeste y anexo este alrededor de la plataforma base.

Son volúmenes rectangulares con techo a dos aguas (sin ventanas ni detalles), todos con el mismo material `Custom/CustomObjectLit` café metálico oxidado: color RGBA `(0.43, 0.21, 0.11, 1)`, metallic `0.68` y smoothness `0.30`, sin texturas. Usan dos mallas compartidas (`OxideBox` y `OxideGable`), 18 partes visuales y nueve `BoxCollider` genéricos. `tools/buildings.py` apoya cada edificio de 0,38 a 0,41 m bajo la nieve mínima de su huella y conserva entre 1,0 y 3,9 m de muro libre sobre la nieve más alta; ninguna huella invade pistas, remontes, salidas ni el snowpark.

`tools/prado15.json` hereda de `tools/prado14.json`. Para generar, comprobar e instalar esta versión:

```bash
.venv/bin/python tools/build_base.py --config tools/prado15.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.5/valle-nevado-prado-15.jbrmap
install -Dm644 output/prado-1.5/valle-nevado-prado-15.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-15.jbrmap
```

La importación, guardado, reapertura y reexportación con Unity 6000.3.12f1 y Map Tools 0.5.0 conservan los nueve edificios. El validador comprueba mallas, normales, material, colisiones, apoyo en la nieve y separación de los andariveles. Falta probar el aspecto y la colisión dentro de Jibbers. Para reimportar: **Jibbers → Valle Nevado → Importar Prado 1.5** o `ImportPrado15Batch`.

### Probar Prado 1.4

En **Valle Nevado - Prado 1.4**, selecciona **Snowpark** (salida 7) para entrar al parque entre Tap I y Tap II. La flecha verde de `resources/Correction_snowpark.png` determina la dirección de salida. Los cinco saltos medianos tienen rampa, meseta y recepción esculpidas en el terreno. Los 14 rieles usan modelos distintos del catálogo de Jibbers, incluido el último en C. `tools/snowpark.py` ajusta el apoyo y la orientación según los ejes y pivotes de cada modelo.

- **Prado top:** dos ramales pisados y una cuña de nieve profunda entre ellos, según `resources/Correction_Prado_top.png`.
- **Carrusel:** queda el trazado con anclas (antes llamado Telecuerda), con cuatro torres y una sola salida. **Candonga:** 335,8 m de recorrido en planta y diez torres. La nieve de su llegada queda 1,28 m por debajo de la plataforma superior de Bajo Cero.
- **Góndola:** Map Tools 0.5 exporta la trayectoria, la transformación y los parámetros de circulación. La posición del pasajero en la cabina no figura en los datos del mapa.

```bash
.venv/bin/python tools/build_base.py --config tools/prado14.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.4/valle-nevado-prado-14.jbrmap
install -Dm644 output/prado-1.4/valle-nevado-prado-14.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-14.jbrmap
```

Escena: `UnityProject/Assets/Scenes/valle-nevado-prado-14_base.unity`. Reimportación: **Jibbers → Valle Nevado → Importar Prado 1.4** o `ImportPrado14Batch`. Se comprobó el guardado, la reapertura y la reexportación en Unity. Falta probar en Jibbers las velocidades de entrada, el deslizamiento y los aterrizajes.

### Probar Prado 1.3

Abre **Valle Nevado - Prado 1.3** en Jibbers o `UnityProject/Assets/Scenes/valle-nevado-prado-13_base.unity` en Unity. En la vista general, el punto amarillo pequeño señala la posición de los esquís y el número identifica la salida.

- Se nivelaron las pistas a lo ancho y se suavizaron las uniones. En 7.700 cortes, uno por metro sobre el 64 % central del ancho de cada tramo, la inclinación lateral mediana bajó de 7,36° a 0,57°. La pendiente media de bajada pasó de 22,15 % a 22,12 %.
- Los siete puntos de aparición quedan al costado de su estación superior, a 6,55–12,79 m del centro. Se apoya la base de los esquís (`MapSpawnPoint`, Y local −0,95 m) sobre el terreno. Bajo Cero da un impulso inicial de 3,5 m/s para salir de la plataforma plana.
- Telecuerda usa `tbar` con cuatro torres y anclas cada 12 m. Carrusel y Baby siguen como `ropetow`. Vaivén carga en el borde derecho de Cuando, 63,37 m al este de su ubicación anterior. La llegada se conserva.

`tools/prado13.json` hereda de `tools/prado12.json`. Para generar, comprobar e instalar esta versión:

```bash
.venv/bin/python tools/build_base.py --config tools/prado13.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.3/valle-nevado-prado-13.jbrmap
install -Dm644 output/prado-1.3/valle-nevado-prado-13.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-13.jbrmap
```

Para reimportar, usa **Jibbers → Valle Nevado → Importar Prado 1.3** o el método `ImportPrado13Batch` del editor. Este último reabre la escena, reconstruye los cables, verifica los parámetros de anclas y mide el contacto de los esquís con `TerrainCollider` en las siete salidas.

### Probar Prado 1.2

Busca **Valle Nevado - Prado 1.2** en la lista de mapas locales. La escena editable es `UnityProject/Assets/Scenes/valle-nevado-prado-12_base.unity`; usa terreno, material y máscaras propios. Para volver a importarla desde el mapa instalado: **Jibbers → Valle Nevado → Importar Prado 1.2**.

- Las marcas de `resources/Correction_references_0.png` se aplicaron a Tap I y II, Cuando, Diablada y sus enlaces. A ambos lados de Candonga se recuperó nieve profunda. La pista baja 0,60 m y el terreno fuera de pista sube 0,75 m, con transición de 5 m. La nieve visual del shader se suma al relieve físico.
- El desnivel de Bajo Cero pasa de 158,76 a 188,72 m. Las estaciones tienen plataformas despejadas de 28 × 40 m. En la escena reabierta, los pivotes quedaron a 0,487 y 0,493 m de la nieve; los mínimos de cable a nieve fueron 1,10 m en Telecuerda y 1,09 m en Carrusel.
- Se validaron las siete salidas y los siete remontes en Unity, incluida la reexportación con Map Tools 0.5.0. Falta comprobar el comportamiento en Jibbers; Unity representa la góndola con el modelo de una silla.

### Probar la base 1.1

El `.jbrmap` ya está en `~/.config/Jibbers/Maps/`. Abre Jibbers y busca el mapa **“Valle Nevado - Sector Prado”** en la lista de mapas. Como es un mapa local, no necesita mod.io.

Contenido del sector generado:

| Dato | Valor |
|---|---|
| Sector | 2200 × 2200 m, resolución de heightmap 2049 (≈1,07 m/celda) |
| Elevación | ~2398 m a ~3219 m (los bordes incluyen laderas fuera del dominio esquiable) |
| Pistas seleccionadas | 12 pistas en 15 tramos OSM, de 15 a 32 m de ancho |
| Relieve de la nieve | +55 cm en el heightmap fuera de pista, transición gradual de 9 m |
| Nieve pisada | ~5,9 % del sector, incluidas las estaciones y los arrastres |
| Remontes incluidos | Prado, Vaivén, Candonga, Bajo Cero, Carrusel, Telecuerda y Baby |
| Puntos de aparición | 7 salidas sobre pista, a ~1,2 m de la superficie y orientadas cuesta abajo |

Los remontes son objetos reales de Jibbers (`chairlift`, `tbar`, `ropetow`, `gondola`) con su `lift` (`end-position` + torres). El script creó un `gondola_placeholder.prefab` en el proyecto Unity a partir del de silla para que `gondola` también se pueda importar/exportar desde Unity (el SDK no traía ese placeholder).

### Criterio de trazado

El PDF sirve para identificar pistas, cruces y llegadas. Las posiciones proceden del DEM y de OSM en el recorte original. Se descartaron las pistas numeradas de El Colorado, Ronda, variantes duplicadas, ramales sin correspondencia y continuaciones hacia otros sectores.

- **Prado y Vaivén:** Cuando, Polka y Cuncuna. La parte de `Camino Bajo` que OSM prolonga desde Bajo Cero hacia Prado se interpreta como el inicio de Cuando, con un ramal a Plaza La Góndola. Cuncuna corresponde a la línea sin nombre desde Vaivén hasta Cuando; se redujo su inclinación lateral.
- **Candonga:** Tap I y Tap II a cada lado del arrastre, con el enlace de Tap I a Sol. Se ajustaron la última curva y la plataforma de carga para evitar una subida de más de cuatro metros.
- **Bajadas que entran al sector:** Sol I, Sol II, Sol, Diablada, Cancán, Fox Trot y Retorno Bajo. Solo están representados los tramos locales; sus cabeceras no implican remontes adicionales.

Las estaciones tienen plataformas niveladas y las torres se apoyan en el relieve final. Los andariveles aéreos solo despejan la nieve alrededor de sus apoyos. Las tres telecuerdas carecen de torres intermedias en el SDK: el terreno se perfila a lo largo del cable. Las coordenadas de las demás torres son locales a la base y van **dentro de `lift.masts`**; `masts-count` va en `lift`.

## Cómo activar y abrir Unity

1. Lanza Unity Hub:
   ```bash
   flatpak run com.unity.UnityHub
   ```
2. Inicia sesión con tu cuenta Unity y activa una licencia **Personal** gratuita (Manage licenses / Sign in). Es el único paso que no se puede automatizar sin credenciales.
3. El editor ya está instalado en la ruta estándar de Hub (`~/Unity/Hub/Editor/6000.3.12f1`). Si no aparece en Hub, usa **Locate** / **Add existing install** y elige esa carpeta.
4. Abre el proyecto `~/Proyectos/Personal/jibbers-valle-nevado/UnityProject` desde Hub, o desde terminal:
   ```bash
   ~/Proyectos/Personal/jibbers-valle-nevado/abrir-unity.sh
   ```
   En la primera apertura Unity resolverá paquetes (URP, Input System, Newtonsoft JSON) y compilará el proyecto; puede tardar unos minutos.

> Nota CachyOS/Arch: Unity 6000.3.12f1 pide `libxml2.so.2` y `libicuuc.so.76`, que ya no son las versiones del sistema. Se extrajeron en `~/.local/lib/unity-compat/` y el script `abrir-unity.sh` / `~/.local/bin/unity-editor` configura `LD_LIBRARY_PATH` automáticamente.

## Importar la base a Unity

Con el proyecto abierto:

1. Menú **Jibbers → Valle Nevado → Importar base (valle-nevado-prado)**.
2. El script:
   - lee `~/.config/Jibbers/Maps/valle-nevado-prado.jbrmap`,
   - crea la escena con `Terrain`, `MapObjects`, `SpawnPoints`, `MapExporter`,
   - guarda `TerrainData`, material de nieve y máscaras como assets reales en `Assets/ValleNevado/Generated/`,
   - guarda la escena base en `Assets/Scenes/valle-nevado-prado_base.unity`.
3. Haz **File → Save As** y guarda tu copia de trabajo como `Assets/Scenes/ValleNevado.unity`.

Si vuelves a regenerar el `.jbrmap` base, importa de nuevo en una escena nueva; tu escena de trabajo no se toca.

### Qué hay en la escena

- `ValleNevado_Map` (raíz):
  - `MapImporter` (solo se usó para importar)
  - `MapExporter` con los metadatos del mapa, chunks, spawns y referencias a las máscaras
  - un `Terrain` (hijo) de 2200 × 842 × 2200 m con `BetterTerrainEditor` disponible
    - `MapObjects`: los 7 remontes como prefabs editables (`MapObject` + `LiftSetup`)
    - `SpawnPoints`: 7 puntos de aparición
- Luz direccional “editor only” fuera de la raíz (no se exporta).

### Editar terreno, nieve y remontes

- **Terreno:** selecciona el `Terrain` y usa las herramientas **Terrain** de Unity o **BetterTerrainEditor** del SDK (curvas, inserciones, suavizado, etc.). La transición física entre pista y fuera de pista está grabada en `TerrainData`.
- **Nieve pisada / nieve profunda:** la textura `_SnowMask` del material del terreno es un PNG RGBA cargado en un asset `.asset`:
  - `R` = cobertura de nieve (1 = nieve),
  - `G`/`B` = marcas de pista (no usadas en esta base),
  - `A` = profundidad de nieve profunda: **0 = pisada/groomed, 1 = powder**.
  - `_SnowMask2` guarda la dirección de pendiente (R = ángulo 0..1) para orientar el corrugado/grooves al bajar.
  - Puedes repintar la máscara con el pincel **Powder** de `BetterTerrainEditor`. El shader aplica su propia capa visual de nieve sobre el relieve. Repintar la máscara no cambia el heightmap.
- **Remontes:** selecciona un `chairlift`/`tbar`/`ropetow`/`gondola` bajo `MapObjects`:
  - `LiftSetup` define `end-position` (local a la estación base) y `mastPositions` (locales).
  - En el Inspector tienes **Edit Lift** para mover la estación superior/torres en la escena y **Auto-Place Masts** si quieres regenerarlas sobre el terreno.
  - Los parámetros de velocidad, `reversed`, `slack`, `spacing`/`extension` están en el componente `MapObject`.
- **Spawns:** selecciona objetos bajo `SpawnPoints`; puedes moverlos, rotarlos y ajustar velocidad (`MapSpawnPoint`).

### Exportar de vuelta a Jibbers

1. Cierra Jibbers mientras exportas (para no bloquear el archivo).
2. Selecciona el objeto raíz `ValleNevado_Map` (el que tiene `MapExporter`).
3. Pulsa **Shift + Ctrl + E** o en el Inspector de `MapExporter` pulsa **Export**.
4. Se escribe directamente `~/.config/Jibbers/Maps/valle-nevado-prado.jbrmap` (sobrescribe la base).
5. Abre Jibbers y prueba el mapa. Si cambias el `id` en `MapExporter`, se crea un archivo nuevo con ese id.
6. Si vas a subirlo a mod.io, sube la versión (`Map Version`) antes de exportar.

## Regenerar la base desde datos

Los datos ya están descargados y el extracto OSM procesado:

- `data/raw/Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif` — DEM (40 MB)
- `data/raw/chile-latest.osm.pbf` — extracto Geofabrik Chile (338 MB)
- `data/processed/osm_valle_nevado.json` — pistas/remontes ya filtrados al bbox amplio de Valle Nevado
- `data/raw/gem15-prado.tif` — DTM GEM-15 (15 m) desde la 1.2; es una entrada **local** (no versionada), ver «Repositorio».

Para reconstruir el `.jbrmap` **1.1** y copiarlo a Jibbers:

```bash
cd ~/Proyectos/Personal/jibbers-valle-nevado
./regenerar-base.sh
```

### Entorno Python y variante 1.2

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Las versiones fijadas en `requirements.txt` son las probadas con Python 3.14 (`osmium` solo se usa en `tools/extract_osm.py`). La base 1.1 se regenera con `./regenerar-base.sh` (configuración por defecto `tools/config.json` + DEM Copernicus + OSM procesado).

La variante **1.2** (`tools/prado12.json`) usa GEM-15 y cubre sus huecos con Copernicus. `tools/height_reference.py` alinea `Height_map_gondola.png` con ocho estaciones y lee la escala de `Height_color_reference_gondola.png`. Corrige las pendientes amplias con el 40 % de la diferencia suavizada y calibrada respecto al terreno, hasta ±4 m. Después se multiplica la pendiente por 1,20 respecto de la cota 2.950 m y se modelan pistas, carriles y plataformas. Las cotas finales son de juego.

Para generar, validar e instalar la 1.2:

```bash
.venv/bin/python tools/build_base.py --config tools/prado12.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.2/valle-nevado-prado-12.jbrmap
install -Dm644 output/prado-1.2/valle-nevado-prado-12.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-12.jbrmap
```

Como alternativa de DEM regional, `tools/fetch_tessadem.py` descarga un GeoTIFF TessaDEM de 128 × 128 para el mismo sector (`--dry-run` solo muestra la extensión calculada). Requiere clave de API en la variable `TESSADEM_API_KEY` o en `~/.config/tessadem/api_key` — nunca versionar esa clave — y deja el archivo en `data/raw/tessadem-prado.tif`, usable como `--dem` de `build_base.py`.

Parámetros en `tools/config.json`:

| Campo | Uso |
|---|---|
| `sector.bbox_lonlat` | `[west, south, east, north]` en lat/lon |
| `sector.size_m` | Tamaño del chunk en metros `[x, z]` |
| `sector.heightmap_resolution` | Resolución del heightmap (2049 actual) |
| `sector.mask_resolution` | Resolución de la máscara de nieve/profundidad (2048) |
| `sector.pistes` | Lista explícita de tramos por `id` OSM, nombre del plano y `width_m`. `start` y las claves de `replace` son índices de vértice OSM desde cero; los valores de `replace` son puntos locales `[x, z]` en metros. |
| `sector.pistes[].spawns` | Anclas `[x, z]` por remonte, proyectadas al eje de la pista. La altura y la orientación se calculan después de cuantizar el terreno. |
| `sector.off_piste_raise_m` / `piste_transition_m` | Relieve físico adicional (0,55 m) y ancho de transición (9 m). |
| `sector.include_lifts` | Nombres exactos y orden de los remontes y spawns. |
| `sector.mast_spacing_m` | Separación objetivo (42 m), ajustada cerca de cruces. |
| `sector.origin_utm` / `center_utm` | Opcional para futuros sectores: origen y centro UTM compartidos |
| `map.*` | Id, nombre, versión, autor del mapa |

Para regenerar el extracto OSM se puede volver a correr `tools/extract_osm.py` con el PBF. Si cambia el extracto, revisa los IDs y los índices de vértice de la selección.

### Vista previa y validación

`output/preview.png` muestra el norte arriba, nieve pisada celeste, ejes por dificultad, andariveles oscuros y salidas numeradas en amarillo. `output/base_info.json` incluye nombre original de OSM, desnivel, máxima subida acumulada de cada tramo y posiciones.

`./regenerar-base.sh` ejecuta `tools/validate_jbrmap.py` antes de instalar. Comprueba el R16, las máscaras, los apoyos, las telecuerdas y los primeros 25 m de cada salida (pendiente, nieve pisada y distancia a los andariveles). Para volver a importar en Unity con el editor cerrado y validar la geometría tras reabrir la escena:

```bash
./abrir-unity.sh -batchmode -nographics -quit \
  -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportBaseBatch \
  -logFile "$PWD/UnityProject/Logs/ValleNevado.log"
```

Para la 1.2 sustituye `ImportBaseBatch` por `ImportPrado12Batch`. El registro muestra las alturas de salida y la separación mínima entre cada cable y la nieve, muestreada cada 50 cm con `LiftGeometry`. Si defines `VN_CHECK_EXPORT_DIR` antes de ejecutar Unity, el editor también exporta una copia en esa carpeta. Puedes comprobarla con `.venv/bin/python tools/validate_jbrmap.py "$VN_CHECK_EXPORT_DIR/valle-nevado-prado-12.jbrmap"`.

## Repositorio: qué se versiona y qué queda local

Repositorio público: <https://github.com/MateoTaito/jibbers-valle-nevado>. Primera publicación el 2026-12-17, con el avance hasta ese momento (base 1.1 generada y validada + trabajo experimental 1.2 en `tools/`). La lista de excluidos vive en [`.gitignore`](.gitignore):

| Versionado en git | Local, no versionado (`.gitignore`) |
|---|---|
| `tools/` — `build_base.py`, `sector.py`, `validate_jbrmap.py`, `extract_osm.py`, `fetch_tessadem.py`, `height_reference.py`, `snowpark.py`, `buildings.py`, `buildings_v2.py`, `piste_markings.py`, `config.json`, `prado12.json` a `prado18.json` | `.venv/` — recrear con `requirements.txt` |
| `UnityProject/Assets/`, `UnityProject/Packages/` (`fun.jibbers.map-tools` 0.5.0 vendorizado en 9b8d9f0, con su propia licencia), `UnityProject/ProjectSettings/` | `UnityProject/Library/`, `Temp/`, `Logs/`, `UserSettings/`, `*.csproj`/`*.sln` (los regenera Unity) |
| `output/valle-nevado-prado.jbrmap` (1.1), `output/preview.png`, `output/base_info.json` | `backups/*.tar.gz` |
| `data/processed/osm_valle_nevado.json`, `resources/*.png` (imágenes de referencia/corrección) | `data/raw/` — DEM, PBF y DTM descargables (ver abajo) |
| `README.md`, `GUIA-MODELOS-JIBBERS.md`, `CHANGELOG.md`, `LICENSE`, `requirements.txt`, `abrir-unity.sh`, `regenerar-base.sh` | `3MAPA_compressed.pdf` — plano de referencia del centro, conservado solo localmente |

Cómo reobtener las entradas locales de `data/raw/`:

- **DEM Copernicus GLO-30:** tile `Copernicus_DSM_COG_10_S34_00_W071_00_DEM.tif` (nombre exacto que espera `tools/build_base.py`); descarga pública de Copernicus DEM.
- **Extracto OSM:** `chile-latest.osm.pbf` de Geofabrik; `tools/extract_osm.py` regenera `data/processed/osm_valle_nevado.json` (si cambia el extracto, revisar IDs e índices de vértice de la selección, como se indica más abajo).
- **DTM GEM-15 (desde 1.2):** ventana de 174 × 174 px a 15 m en EPSG:32719 (E 382395–385005, N 6307650–6310260) del ítem `gem-15_wm71sm34` de Google GEM-15 v1.1.0, CC BY 4.0 — fuente: <https://storage.googleapis.com/climate-and-sustainability/gem-15_v1.1.0/m40_m80/wm71sm34/dtm/zall/mosaic.tif>.

## Limitaciones conocidas

- Las fuentes de 15 y 30 m sirven para lomas, quebradas y desniveles generales; no capturan microrelieve ni parques reales. Los bordes del sector incluyen laderas fuera del dominio esquiable.
- Los anchos y algunos enlaces se estiman a partir del plano y la pendiente. La góndola utiliza la geometría de silla como representación en el editor.
- No hay árboles, rocas ni vehículos. Los edificios y la señalización representan de forma aproximada el sector local.
- Solo se incluyó el sector Prado / Vaivén / Bajo Cero; el resto de Valle Nevado requeriría sectores adicionales o ampliar el recorte.

## Créditos y licencias

- **Copernicus DEM GLO-30 Public** — © ESA / Copernicus; uso gratuito con atribución.
- **OpenStreetMap** — © OpenStreetMap contributors, datos bajo ODbL 1.0.
- **Jibbers Map Tools** — MIT (https://github.com/jibbers-ski/Map-Tools). La copia vendorizada en `UnityProject/Packages/fun.jibbers.map-tools/` conserva su propia licencia (`LICENSE` en esa carpeta).
- **GEM-15 v1.1.0** (desde Prado 1.2) — This dataset is produced by Google. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Recorte, interpolación y adaptación de pendientes para el juego. **TessaDEM** (fuente opcional, no usada en esta generación) — <https://tessadem.com/>, ODbL 1.0.
- **Código y textos de este repositorio** — MIT (ver [`LICENSE`](LICENSE)), sin perjuicio de las licencias de terceros indicadas arriba, que aplican a sus respectivos datos y al plano de referencia local `3MAPA_compressed.pdf` (no incluido en git).
