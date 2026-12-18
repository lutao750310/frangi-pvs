"""Frangi 2.2 只读 T1 网格预检。FSLeyes → File → Run script，或用 FSL Python 后接 T1 文件名。"""
from pathlib import Path
import sys
import numpy as np
import nibabel as nib


def check_grid(path):
    path = Path(path)
    try:
        if not path.name.lower().endswith(('.nii', '.nii.gz')):
            return False, '请选三维 T1 的 NIfTI 文件（.nii 或 .nii.gz）。'
        img = nib.load(str(path))
        axes = img.affine[:3, :3]
        mm = np.linalg.norm(axes, axis=0)
        unit = img.header.get_xyzt_units()[0]
        line = ' × '.join(f'{d:.9g}' for d in mm) + ' ' + unit
        lines = [path.name, '网格间距　' + line]
        issues = []
        if len(img.shape) != 3:
            issues.append('需要单幅三维 T1，请检查所选序列和维度。')
        if unit != 'mm':
            issues.append('长度单位未标为 mm，请核对影像转换设置。')
        if not np.all(np.isfinite(mm)) or np.any(mm <= 0):
            issues.append('仿射矩阵无效，请核对原始序列及转换。')
        else:
            if not np.allclose(axes.T @ axes, np.diag(mm**2), atol=1e-4):
                issues.append('网格含剪切，请核对原始几何与转换。单纯旋转允许。')
            if unit == 'mm':
                for axis, d in zip('XYZ', mm):
                    if d < .24 or d >= 1.001:
                        issues.append(f'{axis} 轴超出 2.2 范围。每轴须 ≥ 0.24 且 < 1.001 mm。')
        if issues:
            lines.extend(['', *issues, '', '核对原始 T1 的像素和层间距。若确实超限，请换合适的序列。',
                          '不要为通过检查而改头文件或插值。'])
        else:
            lines += ['', '符合 2.2 的网格要求。若选的是原始 T1，可继续做预处理。',
                      '做完后仍须用 check_inputs.sh 检查六项输入并目视核对配准。']
        return not issues, '\n'.join(lines)
    except Exception as exc:
        return False, f'无法读取 {path.name}，请核对文件和转换。\n{exc}'


def show_grid_check(parent):
    import wx
    with wx.FileDialog(parent, '选择 T1 文件做只读网格预检',
                       wildcard='NIfTI (*.nii, *.nii.gz)|*.nii;*.nii.gz|所有文件|*',
                       style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST) as dialog:
        if dialog.ShowModal() != wx.ID_OK:
            return
        filename = dialog.GetPath()
    ok, message = check_grid(filename)
    wx.MessageBox(message, 'Frangi 2.2  ·  T1 网格' + ('通过' if ok else '未通过'),
                  wx.OK | (wx.ICON_INFORMATION if ok else wx.ICON_WARNING), parent=parent)


if 'frame' in globals():  # FSLeyes File > Run script
    show_grid_check(frame)
elif __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit('请在 FSLeyes 的 File → Run script 打开，或用 FSL Python 后接 T1 文件路径。')
    failed = False
    for filename in sys.argv[1:]:
        ok, message = check_grid(filename)
        print(('通过' if ok else '未通过'), message, '\n')
        failed |= not ok
    sys.exit(int(failed))
