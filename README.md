# Mural-VISTA

**How does a mural cell wrap around a blood vessel?** Mural-VISTA traces the cell’s centerlines, measures its 3D shape and branching pattern, and quantifies its position relative to a registered vessel surface.

[简体中文](READMEs/README.zh-Simp.md) · [繁體中文](READMEs/README.zh-Trad.md) · [日本語](READMEs/README.ja.md) · [Quick start](#quick-start) · [Analysis guide](docs/guide.md) · [Preprint](https://doi.org/10.64898/2026.08.27.747487)

![A pericyte rotates in three synchronized views showing its centerlines, segmented regions and position on a vessel.](assets/cell-vessel.gif)

The same pericyte rotates in all three views. The left shows selected endpoints and centerlines. The middle separates the **soma** (pink), **main axis** (orange) and **branches** (blue). The right adds the vessel surface (teal).

## Quick start

1. Download the [Windows x64 app (v2.1.0)](https://github.com/HedeleZeng/Mural-VISTA/releases/download/v2.1.0/Mural-VISTA_v2.1.0_Windows_x64.zip). Extract the entire ZIP and open `Mural-VISTA.exe` alongside its `_internal` folder.
2. Choose an input folder with a triangulated cell mesh (`*_fused_green.ply` or `*_fused_gre.ply`). Add a matching `*_fused_red.ply` for vessel measurements. Choose an output folder and click **Explore files**.
3. Select measurements and output formats. Click **Add selected**, then **Run analysis**. Mark endpoints and review the segmentation in the 3D windows.

[Example meshes](example_mesh) · [GUI guide](README_GUI.md) · [Python source](source_code&update_records/v2.1.0) · [Update records](source_code&update_records/records.md)

## What does 3D reveal?

![Three equal-length branches wrap around a cylinder in longitudinal, helical and circumferential directions.](assets/wrapping.gif)

**Equal lengths can span different distances.** On a model vessel, all three centerlines are 24 units long. When the branches run lengthwise, helically and around the circumference, their axial spans are **24.00**, **13.77** and **0.00** units, respectively.

![Two identical XY silhouettes rotate to reveal one connected junction and two branches at different depths.](assets/topology.gif)

**Do the branches meet?** Both synthetic structures have exactly the same binary XY projection. As they rotate, A reveals a junction and B reveals two paths at different depths.

## From 3D meshes to AI training data

![A biologist at a computer selects endpoints and reviews cell regions. Three example pairs show how a mesh and its segmentation form a dataset.](assets/training-dataset.png)

Biologists can annotate their own meshes **without writing code**. Pair each 3D cell surface with the reviewed regions exported by Mural-VISTA to build a training dataset. Converting the pairs to a particular model’s input format is a separate step.

Researcher illustration by [いらすとや](https://www.irasutoya.com/2020/11/blog-post_45.html).

---

[How to cite](docs/guide.md#citation) · [Zenodo](https://doi.org/10.5281/zenodo.22124716) · [License](LICENSE) · [Third-party notices](THIRD_PARTY_LICENSES.md)
