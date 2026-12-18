# Mural-VISTA

**血管壁细胞如何环抱血管？** Mural-VISTA 提取细胞中心线，量化三维形态和分支拓扑。加入配准好的血管网格后，还可以测量细胞与血管的空间关系。

[English](../README.md) · [繁體中文](README.zh-Trad.md) · [日本語](README.ja.md) · [快速开始](#快速开始) · [分析指南](../docs/guide.zh-Simp.md) · [预印本](https://doi.org/10.64898/2026.08.27.747487)

![同一个周细胞的三个同步旋转视图，分别展示中心线、分区和血管表面。](../assets/cell-vessel.gif)

三个视图展示同一个周细胞。左图显示选点和中心线，中图用粉色、橙色和蓝色分别标出**胞体、主轴和分支**，右图显示细胞与青绿色血管表面的位置关系。

## 快速开始

1. 下载 [Windows 64 位程序（v2.1.0）](https://github.com/HedeleZeng/Mural-VISTA/releases/download/v2.1.0/Mural-VISTA_v2.1.0_Windows_x64.zip)，完整解压后运行 `Mural-VISTA.exe`。请保留同目录下的 `_internal` 文件夹。
2. 选择含细胞三角网格（`*_fused_green.ply` 或 `*_fused_gre.ply`）的输入文件夹。如需分析血管关系，加入同前缀的 `*_fused_red.ply`。选择输出文件夹，点击 **Explore files**。
3. 选择测量指标和导出格式，依次点击 **Add selected** 和 **Run analysis**。在三维窗口中标记端点，检查分割结果。

[示例网格](../example_mesh) · [图形界面指南](README_GUI.zh-Simp.md) · [Python 源码](../source_code&update_records/v2.1.0) · [更新记录](../source_code&update_records/records.md)

## 三维分析能看出什么？

![三条等长分支沿圆柱纵向、螺旋方向和周向延伸。](../assets/wrapping.gif)

**分支等长，沿血管延伸的距离却不同。** 在这个模拟圆柱上，三条分支的中心线长度都为 24 个单位。分别沿纵向、螺旋方向和周向排列时，轴向跨度为 **24.00、13.77 和 0.00** 个单位。

![两个结构的二维投影完全相同。旋转后可见一处真实连接和两条深度不同的分支。](../assets/topology.gif)

**相交的分支真的相连吗？** 这两个模拟结构的 XY 二值投影逐像素相同。旋转后能看到，A 的两条分支在交点处相连，B 的两条分支位于不同深度，彼此分离。

## 从三维网格到 AI 训练数据

![生物学家在电脑上选点并检查细胞分区。下方三组示例分别将原始网格与对应的分割结果配对。](../assets/training-dataset.png)

生物学家**无需编程经验**，就能用 Mural-VISTA 标注自己的细胞网格。核对分区后，将导出的分割结果与对应的三维网格配对，即可建立训练数据集。具体模型所需的格式转换可另行完成。

研究人员插图来自[いらすとや](https://www.irasutoya.com/2020/11/blog-post_45.html)。

---

[如何引用](../docs/guide.zh-Simp.md#引用) · [Zenodo](https://doi.org/10.5281/zenodo.22124716) · [许可证](../LICENSE) · [第三方声明](../THIRD_PARTY_LICENSES.md)
