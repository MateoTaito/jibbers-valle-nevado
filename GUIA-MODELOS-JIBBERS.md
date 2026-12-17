# Modelos y mapas de Jibbers · Valle Nevado

Investigación y prueba local, 17 de diciembre de 2026. Entorno comprobado: Unity **6000.3.12f1** (editor y juego nativo Linux), URP **17.3.0** y `fun.jibbers.map-tools` **0.5.0**. El paquete en `UnityProject/Packages/` coincide con [el código oficial en 9b8d9f0](https://github.com/jibbers-ski/Map-Tools/tree/9b8d9f037fe1f1117e881ba6254a63c716e01df2). Conservar esa referencia al reproducir la prueba.

## Qué va en el mapa

El juego carga un `.jbrmap`. El exportador escribe datos del mapa, no una compilación de Unity. Los scripts de Editor sirven para construir el contenido. No se transfieren componentes C# arbitrarios ni el código de los shaders de Blender o Unity.

| Necesidad | Herramienta | Qué llega al juego |
|---|---|---|
| Pistas, peraltes, recepciones, relieve | `Terrain`, `BetterTerrainEditor`, `SkiLineBuilder` | Alturas R16 por sector y máscaras de nieve |
| Remonte, rail o módulo existente | Prefab de referencia con `MapObject`, dentro del `mapObjectContainer` | ID, transformación, parámetros y, cuando corresponde, geometría del remonte |
| Edificio, señal, roca o módulo propio | `CustomMapObject` bajo el terreno o su contenedor de objetos | Partes, referencias a mallas y texturas, propiedades de materiales, colisiones, LOD y luces compatibles |
| Salidas | `MapSpawnPoint` activo bajo el exportador | Posición, orientación y parámetros de salida |

Usar un objeto de catálogo si ya resuelve la física necesaria. Cambiar su malla de previsualización no convierte esa malla en un modelo propio exportado. Para una pieza original usar `CustomMapObject`.

## Preparar la escena de trabajo

1. Ejecutar `./abrir-unity.sh` desde esta carpeta. Abrir `Assets/Scenes/valle-nevado-prado_base.unity` y guardar una copia de trabajo, por ejemplo `ValleNevado_Park.unity`.
2. Cambiar **Id** en `ValleNevado_Map → MapExporter`, por ejemplo `vn-prado-lab`, y darle un nombre diferenciable. El ID admite de 1 a 36 caracteres ASCII: letras, cifras, `-` y `_`. El mismo ID sobrescribe el mismo archivo. `regenerar-base.sh` vuelve a instalar la base bajo el ID original.
3. **Guardar como no duplica los assets.** Para esculpir sin afectar la base, duplicar en Unity el `TerrainData`, el material del terreno y las dos máscaras. Reasignar el mismo TerrainData nuevo a `Terrain` y `TerrainCollider`; vincular las nuevas máscaras al material y al `chunk` del exportador. Para colocar únicamente objetos basta con mantener el terreno compartido sin editar.
4. Conservar las fuentes y prefabs como originales editables. El importador reconstruye partes; no conserva la estructura de autoría ni los enlaces originales a los prefabs.

## Primer módulo: cajón recto

Convención de trabajo: una unidad de Unity por metro. Un cajón de prueba de 4 m de largo, 60 cm de ancho y 50 cm de alto:

```text
ValleNevado_Map [MapExporter]
└── Terrain
    └── MapObjects
        └── VN_Box_04 [CustomMapObject: Jib, LocalBody; escala 1,1,1]
            ├── Visual [MeshFilter, MeshRenderer]
            └── Contacto [BoxCollider; size 0.60, 0.50, 4.00]
```

- En Unity, **Y local hacia arriba, Z local en la dirección del deslizamiento** y X a lo ancho. Con el pivote en el centro de la base, centrar visual y colisión a Y = 0,25 m. Ajustar inclinación y entrada a la nieve real. Usar los gizmos: verde indica arriba, azul el recorrido.
- `Jib` para superficies de deslizamiento, `Snow` para nieve, `Generic` para estructuras. Las etiquetas `Generic`, `Snow` o `Jib` en el GameObject de un collider pueden sobrescribir la superficie del objeto. Evitar que los soportes sean también superficies de deslizamiento.
- Para un rail curvo en planta, probar `PerBodyYUpZForward` con colisiones por segmento; para un arco vertical con X transversal, `LocalBodyRightProjected`. Comprobar uniones, entrada, salida y deslizamiento en ambos sentidos dentro de Jibbers.
- Preferir cajas, cápsulas o esferas. Un `MeshCollider` debe tener malla **convexa y legible**. El exportador puede omitir una colisión inválida y aun así escribir el mapa. Un `CustomMapObject` con solo colisiones, sin partes visuales ni luces compatibles, se omite.
- El relieve actual tiene `2200 / 2048 ≈ 1,07 m` entre muestras. Sirve para pendientes y transiciones amplias. Usar mallas y colliders para bordes estrechos, barandillas y geometría de precisión. Para un parque con mucho detalle de nieve, probar primero un sector de menor extensión con la misma resolución.

## Entorno de modelado recomendado

- **Unity + C# de Editor** para módulos paramétricos, distribuir prefabs, comprobar ejes, exportar por lotes y producir vistas de revisión. No hace falta Blender para una familia de cajones o rails rectos.
- **Blender** para estaciones, fachadas, elementos reconocibles, piezas curvas, UV y texturas. Guardar `.blend` fuera de `Assets` y exportar FBX a `Assets/ValleNevado/Models`. Aplicar rotación y escala, comprobar dimensiones con una referencia de 1 m y verificar en Unity el eje de deslizamiento. Evitar escalas negativas en toda la jerarquía. Activar **Read/Write** en las mallas exportadas, incluidas las de colisión.
- Usar `Custom/CustomObjectLit` o `Custom/CustomObjectUnlit` del paquete. Hornear materiales procedurales a texturas; propiedades principales: `_BaseMap`, `_MetallicMap`, `_RoughnessMap`, `_NormalMap`, `_EmissionMap`. Revisar transparencias y normales en el juego. Para exportar sin GPU, preferir texturas legibles: la captura alternativa del SDK utiliza `Graphics.Blit`.
- Reutilizar los mismos assets de malla y textura. El exportador los identifica por ruta/subasset o nombre si están en memoria. Asignar nombres únicos a mallas procedurales distintas. Agrupar por objeto, evitar anidar `CustomMapObject` y mantener el descarte por distancia salvo en hitos grandes. Usar `LODGroup` para edificios y objetos repetidos complejos.
- Para trabajar con OpenCode, abrir esta carpeta como proyecto y limitar búsquedas a `tools/`, `UnityProject/Assets/`, `UnityProject/Packages/` y `ProjectSettings/`. El ciclo útil es generar → exportar → revisar datos y vistas → probar una bajada. FFmpeg permite extraer fotogramas de repeticiones para localizar enganches. Un servidor MCP es opcional.
- Para control de versiones, versionar fuentes, `.meta`, escenas, `Packages` y `ProjectSettings`; excluir `Library`, `Temp`, `Logs`, `.venv`, copias y cachés. Considerar Git LFS para binarios grandes. No guardar cambios manuales dentro de las salidas regenerables.

## Exportar y probar

Seleccionar `ValleNevado_Map`, activar **Enable Breakdown** y pulsar **Export** o `Ctrl+Shift+E`. Revisar la consola y `~/.config/Jibbers/Maps/<id>.jbrmap`. Para automatizar, `MapExporter.Export(directorio)` acepta otra ruta; terminarla con `/`. No usar `ImportBaseBatch` para exportar una escena de autoría: vuelve a importar la base.

Validación de la base desde la raíz:

```bash
.venv/bin/python -B tools/validate_jbrmap.py output/valle-nevado-prado.jbrmap
```

En Jibbers, elegir el mapa local por el nuevo nombre, probar aproximación, contacto, deslizamiento, salida y aterrizaje a distintas velocidades. Comparar tiempos de carga y fluidez en el mismo recorrido antes y después de añadir detalle. Para publicar una actualización en [mod.io](https://mod.io/g/jibbers), conservar el ID publicado y subir `Map Version`; la versión del formato `0.5` es independiente.

## Resultados y correcciones prioritarias

En una copia temporal de `UnityProject`, sin instalar el resultado en el juego:

- La base coincide con el archivo instalado (SHA-256). Pasa el validador: un sector, siete remontes, siete salidas, cero objetos propios.
- Unity en `-batchmode -nographics` exportó dos cajones con `SurfaceType.Jib`, `BoxCollider` y un material con textura compartida. El lector del SDK y `MapImporter.SpawnMap` recuperaron los dos objetos con tamaño 0,60 × 0,50 × 4,00 m, **una malla y una textura**. El validador de la base también pasó. Esto prueba los datos, no la física, el aspecto renderizado ni el rendimiento en el juego.
- **Importación:** `UnityProject/Assets/Editor/ValleNevadoTools.cs:123–128` asigna `SnowTerrain.mat` a las dos plantillas de objetos. Reproducción: al reabrir se obtuvo `Custom/BasicSnowTerrain` sin `_BaseMap`. En la copia, dejar `customObjectMaterial` y `customObjectUnlitMaterial` en `null` permitió al SDK elegir el shader: se recuperó `Custom/CustomObjectLit` con textura tras guardar y reabrir. Mantener `material` del terreno. Este fallo afecta a la reimportación local; no implica que la exportación directa de prefabs esté rota.
- **Validación:** `tools/validate_jbrmap.py:49–81` trata cada `MapObject` como remonte y exige una salida por remonte; también presupone un único sector. Separar esos controles de base de una validación de mapas de autoría. Comprobar referencias de malla/textura, superficies, dimensiones, colisiones esperadas y recuentos de objetos propios. Probar con un objeto de catálogo, un cajón propio y una salida de prueba antes de escalar el parque.

### Fuentes

[Instalación y terreno](https://github.com/jibbers-ski/Map-Tools/tree/9b8d9f037fe1f1117e881ba6254a63c716e01df2) · [Exportador](https://github.com/jibbers-ski/Map-Tools/blob/9b8d9f037fe1f1117e881ba6254a63c716e01df2/Scripts/MapData/MapExporter.cs#L414-L690) · [Ejes de deslizamiento](https://github.com/jibbers-ski/Map-Tools/blob/9b8d9f037fe1f1117e881ba6254a63c716e01df2/Scripts/MapData/JibIntentions.cs#L62-L76) · [Materiales al importar](https://github.com/jibbers-ski/Map-Tools/blob/9b8d9f037fe1f1117e881ba6254a63c716e01df2/Scripts/MapData/MapImporter.cs#L605-L639) · [Actualización de modding y multijugador](https://steamcommunity.com/games/4397910/announcements/detail/713415392836453430)
