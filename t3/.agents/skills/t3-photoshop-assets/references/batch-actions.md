# Photoshop Actions and Batch

1. Choose a repeatable edit such as resizing source copies. In `Window > Actions`, create an action, record the edit on a representative copy, and stop recording. Inspect the steps for recorded file paths, layer names, and interactive dialogs that may differ for other inputs.
2. When converting the output format through Batch, record `Save As` with the desired format and settings, then `Close`. Use `File > Automate > Batch`, select the action and source folder, and select a separate destination folder.
3. With a recorded `Save As` step, select `Override Action “Save As” Commands` so Batch uses its destination and naming while keeping the recorded format options. If the action contains a recorded `Open` step, check `Override Action “Open” Commands` so each chosen input is used.
4. Run a small set of copies first, including inputs with different sizes or alpha edges. Match the output count, names, dimensions, and format against the inputs. Reopen several outputs and check that their source files are intact before expanding the batch.

If every file appears to use the same source, inspect the recorded `Open` step. If outputs overwrite one another or land in the recorded folder, inspect the destination, naming, and `Save As` override. If Batch stops on a dialog, inspect that recorded step on a sample before suppressing prompts for the full set.

[Adobe record an action](https://helpx.adobe.com/photoshop/desktop/automate-tasks/create-record-actions/record-an-action.html) · [Adobe Batch](https://helpx.adobe.com/photoshop/desktop/automate-tasks/process-a-batch-of-files/batch-process-files.html) · [Adobe Batch settings](https://helpx.adobe.com/photoshop/desktop/automate-tasks/process-a-batch-of-files/batch-and-droplet-processing-options.html)
