# Mural-VISTA
**Mural cell-Vessel Interaction and Single-cell Topo-morphology Analysis**
A tool for mural cell-vessel interaction assessment and multiscale single-cell topo-morphological analysis

# v1.0.0 (260726) 

First release for the preprint

# v2.0.0 (261006) 

1. Refined the cell body extraction process to prevent underestimation caused by failed mesh hole filling in isolated components.
2. Added the "Branch tree max length (rooted)" parameter to calculate the maximum root-to-tip path length of the secondary-process tree.
3. Introduced a napari viewer in the GUI version for structural reference.
4. Optimized the GUI processing logic to reduce freezing and unexpected crashes.
   
# v2.1.0 (261023) 

1. Slightly adjusted core analysis code structure and GUI.
2. Changed the file name style for smoother PyInstaller packaging.
3. Solved a skimage cache check issue in last packaged version. 

# v.2.1.1 (261218)

Added visual demonstrations to the GitHub README in English, Simplified Chinese, Traditional Chinese and Japanese.

## AI Trainer (261220)

Added [AI Trainer](../AI_trainer), a separate desktop tool for training a mesh segmentation model and applying it to new meshes. The READMEs now compare three test predictions with reviewed annotations.
