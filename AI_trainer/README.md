# Mural-VISTA AI Trainer

Train a segmentation model on your reviewed 3D meshes and use it on new PLY files. The model learns from surface geometry alone.

## Start on Windows

1. Install 64-bit Python 3.12 with the Python launcher and Tcl/Tk. [Download this repository](https://github.com/HedeleZeng/Mural-VISTA/archive/refs/heads/main.zip) and extract the ZIP.
2. Open the `AI_trainer` folder and double-click **Start_AI_Trainer.bat**. The first launch downloads the packages into a local environment. Keep the window open while setup runs.
3. The trainer displays the GPU it can use. It also runs on CPU.

AI Trainer is a separate application from the v2.1.0 analysis download.

## Train a model

Choose **Train model**, select your Mural-VISTA output folder, then choose where to save the results. Use only your own or trusted exports. Loading a pickle file can run code.

Each training example needs a clipped mesh and its reviewed segmentation. Keep the original export names, as in this example.

```text
dataset/
  sample01_fused_green_clipped.ply
  sample01/
    clipped_mesh.pkl
  sample02_fused_gre_clipped.ply
  sample02/
    clipped_mesh.pkl
  ...
```

Use one mesh per sample and consistent physical units. For independent samples, the trainer makes a repeatable split of about 70% training, 15% validation and 15% testing. It needs at least three independent samples and all three regions in the training set.

If several meshes share a source, put the pairs into **train**, **validation** and **test** subfolders yourself. Keep related meshes in the same set. An existing `manifest.csv` in the selected folder takes priority. It needs `mesh` and `split` columns and can include a `group` column. Each group must belong to one split.

## Segment new meshes

1. Choose **Segment meshes** and select the saved `model.pt`.
2. Select one or more unlabelled PLY meshes and choose an output folder.
3. Choose **View result** to open a VTP file. Rotate the mesh and check the regions before using them for measurements.

Each run creates a new folder. VTP files retain the full mesh and store the prediction in `AI_label` (0 = soma, 1 = main axis, 2 = branches) and the display colors in `AI_RGB`.

## How the model is evaluated

The trainer uses three [DiffusionNet](https://github.com/nmwsharp/diffusion-net) blocks on a simplified surface. It saves the checkpoint with the highest validation Dice and stops after 12 epochs without improvement or 60 epochs in total. Only then does it evaluate the held-out meshes at full resolution.

Dice measures overlap with the reviewed regions. The score weights vertices by surface area and excludes unlabelled or conflicting vertices. The trainer averages the region scores within each mesh, then averages across meshes.

`training.json` records the device, training and validation time, and selected epoch. `history.csv` tracks training progress, `split.csv` records local paths and `test.csv` gives the score for each test prediction. Keep these files local when they contain identifying information.

The spectral blocks use the [DiffusionNet MIT license](LICENSE-DiffusionNet.txt).
