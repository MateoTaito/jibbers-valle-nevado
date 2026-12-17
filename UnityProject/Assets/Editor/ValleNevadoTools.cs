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

        // Entry point for batchmode:
        // Unity -batchmode -projectPath ... -executeMethod ValleNevado.EditorTools.ValleNevadoTools.ImportBaseBatch -quit
        public static void ImportBaseBatch() => ImportAndCheck(DefaultMapId);
        public static void ImportPrado12Batch() => ImportAndCheck(Prado12Id);
        public static void ImportPrado13Batch() => ImportAndCheck(Prado13Id);
        public static void ImportPrado14Batch() => ImportAndCheck(Prado14Id);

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
            bool park = mapId == Prado14Id;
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
            if (lifts.Length != (park ? 6 : 7) || spawns.Length != 7)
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
            var pCustom = so.FindProperty("customObjectMaterial");
            if (pCustom != null) pCustom.objectReferenceValue = terrainMat;
            var pCustomUnlit = so.FindProperty("customObjectUnlitMaterial");
            if (pCustomUnlit != null) pCustomUnlit.objectReferenceValue = terrainMat;
            so.ApplyModifiedPropertiesWithoutUndo();

            Undo.RegisterCreatedObjectUndo(root, "Import Valle Nevado Base");
            importer.Import();

            if (root.transform.childCount == 0)
            {
                throw new InvalidDataException("La importación no creó objetos. Revisa la consola.");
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
            AssetDatabase.SaveAssets();
        }

        static Texture2D PersistTexture(Texture2D tex, string baseName)
        {
            if (tex == null) return null;
            if (AssetDatabase.Contains(tex)) return tex;
            tex.name = baseName;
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
