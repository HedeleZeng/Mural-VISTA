# Mural-VISTA

**血管壁細胞如何環抱血管？** Mural-VISTA 擷取細胞中心線，量化三維形態與分支拓撲。加入已對位的血管網格後，還能測量細胞與血管的空間關係。

[English](../README.md) · [简体中文](README.zh-Simp.md) · [日本語](README.ja.md) · [快速開始](#快速開始) · [AI Trainer](../AI_trainer) · [分析指南](../docs/guide.zh-Trad.md) · [預印本](https://doi.org/10.64898/2026.08.27.747487)

![同一個周細胞的三個同步旋轉視圖，分別呈現中心線、分區與血管表面。](../assets/cell-vessel.gif)

三個視圖呈現同一個周細胞。左圖顯示選取的端點與中心線，中圖以粉紅色、橘色與藍色分別標示**胞體、主軸與分支**，右圖顯示細胞與藍綠色血管表面的相對位置。

## 快速開始

1. 下載 [Windows 64 位元程式（v2.1.0）](https://github.com/HedeleZeng/Mural-VISTA/releases/download/v2.1.0/Mural-VISTA_v2.1.0_Windows_x64.zip)，完整解壓縮後執行 `Mural-VISTA.exe`。請保留同一目錄下的 `_internal` 資料夾。
2. 選擇含細胞三角網格（`*_fused_green.ply` 或 `*_fused_gre.ply`）的輸入資料夾。如需分析血管關係，加入相同檔名前綴的 `*_fused_red.ply`。選擇輸出資料夾，按一下 **Explore files**。
3. 選擇測量指標與匯出格式，依序按下 **Add selected** 和 **Run analysis**。在三維視窗中標記端點，檢查分割結果。

[範例網格](../example_mesh) · [圖形介面指南](README_GUI.zh-Trad.md) · [Python 原始碼](../source_code&update_records/v2.1.0) · [更新紀錄](../source_code&update_records/records.md)

## 三維分析能看出什麼？

![三條等長的分支沿圓柱縱向、螺旋方向與圓周方向延伸。](../assets/wrapping.gif)

**分支等長，沿血管延伸的距離卻不同。** 在這個模擬圓柱上，三條分支的中心線長度皆為 24 個單位。分別沿縱向、螺旋方向與圓周方向排列時，軸向跨度為 **24.00、13.77 和 0.00** 個單位。

![兩個結構的二維投影完全相同。旋轉後可見一處實際連接與兩條深度不同的分支。](../assets/topology.gif)

**交叉的分支真的相連嗎？** 這兩個模擬結構的 XY 二值投影在每個像素上都相同。旋轉後可見，A 的兩條分支在交點處相連，B 的兩條分支位於不同深度，彼此分離。

## 不用寫程式，也能訓練三維分割模型

生物學家在 Mural-VISTA 中核對網格分區後，開啟 [AI Trainer](../AI_trainer)，按一下 **Train model** 並選取標註資料夾，即可訓練自己的模型。按一下 **Segment meshes**，就能讓模型自動分割新網格。

![生物學家在電腦上選取端點，檢查細胞分區。下方三組範例分別將原始網格與對應的分割結果配對。](../assets/training-dataset.png)

研究人員插圖來自[いらすとや](https://www.irasutoya.com/2020/11/blog-post_45.html)。

![三組測試範例。每列由左至右依序是同一視角下的輸入網格、AI 自動分割與人工核對的標註。](../assets/ai-segmentation.png)

本次使用 **263 個網格訓練、61 個驗證、77 個測試**。上圖為三組精選測試結果。全部 77 個測試網格的面積加權 Dice 平均值為 **0.643**。

**純網格 DiffusionNet** 在一張 NVIDIA RTX A5000 Laptop GPU（16 GB）上訓練了 **1 分 34 秒**。計時包含 49 輪訓練與驗證，不含網格前處理與測試。

---

[引用方式](../docs/guide.zh-Trad.md#引用) · [Zenodo](https://doi.org/10.5281/zenodo.22124716) · [授權條款](../LICENSE) · [第三方聲明](../THIRD_PARTY_LICENSES.md)
