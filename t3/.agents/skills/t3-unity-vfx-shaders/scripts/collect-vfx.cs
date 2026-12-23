// Read-only method body for Unity MCP execute_code (C# 6).
// Caller MUST prepend: string[] t3Scopes = new[] { "Assets/YourFolder", "Assets/Selected.prefab" };
// Keep this file outside Assets. Never install it as a Unity script.
var errors = new System.Collections.Generic.List<string>();
var dirty = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
var files = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
var materialPaths = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
var texturePaths = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
var projectRoot = System.IO.Path.GetFullPath(System.IO.Path.Combine(UnityEngine.Application.dataPath, ".."));
var packageRoots = new System.Collections.Generic.SortedDictionary<string, string>(System.StringComparer.Ordinal);
System.Func<string, string> absolute = p => {
    p = p.Replace('\\', '/');
    if (p.StartsWith("Packages/", System.StringComparison.Ordinal)) {
        var package = UnityEditor.PackageManager.PackageInfo.FindForAssetPath(p);
        if (package != null && !string.IsNullOrEmpty(package.resolvedPath)) {
            packageRoots[package.assetPath] = System.IO.Path.GetFullPath(package.resolvedPath);
            return System.IO.Path.GetFullPath(System.IO.Path.Combine(package.resolvedPath, p.Substring(package.assetPath.Length).TrimStart('/')));
        }
    }
    return System.IO.Path.GetFullPath(System.IO.Path.Combine(projectRoot, p));
};
System.Func<string, bool> safeDiskPath = p => {
    var full = absolute(p);
    var allowedRoot = projectRoot;
    foreach (var package in packageRoots) if (p.StartsWith(package.Key + "/", System.StringComparison.Ordinal)) { allowedRoot = package.Value; break; }
    if (!full.StartsWith(allowedRoot + System.IO.Path.DirectorySeparatorChar, System.StringComparison.OrdinalIgnoreCase)) return false;
    for (var current = full; !string.Equals(current, allowedRoot, System.StringComparison.OrdinalIgnoreCase); current = System.IO.Path.GetDirectoryName(current)) {
        if (string.IsNullOrEmpty(current)) return false;
        if ((System.IO.File.Exists(current) || System.IO.Directory.Exists(current)) && (System.IO.File.GetAttributes(current) & System.IO.FileAttributes.ReparsePoint) != 0) { errors.Add("Rejected linked disk path: " + p); return false; }
    }
    return true;
};
System.Action<UnityEngine.Object> checkDirty = o => { if (o != null && UnityEditor.EditorUtility.IsDirty(o)) dirty.Add(UnityEditor.AssetDatabase.GetAssetPath(o) + "#" + o.name + ":" + o.GetType().Name); };
System.Action<string> addFile = p => {
    if (string.IsNullOrEmpty(p)) return;
    p = p.Replace('\\', '/');
    if (!(p.StartsWith("Assets/", System.StringComparison.Ordinal) || p.StartsWith("Packages/", System.StringComparison.Ordinal) || p.StartsWith("ProjectSettings/", System.StringComparison.Ordinal))) return;
    if (p.Split('/').Any(x => x == ".." || x == ".")) { errors.Add("Rejected dependency path: " + p); return; }
    if (safeDiskPath(p) && System.IO.File.Exists(absolute(p))) files.Add(p);
    if (safeDiskPath(p + ".meta") && System.IO.File.Exists(absolute(p + ".meta"))) files.Add(p + ".meta");
};
var scopes = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
foreach (var rawScope in t3Scopes ?? new string[0]) {
    var s = (rawScope ?? "").Replace('\\', '/').TrimEnd('/');
    if (!(s == "Assets" || s.StartsWith("Assets/", System.StringComparison.Ordinal)) || s.Split('/').Any(x => x == ".." || x == "." || x == "")) throw new System.ArgumentException("Scope must be inside Assets without traversal: " + rawScope);
    bool validFolder = UnityEditor.AssetDatabase.IsValidFolder(s);
    bool validPrefab = s.EndsWith(".prefab", System.StringComparison.OrdinalIgnoreCase) && UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(s) != null;
    if (!validFolder && !validPrefab) throw new System.ArgumentException("Scope must be an existing Assets folder or prefab without traversal: " + rawScope);
    scopes.Add(s);
}
if (scopes.Count == 0) throw new System.ArgumentException("At least one explicit Assets folder or prefab scope is required.");
// Include unimported files too. Do not traverse junctions/symlinks out of the project.
foreach (var scope in scopes) {
    if (!safeDiskPath(scope)) throw new System.ArgumentException("Linked scope is not allowed: " + scope);
    if (!UnityEditor.AssetDatabase.IsValidFolder(scope)) { addFile(scope); continue; }
    var pending = new System.Collections.Generic.Stack<string>(); pending.Push(absolute(scope));
    while (pending.Count > 0) {
        var directory = pending.Pop();
        if ((System.IO.File.GetAttributes(directory) & System.IO.FileAttributes.ReparsePoint) != 0) { errors.Add("Skipped linked scope directory: " + directory); continue; }
        foreach (var diskFile in System.IO.Directory.GetFiles(directory)) {
            if ((System.IO.File.GetAttributes(diskFile) & System.IO.FileAttributes.ReparsePoint) != 0) { errors.Add("Skipped linked file: " + diskFile); continue; }
            addFile(diskFile.Substring(projectRoot.Length + 1).Replace('\\', '/'));
        }
        foreach (var child in System.IO.Directory.GetDirectories(directory)) pending.Push(child);
    }
}
var allPaths = UnityEditor.AssetDatabase.GetAllAssetPaths().OrderBy(p => p, System.StringComparer.Ordinal).ToArray();
foreach (var p in allPaths) if (scopes.Any(s => p == s || p.StartsWith(s + "/", System.StringComparison.Ordinal))) {
    addFile(p);
    checkDirty(UnityEditor.AssetDatabase.LoadMainAssetAtPath(p));
}
System.Func<UnityEngine.Sprite, object> spriteRecord = sprite => {
    if (sprite == null) return null;
    checkDirty(sprite);
    string guid; long localId;
    bool identified = UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(sprite, out guid, out localId);
    string texturePath = sprite.texture == null ? null : UnityEditor.AssetDatabase.GetAssetPath(sprite.texture);
    if (!string.IsNullOrEmpty(texturePath)) texturePaths.Add(texturePath);
    string rotation = null;
    try { rotation = sprite.packed ? sprite.packingRotation.ToString() : "None"; } catch (System.Exception ex) { errors.Add("Sprite packingRotation " + sprite.name + ": " + ex.Message); }
    var r = sprite.rect; var pivot = sprite.pivot;
    return new { path = UnityEditor.AssetDatabase.GetAssetPath(sprite), guid = identified ? guid : null, fileId = identified ? (long?)localId : null, texturePath, textureName = sprite.texture == null ? null : sprite.texture.name, packed = sprite.packed, packingRotation = rotation, rect = new { x = r.x, y = r.y, width = r.width, height = r.height }, pivot = new { x = pivot.x, y = pivot.y } };
};
System.Func<UnityEngine.ParticleSystem.MinMaxCurve, object> curveRecord = curve => new { mode = curve.mode.ToString(), constant = curve.constant, constantMin = curve.constantMin, constantMax = curve.constantMax, curveMultiplier = curve.curveMultiplier, curveMin = curve.curveMin == null ? null : new { preWrapMode = curve.curveMin.preWrapMode.ToString(), postWrapMode = curve.curveMin.postWrapMode.ToString(), keys = curve.curveMin.keys.Select(k => new { time = k.time, value = k.value, inTangent = k.inTangent, outTangent = k.outTangent, inWeight = k.inWeight, outWeight = k.outWeight, weightedMode = k.weightedMode.ToString() }).ToArray() }, curveMax = curve.curveMax == null ? null : new { preWrapMode = curve.curveMax.preWrapMode.ToString(), postWrapMode = curve.curveMax.postWrapMode.ToString(), keys = curve.curveMax.keys.Select(k => new { time = k.time, value = k.value, inTangent = k.inTangent, outTangent = k.outTangent, inWeight = k.inWeight, outWeight = k.outWeight, weightedMode = k.weightedMode.ToString() }).ToArray() } };
var prefabs = new System.Collections.Generic.List<object>();
System.Func<UnityEngine.ParticleSystem, bool> isUiReceiver = ps => {
    foreach (var component in ps.GetComponentsInParent<UnityEngine.Component>(true)) {
        if (component == null || component.GetType().FullName != "Coffee.UIExtensions.UIParticle") continue;
        var behaviour = component as UnityEngine.Behaviour;
        if (behaviour != null && !behaviour.enabled) continue;
        bool receiverActive = true;
        for (var t = component.transform; t != null; t = t.parent) receiverActive = receiverActive && t.gameObject.activeSelf;
        if (!receiverActive) continue;
        try {
            var property = component.GetType().GetProperty("particles");
            var particles = property == null ? null : property.GetValue(component, null) as System.Collections.IEnumerable;
            if (particles == null) { errors.Add("UIParticle particles getter unavailable: " + UnityEditor.AssetDatabase.GetAssetPath(ps)); continue; }
            foreach (var item in particles) if (object.ReferenceEquals(item, ps)) return true;
        } catch (System.Exception ex) { errors.Add("UIParticle receiver inspection: " + ex.Message); }
    }
    return false;
};
var searchFolders = scopes.Select(s => UnityEditor.AssetDatabase.IsValidFolder(s) ? s : System.IO.Path.GetDirectoryName(s).Replace('\\', '/')).Distinct().ToArray();
var prefabPaths = UnityEditor.AssetDatabase.FindAssets("t:Prefab", searchFolders).Select(UnityEditor.AssetDatabase.GUIDToAssetPath).Where(p => scopes.Any(s => p == s || (UnityEditor.AssetDatabase.IsValidFolder(s) && p.StartsWith(s + "/", System.StringComparison.Ordinal)))).Distinct().OrderBy(p => p, System.StringComparer.Ordinal).ToArray();
foreach (var path in prefabPaths) {
    try {
        foreach (var dependency in UnityEditor.AssetDatabase.GetDependencies(path, true)) addFile(dependency);
        var root = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>(path);
        if (root == null) { errors.Add("Could not load prefab: " + path); continue; }
        checkDirty(root);
        var systems = new System.Collections.Generic.List<object>();
        foreach (var ps in root.GetComponentsInChildren<UnityEngine.ParticleSystem>(true)) {
            checkDirty(ps); checkDirty(ps.gameObject);
            var names = new System.Collections.Generic.List<string>();
            bool active = true;
            for (var t = ps.transform; t != null; t = t.parent) active = active && t.gameObject.activeSelf;
            for (var t = ps.transform; t != null; t = t.parent) names.Insert(0, t.name + "[" + t.GetSiblingIndex() + "]");
            var renderer = ps.GetComponent<UnityEngine.ParticleSystemRenderer>();
            checkDirty(renderer);
            var mats = new System.Collections.Generic.List<string>();
            if (renderer != null) foreach (var mat in renderer.sharedMaterials) { var mp = mat == null ? null : UnityEditor.AssetDatabase.GetAssetPath(mat); mats.Add(mp); if (!string.IsNullOrEmpty(mp)) materialPaths.Add(mp); checkDirty(mat); }
            string trailMaterialPath = renderer == null || renderer.trailMaterial == null ? null : UnityEditor.AssetDatabase.GetAssetPath(renderer.trailMaterial);
            if (!string.IsNullOrEmpty(trailMaterialPath)) materialPaths.Add(trailMaterialPath);
            var streams = new System.Collections.Generic.List<UnityEngine.ParticleSystemVertexStream>();
            var trailStreams = new System.Collections.Generic.List<UnityEngine.ParticleSystemVertexStream>();
            if (renderer != null) { renderer.GetActiveVertexStreams(streams); renderer.GetActiveTrailVertexStreams(trailStreams); }
            var sheet = ps.textureSheetAnimation;
            var sprites = new System.Collections.Generic.List<object>();
            for (int i = 0; i < sheet.spriteCount; i++) sprites.Add(spriteRecord(sheet.GetSprite(i)));
            systems.Add(new { id = string.Join("/", names.ToArray()), active = active, activeSelf = ps.gameObject.activeSelf, rendererEnabled = renderer != null && renderer.enabled, uiReceiver = isUiReceiver(ps), renderMode = renderer == null ? null : renderer.renderMode.ToString(), materialPaths = mats, trailMaterialPath, trailsEnabled = ps.trails.enabled, vertexStreams = streams.Select(x => x.ToString()).ToArray(), trailVertexStreams = trailStreams.Select(x => x.ToString()).ToArray(), sortingLayerId = renderer == null ? (int?)null : renderer.sortingLayerID, sortingLayerName = renderer == null ? null : renderer.sortingLayerName, sortingOrder = renderer == null ? (int?)null : renderer.sortingOrder, sortMode = renderer == null ? null : renderer.sortMode.ToString(), sortingFudge = renderer == null ? (float?)null : renderer.sortingFudge, textureSheet = new { enabled = sheet.enabled, mode = sheet.mode.ToString(), timeMode = sheet.timeMode.ToString(), fps = sheet.fps, tilesX = sheet.numTilesX, tilesY = sheet.numTilesY, cycleCount = sheet.cycleCount, animation = sheet.animation.ToString(), rowMode = sheet.rowMode.ToString(), rowIndex = sheet.rowIndex, frameOverTime = curveRecord(sheet.frameOverTime), startFrame = curveRecord(sheet.startFrame), uvChannelMask = sheet.uvChannelMask.ToString(), sprites } });
        }
        prefabs.Add(new { path, systems });
    } catch (System.Exception ex) { errors.Add("Prefab " + path + ": " + ex); }
}
var materials = new System.Collections.Generic.List<object>();
foreach (var path in materialPaths) {
    try {
        var mat = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(path);
        if (mat == null) { errors.Add("Could not load material: " + path); continue; }
        checkDirty(mat); addFile(path);
        var props = new System.Collections.Generic.SortedDictionary<string, object>(System.StringComparer.Ordinal);
        var mt = new System.Collections.Generic.SortedSet<string>(System.StringComparer.Ordinal);
        if (mat.shader != null) for (int i = 0; i < UnityEditor.ShaderUtil.GetPropertyCount(mat.shader); i++) {
            var name = UnityEditor.ShaderUtil.GetPropertyName(mat.shader, i);
            var type = UnityEditor.ShaderUtil.GetPropertyType(mat.shader, i);
            if (type == UnityEditor.ShaderUtil.ShaderPropertyType.TexEnv) {
                var tex = mat.GetTexture(name); checkDirty(tex);
                var tp = tex == null ? null : UnityEditor.AssetDatabase.GetAssetPath(tex);
                if (!string.IsNullOrEmpty(tp)) { texturePaths.Add(tp); mt.Add(tp); }
                var scale = mat.GetTextureScale(name); var offset = mat.GetTextureOffset(name);
                string textureGuid = null; long textureFileId = 0;
                bool textureIdentified = tex != null && UnityEditor.AssetDatabase.TryGetGUIDAndLocalFileIdentifier(tex, out textureGuid, out textureFileId);
                props[name] = new { type = type.ToString(), path = tp, guid = textureIdentified ? textureGuid : null, fileId = textureIdentified ? (long?)textureFileId : null, fallbackName = textureIdentified || tex == null ? null : tex.name, fallbackType = textureIdentified || tex == null ? null : tex.GetType().FullName, scale = new[] { scale.x, scale.y }, offset = new[] { offset.x, offset.y } };
            } else if (type == UnityEditor.ShaderUtil.ShaderPropertyType.Color || type == UnityEditor.ShaderUtil.ShaderPropertyType.Vector) {
                var v = mat.GetVector(name); props[name] = new { type = type.ToString(), value = new[] { v.x, v.y, v.z, v.w } };
            } else if (type.ToString() == "Int") props[name] = new { type = type.ToString(), value = mat.GetInteger(name) };
            else props[name] = new { type = type.ToString(), value = mat.GetFloat(name) };
        }
        var passes = new System.Collections.Generic.List<object>();
        for (int i = 0; i < mat.passCount; i++) { var pn = mat.GetPassName(i); passes.Add(new { name = pn, enabled = mat.GetShaderPassEnabled(pn) }); }
        var keywords = mat.shaderKeywords.OrderBy(x => x, System.StringComparer.Ordinal).ToArray();
        // Conservative candidate signature: retain complete serialized material state,
        // including saved properties and override tags. Instance references can cause
        // false negatives between sessions; this is never an equivalence proof.
        var signature = new { shader = mat.shader == null ? null : UnityEditor.AssetDatabase.GetAssetPath(mat.shader), shaderName = mat.shader == null ? null : mat.shader.name, properties = props, keywords, renderQueue = mat.renderQueue, enableInstancing = mat.enableInstancing, doubleSidedGI = mat.doubleSidedGI, globalIlluminationFlags = mat.globalIlluminationFlags.ToString(), passes, serializedJSON = System.Text.RegularExpressions.Regex.Replace(UnityEditor.EditorJsonUtility.ToJson(mat, false), @"""m_Name""\s*:\s*""(?:\\.|[^""\\])*""", "\"m_Name\":\"\"") };
        materials.Add(new { path, shader = mat.shader == null ? null : mat.shader.name, renderQueue = mat.renderQueue, keywords, enableInstancing = mat.enableInstancing, passCount = mat.passCount, stateSignature = signature, texturePaths = mt.ToArray() });
    } catch (System.Exception ex) { errors.Add("Material " + path + ": " + ex); }
}
var atlases = new System.Collections.Generic.List<object>();
foreach (var path in UnityEditor.AssetDatabase.FindAssets("t:SpriteAtlas").Select(UnityEditor.AssetDatabase.GUIDToAssetPath).Distinct().OrderBy(p => p, System.StringComparer.Ordinal)) {
    try {
        var atlas = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.U2D.SpriteAtlas>(path);
        if (atlas == null) { errors.Add("SpriteAtlas unavailable (including possible V2 importer): " + path); addFile(path); continue; }
        checkDirty(atlas);
        foreach (var dependency in UnityEditor.AssetDatabase.GetDependencies(path, true)) addFile(dependency);
        var packing = UnityEditor.U2D.SpriteAtlasExtensions.GetPackingSettings(atlas);
        var packables = UnityEditor.U2D.SpriteAtlasExtensions.GetPackables(atlas);
        foreach (var obj in packables) { checkDirty(obj); var sprite = obj as UnityEngine.Sprite; if (sprite != null) spriteRecord(sprite); }
        atlases.Add(new { path, packables = packables.Select(o => o == null ? null : UnityEditor.AssetDatabase.GetAssetPath(o)).ToArray(), includeInBuild = UnityEditor.U2D.SpriteAtlasExtensions.IsIncludeInBuild(atlas), allowRotation = packing.enableRotation, tightPacking = packing.enableTightPacking, padding = packing.padding });
    } catch (System.Exception ex) { errors.Add("Atlas " + path + ": " + ex); }
}
var textures = new System.Collections.Generic.List<object>();
foreach (var path in texturePaths) {
    try {
        if (!(path.StartsWith("Assets/", System.StringComparison.Ordinal) || path.StartsWith("Packages/", System.StringComparison.Ordinal))) continue;
        addFile(path);
        var tex = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture>(path); checkDirty(tex);
        var importer = UnityEditor.AssetImporter.GetAtPath(path) as UnityEditor.TextureImporter; checkDirty(importer);
        if (importer == null) { errors.Add("No TextureImporter: " + path); continue; }
        foreach (var obj in UnityEditor.AssetDatabase.LoadAllAssetsAtPath(path)) if (obj is UnityEngine.Sprite) checkDirty(obj);
        var android = importer.GetPlatformTextureSettings("Android"); var iphone = importer.GetPlatformTextureSettings("iPhone");
        textures.Add(new { path, sRGB = importer.sRGBTexture, mipmap = importer.mipmapEnabled, filterMode = importer.filterMode.ToString(), wrapU = importer.wrapModeU.ToString(), wrapV = importer.wrapModeV.ToString(), textureType = importer.textureType.ToString(), width = tex == null ? (int?)null : tex.width, height = tex == null ? (int?)null : tex.height, alphaSource = importer.alphaSource.ToString(), alphaIsTransparency = importer.alphaIsTransparency, compression = importer.textureCompression.ToString(), maxTextureSize = importer.maxTextureSize, platforms = new { Android = new { overridden = android.overridden, maxTextureSize = android.maxTextureSize, format = android.format.ToString(), compressionQuality = android.compressionQuality }, iPhone = new { overridden = iphone.overridden, maxTextureSize = iphone.maxTextureSize, format = iphone.format.ToString(), compressionQuality = iphone.compressionQuality } }, importerSignature = safeDiskPath(path + ".meta") && System.IO.File.Exists(absolute(path + ".meta")) ? System.IO.File.ReadAllText(absolute(path + ".meta")) : null });
    } catch (System.Exception ex) { errors.Add("Texture " + path + ": " + ex); }
}
foreach (var p in new[] { "Packages/manifest.json", "Packages/packages-lock.json", "ProjectSettings/GraphicsSettings.asset", "ProjectSettings/QualitySettings.asset", "ProjectSettings/ProjectSettings.asset", "ProjectSettings/EditorSettings.asset", "ProjectSettings/ProjectVersion.txt" }) addFile(p);
foreach (var packagePath in packageRoots.Keys.ToArray()) addFile(packagePath + "/package.json");
var hashes = new System.Collections.Generic.SortedDictionary<string, string>(System.StringComparer.Ordinal);
foreach (var p in files) try { if (!safeDiskPath(p)) continue; using (var sha = System.Security.Cryptography.SHA256.Create()) using (var stream = System.IO.File.OpenRead(absolute(p))) hashes[p] = System.BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant(); } catch (System.Exception ex) { errors.Add("Hash " + p + ": " + ex.Message); }
var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
return new { schema = "t3-vfx-inventory/1", projectRoot, unityVersion = UnityEngine.Application.unityVersion, buildTarget = UnityEditor.EditorUserBuildSettings.activeBuildTarget.ToString(), pipeline = pipeline == null ? "Built-in" : pipeline.GetType().FullName + ":" + UnityEditor.AssetDatabase.GetAssetPath(pipeline), colorSpace = UnityEngine.QualitySettings.activeColorSpace.ToString(), scopes = scopes.ToArray(), prefabs, materials, textures, atlases, packageRoots, fileHashes = hashes, dirtyAssets = dirty.ToArray(), errors };
