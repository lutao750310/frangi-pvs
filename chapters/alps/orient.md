# 打开面板，先找侧脑室体部

先看清楚哪一侧、哪一层、哪一束，再放第一个点。保持 FSLeyes 的**普通浏览模式**，不要打开画笔。

在开始前先[下载单掩膜面板](../../docs/alps/ALPS_SingleMask.zip)，解压后保持 `alps.py` 和主脚本在同一目录。本面板按 X 左右、Y 前后、Z 上下的图像轴顺序检查，请核实影像方向和头位。

## 两种打开方式，选一种

**已经开着 FSLeyes**　点 **File → Add from file** 加载同一病例的 `dti_FA.nii.gz` 和 `dti_V1.nii.gz`。选中 V1，图层类型设为 **3-direction vector image (RGB)**，Modulate by 选择 `dti_FA`。再点 **File → Run script**，打开 `ALPS_SingleMask/ALPS_SingleMask.py`。在面板第一行点「浏览」选 `dti_tensor.nii.gz`。

![用 Add from file 打开图像，用靠下的 Run script 运行 ALPS_SingleMask.py。不要选 Load plugin。](../../theme/alps/steps/file-menu.png "File 菜单")

**从终端启动**　回到培训根目录，在能看到 `subjects` 的位置另开终端。下面这条命令会加载同一次拟合的三个图层，并自动寻找已有的 `roi_ALPS.nii.gz`。

```bash
bash ALPS_SingleMask/launch.sh subjects/Demo-A/work_fsl
```

![前三行依次是 dti_tensor、dti_FA 和 dti_V1。首次练习时「四区掩膜」可以为空。若已有掩膜，直接选中它。](../../theme/alps/steps/inputs.png "核对输入")

> 面板允许 FA 和 V1 留空，但本课请两张都加载。没有 V1 就无法提示主方向异常。若图层同名，逐项用「浏览」核对路径，尤其注意病例与处理批次。

## 从三视图找到轴位层面

1. 在矢状面和冠状面确认侧脑室体部，再到轴位看两侧白质。靠上下邻层核对结构连续性。
2. 选中 `dti_V1`，用图层列表的小眼睛在 FA 和方向图之间切换。需要时暂时隐藏张量灰度层，以免挡住底图。
3. 本例 **Voxel location** 第三格是 32。学员可以用它回到示范层。换病例重新选层，不要套用坐标。

![右侧为轴位图。先认画面边缘的 R 和 L，再看右下的 Voxel location。左边的 Coordinates 是另一套坐标。](../../theme/alps/steps/ortho.png "三视图")
![FA 灰度图有助于观察脑室边缘。避开脑脊液和紧贴边缘的混杂区域。](../../theme/alps/steps/fa.png "同层 FA")
![顶栏的 Modulate by 为 dti_FA。红、绿、蓝分别表示左右、前后、上下方向占主导。](../../theme/alps/steps/v1.png "同层 V1")

## 从内向外认两条纤维束

先找两侧脑室外侧的白质。**投射区**比较靠内，找以上下方向为主的蓝色带。再向外找以前后方向为主的绿色带，作为**联合区**。避免跨越蓝绿交界、明显混色或异常低信号位置。

![图上 R 在画面左侧，表示受试者右侧。试着从中线向外各找一蓝一绿。](../../theme/alps/steps/base.png "先看底图")
![画面左半的青色小块是右投射，紫色是右联合。小方块颜色由标签决定，与底图方向色分开读。](../../theme/alps/steps/four-areas.png "再看示例")

选层和头位会影响结果。关于区域位置、方向定义和重复性，参阅 [Taoka 等的 CHAMONIX 研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC8803717/)。
