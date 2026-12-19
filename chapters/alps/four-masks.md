# 用 FSLeyes 分四次新建掩膜

每次新建一张空白掩膜，只画一个 ROI，画完马上保存。**四张图的背景都是 0，方块都是 1。** 看文件名区分左右和纤维束。四张图画完后，一次算出左侧、右侧和双侧 ALPS。

[下载四掩膜计算面板（ZIP）](../../docs/alps/ALPS_Calculator.zip) [已有四张掩膜，直接计算](#calculate) [只有一张图，回单掩膜教程](place.md)
{: .mask-links }

## 先认左右，记下四个文件名 {#names}

沿用[第 02 节](fit.md)同一次 DTIFIT 的结果。打开 FSLeyes，依次加载 `dti_FA.nii.gz` 和 `dti_V1.nii.gz`。选中 V1，类型设为 **3-direction vector image (RGB)**，点齿轮，把 **Modulate by** 设为 `dti_FA`。

在三视图中找到侧脑室体部，记住轴位图的 Z 层。先看 **L / R** 标记，再从脑室旁往外看。下图可切换底图和四个目标位置。方块的颜色只用于示意位置。

![先看 L 和 R。本例受试者左侧在画面右半。每侧从内往外找蓝色带和绿色带。](../../theme/alps/steps/base.png "方向底图")
![四块示意沿用第 04 节配图。这一页把四个位置分别保存，画笔的填充值始终为 1。](../../theme/alps/steps/four-areas.png "四个目标位置")

| 顺序 | 掩膜对应区域 | 轴位图上的位置 | 存到本例 work_fsl |
|---|---|---|---|
| 1 | 左投射 | L 侧，内侧蓝带 | `roi_L_proj.nii.gz` |
| 2 | 左联合 | L 侧，外侧绿带 | `roi_L_assoc.nii.gz` |
| 3 | 右投射 | R 侧，内侧蓝带 | `roi_R_proj.nii.gz` |
| 4 | 右联合 | R 侧，外侧绿带 | `roi_R_assoc.nii.gz` |

## 第一次，画左投射区 {#draw}

1. 在 **Overlay list** 选中三维的 **dti_FA** 作为模板，保持 V1 彩图可见。在三视图点 **Tools → Edit mode**。
2. 点左侧竖栏的**空白纸张**图标。把鼠标停在按钮上，提示应以 **Create an empty 3D mask** 开头。确认列表新增并选中了 `dti_FA_mask`。用列表左侧的 ▲ 把新图移到 V1 上方。
3. 在上方选择 **Draw** 和铅笔，点 **2D**，把 **Selection size** 设为 **3**、**Fill value** 设为 **1**。确认当前选中的是新掩膜后，在轴位图 L 侧蓝色带中央**单击一次**，不要拖动。确认整个 3×3 方块都在目标带内。
4. 选中刚画的掩膜，点它那一行的**磁盘**，或点 **Overlay → Save**，保存为 `roi_L_proj.nii.gz`。再点小眼睛隐藏这一层，看看方块下面的方向是否合适。

![左侧第二个纸张图标用于新建掩膜。顶栏蓝色铅笔和 2D 已选中，右侧两个数从上到下是 3 和 1。](../../theme/alps/steps/four-tools.png "新建和画笔")
![新建后高亮的是 dti_FA_mask。图中它还在 V1 下方，先点左上角 ▲ 上移一层。磁盘保存，眼睛切换显示。](../../theme/alps/steps/four-list.png "找图层和保存键")

> **落笔前看高亮行。** 如果高亮的是 FA、V1 或上一张 ROI，先停下。隐藏一层只是让它暂时不可见，仍需新建下一张。工具栏图标因版本而异，可对照 [FSLeyes 编辑说明](https://pages.fmrib.ox.ac.uk/fsl/fsleyes/fsleyes/userdoc/editing_images)。

## 再新建三次，每次只画一块 {#repeat}

保持编辑模式。在图层列表重新点 **dti_FA**，再点空白纸张。选中新掩膜、移到顶层、点一下、保存、隐藏。依次完成左联合、右投射、右联合。**第二次开始仍填 1**，每次都回到刚才记下的 Z 层。

![模拟图层列表。四行 roi_ 分别对应四张图，逐个开关眼睛时，每次只有一个方块出现或消失。](../../theme/alps/steps/four-filled.png "四张独立掩膜")

**只改右投射怎么办？** 刚点错时选中右投射掩膜，点撤销，再点正确位置。已经保存过时，可只重建这一张，另存为 `roi_R_proj_v2.nii.gz`，在计算面板的「右投射」行手动选新版。保留另外三张，重新检查、计算并另存 CSV。

## 用四掩膜面板计算 {#calculate}

1. 退出 **Tools → Edit mode**。解压[四掩膜计算面板](../../docs/alps/ALPS_Calculator.zip)，将两个 Python 文件留在一起。点 **File → Run script**，选择 **ALPS_Calculator.py**。窗口标题应显示「四掩膜」。
2. 选择同一病例、同一次拟合的 `dti_tensor.nii.gz`、FA、V1 和四张独立掩膜。缺图时点「浏览」。逐行核对文件名，尤其是改过位置的那一行。请确认六卷张量的图像轴对应左右、前后、上下，并核实头位。
3. 点 **检查输入**，再依次点四行的 **定位**。本课要求同一轴位层、每张一个完整的 3×3 方块、各 9 个体素、四区无重叠。体素数正确也要回看形状和位置。投射区看 Z 分量，联合区看 Y 分量，出现提示时按[第 06 节](qc.md)回查。
4. 点 **确认并计算**。核对左右指数与双侧均值，填脱敏编号，点 **导出 CSV**，保存为 `ALPS_four.csv`。面板读取当前图层，改过的掩膜要另行保存。最后保留四张掩膜和一份对应的表。

![模拟数据 Sim-01。四张掩膜各 9 个体素。左侧 1.6000，右侧 1.5000，双侧 1.5500，仅供核对操作。](../../theme/alps/steps/four-panel.png "检查与计算")

<details><summary>已经存好四张图，怎样从终端一次打开？</summary>

把解压出的 <code>ALPS_Calculator</code> 文件夹放在 <code>subjects</code> 旁边。在二者的上一级目录运行，先把 <code>Demo-A</code> 换成本例目录名。下面按表中四个文件名加载，若另存过新版，请一并修改相应文件名。

<pre><code class="language-bash">(
  cd subjects/Demo-A/work_fsl &amp;&amp;
  fsleyes --scene ortho --runscript ../../../ALPS_Calculator/ALPS_Calculator.py \
    dti_tensor.nii.gz -d dti_FA.nii.gz \
    dti_V1.nii.gz -ot rgbvector --modulateImage dti_FA.nii.gz \
    roi_L_proj.nii.gz -ot mask roi_L_assoc.nii.gz -ot mask \
    roi_R_proj.nii.gz -ot mask roi_R_assoc.nii.gz -ot mask
)</code></pre>
</details>

## 核对四个图层和三个指数 {#read-four}

先看表格中四个 `layer_` 区域字段，确认它们分别指向四个 ROI 图层。下面用八个扩散系数复算左右指数，再取两侧的算术平均。只有张量、四个 ROI 的体素位置和计算方式都相同时，才适合与单掩膜结果直接对照。网页只能检查表内信息，不能判断画在哪里或是否重叠。

<!-- four-reader -->
