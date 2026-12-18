"""Public ALPS exercises. Never read participant data or local CSV files."""
import base64
import csv
import io

CHAPTERS = [
    ('index', '使用指南', '手册概览'),
    ('prep', '影像预处理', '01　准备与 BET'),
    ('fit', '影像预处理', '02　Eddy 与 DTIFIT'),
    ('orient', '单掩膜实操', '03　打开面板与选层'),
    ('place', '单掩膜实操', '04　放置四个 ROI'),
    ('move', '单掩膜实操', '05　改错与撤销'),
    ('qc', '单掩膜实操', '06　方向复核'),
    ('outputs', '结果与排错', '07　保存与读表'),
    ('help', '结果与排错', '08　现场排错'),
]

SHIFT = """<details id="shiftSummary"><summary>查看两次实测结果</summary>
<table>
<tr><th>右投射 X</th><th>平均 FA</th><th>平均绝对 Vz</th><th>右侧 ALPS</th><th>双侧均值</th></tr>
<tr data-x="97"><td>97</td><td>0.414</td><td>0.719</td><td>1.2373</td><td>1.4697</td></tr>
<tr data-x="98"><td>98</td><td>0.441</td><td>0.792</td><td>1.3171</td><td>1.5096</td></tr>
</table>右投射中心从 97 移到 98 后，右侧指数增加约 6.45%，左侧仍为 1.7021。高亮行对应上面所选的位置。</details>"""

QUIZ = """<section id="try" class="practice">
<p><strong>如果只能先回看一例，你选哪例？</strong></p>
<div class="page-tools">
<button value="Demo-A" aria-pressed="false">Demo-A</button>
<button value="Demo-B" aria-pressed="false">Demo-B</button>
</div><output aria-live="polite"></output></section>"""


def simulated_csv():
    """Invented coordinates and coefficients, following the panel's CSV schema."""
    keys = ['L_proj', 'L_assoc', 'R_proj', 'R_assoc']
    row = {'subject_id': 'Sim-01', 'layer_tensor': 'dti_tensor',
           'layer_FA': 'dti_FA', 'layer_V1': 'dti_V1'}
    for i, key in enumerate(keys, 1):
        row['layer_' + key] = f'roi_ALPS#{i}'
    for i, (key, x) in enumerate(zip(keys, [72, 80, 48, 40])):
        row['vox_' + key] = 9
        for axis, n in zip('xyz', [x, 60, 24]):
            row[key + '_' + axis] = n
        row['FA_' + key] = 0.5
        for axis, val in zip('xyz', [0, 1, 0] if i % 2 else [0, 0, 1]):
            row['mean_abs_V' + axis + '_' + key] = val
    row['diffusivity_unit'] = 'mm^2/s'
    for side, coeffs in [('L', (650, 750, 480, 395)), ('R', (630, 720, 520, 380))]:
        for name, coeff in zip(['Dxx_proj', 'Dxx_assoc', 'Dyy_proj', 'Dzz_assoc'], coeffs):
            row[side + '_' + name] = coeff / 1_000_000
    row.update(ALPS_L=1.6, ALPS_R=1.5, ALPS_bilateral=1.55, qc_notes='')
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=row)
    writer.writeheader()
    writer.writerow(row)
    return out.getvalue()


def insert_exercises(content):
    content = content.replace('<!-- shift -->', SHIFT).replace('<!-- quiz -->', QUIZ)
    if '<!-- reader -->' in content:
        raw = simulated_csv().replace('\r\n', '\n')
        encoded = base64.b64encode(raw.encode('utf-8-sig')).decode('ascii')
        reader = f"""<p><a download="ALPS_simulated.csv" href="data:text/csv;charset=utf-8;base64,{encoded}">下载模拟练习表 Sim-01（CSV）</a></p>
<section class="practice" id="reader">
<p><strong>复算一份单掩膜 CSV</strong>　请选模拟表或已脱敏的单病例导出表。只在本页读取，不上传。核对数字后仍需回看 ROI。</p>
<div class="page-tools">
<label class="filepick">选择本机 CSV<input aria-label="选择本机 CSV" type="file" accept=".csv,text/csv"></label>
<button id="reset">清除并恢复模拟表</button>
</div><div class="resultTable"></div><output aria-live="polite"></output>
</section><script type="text/plain" id="rawCSV">{raw.strip()}</script>"""
        content = content.replace('<!-- reader -->', reader)
    return content


def colour_labels(document):
    cells = document.select('tbody td:first-child')
    if [td.get_text(strip=True) for td in cells] != ['1', '2', '3', '4']:
        raise ValueError('Expected four ordered ALPS labels')
    for cell, colour in zip(cells, ['#ffb735', '#fb6082', '#34d7f0', '#ae8cff']):
        badge = document.new_tag('span', attrs={'class': 'badge', 'style': 'background:' + colour})
        cell.string.wrap(badge)
