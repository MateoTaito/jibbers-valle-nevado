using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using Jibbers.MapTools;

namespace ValleNevado.EditorTools
{
    /// <summary>
    /// Imports the generated base .jbrmap with the official fun.jibbers.map-tools
    /// MapImporter and persists the runtime-created TerrainData, material and mask
    /// textures as real assets so the scene survives save/reopen.
    /// </summary>
    public static class ValleNevadoTools
    {
        public const string DefaultMapId = "valle-nevado-prado";
        const string Prado12Id = "valle-nevado-prado-12";
        const string Prado13Id = "valle-nevado-prado-13";
        const string Prado14Id = "valle-nevado-prado-14";
        const string Prado15Id = "valle-nevado-prado-15";
        const string Prado16Id = "valle-nevado-prado-16";
        const string Prado17Id = "valle-nevado-prado-17";
        const string Prado18Id = "valle-nevado-prado-18";
        const string Valle21Id = "valle-nevado-21";
        const string Valle20Id = "valle-nevado-20";
        const string GeneratedDir = "Assets/ValleNevado/Generated";

        [MenuItem("Jibbers/Valle Nevado/Importar base (valle-nevado-prado)")]
        public static void ImportBaseMenu()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                return;
            ImportBase(DefaultMapId);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.2")]
        public static void ImportPrado12Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado12Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.3")]
        public static void ImportPrado13Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado13Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.4")]
        public static void ImportPrado14Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado14Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.5")]
        public static void ImportPrado15Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado15Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.6")]
        public static void ImportPrado16Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado16Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.7")]
        public static void ImportPrado17Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado17Id);
        }

        [MenuItem("Jibbers/Valle Nevado/Importar Prado 1.8")]
        public static void ImportPrado18Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Prado18Id);
        }

        // Entry point for batchmode:
        // Unity -batchmode -projectPath ... -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportBaseBatch -quit
        public static void ImportBaseBatch() => ImportAndCheck(DefaultMapId);
        public static void ImportPrado12Batch() => ImportAndCheck(Prado12Id);
        public static void ImportPrado13Batch() => ImportAndCheck(Prado13Id);
        public static void ImportPrado14Batch() => ImportAndCheck(Prado14Id);
        public static void ImportPrado15Batch() => ImportAndCheck(Prado15Id);
        public static void ImportPrado16Batch() => ImportAndCheck(Prado16Id);
        public static void ImportPrado17Batch() => ImportAndCheck(Prado17Id);
        public static void ImportPrado18Batch() => ImportAndCheck(Prado18Id);
        public static void ImportValle21Batch() => ImportAndCheck(Valle21Id);

        [MenuItem("Jibbers/Valle Nevado/Importar Valle Nevado 2.1")]
        public static void ImportValle21Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Valle21Id);
        }

        public static void ImportValle20Batch() => ImportAndCheck(Valle20Id);

        [MenuItem("Jibbers/Valle Nevado/Importar Valle Nevado 2.0")]
        public static void ImportValle20Menu()
        {
            if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
                ImportBase(Valle20Id);
        }

        static void ImportAndCheck(string mapId)
        {
            ImportBase(mapId);
            // Reopen from disk: a valid in-memory preview is not enough if prefab
            // overrides or the texture references were lost on save.
            EditorSceneManager.OpenScene($"Assets/Scenes/{mapId}_base.unity");
            var exporter = Object.FindFirstObjectByType<MapExporter>();
            CheckGeometry(exporter, mapId);
            string checkDir = System.Environment.GetEnvironmentVariable("VN_CHECK_EXPORT_DIR");
            if (!string.IsNullOrEmpty(checkDir))
            {
                exporter.enableLogs = true;
                exporter.enableBreakdown = true;
                exporter.Export(Path.GetFullPath(checkDir) + Path.DirectorySeparatorChar);
            }
            EditorApplication.Exit(0);
        }

        static void CheckGeometry(MapExporter exporter, string mapId)
        {
            bool december = mapId == Valle21Id;
            bool full = mapId == Valle20Id || mapId == Valle21Id;
            bool prado18 = mapId == Prado18Id || full;
            bool prado17 = mapId == Prado17Id || prado18;
            bool prado16 = mapId == Prado16Id || prado17;
            bool prado15 = mapId == Prado15Id || prado16;
            bool park = mapId == Prado14Id || prado15;
            bool stationExits = mapId == Prado13Id || park;
            bool revised = mapId == Prado12Id || stationExits;
            var chunk = exporter.chunks[0];
            var terrain = chunk.terrain;
            var data = terrain.terrainData;
            var origin = terrain.transform.position;
            var mask = chunk.snowMask;
            var material = terrain.materialTemplate;
            if (!mask || !chunk.snowMask2 || material.GetTexture("_SnowMask") != mask ||
                material.GetTexture("_SnowMask2") != chunk.snowMask2)
                throw new InvalidDataException("Faltan las máscaras de nieve en la escena guardada.");
            var terrainCollider = terrain.GetComponent<TerrainCollider>();
            if (terrainCollider?.terrainData != data)
                throw new InvalidDataException("El collider no usa el relieve de la escena.");
            float powderMax = material.GetFloat("_PowderMaxHeight");
            float Clearance(Vector3 p)
            {
                float u = (p.x - origin.x) / data.size.x;
                float v = (p.z - origin.z) / data.size.z;
                float snow = mask.GetPixelBilinear(u, 1 - v).a * powderMax;
                return p.y - origin.y - data.GetInterpolatedHeight(u, v) - snow;
            }

            var lifts = exporter.GetComponentsInChildren<LiftSetup>();
            var spawns = exporter.GetComponentsInChildren<MapSpawnPoint>();
            if (lifts.Length != (december ? 15 : full ? 14 : park ? 6 : 7) || spawns.Length != (december ? 16 : full ? 15 : 7))
                throw new InvalidDataException("Faltan andariveles o puntos de salida.");
            if (park)
            {
                var rails = new HashSet<string>();
                foreach (var obj in exporter.GetComponentsInChildren<MapObject>())
                {
                    if (obj.GetComponent<LiftSetup>()) continue;
                    if (!rails.Add(obj.id))
                        throw new InvalidDataException("Riel repetido: " + obj.id);
                    // Check the actual catalogue support and top after reopening:
                    // different rail families have very different pivot offsets.
                    float min = float.PositiveInfinity, max = float.NegativeInfinity;
                    foreach (var mesh in obj.GetComponentsInChildren<MeshFilter>())
                        foreach (var vertex in mesh.sharedMesh.vertices)
                        {
                            float gap = Clearance(mesh.transform.TransformPoint(vertex));
                            min = Mathf.Min(min, gap);
                            max = Mathf.Max(max, gap);
                        }
                    Debug.Log($"[ValleNevado] {obj.id}: base {min:F2} m, extremo superior {max:F2} m sobre nieve.");
                    if (min > 0.02f || max < 0.25f || max > 2f)
                        throw new InvalidDataException("Revisar el apoyo del riel: " + obj.id);
                }
                if (rails.Count != 14 || !rails.Contains("c_rail_wide") ||
                    !System.Array.Exists(spawns, spawn => spawn.name == "Snowpark"))
                    throw new InvalidDataException("Snowpark incompleto.");
            }
            if (prado17)
                CheckDetailedBuildings(exporter, data, origin, mask, powderMax, prado18, full, december);
            else if (prado15)
                CheckBuildings(exporter, terrain, data, origin, mask, powderMax);
            foreach (var lift in lifts)
            {
                lift.Rebuild();
                var preview = lift.transform.Find("[LiftPreview]");
                var masts = preview.GetComponentsInChildren<LiftMast>();
                var obj = lift.GetComponent<MapObject>();
                float slack = LiftGeometry.GetFloat(obj.parameters, "slack", LiftGeometry.DefaultSlack);
                var loop = LiftGeometry.BuildLoop(lift.baseStation, lift.topStation, masts, slack);
                if (loop == null || masts.Length != lift.mastPositions.Count)
                    throw new InvalidDataException($"No se pudo reconstruir {obj.id}.");
                float gap = float.PositiveInfinity;
                for (float d = 0; d < loop.LoopLength; d += 0.5f)
                    gap = Mathf.Min(gap, Clearance(LiftGeometry.SamplePoint(loop, d)));
                Debug.Log($"[ValleNevado] {obj.id} {lift.transform.position}: {masts.Length} torres, mínimo cable-nieve {gap:F2} m.");
                if (gap < (revised && obj.id == "ropetow" ? 1.05f : 0.5f))
                    throw new InvalidDataException($"Cable demasiado bajo en {obj.id}.");
                if (stationExits && obj.id == "tbar")
                {
                    float spacing = LiftGeometry.GetFloat(obj.parameters, "spacing", 0);
                    float extension = LiftGeometry.GetFloat(obj.parameters, "extension", 0);
                    if (masts.Length == 0 || gap < 2.5f || spacing <= 0 || extension <= 0)
                        throw new InvalidDataException("Arrastre sin anclas configuradas o cable demasiado bajo.");
                    Debug.Log($"[ValleNevado] Anclas T: separación {spacing:F1} m, extensión {extension:F1} m.");
                }
                if (revised && obj.id == "gondola")
                {
                    // Check the entire 28 × 40 m pads in each terminal's local frame.
                    foreach (var station in new[] {lift.baseStation.transform, lift.topStation.transform})
                    {
                        float min = float.PositiveInfinity, max = float.NegativeInfinity;
                        for (int i = -28; i <= 28; i++)
                            for (int j = -40; j <= 40; j++)
                            {
                                float space = Clearance(station.position + station.right*i*0.5f + station.forward*j*0.5f);
                                min = Mathf.Min(min, space);
                                max = Mathf.Max(max, space);
                            }
                        Debug.Log($"[ValleNevado] Plataforma Bajo Cero {station.position}: {min:F3} a {max:F3} m.");
                        if (min < 0.46f || max > 0.54f)
                            throw new InvalidDataException("Plataforma de la góndola desnivelada o cubierta de nieve.");
                    }
                }
            }
            Physics.SyncTransforms();
            foreach (var spawn in spawns)
            {
                if (stationExits)
                {
                    // Measure the soles in the same local frame as MapSpawnPoint.OnDrawGizmos.
                    float min = float.PositiveInfinity, max = float.NegativeInfinity;
                    foreach (float x in new[] {-0.185f, -0.035f, 0.035f, 0.185f})
                        for (int j = -4; j <= 5; j++)
                        {
                            Vector3 p = spawn.transform.TransformPoint(x, -0.95f, j*0.2f);
                            var ray = new Ray(p + Vector3.up, Vector3.down);
                            if (!terrainCollider.Raycast(ray, out var hit, 2f))
                                throw new InvalidDataException("Sin terreno bajo " + spawn.name);
                            min = Mathf.Min(min, p.y-hit.point.y);
                            max = Mathf.Max(max, p.y-hit.point.y);
                        }
                    Debug.Log($"[ValleNevado] {spawn.name}: suelas a {min*100:F1}–{max*100:F1} cm del collider.");
                    if (min < -0.015f || min > 0.015f || max > 0.03f)
                        throw new InvalidDataException("Esquís fuera de la superficie: " + spawn.name);
                    continue;
                }
                float gap = Clearance(spawn.transform.position);
                Debug.Log($"[ValleNevado] {spawn.name}: +{gap:F2} m.");
                if (gap < 1.05f || gap > 1.5f)
                    throw new InvalidDataException($"Altura incorrecta: {spawn.name}.");
            }
            if (prado16)
                CheckSpawnVelocities(spawns);
        }

        static void CheckSpawnVelocities(MapSpawnPoint[] spawns)
        {
            foreach (var sp in spawns)
            {
                if (!sp.forwardVelocity || sp.speedKmh < 3f)
                    throw new InvalidDataException($"Salida sin velocidad editable: {sp.name}");
                var v = sp.GetVelocity();
                if (v.magnitude < 1f || sp.velocity.magnitude < 1f)
                    throw new InvalidDataException($"Velocidad inicial nula en {sp.name}");
                if (Vector3.Dot(v.normalized, sp.transform.forward.normalized) < 0.999f)
                    throw new InvalidDataException($"La velocidad no sigue la dirección en {sp.name}");
                if (v.y > 0.02f)
                    throw new InvalidDataException($"La salida {sp.name} apunta hacia arriba");
                Debug.Log($"[ValleNevado] Salida {sp.name}: {sp.speedKmh:F1} km/h, " +
                          $"velocidad ({v.x:F2}, {v.y:F2}, {v.z:F2}) m/s.");
            }
        }

        static void CheckBuildings(MapExporter exporter, Terrain terrain, TerrainData data,
            Vector3 origin, Texture2D mask, float powderMax)
        {
            var custom = exporter.GetComponentsInChildren<CustomMapObject>();
            if (custom.Length != 9)
                throw new InvalidDataException("Se esperaban nueve edificios CustomMapObject.");
            int parts = 0, colliders = 0;
            var meshes = new HashSet<Mesh>();
            var materials = new HashSet<Material>();
            var boxMeshCheck = false;
            var gableMeshCheck = false;
            foreach (var obj in custom)
            {
                if (obj.surfaceType != SurfaceType.Generic || obj.timedVisibility)
                    throw new InvalidDataException("Edificio con superficie o visibilidad inesperada.");
                var filters = obj.GetComponentsInChildren<MeshFilter>();
                parts += filters.Length;
                if (filters.Length != 2)
                    throw new InvalidDataException("Cada edificio debe tener pared y techo.");
                foreach (var mf in filters)
                {
                    var mesh = mf.sharedMesh;
                    if (mesh == null || !mesh.isReadable || mesh.vertexCount == 0 ||
                        mesh.triangles.Length == 0 || mesh.normals.Length != mesh.vertexCount)
                        throw new InvalidDataException("Malla de edificio inválida o no legible.");
                    meshes.Add(mesh);
                    if (mesh.name.Contains("OxideBox")) boxMeshCheck = true;
                    if (mesh.name.Contains("OxideGable")) gableMeshCheck = true;
                    var mr = mf.GetComponent<MeshRenderer>();
                    if (mr == null || mr.sharedMaterials.Length != 1 || mr.sharedMaterials[0] == null)
                        throw new InvalidDataException("Renderer de edificio sin material único.");
                    var mat = mr.sharedMaterials[0];
                    if (mat.shader.name != "Custom/CustomObjectLit")
                        throw new InvalidDataException("Material de edificio con shader incorrecto: " + mat.shader.name);
                    materials.Add(mat);
                    if (!mat.HasProperty("_BaseColor") || !mat.HasProperty("_Metallic") ||
                        !mat.HasProperty("_Smoothness"))
                        throw new InvalidDataException("Material sin propiedades de óxido.");
                    var c = mat.GetColor("_BaseColor");
                    if (c.r <= c.g || c.g <= c.b || Mathf.Abs(c.r - 0.43f) > 0.005f ||
                        Mathf.Abs(c.g - 0.21f) > 0.005f || Mathf.Abs(c.b - 0.11f) > 0.005f || c.a < 0.99f)
                        throw new InvalidDataException("Color de óxido alterado: " + c);
                    if (Mathf.Abs(mat.GetFloat("_Metallic") - 0.68f) > 0.005f ||
                        Mathf.Abs(mat.GetFloat("_Smoothness") - 0.30f) > 0.005f)
                        throw new InvalidDataException("Metal o brillo de óxido alterados.");
                }
                var boxes = obj.GetComponentsInChildren<BoxCollider>();
                colliders += boxes.Length;
                if (boxes.Length != 1)
                    throw new InvalidDataException("Cada edificio necesita un BoxCollider.");
                var bc = boxes[0];
                var ct = bc.transform;
                Vector3 centre = ct.TransformPoint(bc.center);
                float baseY = centre.y - bc.size.y * 0.5f;
                float topY = centre.y + bc.size.y * 0.5f;
                float minSnow = float.PositiveInfinity, maxSnow = float.NegativeInfinity;
                for (int i = -2; i <= 2; i++)
                    for (int j = -2; j <= 2; j++)
                    {
                        Vector3 p = ct.TransformPoint(bc.center + new Vector3(
                            i * bc.size.x * 0.25f, 0f, j * bc.size.z * 0.25f));
                        float u = (p.x - origin.x) / data.size.x;
                        float v = (p.z - origin.z) / data.size.z;
                        if (u < 0f || u > 1f || v < 0f || v > 1f)
                            throw new InvalidDataException("Edificio fuera del terreno.");
                        float snow = origin.y + data.GetInterpolatedHeight(u, v) +
                            mask.GetPixelBilinear(u, 1f - v).a * powderMax;
                        minSnow = Mathf.Min(minSnow, snow);
                        maxSnow = Mathf.Max(maxSnow, snow);
                    }
                if (baseY > minSnow - 0.05f)
                    throw new InvalidDataException("Edificio flotando sobre la nieve.");
                if (topY < maxSnow + 0.65f)
                    throw new InvalidDataException("Edificio demasiado enterrado en la ladera.");
                Debug.Log($"[ValleNevado] Edificio {obj.name}: {bc.size.x:F0}×{bc.size.z:F0} m, " +
                    $"base {baseY - minSnow:F2} m bajo la nieve mínima, muro libre {topY - maxSnow:F2} m.");
            }
            if (parts != 18 || colliders != 9 || meshes.Count != 2 || materials.Count != 1 ||
                !boxMeshCheck || !gableMeshCheck)
                throw new InvalidDataException("Recuento de piezas, mallas, colliders o materiales de edificios incorrecto.");
            Debug.Log($"[ValleNevado] 9 edificios de óxido: {parts} partes, {meshes.Count} mallas, " +
                      $"{colliders} colliders, {materials.Count} material.");
        }

        static void CheckDetailedBuildings(MapExporter exporter, TerrainData data,
            Vector3 origin, Texture2D mask, float powderMax, bool marked, bool full, bool december)
        {
            var custom = exporter.GetComponentsInChildren<CustomMapObject>();
            int signs = 0, poles = 0;
            var plates = new HashSet<Texture>();
            var paints = new HashSet<Texture>();
            int parts = 0, colliders = 0, texturedMats = 0, plainMats = 0, emissionMats = 0;
            var meshes = new HashSet<Mesh>();
            var materials = new HashSet<Material>();
            var textures = new HashSet<Texture2D>();
            bool wallMesh = false, roofMesh = false, gableMesh = false, wedgeMesh = false;
            int index = 0;
            int skyline = 0, rocks = 0;
            foreach (var obj in custom)
            {
                if (obj.surfaceType != SurfaceType.Generic || obj.timedVisibility || (!full && obj.disableDistanceCulling))
                    throw new InvalidDataException("Edificio detallado con superficie o visibilidad inesperada.");
                var filters = obj.GetComponentsInChildren<MeshFilter>(true);
                if (marked && filters.Length == 1)
                {
                    var mesh = filters[0].sharedMesh;
                    var mat = filters[0].GetComponent<MeshRenderer>().sharedMaterial;
                    var tex = mat.GetTexture("_BaseMap");
                    if (!mesh || !mesh.isReadable || !tex || !AssetDatabase.Contains(tex) ||
                        mat.shader.name != "Custom/CustomObjectLit" || obj.GetComponentInChildren<Collider>())
                        throw new InvalidDataException("Señalización sin textura, malla o libre paso.");
                    if (full && mesh.name.Contains("_Cordillera") && obj.disableDistanceCulling)
                        skyline++;
                    else if (full && mesh.name.Contains("_Roca") && !obj.disableDistanceCulling)
                        rocks++;
                    else if (mesh.name.Contains("_PisteSign") && tex.name.Contains("_Trail_"))
                    {
                        signs++;
                        plates.Add(tex);
                    }
                    else if (mesh.name.Contains("_Bamboo_") && tex.name.Contains("_Paint_") &&
                             mesh.vertexCount % 41 == 0)
                    {
                        poles += mesh.vertexCount / 41; // 8 quads and a capped octagon per pole
                        paints.Add(tex);
                    }
                    else throw new InvalidDataException("Señalización inesperada: " + mesh.name);
                    continue;
                }
                index++;
                parts += filters.Length;
                if (filters.Length < 6)
                    throw new InvalidDataException("Edificio detallado con muy pocas partes.");
                foreach (var mf in filters)
                {
                    var mesh = mf.sharedMesh;
                    if (mesh == null || !mesh.isReadable || mesh.vertexCount == 0 ||
                        mesh.triangles.Length == 0 || mesh.normals.Length != mesh.vertexCount)
                        throw new InvalidDataException("Malla de edificio detallado inválida o no legible.");
                    meshes.Add(mesh);
                    if (mesh.name.Contains("BuildingWall")) wallMesh = true;
                    else if (mesh.name.Contains("GableRoof")) roofMesh = true;
                    else if (mesh.name.Contains("GableWall")) gableMesh = true;
                    else if (mesh.name.Contains("SlopedTower")) wedgeMesh = true;
                    var mr = mf.GetComponent<MeshRenderer>();
                    if (mr == null || mr.sharedMaterials.Length != 1 || mr.sharedMaterials[0] == null)
                        throw new InvalidDataException("Parte de edificio detallado sin material único.");
                    var mat = mr.sharedMaterials[0];
                    if (mat.shader.name != "Custom/CustomObjectLit")
                        throw new InvalidDataException("Material detallado con shader incorrecto: " + mat.shader.name);
                    if (!mat.HasProperty("_BaseColor") || !mat.HasProperty("_Metallic") ||
                        !mat.HasProperty("_Smoothness"))
                        throw new InvalidDataException("Material detallado sin propiedades esperadas.");
                    if (materials.Add(mat))
                    {
                        var baseTex = mat.HasProperty("_BaseMap") ? mat.GetTexture("_BaseMap") as Texture2D : null;
                        var emisTex = mat.HasProperty("_EmissionMap") ? mat.GetTexture("_EmissionMap") as Texture2D : null;
                        if (baseTex != null)
                        {
                            texturedMats++;
                            textures.Add(baseTex);
                            string path = AssetDatabase.GetAssetPath(baseTex);
                            if (!AssetDatabase.Contains(baseTex) || string.IsNullOrEmpty(path) ||
                                !path.StartsWith("Assets/ValleNevado/Generated/"))
                                throw new InvalidDataException("Textura de fachada sin asset: " + baseTex.name + " (" + path + ")");
                            if (baseTex.width < 64 || baseTex.height < 32)
                                throw new InvalidDataException("Textura de fachada demasiado pequeña: " + baseTex.name);
                        }
                        else plainMats++;
                        if (emisTex != null)
                        {
                            emissionMats++;
                            textures.Add(emisTex);
                            if (!AssetDatabase.Contains(emisTex))
                                throw new InvalidDataException("Textura emisiva sin asset: " + emisTex.name);
                        }
                    }
                }
                var boxes = obj.GetComponentsInChildren<BoxCollider>(true);
                colliders += boxes.Length;
                if (boxes.Length < 1)
                    throw new InvalidDataException("Edificio detallado sin BoxCollider.");
                float baseY = obj.transform.position.y;
                float topY = float.NegativeInfinity;
                float minSnow = float.PositiveInfinity, maxSnow = float.NegativeInfinity;
                foreach (var bc in boxes)
                {
                    var t = bc.transform;
                    Vector3 size = Vector3.Scale(bc.size, t.lossyScale);
                    topY = Mathf.Max(topY, t.TransformPoint(bc.center + new Vector3(0f, size.y * 0.5f, 0f)).y);
                    float bottom = t.TransformPoint(bc.center - new Vector3(0f, size.y * 0.5f, 0f)).y;
                    if (Mathf.Abs(bottom - baseY) > 0.05f)
                        throw new InvalidDataException("Collider de edificio detallado no apoyado en la base.");
                    for (int i = 0; i <= 4; i++)
                        for (int j = 0; j <= 4; j++)
                        {
                            Vector3 p = t.TransformPoint(bc.center + new Vector3(
                                (i / 4f - 0.5f) * size.x, 0f, (j / 4f - 0.5f) * size.z));
                            float u = (p.x - origin.x) / data.size.x;
                            float v = (p.z - origin.z) / data.size.z;
                            if (u < 0f || u > 1f || v < 0f || v > 1f)
                                throw new InvalidDataException("Edificio detallado fuera del terreno.");
                            float snow = origin.y + data.GetInterpolatedHeight(u, v) +
                                mask.GetPixelBilinear(u, 1f - v).a * powderMax;
                            minSnow = Mathf.Min(minSnow, snow);
                            maxSnow = Mathf.Max(maxSnow, snow);
                        }
                }
                if (minSnow - baseY < 0.08f || minSnow - baseY > 2.0f)
                    throw new InvalidDataException($"Cimentación incorrecta en edificio detallado #{index}: {minSnow - baseY:F2} m.");
                if (topY - maxSnow < 0.65f)
                    throw new InvalidDataException($"Edificio detallado demasiado enterrado #{index}: {topY - maxSnow:F2} m.");
                Debug.Log($"[ValleNevado] Edificio detallado {index}: {filters.Length} partes, " +
                          $"{boxes.Length} colliders, base {minSnow - baseY:F2} m bajo la nieve mínima, " +
                          $"muro libre {topY - maxSnow:F2} m.");
            }
            if (marked)
            {
                if (full ? (signs != 43 || plates.Count != 38 || paints.Count != 4 || poles < 7000 ||
                            skyline == 0 || rocks == 0) :
                           (signs != 15 || plates.Count != 12 || paints.Count != 3 || poles != 1475))
                    throw new InvalidDataException($"Señalización incompleta: {signs} carteles y {poles} balizas.");
                Debug.Log($"[ValleNevado] {signs} carteles de {plates.Count} pistas y {poles} balizas.");
            }
            int expectedTextures = full ? 20 : marked ? 19 : 23;
            if (index != (december ? 15 : full ? 9 : marked ? 6 : 9) || parts != (december ? 185 : full ? 121 : marked ? 97 : 133) ||
                colliders != (december ? 21 : full ? 14 : marked ? 11 : 13) || meshes.Count != 4 || materials.Count != expectedTextures + 4 ||
                textures.Count != expectedTextures || texturedMats != expectedTextures ||
                plainMats != 4 || emissionMats != (marked ? 0 : 1) ||
                !wallMesh || !roofMesh || !gableMesh || !wedgeMesh)
                throw new InvalidDataException($"Recuento de edificios detallados incorrecto: {parts} partes, " +
                    $"{colliders} colliders, {meshes.Count} mallas, {materials.Count} materiales, " +
                    $"{texturedMats} texturizados, {plainMats} lisos, {textures.Count} texturas, {emissionMats} emisivos.");
            Debug.Log($"[ValleNevado] {index} edificios detallados: {parts} partes, {colliders} colliders, " +
                      $"{meshes.Count} mallas, {textures.Count} texturas, {materials.Count} materiales.");
        }

        public static void ImportBase(string mapId)
        {
            string sourceFile = Path.Combine(Utility.DataPath, "Maps", mapId + ".jbrmap");
            if (!File.Exists(sourceFile))
            {
                throw new FileNotFoundException("No se encontró el mapa base", sourceFile);
            }

            Material terrainMat = AssetDatabase.LoadAssetAtPath<Material>(
                "Packages/fun.jibbers.map-tools/Materials/SnowTerrain.mat");
            if (terrainMat == null)
            {
                foreach (var guid in AssetDatabase.FindAssets("SnowTerrain t:Material",
                             new[] { "Packages/fun.jibbers.map-tools" }))
                {
                    terrainMat = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                    if (terrainMat != null) break;
                }
            }
            if (terrainMat == null)
            {
                throw new FileNotFoundException("No se encontró SnowTerrain.mat en fun.jibbers.map-tools.");
            }

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var root = new GameObject("ValleNevado_Map");
            var importer = root.AddComponent<MapImporter>();

            var so = new SerializedObject(importer);
            var pMap = so.FindProperty("mapFileName");
            if (pMap != null) pMap.stringValue = mapId;
            var pMat = so.FindProperty("material");
            if (pMat != null) pMat.objectReferenceValue = terrainMat;
            // Leave the custom-object templates null: MapImporter then builds
            // materials with the dedicated Custom/CustomObjectLit shader instead
            // of inheriting the snow-terrain shader.
            var pCustom = so.FindProperty("customObjectMaterial");
            if (pCustom != null) pCustom.objectReferenceValue = null;
            var pCustomUnlit = so.FindProperty("customObjectUnlitMaterial");
            if (pCustomUnlit != null) pCustomUnlit.objectReferenceValue = null;
            so.ApplyModifiedPropertiesWithoutUndo();

            Undo.RegisterCreatedObjectUndo(root, "Import Valle Nevado Base");
            importer.Import();

            if (root.transform.childCount == 0)
            {
                throw new InvalidDataException("La importación no creó objetos. Revisa la consola.");
            }

            if (mapId == Prado16Id || mapId == Prado17Id || mapId == Prado18Id || mapId == Valle20Id || mapId == Valle21Id)
            {
                // Jibbers derives speed and direction from each spawn vector.
                // Keep every terminal editable as forward velocity + km/h in Unity.
                foreach (var spawn in root.GetComponentsInChildren<MapSpawnPoint>())
                {
                    float speed = spawn.velocity.magnitude;
                    if (speed > 0.01f)
                    {
                        spawn.forwardVelocity = true;
                        spawn.speedKmh = speed * 3.6f;
                        EditorUtility.SetDirty(spawn);
                    }
                }
            }

            foreach (var lift in root.GetComponentsInChildren<LiftSetup>())
                PrefabUtility.RecordPrefabInstancePropertyModifications(lift);
            foreach (var obj in root.GetComponentsInChildren<MapObject>())
            {
                PrefabUtility.RecordPrefabInstancePropertyModifications(obj.transform);
                PrefabUtility.RecordPrefabInstancePropertyModifications(obj);
            }
            PersistImportedAssets(root, mapId);

            // Simple editing light (outside the map root, so it never gets exported).
            var lightGo = new GameObject("Directional Light (editor only)");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.15f;
            light.color = new Color(1f, 0.96f, 0.88f);
            lightGo.transform.rotation = Quaternion.Euler(48f, -35f, 0f);

            Directory.CreateDirectory("Assets/Scenes");
            string scenePath = "Assets/Scenes/" + mapId + "_base.unity";
            if (!EditorSceneManager.SaveScene(scene, scenePath))
                throw new IOException("No se pudo guardar " + scenePath);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Selection.activeGameObject = root;
            SceneView.lastActiveSceneView?.FrameSelected();

            Debug.Log("[ValleNevado] Base importada y guardada en " + scenePath +
                ". Haz File > Save As y guarda una copia como Assets/Scenes/ValleNevado.unity para trabajar sin pisar la base.");
            if (!Application.isBatchMode)
            {
                EditorUtility.DisplayDialog(
                    "Valle Nevado",
                    "Base importada y guardada en:\n" + scenePath +
                    "\n\nHaz File > Save As y guarda una copia como Assets/Scenes/ValleNevado.unity para editar sin pisar la base.",
                    "OK");
            }
        }

        static void PersistImportedAssets(GameObject root, string mapId)
        {
            Directory.CreateDirectory(GeneratedDir);
            AssetDatabase.Refresh();

            var exporter = root.GetComponent<MapExporter>();
            var terrains = root.GetComponentsInChildren<Terrain>(true);

            foreach (var terrain in terrains)
            {
                string safeName = Sanitize(terrain.gameObject.name);

                // TerrainData is created in memory by MapImporter; save it as a real asset.
                TerrainData td = terrain.terrainData;
                if (td != null && !AssetDatabase.Contains(td))
                {
                    td.name = safeName + "_TerrainData";
                    string tdPath = AssetDatabase.GenerateUniqueAssetPath(
                        GeneratedDir + "/" + mapId + "_" + safeName + "_TerrainData.asset");
                    AssetDatabase.CreateAsset(td, tdPath);
                    terrain.terrainData = td;
                }

                // Material created by MapImporter is a runtime copy; save it too.
                // IMPORTANT: persist the mask textures FIRST, then assign them back to the
                // material and only then save the material asset. Saving the material while
                // its textures are still runtime-created objects drops those references.
                Material mat = terrain.materialTemplate;
                Texture2D mask = mat != null ? mat.GetTexture("_SnowMask") as Texture2D : null;
                Texture2D mask2 = mat != null && mat.HasProperty("_SnowMask2")
                    ? mat.GetTexture("_SnowMask2") as Texture2D : null;
                mask = PersistTexture(mask, mapId + "_" + safeName + "_SnowMask");
                mask2 = PersistTexture(mask2, mapId + "_" + safeName + "_SnowMask2");

                if (mat != null)
                {
                    if (mask != null) mat.SetTexture("_SnowMask", mask);
                    if (mask2 != null) mat.SetTexture("_SnowMask2", mask2);
                    if (!AssetDatabase.Contains(mat))
                    {
                        mat.name = safeName + "_SnowTerrain";
                        string matPath = AssetDatabase.GenerateUniqueAssetPath(
                            GeneratedDir + "/" + mapId + "_" + safeName + "_SnowTerrain.mat");
                        AssetDatabase.CreateAsset(mat, matPath);
                        terrain.materialTemplate = mat;
                    }
                    EditorUtility.SetDirty(mat);
                }

                if (exporter != null && exporter.chunks != null)
                {
                    foreach (var chunk in exporter.chunks)
                    {
                        if (chunk == null || chunk.terrain != terrain) continue;
                        if (mask != null) chunk.snowMask = mask;
                        if (mask2 != null) chunk.snowMask2 = mask2;
                        if (chunk.mapObjectContainer == null)
                        {
                            var objects = terrain.transform.Find("MapObjects");
                            if (objects != null) chunk.mapObjectContainer = objects;
                        }
                        EditorUtility.SetDirty(chunk.mapObjectContainer);
                    }
                    EditorUtility.SetDirty(exporter);
                }
                EditorUtility.SetDirty(terrain);
            }
            PersistCustomObjectAssets(root, mapId);
            AssetDatabase.SaveAssets();
        }

        static void PersistCustomObjectAssets(GameObject root, string mapId)
        {
            bool detailed = mapId == Prado17Id || mapId == Prado18Id || mapId == Valle20Id || mapId == Valle21Id;
            var meshes = new HashSet<Mesh>();
            var reused = new Dictionary<Mesh, Mesh>();
            var materials = new HashSet<Material>();
            foreach (var obj in root.GetComponentsInChildren<CustomMapObject>(true))
            {
                foreach (var mf in obj.GetComponentsInChildren<MeshFilter>(true))
                {
                    var mesh = mf.sharedMesh;
                    if (mesh != null && reused.TryGetValue(mesh, out var savedMesh))
                    {
                        mf.sharedMesh = savedMesh;
                        continue;
                    }
                    if (mesh == null || AssetDatabase.Contains(mesh) || !meshes.Add(mesh)) continue;
                    string assetPath;
                    if (mesh.name.StartsWith("ValleNevado/Generated/") && !mesh.name.Contains(".."))
                        assetPath = "Assets/" + mesh.name + ".asset";
                    else
                        assetPath = GeneratedDir + "/" + mapId + "_" + Sanitize(mesh.name) + ".asset";
                    // Map Tools exports the asset path as the mesh key. Keep
                    // generated 2.1 keys stable on repeat imports, like the PNGs.
                    if (assetPath.StartsWith(GeneratedDir + "/" + Valle21Id + "_") && mapId == Valle21Id)
                    {
                        var previous = AssetDatabase.LoadAssetAtPath<Mesh>(assetPath);
                        if (previous != null)
                        {
                            EditorUtility.CopySerialized(mesh, previous);
                            EditorUtility.SetDirty(previous);
                            reused.Add(mesh, previous);
                            mf.sharedMesh = previous;
                            continue;
                        }
                    }
                    assetPath = AssetDatabase.GenerateUniqueAssetPath(assetPath);
                    AssetDatabase.CreateAsset(mesh, assetPath);
                    EditorUtility.SetDirty(mesh);
                }
                foreach (var mr in obj.GetComponentsInChildren<MeshRenderer>(true))
                {
                    var mats = mr.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++)
                    {
                        var mat = mats[i];
                        if (mat == null) continue;
                        // Persist every texture FIRST and point the material at the
                        // persisted asset; otherwise the material loses its maps.
                        foreach (string prop in new[] { "_BaseMap", "_MetallicMap", "_RoughnessMap", "_NormalMap", "_EmissionMap" })
                        {
                            if (!mat.HasProperty(prop)) continue;
                            var tex = mat.GetTexture(prop) as Texture2D;
                            var saved = PersistCustomTexture(tex, mapId);
                            if (saved != null && saved != tex) mat.SetTexture(prop, saved);
                        }
                        if (materials.Add(mat) && !AssetDatabase.Contains(mat))
                        {
                            var texture = mat.GetTexture("_BaseMap");
                            if ((mapId == Prado18Id || mapId == Valle20Id || mapId == Valle21Id) && texture &&
                                (texture.name.Contains("_Trail_") || texture.name.Contains("_Paint_") ||
                                 texture.name.Contains("_Cordillera") || texture.name.Contains("_Roca")))
                                mat.name = texture.name;
                            else if (detailed)
                                mat.name = mapId + "_BuildingMat_" + materials.Count.ToString("D2");
                            else
                                mat.name = mapId + "_OxideMetal";
                            string matPath = AssetDatabase.GenerateUniqueAssetPath(
                                GeneratedDir + "/" + mat.name + ".mat");
                            AssetDatabase.CreateAsset(mat, matPath);
                            EditorUtility.SetDirty(mat);
                        }
                    }
                    mr.sharedMaterials = mats;
                    EditorUtility.SetDirty(mr);
                }
            }
        }

        static Texture2D PersistCustomTexture(Texture2D tex, string mapId)
        {
            if (tex == null) return null;
            if (AssetDatabase.Contains(tex)) return tex;
            // Persist facade textures as real PNG assets with an sRGB TextureImporter
            // (not raw .asset Texture2D) so the map exporter keeps encoding="png",
            // linear=false, mipmaps=true and the original texture key/path.
            string key = tex.name;
            string assetPath;
            if (key.StartsWith("ValleNevado/Generated/") && !key.Contains(".."))
                assetPath = "Assets/" + key + ".png";
            else
                assetPath = GeneratedDir + "/" + mapId + "_" + Sanitize(key) + ".png";
            string dir = Path.GetDirectoryName(assetPath);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
            File.WriteAllBytes(assetPath, tex.EncodeToPNG());
            AssetDatabase.ImportAsset(assetPath,
                ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            var importer = AssetImporter.GetAtPath(assetPath) as TextureImporter;
            if (importer != null)
            {
                importer.textureType = TextureImporterType.Default;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.sRGBTexture = true;
                importer.mipmapEnabled = true;
                importer.isReadable = true;
                importer.alphaIsTransparency = false;
                importer.wrapMode = TextureWrapMode.Repeat;
                importer.filterMode = FilterMode.Bilinear;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                importer.SaveAndReimport();
            }
            AssetDatabase.ImportAsset(assetPath,
                ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            var saved = AssetDatabase.LoadAssetAtPath<Texture2D>(assetPath);
            if (saved == null)
                throw new InvalidDataException("No se pudo persistir la textura " + assetPath);
            return saved;
        }

        static Texture2D PersistTexture(Texture2D tex, string baseName)
        {
            if (tex == null) return null;
            if (AssetDatabase.Contains(tex)) return tex;
            tex.name = baseName;
            // A 4096 RGBA mask serialized as YAML exceeds GitHub's file limit.
            if (baseName.StartsWith(Valle20Id + "_") || baseName.StartsWith(Valle21Id + "_"))
            {
                string png = AssetDatabase.GenerateUniqueAssetPath(GeneratedDir + "/" + baseName + ".png");
                File.WriteAllBytes(png, tex.EncodeToPNG());
                AssetDatabase.ImportAsset(png, ImportAssetOptions.ForceSynchronousImport);
                var importer = (TextureImporter)AssetImporter.GetAtPath(png);
                importer.maxTextureSize = 4096;
                importer.sRGBTexture = false;
                importer.isReadable = true;
                importer.mipmapEnabled = tex.mipmapCount > 1;
                importer.wrapMode = tex.wrapMode;
                importer.filterMode = tex.filterMode;
                importer.textureCompression = TextureImporterCompression.Uncompressed;
                importer.SaveAndReimport();
                return AssetDatabase.LoadAssetAtPath<Texture2D>(png);
            }
            string path = AssetDatabase.GenerateUniqueAssetPath(GeneratedDir + "/" + baseName + ".asset");
            AssetDatabase.CreateAsset(tex, path);
            return tex;
        }

        static string Sanitize(string s)
        {
            foreach (char c in Path.GetInvalidFileNameChars())
                s = s.Replace(c, '_');
            return s.Replace(' ', '_');
        }
    }
}
