# Valle Nevado · notas de revisión interna

Documento de trabajo para probar versiones, revisar decisiones de trazado y
repetir importaciones locales. La presentación del proyecto, el proceso de
generación y los datos técnicos están en el [README](../README.md).

## Valle Nevado 2.1 · correcciones c_1218

Copia `output/valle-2.1/valle-nevado-21.jbrmap` a `~/.config/Jibbers/Maps/`. El lanzador `./abrir-unity.sh` abre `Assets/Scenes/valle-nevado-21_base.unity` y la crea si falta. Para actualizarla después de regenerar usa **Jibbers → Valle Nevado → Importar Valle Nevado 2.1**. La reimportación actualiza las mallas y texturas generadas de 2.1. Si las editaste a mano, duplica esos recursos junto con tu escena antes de reimportar.

El mapa incluye 355 torres, 43 carteles y 7.246 balizas. Sobre 38.727 cortes de pista, la inclinación transversal mediana es 0,69° y el percentil 90 es 2,64°. La subida residual máxima de los ejes es 0,36 m.

1. Desde **Mirador top**, recorre Camino Bajo. Prueba la entrada y la salida del medio tubo, con labios alternos a 95, 211, 340 y 438 m de su inicio. Comprueba también los aterrizajes laterales: `c_1218.side_jumps` en `base_info.json` da pista, posición, dirección y altura de cada uno.
2. Desde **Arrastre Andes top**, comprueba el descenso hacia Bajo Cero y el embarque. Revisa la ubicación del refugio y el paso hacia Candonga. Desde **Vaivén top**, revisa el nuevo embarque y las dos filas de edificios del hotel.
3. Compara el [mosaico de nieve](../output/valle-2.1/correcciones.png) con las [14 capturas](../resources/Correcciones/c_1218). La proyección desde píxeles es aproximada. Se ajustaron los edificios para dejar paso y se mantuvo nieve pisada en los carriles de salida y arrastre cuando coinciden con rojo. Verifica especialmente Inca, Momia y los cruces en Andes.
4. Prueba el rendimiento y la distancia visual a las rocas en laderas pronunciadas. Las mallas de roca son decorativas. La respuesta del esquiador y la visibilidad en el juego requieren prueba manual.

```bash
.venv/bin/python tools/fetch_valle.py
.venv/bin/python tools/build_base.py --config tools/valle21.json
.venv/bin/python tools/validate_jbrmap.py output/valle-2.1/valle-nevado-21.jbrmap
.venv/bin/python tools/review_december.py
blender --background --factory-startup --python "$PWD/tools/relief_review.py"
cp output/valle-2.1/valle-nevado-21.jbrmap ~/.config/Jibbers/Maps/
# Con el editor cerrado, guardar, reabrir, comprobar y reexportar:
export VN_CHECK_EXPORT_DIR="$(mktemp -d)"
./abrir-unity.sh -batchmode -nographics -quit -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportValle21Batch -logFile "$VN_CHECK_EXPORT_DIR/import.log"
.venv/bin/python tools/validate_jbrmap.py "$VN_CHECK_EXPORT_DIR"/*.jbrmap
```

## Valle Nevado 2.0 · primera revisión del centro

Copia `output/valle-2.0/valle-nevado-20.jbrmap` en `~/.config/Jibbers/Maps/` y abre **Valle Nevado 2.0**. Para recorrer la ampliación empieza por **Andes Express top** (Momia), **Mirador top** (Camino Bajo) o **Tres Puntas top** (Vals). El plano muestra las 15 salidas, incluido el snowpark. El terreno mide 5,5 × 5,5 km, con una muestra cada 1,34 m. Las coordenadas locales conservan el origen de Prado. Las alturas de juego incluyen el factor de pendiente 1,20 de las versiones anteriores, la nivelación transversal, el rebaje de 60 cm y los 75 cm añadidos fuera de pista.

Se cotejaron el PDF, [el listado del centro](https://vallenevado.com/es/pistas) y las vías OSM. Se añadieron ocho andariveles a los seis de Prado: Andes Express, Mirador y Embalse con sillas; Escondida, Ballicas, Tres Puntas, Valle del Inca y Ancla con arrastres T. El catálogo representa los arrastres de platillo con anclas. Las sillas y anclas se definen por los parámetros del remonte nativo. Se mantiene Baby de Prado. Las tres casetas de socorro son aproximaciones basadas en los símbolos del plano.

**Para revisar en terreno:** los recorridos de 2.0 son una primera correspondencia. Las entradas de La Oficina y Lazo incorporan enlaces de OSM; Camino Alto, Camino Bajo, Puntilla y El Trote usan tramos parciales. El Trote termina en Ballicas antes de la subida de la traza OSM hacia Tres Puntas. El PDF es esquemático. Quedan sin marcar Rock & Roll, Camino Ostra, Charlestón, El Plomo, El Dedo, Cerro Amarillo y La Ola por falta de un eje fiable. También queda pendiente el circuito de Boarder Cross. No se añadieron pistas de los centros vecinos.

`tools/valle20.json` enumera las ampliaciones por dificultad. Cada fila contiene nombre, ancho en metros y vías OSM en orden de descenso; `[id, inicio, fin]` selecciona nodos con el límite final excluido. En `summits` cada fila comienza con la velocidad en m/s y sigue con puntos X/Z del acceso. Para regenerar:

```bash
.venv/bin/python tools/fetch_valle.py
.venv/bin/python tools/build_base.py --config tools/valle20.json
.venv/bin/python tools/validate_jbrmap.py output/valle-2.0/valle-nevado-20.jbrmap
VN_VERSION=2.0 blender --background --factory-startup --python "$PWD/tools/relief_review.py"
```

Reimportación en Unity: con Unity abierto usa **Jibbers → Valle Nevado → Importar Valle Nevado 2.0** o `ImportValle20Batch`. La importación crea la escena `UnityProject/Assets/Scenes/valle-nevado-20_base.unity` y sus assets en `Assets/ValleNevado/Generated/`; esos archivos generados de 2.0 no se versionan por tamaño (unos 480 MB) y se reconstruyen al importar. El lanzador usa `-openfile` para no restaurar la última escena (por ejemplo, Prado 1.8).

Revisión superada en una copia aislada de Unity 6000.3.12f1 + Map Tools 0.5.0: importación, guardado, reapertura, comprobación de los 14 remontes y 15 salidas, y reexportación. El mapa reexportado pasa `tools/validate_jbrmap.py` y la auditoría (`chunks=1 spawns=15 native=28 custom=416 parts=528 colliders=14 jib=0 meshes=369 textures=64`). Las suelas quedan entre −1,3 y +1,9 cm del `TerrainCollider`; la reexportación de Map Tools trunca el R16 y puede desplazar un vértice un cuantum (2,74 cm), tolerancia que aplica el validador a las balizas y al apoyo de esquís. Prado 1.8 se regenera byte a byte igual (SHA-256 `7d69506141399055ff59770ba03f425da05d3ce10eb31cab01f4213e858d94c5`). Las rocas y la cordillera son visuales; la colisión del esquiador sigue el terreno. Falta confirmar el aspecto, el rendimiento y el comportamiento dentro de Jibbers.

## Probar Prado 1.8

Abre **Valle Nevado - Prado 1.8** en Jibbers. Desde **Prado top** se ven los carteles de Cuando y Polka. Los **15 accesos** de los 12 recorridos locales tienen carteles de doble cara con el nombre y el símbolo de dificultad de `resources/Formas/3MAPA_compressed.pdf`. Cuando tiene tres tramos señalizados y Tap I tiene dos, incluido el enlace hacia Sol.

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

## Probar Prado 1.7

Abre **Valle Nevado - Prado 1.7** en Jibbers o `UnityProject/Assets/Scenes/valle-nevado-prado-17_base.unity` en Unity. Sustituye los nueve volúmenes de óxido por composiciones aproximadas a partir de las ocho imágenes de referencia `resources/Fotos/Hotel_vista_*.png` y `resources/Fotos/Vista_*.png`:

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

## Probar Prado 1.6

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

## Probar Prado 1.5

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

## Probar Prado 1.4

En **Valle Nevado - Prado 1.4**, selecciona **Snowpark** (salida 7) para entrar al parque entre Tap I y Tap II. La flecha verde de `resources/Correcciones/c_old/Correction_snowpark.png` determina la dirección de salida. Los cinco saltos medianos tienen rampa, meseta y recepción esculpidas en el terreno. Los 14 rieles usan modelos distintos del catálogo de Jibbers, incluido el último en C. `tools/snowpark.py` ajusta el apoyo y la orientación según los ejes y pivotes de cada modelo.

- **Prado top:** dos ramales pisados y una cuña de nieve profunda entre ellos, según `resources/Correcciones/c_old/Correction_Prado_top.png`.
- **Carrusel:** queda el trazado con anclas (antes llamado Telecuerda), con cuatro torres y una sola salida. **Candonga:** 335,8 m de recorrido en planta y diez torres. La nieve de su llegada queda 1,28 m por debajo de la plataforma superior de Bajo Cero.
- **Góndola:** Map Tools 0.5 exporta la trayectoria, la transformación y los parámetros de circulación. La posición del pasajero en la cabina no figura en los datos del mapa.

```bash
.venv/bin/python tools/build_base.py --config tools/prado14.json
.venv/bin/python tools/validate_jbrmap.py output/prado-1.4/valle-nevado-prado-14.jbrmap
install -Dm644 output/prado-1.4/valle-nevado-prado-14.jbrmap ~/.config/Jibbers/Maps/valle-nevado-prado-14.jbrmap
```

Escena: `UnityProject/Assets/Scenes/valle-nevado-prado-14_base.unity`. Reimportación: **Jibbers → Valle Nevado → Importar Prado 1.4** o `ImportPrado14Batch`. Se comprobó el guardado, la reapertura y la reexportación en Unity. Falta probar en Jibbers las velocidades de entrada, el deslizamiento y los aterrizajes.

## Probar Prado 1.3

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

## Probar Prado 1.2

Busca **Valle Nevado - Prado 1.2** en la lista de mapas locales. La escena editable es `UnityProject/Assets/Scenes/valle-nevado-prado-12_base.unity`; usa terreno, material y máscaras propios. Para volver a importarla desde el mapa instalado: **Jibbers → Valle Nevado → Importar Prado 1.2**.

- Las marcas de `resources/Correcciones/c_old/Correction_references_0.png` se aplicaron a Tap I y II, Cuando, Diablada y sus enlaces. A ambos lados de Candonga se recuperó nieve profunda. La pista baja 0,60 m y el terreno fuera de pista sube 0,75 m, con transición de 5 m. La nieve visual del shader se suma al relieve físico.
- El desnivel de Bajo Cero pasa de 158,76 a 188,72 m. Las estaciones tienen plataformas despejadas de 28 × 40 m. En la escena reabierta, los pivotes quedaron a 0,487 y 0,493 m de la nieve; los mínimos de cable a nieve fueron 1,10 m en Telecuerda y 1,09 m en Carrusel.
- Se validaron las siete salidas y los siete remontes en Unity, incluida la reexportación con Map Tools 0.5.0. Falta comprobar el comportamiento en Jibbers; Unity representa la góndola con el modelo de una silla.

## Probar la base 1.1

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

## Criterio de trazado del sector Prado

El PDF sirve para identificar pistas, cruces y llegadas. Las posiciones proceden del DEM y de OSM en el recorte original. Se descartaron las pistas numeradas de El Colorado, Ronda, variantes duplicadas, ramales sin correspondencia y continuaciones hacia otros sectores.

- **Prado y Vaivén:** Cuando, Polka y Cuncuna. La parte de `Camino Bajo` que OSM prolonga desde Bajo Cero hacia Prado se interpreta como el inicio de Cuando, con un ramal a Plaza La Góndola. Cuncuna corresponde a la línea sin nombre desde Vaivén hasta Cuando; se redujo su inclinación lateral.
- **Candonga:** Tap I y Tap II a cada lado del arrastre, con el enlace de Tap I a Sol. Se ajustaron la última curva y la plataforma de carga para evitar una subida de más de cuatro metros.
- **Bajadas que entran al sector:** Sol I, Sol II, Sol, Diablada, Cancán, Fox Trot y Retorno Bajo. Solo están representados los tramos locales; sus cabeceras no implican remontes adicionales.

Las estaciones tienen plataformas niveladas y las torres se apoyan en el relieve final. Los andariveles aéreos solo despejan la nieve alrededor de sus apoyos. Las tres telecuerdas carecen de torres intermedias en el SDK: el terreno se perfila a lo largo del cable. Las coordenadas de las demás torres son locales a la base y van **dentro de `lift.masts`**; `masts-count` va en `lift`.

## Entorno Unity local

1. Lanza Unity Hub:
   ```bash
   flatpak run com.unity.UnityHub
   ```
2. Inicia sesión con tu cuenta Unity y activa una licencia **Personal** gratuita (Manage licenses / Sign in). Es el único paso que no se puede automatizar sin credenciales.
3. El editor está instalado en la ruta estándar de Hub (`~/Unity/Hub/Editor/6000.3.12f1`). Si no aparece en Hub, usa **Locate** / **Add existing install** y elige esa carpeta.
4. Abre el proyecto `~/Proyectos/Personal/jibbers-valle-nevado/UnityProject` desde Hub, o desde terminal:
   ```bash
   ~/Proyectos/Personal/jibbers-valle-nevado/abrir-unity.sh
   ```
   Sin argumentos abre Valle Nevado 2.1 y, si su escena no existe, la importa primero desde `~/.config/Jibbers/Maps/valle-nevado-20.jbrmap` (la primera vez tarda unos minutos). Cierra cualquier Unity abierto sobre el proyecto antes de repetir el lanzamiento. En la primera apertura Unity resolverá paquetes (URP, Input System, Newtonsoft JSON) y compilará el proyecto.

> Nota CachyOS/Arch: Unity 6000.3.12f1 pide `libxml2.so.2` y `libicuuc.so.76`, que ya no son las versiones del sistema. Se extrajeron en `~/.local/lib/unity-compat/` y el script `abrir-unity.sh` / `~/.local/bin/unity-editor` configura `LD_LIBRARY_PATH` automáticamente.

- **Unity Hub (Flatpak):** `com.unity.UnityHub`.
- **Lanzador con librerías compatibles:** `./abrir-unity.sh` o `~/.local/bin/unity-editor`.
- **Licencia Unity Personal:** activada desde Unity Hub (Flatpak). La licencia se copió de `~/.var/app/com.unity.UnityHub/config/unity3d/Unity/licenses/UnityEntitlementLicense.xml` a `~/.config/unity3d/Unity/licenses/` para que el editor nativo la reconozca.
- **Escenas base:** `UnityProject/Assets/Scenes/valle-nevado-prado_base.unity` (1.1) y `valle-nevado-prado-12_base.unity` a `valle-nevado-prado-18_base.unity` para las variantes del sector Prado.
- **Respaldos locales:** `backups/antes-correccion-prado-1.0.tar.gz` y `backups/antes-correccion-prado-1.1.tar.gz` (no versionados en git).

### Qué hay en la escena

- `ValleNevado_Map` (raíz):
  - `MapImporter` (solo se usó para importar)
  - `MapExporter` con los metadatos del mapa, chunks, spawns y referencias a las máscaras
  - un `Terrain` (hijo) con `BetterTerrainEditor` disponible
    - `MapObjects`: los remontes como prefabs editables (`MapObject` + `LiftSetup`)
    - `SpawnPoints`: puntos de aparición
- Luz direccional “editor only” fuera de la raíz (no se exporta).

### Editar terreno, nieve y remontes

- **Terreno:** selecciona el `Terrain` y usa las herramientas **Terrain** de Unity o **BetterTerrainEditor** del SDK (curvas, inserciones, suavizado, etc.). La transición física entre pista y fuera de pista está grabada en `TerrainData`.
- **Nieve pisada / nieve profunda:** la textura `_SnowMask` del material del terreno guarda la profundidad de nieve profunda (A: 0 = pisada/groomed, 1 = powder). Puedes repintarla con el pincel **Powder** de `BetterTerrainEditor`. El shader aplica su propia capa visual de nieve sobre el relieve; repintar la máscara no cambia el heightmap.
  - `R` = cobertura de nieve,
  - `G`/`B` = marcas de pista (no usadas en esta base),
  - `_SnowMask2` guarda la dirección de pendiente (R = ángulo 0..1) para orientar el corrugado al bajar.
- **Remontes:** selecciona un `chairlift`/`tbar`/`ropetow`/`gondola` bajo `MapObjects`:
  - `LiftSetup` define `end-position` (local a la estación base) y `mastPositions` (locales).
  - En el Inspector tienes **Edit Lift** para mover la estación superior/torres y **Auto-Place Masts** para regenerarlas sobre el terreno.
  - Los parámetros de velocidad, `reversed`, `slack`, `spacing`/`extension` están en el componente `MapObject`.
- **Spawns:** selecciona objetos bajo `SpawnPoints`; puedes moverlos, rotarlos y ajustar velocidad (`MapSpawnPoint`).

### Exportar de vuelta a Jibbers

1. Cierra Jibbers mientras exportas (para no bloquear el archivo).
2. Selecciona el objeto raíz `ValleNevado_Map` (el que tiene `MapExporter`).
3. Pulsa **Shift + Ctrl + E** o en el Inspector de `MapExporter` pulsa **Export**.
4. Se escribe directamente `~/.config/Jibbers/Maps/valle-nevado-prado.jbrmap` (sobrescribe la base).
5. Abre Jibbers y prueba el mapa. Si cambias el `id` en `MapExporter`, se crea un archivo nuevo con ese id.
6. Si vas a subirlo a mod.io, sube la versión (`Map Version`) antes de exportar.

Para reimportar una versión con el editor cerrado y validar la geometría tras reabrir la escena:

```bash
./abrir-unity.sh -batchmode -nographics -quit \
  -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportBaseBatch \
  -logFile "$PWD/UnityProject/Logs/ValleNevado.log"
```

Sustituye `ImportBaseBatch` por `ImportPrado12Batch` … `ImportPrado18Batch` o `ImportValle20Batch` según la versión. Si defines `VN_CHECK_EXPORT_DIR` antes de ejecutar Unity, el editor también exporta una copia en esa carpeta para validarla con `tools/validate_jbrmap.py`.

## Limitaciones de esta revisión

- Las fuentes de 15 y 30 m sirven para lomas, quebradas y desniveles generales; no capturan microrelieve ni parques reales.
- Los anchos y algunos enlaces se estiman a partir del plano y la pendiente. La góndola utiliza la geometría de silla como representación en el editor.
- 2.0 es una primera correspondencia del centro: faltan pistas menores por trazar y falta confirmar el comportamiento y el rendimiento dentro de Jibbers.
- Las rocas y la cordillera de 2.0 son mallas visuales sin colisión; la colisión del esquiador sigue siendo el terreno.
