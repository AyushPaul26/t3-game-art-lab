# Photoshop Generator and Export As

Use Generator when a PSD needs repeatable exports driven by layer names. Use Export As to choose output settings for the composition or selected layers or groups.

## Generator Image Assets

1. Save a local PSD and work in a folder where the generated files can be reviewed. Enable `File > Automate > Generator Plugins > Image Assets`. In Photoshop versions before 25.11, look under `File > Generate`. If the item is missing, check `Preferences > Plug-Ins > Enable Generator`.
2. Give the export layer or group a filename with an extension, for example `badge.png`. Check that Photoshop writes it to the generated assets subfolder next to the PSD. Make a small edit to the layer and confirm the output updates.
3. For several outputs from one layer, use the documented comma-separated syntax. For example, `badge.png, 200% badge@2x.png` generates two files at the specified sizes. Use distinct stems or directories when different items would resolve to the same output path.

[Adobe Generate Image Assets](https://helpx.adobe.com/photoshop/desktop/save-and-export/export-files-to-different-formats/generate-image-assets-from-layers.html) · [Adobe Generator menu changes](https://helpx.adobe.com/si/photoshop/using/generate-assets-layers.html)

## Export As

1. Use `File > Export > Export As` for the document. To export only specific layers or groups, select them in the Layers panel and choose `Export As` from the context menu.
2. For PNG, enable `Transparency` when the output needs alpha. Check the image size for resampling and the canvas size for padding or cropping. Confirm the output color space before saving.
3. Export to a separate folder and reopen a representative result. Check pixel dimensions, alpha at a translucent edge, and the alignment when the image is placed at its expected origin. If a glow or shadow is clipped, inspect the layer and canvas bounds in the export preview.

[Adobe fine-tune Export As](https://helpx.adobe.com/photoshop/desktop/save-and-export/export-files-to-different-formats/fine-tune-your-export-settings-using-the-export-as-option.html) · [Adobe export settings](https://helpx.adobe.com/photoshop/desktop/save-and-export/export-files-to-different-formats/export-settings-and-export-location-preferences.html)
