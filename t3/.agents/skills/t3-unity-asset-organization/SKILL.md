---
name: t3-unity-asset-organization
description: Name and organize Unity assets and move or rename them while preserving GUIDs and runtime references.
---

# Unity asset organization

1. Follow existing project naming and folder conventions. When defining a new layout, give assets stable names that express their purpose and group feature assets with their consumers. Use a clearly named shared folder for reused assets and keep vendor content in its package or designated vendor folder.
2. Identify import source, generated output, and runtime load paths. Special folders such as `Editor`, `Resources`, and `StreamingAssets` affect build or loading behavior. Check any Addressables entries, build scripts, and string-based references before moving files across those boundaries.
3. Move or rename from Unity's Project window or `AssetDatabase.MoveAsset`. If an external tool performs the move, keep each `.meta` file with its asset. Preserve the GUID and import settings. Handle case-only changes with an intermediate name on case-insensitive file systems and check the staged spelling.

## Checklist

- Compare the GUID and importer settings before and after the move. Include the asset and its `.meta` changes together.
- Inspect affected prefabs, scenes, sprite references, and animation bindings. Update string-based load keys where the consumer requires it.
- Open or build from a clean checkout to catch missing files, casing differences, and unresolved references.

See Unity's [asset metadata](https://docs.unity.com/en-us/engine/6000.0/manual/assets-and-media/import-assets/asset-metadata) and [MoveAsset API](https://docs.unity.com/en-us/engine/6000.0/script-reference/unityeditor/assetdatabase/moveasset).
