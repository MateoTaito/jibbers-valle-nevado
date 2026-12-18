# Changelog

Cambios del mapa y del proyecto. Las versiones del mapa siguen el campo
`mod_version` alcanzado por la salida en `output/` (`tools/config.json` =
1.1; `tools/prado12.json` = 1.2; `tools/prado13.json` = 1.3; `tools/prado14.json` = 1.4; `tools/prado15.json` = 1.5; `tools/prado16.json` = 1.6; `tools/prado17.json` = 1.7; `tools/prado18.json` = 1.8; `tools/valle20.json` = 2.0; `tools/valle21.json` = 2.1). La versión de formato
(`version: 0.5` de Jibbers Map Tools) es independiente.

## 2.1 — 2026-12-18

- Incorporadas las 14 capturas de `resources/Correcciones/c_1218`: cambios de nieve pisada, embarque de Vaivén, refugio Bajo Cero y arrastre Andes con salida propia.
- Medio tubo de Camino Bajo con cuatro labios y 42 saltos laterales en 38 pistas.
- Escala doble en los edificios, tres residencias y tres refugios adicionales. El hotel pasa de tres a seis edificios.
- Afloramientos en laderas cercanas a las pistas, sin colisión propia.
- Nuevo cotejo gráfico de la máscara final, rutas de recursos actualizadas y escena 2.1 predeterminada en `abrir-unity.sh`.

## 2.0 — 2026-12-17

- Primera cobertura amplia de **Valle Nevado** en un único terreno continuo de
  5.500 × 5.500 m con heightmap 4097² (≈1,34 m por muestra) a partir de una
  ventana GEM-15 de 400 × 400 muestras (`tools/fetch_valle.py`).
- **38 pistas en 43 tramos** (38,7 km): 4 verdes, 12 azules, 17 rojas y 5
  negras. La selección y dificultad provienen de `3MAPA_compressed.pdf` y las
  vías OSM validadas; se añadieron nivelación transversal, perfil monótono,
  rampas de salida y ajuste de las suelas a la cuantización del collider. En
  38.591 cortes la inclinación lateral mediana es 0,63° (p90 2,22°) y la
  máxima subida residual es 0,43 m.
- **14 andariveles y 15 salidas**: se añaden Andes Express, Mirador y Embalse
  (sillas), Escondida, Ballicas, Tres Puntas y Valle del Inca (arrastres T) y
  Ancla (arrastre T); 353 torres, 1 góndola y 1 telecuerda. Todas las salidas
  parten con velocidad y dirección reales; el snowpark conserva su salida.
- **9 edificios** (121 partes, 14 colliders, 4 mallas, 20 texturas, 24
  materiales): los seis de Prado 1.8 más tres casetas de socorro aproximadas en
  Andes, Mirador y Tres Puntas.
- **Señalización completa**: 43 carteles de doble cara (38 pistas, cuatro
  dificultades incluido el rombo negro) y 7.430 balizas de bambú en 342 lotes,
  con separación mediana de 10,00 m sobre los contornos reales de la nieve.
- **Horizonte y rocas**: cordillera de baja resolución desde Copernicus DEM
  hasta 14,6 km por lado (167.872 triángulos en 9 lotes, sin montañas de fondo
  predeterminadas) y 68 afloramientos rocosos en laderas de más de 39° y a más
  de 58 m de lo pisado (103.394 triángulos en 13 lotes). Son mallas visuales
  sin colisión.
- Validación: importación, guardado, reapertura y reexportación en copia
  aislada de Unity 6000.3.12f1 superadas; el mapa generado y el reexportado
  pasan `tools/validate_jbrmap.py` y la auditoría (`416` objetos propios, `528`
  partes, `14` colliders, `369` mallas, `64` texturas). Prado 1.8 se regenera
  byte a byte igual.
- Documentación reorganizada: el [README](README.md) presenta el proyecto,
  las pistas y el proceso de construcción; las pruebas y notas por versión se
  trasladaron a [`docs/REVISION-INTERNA.md`](docs/REVISION-INTERNA.md).
- Pendiente de revisión en terreno: pistas sin eje fiable (Rock & Roll, Camino
  Ostra, Charlestón, El Plomo, El Dedo, Cerro Amarillo, La Ola y Boarder
  Cross) y prueba de rendimiento y comportamiento dentro de Jibbers.

## 1.8 — 2026-12-17

- Se redimensionaron seis edificios y se retiraron el anexo y la cabaña independientes de Bajo Cero y el anexo de la plaza. El refugio tiene techo oscuro y colisión en la terraza. El hotel tiene una torre más alta con pisos horizontales, ala larga y balcón elevado. Se quitó la pantalla del mapa de la Plaza de la Góndola, incluido su material emisivo.
- 15 carteles de doble cara para los 15 tramos de las 12 pistas locales, según `resources/Formas/3MAPA_compressed.pdf`. 1.475 balizas de bambú sobre ambos bordes, con una separación mediana de 9,98 m y aperturas para cruces, remontes y parque. [Vistas de revisión](output/prado-1.8/edificios.png) y [plano de señalización](output/prado-1.8/pistas.png).
- Escena y recursos propios de 1.8. Mapa y reexportación Unity validados: 90 objetos propios, 181 partes, 11 colisiones, 74 mallas y 34 texturas. Se conservaron los píxeles de las 34 texturas al reexportar. El relieve, las máscaras, los objetos de catálogo y las siete salidas coinciden con 1.7.

## 1.7 — 2026-12-17

- Nueve edificios rediseñados como composiciones aproximadas a partir de las ocho imágenes de referencia `resources/Fotos/Hotel_vista_*.png` y `resources/Fotos/Vista_*.png`.
- **Bajo Cero:** refugio de madera con cubierta de nieve, ventanal mirador, chimeneas, terraza con barandilla, banderines azules y kiosco naranja; anexo bajo y cabaña con porche. **Hotel Vaivén:** torre de 21,5 m con techo inclinado, podio acristalado, franja de escalera y antenas; ala oeste abuhardillada y chalet con balcón, chimenea y ventanal en el hastial. **Plaza de la Góndola:** pabellón con zócalo de escaparates, bay central, pantalla LED emisiva y ala de ventanas pequeñas; nave con portal oscuro, panel naranja y cartel azul; anexo A-frame con balcón y hastial de madera.
- Generador `tools/buildings_v2.py` (`building_style.generator = 2`): 4 mallas compartidas, 23 texturas PNG procedurales, 27 materiales `Custom/CustomObjectLit`, 133 partes y 13 `BoxCollider`. Bases de 0,38 a 0,71 m bajo la nieve mínima de la huella y muros libres de 1,4 a 14,7 m.
- La escena 1.7 persiste las texturas como PNG sRGB con `TextureImporter` y conserva mallas, texturas y materiales al reabrir y reexportar. El validador Python comprueba mallas, texturas, materiales, apoyos, colisiones y despejes; el mapa reexportado pasa el validador y la auditoría (9 objetos, 133 partes, 13 colliders, 4 mallas, 23 texturas).
- Versiones 1.1–1.6 regeneradas con los mismos SHA-256. Vistas en `output/prado-1.7/edificios.png` y `output/prado-1.7/preview.png`. Pendiente probar el aspecto y la colisión dentro de Jibbers.

## 1.6 — 2026-12-17

- Siete salidas con vector de velocidad inicial 3D real, alineado con el rumbo y la pendiente. Jibbers obtiene de ese vector la dirección y la velocidad de partida.
- Velocidades: 10 m/s en Prado, Vaivén, Candonga y Carrusel; 8,33 en Baby; 7,0 en Snowpark; Bajo Cero conserva 3,5. Contacto de esquís con la nieve mantenido (0–2 cm).
- En la escena 1.6 los `MapSpawnPoint` quedan con **Forward Velocity** y `Speed (kph)` editables; el validador Python comprueba módulo, dirección y sentido de las siete salidas.
- Mapa, escena y assets independientes con ID `valle-nevado-prado-16`; importación, reapertura y reexportación verificadas en Unity. Versiones 1.1–1.5 regeneradas con los mismos SHA-256.

## 1.5 — 2026-12-17

- Nueve edificios simples de metal café oxidado en tres zonas: Bajo Cero (3), Hotel Vaivén (3) y Plaza de la Góndola (3). Mismo material `Custom/CustomObjectLit` (RGBA 0.43, 0.21, 0.11, 1; metallic 0.68; smoothness 0.30), sin texturas.
- Dos mallas compartidas, 18 partes y nueve `BoxCollider` genéricos. Bases enterradas de 0,38 a 0,41 m bajo la nieve mínima y muros libres de 1,0 a 3,9 m.
- Mapa y escena independientes con ID `valle-nevado-prado-15`; importación, guardado, reapertura, reexportación y auditoría de Unity superados. Las cuatro versiones anteriores regeneran con los mismos SHA-256.
- Vistas de los edificios en `output/prado-1.5/edificios.png` y vista general en `output/prado-1.5/preview.png`.

## 1.4 — 2026-12-17

- Carrusel conserva solo el arrastre con anclas. Candonga se prolonga 104,5 m en planta, hasta casi la cota de la góndola.
- Prado top: ajuste de Cuando, conexión hacia Tap y recuperación de nieve profunda en la zona roja del croquis.
- Snowpark con salida propia, cinco saltos esculpidos y catorce tipos de riel. Seis remontes y siete puntos de aparición en total.
- Mapa y escena `valle-nevado-prado-14` validados tras reabrir y reexportar en Unity. Comprobados perfiles de salto, recepciones, rieles y salidas.

## 1.3 — 2026-12-17

- Nivelación transversal en los 15 tramos; perfiles comparados en `output/prado-1.3/cortes.png`.
- Salidas al lado de las siete estaciones superiores, ajustadas a la altura de los esquís.
- Telecuerda convertida a arrastre con anclas en T y cuatro torres. Vaivén se desplaza al borde derecho de Cuando en su extremo inferior.
- Mapa y escena independientes con ID `valle-nevado-prado-13`. Las bases 1.1 y 1.2 se regeneran con los mismos SHA-256.

## 1.2 — 2026-12-17

Generada en `output/prado-1.2/valle-nevado-prado-12.jbrmap`. Escena y assets
independientes de la 1.1. Validada la importación, reapertura y reexportación
con Unity 6000.3.12f1 y Map Tools 0.5.0. Pendiente la prueba en juego.

- DTM GEM-15 v1.1.0 de Google, 15 m (`data/raw/gem15-prado.tif`, entrada
  local no versionada), mezclado con el DEM regional en los bordes.
- Corrección de pendientes amplias desde la imagen de relieve
  `resources/Formas/Height_map_gondola.png` + leyenda
  `resources/Formas/Height_color_reference_gondola.png`
  (`tools/height_reference.py`, peso 0.40, calibrada contra el DTM).
- `grade_multiplier` ×1,20 anclado a 2.950 m, `piste_cut_m` 0,60 m,
  relieve fuera de pista 0,75 m y transición de 5 m.
- Correcciones en Tap I, Tap II, Cuando y Diablada según la referencia
  anotada; se recuperó nieve profunda junto a Candonga.
- Plataformas de 28 × 40 m en ambos extremos de Bajo Cero, con entrada
  suavizada a la estación inferior. Carriles independientes de Telecuerda
  y Carrusel para mantener los cables por encima de la nieve.
- `tools/fetch_tessadem.py`: descarga opcional de un DEM TessaDEM de
  128 × 128 para el mismo sector (requiere clave de API local, nunca
  versionada).

## 1.1 — 2026-12-16

Base jugable y editable publicada en `output/valle-nevado-prado.jbrmap`
(Formato 0.5, `mod_version` 1.1), validada con `tools/validate_jbrmap.py`.

- Sector Prado / Vaivén / Bajo Cero de 2.200 × 2.200 m desde Copernicus DEM
  GLO-30 (30 m) y pistas/remontes de OpenStreetMap (ODbL), seleccionados y
  trazados según el plano `3MAPA_compressed.pdf` (referencia local).
- 12 pistas en 15 tramos, 7 remontes (Prado, Vaivén, Candonga, Bajo Cero,
  Carrusel, Telecuerda, Baby) y 7 puntos de aparición sobre pista.
- Relieve de nieve pisada +55 cm fuera de pista con transición de 9 m;
  ~5,9 % del sector pisado. Detalle completo en `README.md` y
  `output/base_info.json`; vista general en `output/preview.png`.
- Proyecto Unity (`UnityProject/`, Unity 6000.3.12f1 + URP 17.3.0 +
  `fun.jibbers.map-tools` 0.5.0 vendorizado) con la base importada en
  `Assets/Scenes/valle-nevado-prado_base.unity` y los assets generados.
- Respaldo previo a la corrección de Prado conservado localmente en
  `backups/antes-correccion-prado-1.0.tar.gz` (no versionado).

## 1.0 — versión inicial

Primera base generada del sector. Su estado quedó respaldado localmente en
`backups/antes-correccion-prado-1.0.tar.gz` antes de la corrección que dio
paso a la 1.1 (los tarball de `backups/` no se versionan en git).
