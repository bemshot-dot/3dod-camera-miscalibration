# -*- coding: utf-8 -*-
"""Dựng báo cáo dự án (kiểu báo cáo học thuật, A4) và in ra PDF bằng Edge.

    python tao_bao_cao.py

Nội dung chữ nằm trong noi_dung.html; file này chèn công thức, bảng, hình, đánh số theo chương, rồi in hai lượt:
lượt 1 để dò số trang của từng đề mục, lượt 2 điền số trang vào mục lục. Cuối cùng đóng số trang bằng PyMuPDF
và ghi ra ../BAO_CAO_DU_AN.pdf. Cần: Microsoft Edge, PyMuPDF (fitz).

Số liệu lấy từ các file kết quả của dự án:
  thử nghiệm dự án lớn/KET_QUA_VAL.md, KET_QUA_SO_BO.md, TAI_LIEU_LIEN_QUAN.md
  thử nghiệm dự án lớn/val_day_du/sua_calib/{KET_QUA_SUA_CALIB.md, so_voi_goc.md, uoc_luong_canh.json}
  thử nghiệm dự án lớn/val_day_du/ket_qua_vast/goi/ket_qua_giam_sat_val/{tom_tat.md, ket_qua_theo_canh.csv}
  huan_luyen_3dod/{KET_QUA_TUAN2.md, KET_QUA_CHAY_THU.md}
"""
import csv
import json
import math
import re
import statistics as st
import subprocess
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
GOC = HERE.parent
VAL = GOC / 'thử nghiệm dự án lớn' / 'val_day_du'
HTML_OUT = HERE / 'bao_cao.html'
TMP = HERE / '_tam'
TMP.mkdir(exist_ok=True)
PDF_OUT = GOC / 'BAO_CAO_DU_AN.pdf'
EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'

INK, GRID, MUTE = '#111111', '#D9D9D9', '#6B6B6B'
ACC, BAD, LIGHTBAR = '#1F4E9A', '#B5531B', '#A9B4C6'
FONT = "Times New Roman, Times, serif"


def vn(x, d=2):
    s = f'{x:,.{d}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.').replace('-', '−')


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


# =============================================================== số liệu
KB = [  # mã, mô tả, mAP, NDS, mATE, mAOE
    ('goc', 'Không lệch', 44.97, 54.63, 0.619, 0.420),
    ('mot_cam_2', '1 camera 2°, từ khung 20', 44.23, 54.04, 0.639, 0.421),
    ('dot_ngot_1', '6 camera 1°, từ khung 20', 43.71, 53.64, 0.653, 0.421),
    ('mot_cam_5', '1 camera 5°, từ khung 20', 41.98, 52.43, 0.666, 0.438),
    ('dot_ngot_2', '6 camera 2°, từ khung 20', 40.83, 51.27, 0.728, 0.433),
    ('tam_thoi_5', '6 camera 5°, chỉ khung 15–19', 40.45, 51.25, 0.697, 0.432),
    ('co_san_2', '6 camera 2°, từ đầu cảnh', 37.14, 48.33, 0.850, 0.425),
    ('dot_ngot_5', '6 camera 5°, từ khung 20', 31.09, 44.89, 0.868, 0.432),
    ('co_san_5', '6 camera 5°, từ đầu cảnh', 22.43, 38.65, 1.216, 0.474),
]
LOP = ['car', 'truck', 'bus', 'trailer', 'constr.', 'ped.', 'moto', 'bicycle', 'cone', 'barrier']
TAM_LOP = [50, 50, 50, 50, 50, 40, 40, 40, 30, 30]  # bán kính đánh giá của nuScenes (m)
AP = {
    'goc': [63.2, 41.9, 43.3, 20.1, 12.9, 50.7, 44.8, 46.1, 65.0, 61.8],
    'mot_cam_2': [61.6, 41.1, 42.7, 19.8, 12.9, 49.9, 44.0, 45.3, 63.9, 61.1],
    'dot_ngot_1': [60.6, 40.5, 41.4, 19.3, 12.6, 49.4, 44.0, 44.4, 64.3, 60.7],
    'mot_cam_5': [57.8, 38.4, 39.1, 19.0, 12.1, 47.8, 41.1, 43.0, 62.9, 58.5],
    'dot_ngot_2': [54.6, 36.9, 38.3, 19.3, 12.6, 46.6, 41.0, 40.4, 61.2, 57.3],
    'tam_thoi_5': [55.0, 36.9, 39.1, 18.0, 12.2, 46.4, 39.7, 39.8, 60.5, 56.9],
    'co_san_2': [47.8, 32.7, 34.6, 17.7, 11.7, 42.7, 36.9, 36.7, 58.1, 52.5],
    'dot_ngot_5': [39.6, 26.0, 27.7, 14.3, 9.4, 37.8, 30.5, 29.4, 50.9, 45.4],
    'co_san_5': [26.0, 17.1, 20.3, 8.6, 6.9, 27.5, 22.3, 22.4, 39.1, 34.1],
}
KHUNG = list(range(10, 36))
TAM_THOI = [0, 0, 0, 0, 0, .77, 1.21, 1.38, 1.56, 1.60, .83, .56, .45, .36, .30, .22, .20, .15, .13, .12, .10, .08, .07, .07, .06, .06]
DOT_NGOT = [0] * 10 + [.77, 1.22, 1.41, 1.50, 1.57, 1.59, 1.64, 1.65, 1.69, 1.72, 1.74, 1.77, 1.74, 1.78, 1.80, 1.76]
GIAM_SAT = [  # kịch bản, phát hiện /100, trễ trung vị (khung), đúng dấu, có dấu, đúng camera
    ('co_san_5', 38, 20, 35, 36, '–'), ('dot_ngot_5', 29, 11, 28, 28, '–'), ('co_san_2', 29, 23, 29, 29, '–'),
    ('dot_ngot_2', 18, 9, 17, 18, '–'), ('dot_ngot_1', 11, 9, 10, 11, '–'), ('tam_thoi_5', 10, 10, 10, 10, '–'),
    ('mot_cam_5', 8, 13, 7, 8, '6/8'), ('mot_cam_2', 5, 12, 4, 5, '3/5'),
]
DANH_DOI = [  # f, báo nhầm /100, báo nhầm/giờ, báo trước khi lệch, phát hiện /800, trễ
    (0.5, 26, 46.7, 60, 263, 11), (0.6, 22, 39.5, 53, 231, 11), (0.7, 13, 23.3, 28, 216, 10),
    (0.8, 7, 12.6, 15, 181, 10), (0.9, 5, 9.0, 5, 170, 11), (1.0, 1, 1.8, 0, 148, 12),
    (1.2, 1, 1.8, 0, 113, 14), (1.5, 1, 1.8, 0, 69, 14), (2.0, 1, 1.8, 0, 35, 18)]
NAM_MO_HINH = [  # khảo sát ban đầu trên nuScenes-mini, yaw 5°: % chỉ số giữ được
    ('BEVFusion (camera + LiDAR)', 90.5, 'mAP'), ('BEVDepth', 61.9, 'mAP'), ('BEVFusion (chỉ camera)', 58.4, 'mAP'),
    ('StreamPETR', 54.8, 'mAP'), ('Simple-BEV', 49.9, 'IoU lớp xe')]

# ---- số liệu theo cảnh (đọc trực tiếp từ kết quả)
TRE = defaultdict(list)
for r in csv.DictReader(open(VAL / 'ket_qua_vast/goi/ket_qua_giam_sat_val/ket_qua_theo_canh.csv', encoding='utf-8-sig')):
    if r['tre_khung'] and r['tag'] != 'goc':
        TRE[r['tag']].append(int(float(r['tre_khung'])))
UOC = {}
_rows = json.load(open(VAL / 'sua_calib/uoc_luong_canh.json', encoding='utf-8'))['rows']
for _t in ('goc', 'co_san_2', 'co_san_5', 'mot_cam_5'):
    _xs = [r for r in _rows if r['tag'] == _t and r['theta_tv'] is not None]
    _sg = lambda r: 1 if r['goc_that'] >= 0 else -1
    _v = [r['theta_tv'] * _sg(r) for r in _xs]
    # mad_tv đã là sai số chuẩn 1,4826·MAD/√n của trung vị; sửa khi |θ̂| > 3·SE
    _fx = [r['theta_tv'] * _sg(r) for r in _xs if r['mad_tv'] and abs(r['theta_tv']) > 3 * r['mad_tv']]
    _q = st.quantiles(_v, n=4)
    UOC[_t] = dict(v=_v, n=len(_v), med=st.median(_v), q1=_q[0], q3=_q[2], dung=sum(x > 0 for x in _v),
                   sua=len(_fx), dung_sua=sum(x > 0 for x in _fx))


# =============================================================== biểu đồ SVG (phong cách học thuật)
def svg(w, h, body, label):
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" role="img" aria-label="{esc(label)}" '
            f'xmlns="http://www.w3.org/2000/svg" font-family="{FONT}">{body}</svg>')


def truc(L, T, pw, ph, xs, ys, X, Y, xlab, ylab, fx=str, fy=str):
    b = ''
    for v in ys:
        b += f'<line x1="{L}" x2="{L + pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{GRID}" stroke-width="0.8"/>'
        b += f'<text x="{L - 6}" y="{Y(v) + 4:.1f}" font-size="11" fill="{INK}" text-anchor="end">{fy(v)}</text>'
    for v in xs:
        b += f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T + ph}" y2="{T + ph + 4}" stroke="{INK}"/>'
        b += f'<text x="{X(v):.1f}" y="{T + ph + 17}" font-size="11" fill="{INK}" text-anchor="middle">{fx(v)}</text>'
    b += f'<line x1="{L}" x2="{L + pw}" y1="{T + ph}" y2="{T + ph}" stroke="{INK}" stroke-width="1"/>'
    b += f'<line x1="{L}" x2="{L}" y1="{T}" y2="{T + ph}" stroke="{INK}" stroke-width="1"/>'
    b += f'<text x="{L + pw / 2}" y="{T + ph + 36}" font-size="12" fill="{INK}" text-anchor="middle">{esc(xlab)}</text>'
    b += (f'<text x="14" y="{T + ph / 2}" font-size="12" fill="{INK}" text-anchor="middle" '
          f'transform="rotate(-90 14 {T + ph / 2})">{esc(ylab)}</text>')
    return b


def hbar(rows, vmax, ticks, W=600, L=230, R=90, rh=26, fmt=lambda v: vn(v), unit='', label='biểu đồ cột'):
    top = 6
    bw = W - L - R
    H = top + rh * len(rows) + 30
    b = ''
    for v in ticks:
        x = L + bw * v / vmax
        b += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top}" y2="{top + rh * len(rows)}" stroke="{GRID}" stroke-width="0.8"/>'
        b += f'<text x="{x:.1f}" y="{H - 8}" font-size="11" fill="{INK}" text-anchor="middle">{vn(v, 1) if v % 1 else v}{unit}</text>'
    for i, (t, v, col) in enumerate(rows):
        y = top + i * rh
        w = bw * v / vmax
        b += f'<text x="{L - 8}" y="{y + 17}" font-size="12" text-anchor="end" fill="{INK}">{esc(t)}</text>'
        b += f'<rect x="{L}" y="{y + 5}" width="{w:.1f}" height="{rh - 10}" fill="{col}"/>'
        b += f'<text x="{L + w + 6:.1f}" y="{y + 17}" font-size="12" fill="{INK}">{fmt(v)}</text>'
    b += f'<line x1="{L}" x2="{L}" y1="{top}" y2="{top + rh * len(rows)}" stroke="{INK}"/>'
    return svg(W, H, b, label)


def fig_nam_mo_hinh():
    rows = [(f'{t} ({m})', v, ACC if 'LiDAR' in t else LIGHTBAR) for t, v, m in NAM_MO_HINH]
    return hbar(rows, 100, [0, 20, 40, 60, 80, 100], L=240, fmt=lambda v: vn(v, 1) + '%', unit='%')


def fig_map():
    rows = [(mo_ta, m, BAD if k == 'co_san_5' else (INK if k == 'goc' else LIGHTBAR)) for k, mo_ta, m, *_ in KB]
    return hbar(rows, 50, [0, 10, 20, 30, 40, 50], L=200, R=100, fmt=lambda v: f'{vn(v)} ({round(100 * v / 44.97)}%)')


def fig_doi_khoang_cach():
    W, H, L, R, T, B = 600, 260, 52, 120, 10, 44
    pw, ph = W - L - R, H - T - B
    X = lambda x: L + pw * x / 50
    Y = lambda y: T + ph * (1 - y / 4.5)
    b = truc(L, T, pw, ph, [0, 10, 20, 30, 40, 50], [0, 1, 2, 3, 4], X, Y,
             'Khoảng cách từ xe tới vật r (m)', 'Độ dời vị trí (m)')
    for d in (0.5, 1, 2, 4):
        b += f'<line x1="{L}" x2="{L + pw}" y1="{Y(d):.1f}" y2="{Y(d):.1f}" stroke="{MUTE}" stroke-dasharray="5 4" stroke-width="0.9"/>'
        b += f'<text x="{L + pw + 6}" y="{Y(d) + 4:.1f}" font-size="11" fill="{MUTE}">ngưỡng d = {vn(d, 1) if d % 1 else int(d)} m</text>'
    for th, col in ((1, LIGHTBAR), (2, MUTE), (5, ACC)):
        t = math.radians(th)
        pts = ' '.join(f'{X(r):.1f},{Y(min(4.5, 2 * r * math.sin(t / 2))):.1f}' for r in range(0, 51))
        b += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>'
        r_end = 50 if 2 * 50 * math.sin(t / 2) <= 4.5 else 4.5 / (2 * math.sin(t / 2))
        b += f'<text x="{X(r_end) - 4:.1f}" y="{Y(2 * r_end * math.sin(t / 2)) - 7:.1f}" font-size="12" fill="{col}" text-anchor="end">θ = {th}°</text>'
    return svg(W, H, b, 'Độ dời vị trí theo khoảng cách với các góc lệch')


def fig_hinh_hoc():
    W, H = 600, 215
    cx, cy, rr = 60, 192, 290
    a0, th = math.radians(16), math.radians(13)
    P = lambda ang, rad: (cx + rad * math.cos(ang), cy - rad * math.sin(ang))
    px, py = P(a0, rr); qx, qy = P(a0 + th, rr)
    b = f'<rect x="{cx - 15}" y="{cy - 8}" width="30" height="16" fill="none" stroke="{INK}" stroke-width="1.4"/>'
    b += f'<text x="{cx}" y="{cy + 22}" font-size="12" fill="{INK}" text-anchor="middle">xe (gốc toạ độ)</text>'
    b += f'<line x1="{cx}" y1="{cy}" x2="{px:.1f}" y2="{py:.1f}" stroke="{INK}" stroke-width="0.9"/>'
    b += f'<line x1="{cx}" y1="{cy}" x2="{qx:.1f}" y2="{qy:.1f}" stroke="{INK}" stroke-dasharray="5 4" stroke-width="0.9"/>'
    s0, s1 = P(a0, 80), P(a0 + th, 80)
    b += f'<path d="M{s0[0]:.1f} {s0[1]:.1f} A80 80 0 0 0 {s1[0]:.1f} {s1[1]:.1f}" fill="none" stroke="{INK}"/>'
    m = P(a0 + th / 2, 94)
    b += f'<text x="{m[0]:.1f}" y="{m[1] + 5:.1f}" font-size="15" font-style="italic" fill="{INK}">θ</text>'
    b += f'<path d="M{px:.1f} {py:.1f} A{rr} {rr} 0 0 0 {qx:.1f} {qy:.1f}" fill="none" stroke="{ACC}" stroke-width="2.2"/>'
    b += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="{INK}"/>'
    b += f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="6" fill="#fff" stroke="{INK}" stroke-width="1.6"/>'
    b += f'<text x="{px + 12:.1f}" y="{py + 5:.1f}" font-size="12.5" fill="{INK}"><tspan font-style="italic">p</tspan>: vị trí thật, |<tspan font-style="italic">p</tspan>| = <tspan font-style="italic">r</tspan></text>'
    b += f'<text x="{qx + 12:.1f}" y="{qy + 5:.1f}" font-size="12.5" fill="{INK}"><tspan font-style="italic">R</tspan>(<tspan font-style="italic">θ</tspan>)<tspan font-style="italic">p</tspan>: vị trí mô hình đưa ra</text>'
    mm = P(a0 + th / 2, rr)
    b += f'<text x="{mm[0] + 12:.1f}" y="{mm[1] + 5:.1f}" font-size="12.5" fill="{ACC}">2<tspan font-style="italic">r</tspan> sin(<tspan font-style="italic">θ</tspan>/2)</text>'
    b += f'<text x="{W - 4}" y="{H - 6}" font-size="10.5" fill="{MUTE}" text-anchor="end">(góc θ được vẽ phóng đại)</text>'
    return svg(W, H, b, 'Hình học của lệch yaw')


def fig_luong():
    W, H = 600, 214
    def box(x, y, w, h, t1, t2, thick=1.1):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="{INK}" stroke-width="{thick}"/>'
                f'<text x="{x + w / 2}" y="{y + h / 2 - 3}" font-size="12" font-weight="700" fill="{INK}" text-anchor="middle">{esc(t1)}</text>'
                f'<text x="{x + w / 2}" y="{y + h / 2 + 13}" font-size="10.5" fill="{INK}" text-anchor="middle">{esc(t2)}</text>')
    arrow = lambda d: f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="1.1" marker-end="url(#mt)"/>'
    b = (f'<defs><marker id="mt" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         f'<path d="M0 0L10 5L0 10z" fill="{INK}"/></marker></defs>')
    b += box(2, 77, 108, 56, 'Ảnh 6 camera', '+ calib → StreamPETR')
    b += box(134, 77, 108, 56, 'Hộp 3D mỗi khung', '+ pose của xe')
    b += box(266, 77, 112, 56, 'Cặp vật đứng yên', 'khung t−1 ↔ t')
    b += box(404, 8, 112, 56, 'H1: CUSUM', 'lệch đột ngột')
    b += box(404, 146, 112, 56, 'H2: hồi quy', 'θ̂ từng camera')
    b += box(540, 8, 58, 56, 'Báo', 'động')
    b += box(540, 146, 58, 56, 'Sửa', 'R(−θ̂)', 1.8)
    b += arrow('M110 105H131') + arrow('M242 105H263') + arrow('M378 105H390V36H401') + arrow('M390 105V174H401')
    b += arrow('M516 36H537') + arrow('M516 174H537')
    b += f'<path d="M569 202V210H56V136" fill="none" stroke="{INK}" stroke-width="1" stroke-dasharray="4 3" marker-end="url(#mt)"/>'
    return svg(W, H, b, 'Sơ đồ khối của bộ giám sát')


def fig_quan_tinh():
    W, H, L, R, T, B = 600, 250, 52, 16, 10, 44
    pw, ph = W - L - R, H - T - B
    X = lambda x: L + pw * (x - 10) / 25
    Y = lambda y: T + ph * (1 - y / 2.0)
    b = f'<rect x="{X(15):.1f}" y="{T}" width="{X(19) - X(15):.1f}" height="{ph}" fill="#EFEFEF"/>'
    b += f'<text x="{(X(15) + X(19)) / 2:.1f}" y="{T + 14}" font-size="11" fill="{INK}" text-anchor="middle">lệch (tạm thời)</text>'
    b += truc(L, T, pw, ph, [10, 15, 20, 25, 30, 35], [0, 0.5, 1.0, 1.5, 2.0], X, Y, 'Chỉ số khung (2 khung/giây)',
              'Độ dời hộp (m)', fy=lambda v: vn(v, 1))
    for ys, col, dash, name, lx, ly in ((DOT_NGOT, INK, '', 'dot_ngot_5 (lệch từ khung 20, giữ nguyên)', 22.5, 1.93),
                                         (TAM_THOI, ACC, '6 3', 'tam_thoi_5 (lệch khung 15–19)', 21.5, 0.92)):
        pts = ' '.join(f'{X(x):.1f},{Y(y):.1f}' for x, y in zip(KHUNG, ys))
        b += f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="1.8" stroke-dasharray="{dash}"/>'
        b += ''.join(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2.3" fill="{col}"/>' for x, y in zip(KHUNG, ys))
        b += f'<text x="{X(lx):.1f}" y="{Y(ly):.1f}" font-size="12" fill="{col}">{esc(name)}</text>'
    return svg(W, H, b, 'Độ dời hộp theo khung')


def fig_tre():
    order = ['dot_ngot_5', 'dot_ngot_2', 'dot_ngot_1', 'tam_thoi_5', 'mot_cam_5', 'mot_cam_2', 'co_san_5', 'co_san_2']
    W, L, R, T, rh = 600, 92, 16, 8, 30
    H = T + rh * len(order) + 46
    pw = W - L - R
    X = lambda x: L + pw * x / 40
    b = ''
    for v in range(0, 41, 5):
        b += f'<line x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{T}" y2="{T + rh * len(order)}" stroke="{GRID}" stroke-width="0.8"/>'
        b += f'<text x="{X(v):.1f}" y="{T + rh * len(order) + 16}" font-size="11" fill="{INK}" text-anchor="middle">{v}</text>'
    b += f'<text x="{L + pw / 2}" y="{H - 6}" font-size="12" fill="{INK}" text-anchor="middle">Độ trễ phát hiện (khung; 1 khung = 0,5 s)</text>'
    for i, k in enumerate(order):
        yc = T + i * rh + rh / 2
        b += f'<text x="{L - 8}" y="{yc + 4:.1f}" font-size="11" fill="{INK}" text-anchor="end" font-family="Consolas, monospace">{k}</text>'
        d = sorted(TRE.get(k, []))
        cnt = Counter()
        for v in d:
            j = cnt[v]; cnt[v] += 1
            off = (j % 2 * 2 - 1) * ((j + 1) // 2) * 3.6
            b += f'<circle cx="{X(v):.1f}" cy="{yc + off:.1f}" r="2.6" fill="{ACC if k.startswith("co_san") else INK}" fill-opacity="0.8"/>'
        if d:
            m = st.median(d)
            b += f'<line x1="{X(m):.1f}" x2="{X(m):.1f}" y1="{yc - 12:.1f}" y2="{yc + 12:.1f}" stroke="{BAD}" stroke-width="2"/>'
    b += f'<line x1="{L}" x2="{L}" y1="{T}" y2="{T + rh * len(order)}" stroke="{INK}"/>'
    return svg(W, H, b, 'Phân bố độ trễ phát hiện theo kịch bản')


def fig_danh_doi():
    W, H, L, R, T, B = 600, 260, 52, 20, 10, 44
    pw, ph = W - L - R, H - T - B
    X = lambda x: L + pw * x / 30
    Y = lambda y: T + ph * (1 - y / 40)
    b = truc(L, T, pw, ph, [0, 5, 10, 15, 20, 25, 30], [0, 10, 20, 30, 40], X, Y,
             'Báo nhầm (số cảnh không lệch có báo động, trên 100 cảnh)', 'Tỉ lệ phát hiện (%)', fy=lambda v: f'{v}%')
    pts = sorted(((fa, 100 * d / 800, f) for f, fa, _, _, d, _ in DANH_DOI))
    b += f'<polyline points="{" ".join(f"{X(a):.1f},{Y(c):.1f}" for a, c, _ in pts)}" fill="none" stroke="{MUTE}" stroke-width="1.2"/>'
    for fa, det, f in pts:
        main = f == 1.0
        b += f'<circle cx="{X(fa):.1f}" cy="{Y(det):.1f}" r="{4.5 if main else 3}" fill="{ACC if main else INK}"/>'
        if fa > 1:
            b += f'<text x="{X(fa):.1f}" y="{Y(det) - 8:.1f}" font-size="11" fill="{INK}" text-anchor="middle">f = {vn(f, 1)}</text>'
    b += f'<text x="{X(1) + 10:.1f}" y="{Y(18.5) + 4:.1f}" font-size="11.5" fill="{ACC}">f = 1 (ngưỡng chính)</text>'
    b += f'<text x="{X(1) + 10:.1f}" y="{Y(6.5) + 4:.1f}" font-size="11" fill="{INK}">f = 1,2; 1,5; 2</text>'
    return svg(W, H, b, 'Đường đánh đổi báo nhầm và phát hiện')


def fig_hist():
    panels = [('goc', 0, 'Không lệch (goc)'), ('co_san_2', 2, 'Lệch 2° từ đầu (co_san_2)'), ('co_san_5', 5, 'Lệch 5° từ đầu (co_san_5)')]
    W, L, R, ph, gap = 600, 40, 16, 70, 30
    T = 8
    H = T + len(panels) * (ph + gap) + 24
    pw = W - L - R
    lo, hi, bw = -4, 9, 0.5
    X = lambda x: L + pw * (x - lo) / (hi - lo)
    b = ''
    for i, (k, that, ten) in enumerate(panels):
        y0 = T + i * (ph + gap)
        v = UOC.get(k, {}).get('v', [])
        bins = Counter(min(max(math.floor((x - lo) / bw), 0), int((hi - lo) / bw) - 1) for x in v)
        mx = max(bins.values()) if bins else 1
        Y = lambda c: y0 + ph * (1 - 0.74 * c / max(mx, 1))
        for j, c in bins.items():
            x = lo + j * bw
            b += f'<rect x="{X(x) + 0.5:.1f}" y="{Y(c):.1f}" width="{X(x + bw) - X(x) - 1:.1f}" height="{y0 + ph - Y(c):.1f}" fill="{LIGHTBAR}"/>'
        b += f'<line x1="{L}" x2="{L + pw}" y1="{y0 + ph}" y2="{y0 + ph}" stroke="{INK}"/>'
        b += f'<line x1="{X(that):.1f}" x2="{X(that):.1f}" y1="{y0}" y2="{y0 + ph}" stroke="{INK}" stroke-dasharray="5 3"/>'
        if v:
            m = st.median(v)
            b += f'<line x1="{X(m):.1f}" x2="{X(m):.1f}" y1="{y0}" y2="{y0 + ph}" stroke="{BAD}" stroke-width="2"/>'
        b += f'<text x="{L + 4}" y="{y0 + 12}" font-size="12" fill="{INK}">{esc(ten)}: {len(v)} cảnh ước lượng được</text>'
        for t in range(lo, hi + 1, 2):
            b += f'<text x="{X(t):.1f}" y="{y0 + ph + 14}" font-size="10.5" fill="{INK}" text-anchor="middle">{t}°</text>'
    b += (f'<text x="{L + pw / 2}" y="{H - 4}" font-size="12" fill="{INK}" text-anchor="middle">θ̂ của cảnh, đã nhân với dấu của góc thật '
          f'(nét đứt: góc thật; nét đỏ: trung vị)</text>')
    return svg(W, H, b, 'Phân bố góc ước lượng theo cảnh')


def fig_lieu():
    rows = [('Lệch còn lại 0–1° (18 cảnh)', 0.17, ACC), ('Lệch còn lại 1–2° (34 cảnh)', 0.59, ACC),
            ('Lệch còn lại 2–3° (16 cảnh)', 0.81, ACC), ('Lệch còn lại trên 3° (7 cảnh)', 1.71, ACC),
            ('Cảnh không được sửa (75 cảnh)', 1.82, LIGHTBAR)]
    return hbar(rows, 2.0, [0, 0.5, 1.0, 1.5, 2.0], L=220, fmt=lambda v: vn(v) + ' m', unit=' m')


def fig_so_sanh():
    rows = [('Calib đúng', 44.97, INK), ('Lệch 5°, không xử lý', 22.43, LIGHTBAR),
            ('Lệch 5°, mô hình huấn luyện có nhiễu', 21.98, BAD), ('Lệch 5°, phát hiện rồi sửa calib', 30.37, ACC)]
    return hbar(rows, 50, [0, 10, 20, 30, 40, 50], L=250)


FIGS = dict(nam_mo_hinh=fig_nam_mo_hinh, map=fig_map, doi=fig_doi_khoang_cach, hinh_hoc=fig_hinh_hoc, luong=fig_luong,
            quan_tinh=fig_quan_tinh, tre=fig_tre, danh_doi=fig_danh_doi, hist=fig_hist, lieu=fig_lieu, so_sanh=fig_so_sanh)


# =============================================================== công thức (MathML)
def mi(x): return f'<mi>{x}</mi>'
def mn(x): return f'<mn>{x}</mn>'
def mo(x): return f'<mo stretchy="false">{x}</mo>' if x in '()[]|‖' else f'<mo>{x}</mo>'
def sub(a, b): return f'<msub>{a}{b}</msub>'
def sup(a, b): return f'<msup>{a}{b}</msup>'
def subsup(a, b, c): return f'<msubsup>{a}{b}{c}</msubsup>'
def frac(a, b): return f'<mfrac><mrow>{a}</mrow><mrow>{b}</mrow></mfrac>'
def row(*xs): return '<mrow>' + ''.join(xs) + '</mrow>'
def txt(x): return f'<mtext>{x}</mtext>'
def hat(x): return f'<mover accent="true">{x}<mo>^</mo></mover>'
def tilde(x): return f'<mover accent="true">{x}<mo>~</mo></mover>'
def sqrt(x): return f'<msqrt>{x}</msqrt>'
def mat(rows_): return '<mrow><mo>[</mo><mtable>' + ''.join('<mtr>' + ''.join(f'<mtd>{c}</mtd>' for c in r) + '</mtr>' for r in rows_) + '</mtable><mo>]</mo></mrow>'
def sumu(i, body): return row(f'<munder><mo>∑</mo><mrow>{i}</mrow></munder>', body)
SP = txt('&#x2003;')
ITX = mo('&#x2062;')
Rz = lambda a: row(sub(mi('R'), mi('z')), mo('('), a, mo(')'))

EQ = {
    'chieu': row(mi('λ'), mat([[mi('u')], [mi('v')], [mn('1')]]), mo('='), mi('K'), ITX, mo('['), sup(mi('R'), mi('⊤')), mo('|'), mo('−'), sup(mi('R'), mi('⊤')), mi('o'), mo(']'), ITX, mat([[mi('X')], [mn('1')]]), mo(','), SP,
                 mi('K'), mo('='), mat([[sub(mi('f'), mi('x')), mn('0'), sub(mi('c'), mi('x'))], [mn('0'), sub(mi('f'), mi('y')), sub(mi('c'), mi('y'))], [mn('0'), mn('0'), mn('1')]])),
    'rz': row(Rz(mi('θ')), mo('='), mat([[row(mi('cos'), mi('θ')), row(mo('−'), mi('sin'), mi('θ')), mn('0')], [row(mi('sin'), mi('θ')), row(mi('cos'), mi('θ')), mn('0')], [mn('0'), mn('0'), mn('1')]]),
              mo(','), SP, Rz(mi('θ')), mo('≈'), mi('I'), mo('+'), mi('θ'), ITX, sub(mi('J'), mi('z'))),
    'pe': row(subsup(mi('p'), row(mi('i'), mo(','), mi('j')), mn('3D')), mo('='), sub(mi('T'), mi('i')), ITX,
              subsup(mi('K'), mi('i'), row(mo('−'), mn('1'))), ITX,
              sup(row(mo('['), mi('u'), sub(mi('d'), mi('j')), mo(','), mi('v'), sub(mi('d'), mi('j')), mo(','), sub(mi('d'), mi('j')), mo(','), mn('1'), mo(']')), mi('⊤')),
              mo(','), SP, sub(mi('PE'), mi('i')), mo('='), mi('ψ'), mo('('), subsup(mi('p'), row(mi('i'), mo(','), mo('·')), mn('3D')), mo(')')),
    'mln': row(mo('('), mi('γ'), mo(','), mi('β'), mo(')'), mo('='), mi('ξ'), mo('('), mi('E'), mo(','), mi('Δ'), mi('t'), mo(')'), mo(','), SP,
               hat(mi('Q')), mo('='), mi('γ'), mo('⊙'), mi('LN'), mo('('), mi('Q'), mo(')'), mo('+'), mi('β')),
    'lan_truyen': row(sub(mi('P'), mi('t')), mo('='), sub(mi('E'), row(mi('t'), mo('−'), mn('1'), mo('→'), mi('t'))), ITX, sub(mi('P'), row(mi('t'), mo('−'), mn('1'))),
                      mo(','), SP, sub(mi('E'), row(mi('t'), mo('−'), mn('1'), mo('→'), mi('t'))), mo('='), subsup(mi('T'), mi('t'), row(mo('−'), mn('1'))), sub(mi('T'), row(mi('t'), mo('−'), mn('1')))),
    'map': row(mi('mAP'), mo('='), frac(mn('1'), row(mo('|'), mi('ℂ'), mo('|'), mo('|'), mi('𝔻'), mo('|'))),
               sumu(row(mi('c'), mo('∈'), mi('ℂ')), sumu(row(mi('d'), mo('∈'), mi('𝔻')), sub(mi('AP'), row(mi('c'), mo(','), mi('d'))))),
               mo(','), SP, mi('𝔻'), mo('='), mo('{'), mn('0,5'), mo(';'), mn('1'), mo(';'), mn('2'), mo(';'), mn('4'), mo('}'), txt('&#x2009;m')),
    'nds': row(mi('NDS'), mo('='), frac(mn('1'), mn('10')), '<mo>[</mo>', mn('5'), ITX, mi('mAP'), mo('+'),
               sumu(row(mi('e'), mo('∈'), mi('𝕋')), row(mo('('), mn('1'), mo('−'), mi('min'), mo('('), mn('1'), mo(','), mi('e'), mo(')'), mo(')'))), '<mo>]</mo>'),
    'nds_so': row(frac(mn('1'), mn('10')), '<mo>[</mo>', mn('5'), mo('×'), mn('0,4497'), mo('+'), mo('('), mn('0,381'), mo('+'), mn('0,726'), mo('+'), mn('0,580'),
                  mo('+'), mn('0,735'), mo('+'), mn('0,793'), mo(')'), '<mo>]</mo>', mo('='), mn('0,5463')),
    'cusum_ly_thuyet': row(subsup(mi('S'), mi('t'), mo('+')), mo('='), mi('max'), mo('('), mn('0'), mo(','), subsup(mi('S'), row(mi('t'), mo('−'), mn('1')), mo('+')), mo('+'), sub(mi('z'), mi('t')), mo('−'), mi('k'), mo(')'), mo(','), SP,
                           subsup(mi('S'), mi('t'), mo('−')), mo('='), mi('max'), mo('('), mn('0'), mo(','), subsup(mi('S'), row(mi('t'), mo('−'), mn('1')), mo('−')), mo('−'), sub(mi('z'), mi('t')), mo('−'), mi('k'), mo(')')),
    'mad': row(hat(mi('σ')), mo('='), mn('1,4826'), ITX, sub(mi('median'), mi('i')), mo('|'), sub(mi('x'), mi('i')), mo('−'), sub(mi('median'), mi('j')), sub(mi('x'), mi('j')), mo('|')),
    'lech_mo_hinh': row(tilde(sub(mi('T'), mi('i'))), mo('='), Rz(mi('θ')), ITX, sub(mi('T'), mi('i')), SP, mo('⇒'), SP,
                        tilde(mi('p')), mo('='), Rz(mi('θ')), ITX, mi('p'), mo('+'), mo('('), mi('I'), mo('−'), Rz(mi('θ')), mo(')'), ITX, sub(mi('o'), mi('i'))),
    'doi': row(mo('‖'), tilde(mi('p')), mo('−'), mi('p'), mo('‖'), mo('≈'), mo('‖'), Rz(mi('θ')), mi('p'), mo('−'), mi('p'), mo('‖'), mo('='),
               mn('2'), mi('r'), ITX, mi('sin'), mo('&#x2061;'), frac(mi('θ'), mn('2')), mo('≈'), mi('r'), mi('θ')),
    'r_toi_han': row(sub(mi('r'), mo('*')), mo('('), mi('d'), mo(','), mi('θ'), mo(')'), mo('='), frac(mi('d'), row(mn('2'), mi('sin'), mo('&#x2061;'), mo('('), mi('θ'), mo('/'), mn('2'), mo(')'))), mo('≈'), frac(mi('d'), mi('θ'))),
    'huong': row(tilde(mi('ψ')), mo('='), mi('ψ'), mo('+'), mi('θ'), mo(','), SP, tilde(mi('u')), mo('='), Rz(mi('θ')), ITX, mi('u'), SP, mo('⇒'), SP,
                 mo('‖'), tilde(mi('u')), mo('−'), mi('u'), mo('‖'), mo('='), mn('2'), mo('‖'), mi('u'), mo('‖'), ITX, mi('sin'), mo('&#x2061;'), frac(mi('θ'), mn('2'))),
    'pose': row(sub(mi('q'), mi('t')), mo('='), subsup(mi('R'), mi('t'), mi('⊤')), mo('('), mi('g'), mo('−'), sub(mi('e'), mi('t')), mo(')'), mo(','), SP,
                mi('v'), mo('='), subsup(mi('R'), mi('t'), mi('⊤')), mo('('), sub(mi('e'), row(mi('t'), mo('−'), mn('1'))), mo('−'), sub(mi('e'), mi('t')), mo(')')),
    'ab': row(mi('b'), mo('='), sub(mi('R'), mi('θ')), sub(mi('q'), mi('t')), mo(','), SP,
              mi('a'), mo('='), mi('v'), mo('+'), sub(mi('R'), mi('θ')), mo('('), sub(mi('q'), mi('t')), mo('−'), mi('v'), mo(')'), SP, mo('⇒'), SP,
              mi('b'), mo('−'), mi('a'), mo('='), mo('('), sub(mi('R'), mi('θ')), mo('−'), mi('I'), mo(')'), ITX, mi('v'), mo('≈'), mi('θ'), ITX, mi('J'), mi('v')),
    'delta': row(sub(mi('δ'), mi('i')), mo('≈'), frac(row(sub(mi('p'), mi('i')), mo('×'), mo('('), mi('b'), mo('−'), mi('a'), mo(')')), subsup(mi('r'), mi('i'), mn('2'))),
                 mo('='), mi('c'), mo('+'), mi('θ'), ITX, sub(mi('x'), mi('i')), mo(','), SP,
                 sub(mi('x'), mi('i')), mo('='), frac(row(sub(mi('p'), mi('i')), mo('·'), mi('v')), subsup(mi('r'), mi('i'), mn('2'))), mo('='), frac(row(mo('‖'), mi('v'), mo('‖'), ITX, mi('cos'), sub(mi('φ'), mi('i'))), sub(mi('r'), mi('i')))),
    'tin_hieu': row(mo('|'), sub(mi('δ'), txt('trước')), mo('−'), sub(mi('δ'), txt('sau')), mo('|'), mo('≈'), frac(row(mn('2'), mi('θ'), mo('‖'), mi('v'), mo('‖')), mi('r')), mo('='),
                    frac(row(mn('2'), mo('×'), mn('5°'), mo('×'), mn('2,5'), txt('&#x2009;m')), row(mn('20'), txt('&#x2009;m'))), mo('≈'), mn('1,25°')),
    'hoi_quy': row(sub(mi('δ'), mi('i')), mo('='), mi('c'), mo('+'), sub(mi('θ'), row(mi('k'), mo('('), mi('i'), mo(')'))), ITX, sub(mi('x'), mi('i')), mo('+'), sub(mi('ε'), mi('i')),
                   mo(','), SP, mi('i'), mo('='), mn('1'), mo(','), mo('…'), mo(','), mi('n')),
    'ols': row(hat(mi('β')), mo('='), sup(row(mo('('), sup(mi('X'), mi('⊤')), mi('X'), mo(')')), row(mo('−'), mn('1'))), sup(mi('X'), mi('⊤')), mi('y'), mo(','), SP,
               mi('Var'), mo('('), sub(hat(mi('θ')), mi('k')), mo(')'), mo('='), sup(mi('s'), mn('2')), ITX, sub(mi('c'), row(mi('k'), mi('k'))), mo(','), SP,
               sup(mi('s'), mn('2')), mo('='), frac(row(mo('‖'), mi('y'), mo('−'), mi('X'), hat(mi('β')), sup(mo('‖'), mn('2'))), row(mi('n'), mo('−'), mi('m')))),
    'gop': row(sub(hat(mi('θ')), mi('k')), mo('='), frac(sumu(row(mi('t'), mo('∈'), mi('𝒲')), row(sub(mi('w'), mi('t')), sub(mi('θ'), row(mi('k'), mo(','), mi('t'))))), sumu(row(mi('t'), mo('∈'), mi('𝒲')), sub(mi('w'), mi('t')))), mo(','), SP,
               sub(mi('w'), mi('t')), mo('='), frac(mn('1'), row(sub(mi('c'), row(mi('k'), mi('k'), mo(','), mi('t'))), ITX, mi('max'), mo('('), subsup(mi('s'), mi('t'), mn('2')), mo(','), subsup(mi('s'), mi('sàn'), mn('2')), mo(')')))),
    'z_h2': row(sub(mi('SE'), mi('k')), mo('='), sup(row('<mo>(</mo>', sumu(row(mi('t'), mo('∈'), mi('𝒲')), sub(mi('w'), mi('t'))), '<mo>)</mo>'), row(mo('−'), mn('1'), mo('/'), mn('2'))), mo(','), SP,
                sub(mi('z'), mi('k')), mo('='), frac(sub(hat(mi('θ')), mi('k')), sub(mi('SE'), mi('k'))), mo(','), SP,
                txt('báo nếu&#x2002;'), mo('|'), sub(mi('z'), mi('k')), mo('|'), mo('>'), sub(mi('h'), mn('2'))),
    'h1_z': row(sub(mi('z'), mi('t')), mo('='), mi('clip'), '<mo>(</mo>', frac(row(sub(mi('m'), mi('t')), sqrt(row(mi('min'), mo('('), sub(mi('n'), mi('t')), mo(','), mn('30'), mo(')')))), hat(mi('σ'))), mo(','), mo('−'), mn('4'), mo(','), mn('4'), '<mo>)</mo>',
                mo(','), SP, sub(mi('m'), mi('t')), mo('='), sub(mi('median'), mi('i')), ITX, sub(mi('δ'), row(mi('i'), mo(','), mi('t')))),
    'h1_bao': row(sub(mi('t'), txt('báo')), mo('='), mi('min'), mo('{'), mi('t'), mo(':'), mi('max'), mo('('), subsup(mi('S'), mi('t'), mo('+')), mo(','), subsup(mi('S'), mi('t'), mo('−')), mo(')'), mo('>'), sub(mi('h'), mn('1')), mo('}'), mo(','), SP,
                  sub(hat(mi('θ')), txt('H1')), mo('='), sumu(row(mi('t'), mo('≥'), sub(mi('τ'), mn('0'))), sub(mi('m'), mi('t')))),
    'nguong': row(mi('h'), mo('='), mi('f'), mo('×'), mn('1,2'), mo('×'), sub(mi('max'), row(mi('s'), mo('∈'), mi('𝒞'))), sub(mi('max'), mi('t')), ITX, sub(mi('T'), row(mi('s'), mo(','), mi('t')))),
    'sua': row(sub(hat(mi('θ')), txt('cảnh')), mo('='), sub(mi('median'), mi('t')), mo('&#x2061;'), sub(mi('θ'), mi('t')), mo(','), SP,
               mi('SE'), mo('='), frac(row(mn('1,4826'), mo('·'), mi('MAD'), mo('('), sub(mi('θ'), mi('t')), mo(')')), sqrt(mi('n')))),
    'sua_xoay': row(txt('nếu&#x2002;'), mo('|'), sub(hat(mi('θ')), txt('cảnh')), mo('|'), mo('>'), mn('3'), ITX, mi('SE'), mo(':'), txt('&#x2002;'),
                    sub(mi('R'), mi('i')), mo('←'), Rz(row(mo('−'), sub(hat(mi('θ')), txt('cảnh')))), ITX, sub(mi('R'), mi('i')), mo(','), SP, mi('i'), mo('='), mn('1'), mo(','), mo('…'), mo(','), mn('6')),
    'hoi_phuc': row(frac(row(mn('30,37'), mo('−'), mn('22,43')), row(mn('44,97'), mo('−'), mn('22,43'))), mo('='), frac(mn('7,94'), mn('22,54')), mo('≈'), mn('35'), mo('%')),
    'co': row(mi('κ'), mo('='), frac(row(mi('median'), ITX, hat(mi('θ'))), sub(mi('θ'), txt('thật'))), mo(':'), SP,
              frac(mn('1,48'), mn('2')), mo('='), mn('0,74'), mo(','), SP, frac(mn('3,50'), mn('5')), mo('='), mn('0,70')),
    'nhieu_ft': row(tilde(sub(mi('R'), mi('i'))), mo('='), Rz(sub(mi('η'), mi('i'))), ITX, sub(mi('R'), mi('i')), mo(','), SP,
        sub(mi('η'), mi('i')), mo('∼'), mi('𝒰'), mo('['), mo('−'), mn('5°'), mo(','), mn('5°'), mo(']'), txt('&#x2002;với xác suất 0,5; ngược lại&#x2002;'), sub(mi('η'), mi('i')), mo('='), mn('0')),
}


# =============================================================== bảng sinh từ dữ liệu
def bang_kb():
    r = ''.join(f'<tr{" class=hl" if k == "co_san_5" else ""}><td class="ma">{k}</td><td>{mo_ta}</td><td class="n">{vn(m)}</td><td class="n">{vn(nds)}</td>'
                f'<td class="n">{vn(ate, 3)}</td><td class="n">{vn(aoe, 3)}</td><td class="n">{round(100 * m / 44.97)}%</td></tr>'
                for k, mo_ta, m, nds, ate, aoe in KB)
    return ('<table><thead><tr><th>Kịch bản</th><th>Mô tả</th><th class="n">mAP</th><th class="n">NDS</th>'
            '<th class="n">mATE (m)</th><th class="n">mAOE (rad)</th><th class="n">Giữ được</th></tr></thead>'
            f'<tbody>{r}</tbody></table>')


def bang_ap():
    head = ''.join(f'<th class="n">{c}</th>' for c in LOP)
    r = ''
    for k, *_ in KB:
        r += f'<tr><td class="ma">{k}</td>' + ''.join(f'<td class="n">{vn(v, 1)}</td>' for v in AP[k]) + '</tr>'
    r += '<tr class="ke"><td>Giữ được (co_san_5)</td>' + ''.join(f'<td class="n">{round(100 * a / b)}%</td>' for a, b in zip(AP['co_san_5'], AP['goc'])) + '</tr>'
    r += '<tr><td>Bán kính đánh giá</td>' + ''.join(f'<td class="n">{d} m</td>' for d in TAM_LOP) + '</tr>'
    return f'<table class="nho"><thead><tr><th>Kịch bản</th>{head}</tr></thead><tbody>{r}</tbody></table>'


def bang_doi():
    rs = [10, 20, 30, 40, 50]
    r = ''
    for th in (1, 2, 5):
        s = 2 * math.sin(math.radians(th) / 2)
        r += f'<tr><td>θ = {th}°</td>' + ''.join(f'<td class="n">{vn(x * s)}</td>' for x in rs) + '</tr>'
    return ('<table><thead><tr><th>Góc lệch</th>' + ''.join(f'<th class="n">r = {x} m</th>' for x in rs) + '</tr></thead>'
            f'<tbody>{r}</tbody></table>')


def bang_rsao():
    ds = [0.5, 1, 2, 4]
    r = ''
    for th in (1, 2, 5):
        s = 2 * math.sin(math.radians(th) / 2)
        r += f'<tr><td>θ = {th}°</td>' + ''.join(f'<td class="n">{vn(d / s, 1)}</td>' for d in ds) + '</tr>'
    return ('<table><thead><tr><th>Góc lệch</th>' + ''.join(f'<th class="n">d = {vn(d, 1) if d % 1 else d} m</th>' for d in ds) + '</tr></thead>'
            f'<tbody>{r}</tbody></table>')


def bang_gs():
    r = ''.join(f'<tr><td class="ma">{k}</td><td class="n">{d}/100</td><td class="n">{tre} ({vn(tre / 2, 1)} s)</td>'
                f'<td class="n">{dung}/{tong}</td><td class="n">{cam}</td></tr>' for k, d, tre, dung, tong, cam in GIAM_SAT)
    r += '<tr class="ke"><td>Tổng</td><td class="n">148/800 (18%)</td><td class="n">12 (6,0 s)</td><td class="n">140/145</td><td class="n">9/13</td></tr>'
    return ('<table><thead><tr><th>Kịch bản</th><th class="n">Phát hiện</th><th class="n">Trễ trung vị (khung)</th>'
            '<th class="n">Đúng dấu góc</th><th class="n">Đúng camera</th></tr></thead>' f'<tbody>{r}</tbody></table>')


def bang_tre():
    r = ''
    for k, *_ in GIAM_SAT:
        d = sorted(TRE.get(k, []))
        if not d:
            continue
        q = st.quantiles(d, n=4, method='inclusive')
        r += (f'<tr><td class="ma">{k}</td><td class="n">{len(d)}</td><td class="n">{d[0]}</td><td class="n">{vn(q[0], 1)}</td>'
              f'<td class="n">{vn(st.median(d), 1)}</td><td class="n">{vn(q[2], 1)}</td><td class="n">{d[-1]}</td></tr>')
    return ('<table><thead><tr><th>Kịch bản</th><th class="n">Số ca</th><th class="n">Nhỏ nhất</th><th class="n">Q1</th>'
            '<th class="n">Trung vị</th><th class="n">Q3</th><th class="n">Lớn nhất</th></tr></thead>' f'<tbody>{r}</tbody></table>')


def bang_danh_doi():
    r = ''.join(f'<tr{" class=hl" if f == 1.0 else ""}><td class="n">{vn(f, 1)}</td><td class="n">{fa}/100</td><td class="n">{vn(fh, 1)}</td>'
                f'<td class="n">{tr}</td><td class="n">{d}/800 ({round(100 * d / 800)}%)</td><td class="n">{tre}</td></tr>'
                for f, fa, fh, tr, d, tre in DANH_DOI)
    return ('<table><thead><tr><th class="n">Hệ số f</th><th class="n">Báo nhầm</th><th class="n">Báo nhầm/giờ</th>'
            '<th class="n">Báo trước khi lệch</th><th class="n">Phát hiện</th><th class="n">Trễ (khung)</th></tr></thead>'
            f'<tbody>{r}</tbody></table>')


def bang_uoc():
    ten = {'goc': 'goc (0°)', 'co_san_2': 'co_san_2 (2°)', 'co_san_5': 'co_san_5 (5°)', 'mot_cam_5': 'mot_cam_5'}
    r = ''
    for k in ('goc', 'co_san_2', 'co_san_5', 'mot_cam_5'):
        u = UOC[k]
        dd = f'{u["dung"]}/{u["n"]}' if k != 'goc' else '–'
        ds = f'{u["dung_sua"]}/{u["sua"]}' if k != 'goc' else '–'
        r += (f'<tr><td class="ma nw">{ten[k]}</td><td class="n">{u["n"]}/150</td><td class="n">{vn(u["med"])}°</td>'
              f'<td class="n">{vn(u["q1"])}° ; {vn(u["q3"])}°</td><td class="n">{dd}</td><td class="n">{u["sua"]}/150</td><td class="n">{ds}</td></tr>')
    return ('<table><thead><tr><th>Kịch bản</th><th class="n">Ước lượng được</th><th class="n">Trung vị θ̂</th><th class="n">Q1 ; Q3</th>'
            '<th class="n">Đúng dấu</th><th class="n">Qua ngưỡng sửa</th><th class="n">Đúng dấu khi sửa</th></tr></thead>'
            f'<tbody>{r}</tbody></table>')


TABLES = dict(kb=bang_kb, ap=bang_ap, doi=bang_doi, rsao=bang_rsao, gs=bang_gs, tre=bang_tre, danh_doi=bang_danh_doi, uoc=bang_uoc)

CSS = '''
@page { size: A4; margin: 25mm 20mm 24mm 30mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { margin: 0; font-family: 'Times New Roman', Times, serif; font-size: 13pt; line-height: 1.5; color: #000; }
.mk { font-size: 1px; color: #fff; line-height: 0; }
.bia { height: 244mm; border: 3px double #000; padding: 14mm 12mm 12mm; display: flex; flex-direction: column; align-items: center; text-align: center; }
.bia .t1 { font-size: 14pt; font-weight: 700; letter-spacing: .03em; }
.bia .gach { width: 45mm; border-top: 1px solid #000; margin: 5mm 0 0; }
.bia .loai { font-size: 15pt; font-weight: 700; margin-top: 42mm; letter-spacing: .05em; }
.bia .ten { font-size: 20pt; font-weight: 700; line-height: 1.35; margin-top: 9mm; text-transform: uppercase; }
.bia .phu { font-size: 14pt; font-style: italic; margin-top: 7mm; line-height: 1.45; }
.bia .tt { margin-top: auto; font-size: 13pt; line-height: 1.7; }
.bia .tt table { margin: 0 auto; width: auto; border: 0; font-size: 13pt; line-height: 1.7; }
.bia .tt td { border: 0; padding: 0 5mm 0 0; text-align: left; }
.bia .ngay { margin-top: 16mm; font-size: 13pt; font-weight: 700; }
h1 { font-size: 15pt; font-weight: 700; text-align: center; text-transform: uppercase; margin: 0 0 16pt; line-height: 1.35; break-before: page; }
h1 .nhan { display: block; font-size: 13pt; letter-spacing: .06em; margin-bottom: 4pt; }
h2 { font-size: 13.5pt; font-weight: 700; margin: 14pt 0 6pt; break-after: avoid; }
h3 { font-size: 13pt; font-weight: 700; font-style: italic; margin: 10pt 0 4pt; break-after: avoid; }
p { margin: 0 0 6pt; text-align: justify; text-indent: 10mm; hyphens: manual; orphans: 2; widows: 2; }
p.ko, li p, td p { text-indent: 0; }
ul, ol { margin: 0 0 6pt; padding-left: 11mm; } li { margin-bottom: 3pt; text-align: justify; }
code, .ma { font-family: Consolas, monospace; font-size: 10.5pt; }
math { font-family: 'Cambria Math'; font-size: 1.02em; }
.pt { display: flex; align-items: center; margin: 4pt 0 8pt; break-inside: avoid; }
.pt math { flex: 1; text-align: center; }
.pt .so { width: 14mm; text-align: right; }
table { width: 100%; border-collapse: collapse; margin: 3pt 0 10pt; font-size: 11.5pt; line-height: 1.35; break-inside: avoid;
        border-top: 1.6px solid #000; border-bottom: 1.6px solid #000; }
thead th { border-bottom: 0.9px solid #000; font-weight: 700; text-align: left; padding: 4pt 5pt; vertical-align: bottom; }
td { padding: 2.6pt 5pt; vertical-align: top; text-align: left; }
tr.hl td { font-weight: 700; }
tr.ke td { border-top: 0.9px solid #000; }
table.nho { font-size: 10.5pt; } table.nho td, table.nho th { padding: 2.4pt 3pt; }
.n { text-align: right !important; font-variant-numeric: tabular-nums; white-space: nowrap; }
.capb { text-align: center; font-size: 12pt; margin: 10pt 0 2pt; break-after: avoid; text-indent: 0; }
.capb b, figcaption b { font-weight: 700; }
figure { margin: 8pt 0 12pt; break-inside: avoid; text-align: center; }
figure svg { max-width: 100%; height: auto; }
figcaption { font-size: 12pt; margin-top: 4pt; text-align: center; }
.tt-alg { border-top: 1.6px solid #000; border-bottom: 1.6px solid #000; margin: 10pt 0 12pt; font-size: 11.5pt; line-height: 1.45; break-inside: avoid; }
.tt-alg .tieu { border-bottom: 0.9px solid #000; padding: 3pt 0; font-weight: 700; }
.tt-alg ol { margin: 4pt 0; padding-left: 9mm; } .tt-alg li { margin: 0; text-align: left; }
.tt-alg .kw { font-weight: 700; }
.tt-alg .l2 { padding-left: 6mm; } .tt-alg .l3 { padding-left: 12mm; }
.muc-luc { font-size: 13pt; line-height: 1.5; }
.muc-luc .d { display: flex; align-items: baseline; }
.muc-luc .d .t { flex: 0 1 auto; }
.muc-luc .d .cham { flex: 1; border-bottom: 1px dotted #000; margin: 0 4pt; min-width: 8mm; transform: translateY(-4px); }
.muc-luc .d.c1 { font-weight: 700; margin-top: 5pt; }
.muc-luc .d.c2 { padding-left: 8mm; }
.ds .d { font-size: 12.5pt; margin-bottom: 2pt; }
.ds .d .t { padding-left: 21mm; text-indent: -21mm; }
.tukhoa { margin-top: 8pt; text-indent: 0 !important; }
.ref p { text-indent: -9mm; padding-left: 9mm; font-size: 12pt; margin-bottom: 4pt; text-align: left; }
.lenh { font-family: Consolas, monospace; font-size: 10pt; border-left: 2px solid #000; padding: 3pt 8pt; margin: 4pt 0 8pt; white-space: pre-wrap; word-break: break-all; text-indent: 0; }
.kh td:first-child { white-space: nowrap; width: 30mm; }
.nw { white-space: nowrap; }
'''


# =============================================================== lắp ráp
def assemble(page_of=None):
    body = (HERE / 'noi_dung.html').read_text(encoding='utf-8')
    for k, fn in TABLES.items():
        body = body.replace(f'<<bang:{k}>>', fn())
    toks = re.compile(r'<h1([^>]*)data-c="([^"]+)"|<<(eq|fig|tab|alg):([a-z0-9_]+)(?:\|(.*?))?>>')
    num, caps, chap, cnt = {}, {'fig': [], 'tab': []}, '0', Counter()
    out, pos = [], 0
    for m in toks.finditer(body):
        out.append(body[pos:m.start()]); pos = m.end()
        if m.group(2):
            chap = m.group(2); cnt = Counter(); out.append(m.group(0)); continue
        kind, key, cap = m.group(3), m.group(4), m.group(5) or ''
        cnt[kind] += 1
        n = f'{chap}.{cnt[kind]}'
        num[(kind, key)] = n
        if kind == 'eq':
            out.append(f'<div class="pt"><math display="block">{EQ[key]}</math><span class="so">({n})</span></div>')
        elif kind == 'fig':
            caps['fig'].append((n, cap))
            out.append(f'<figure>{FIGS[key]()}<figcaption><span class="mk">@@f{n}@@</span><b>Hình {n}.</b> {cap}</figcaption></figure>')
        elif kind == 'tab':
            caps['tab'].append((n, cap))
            out.append(f'<p class="capb"><span class="mk">@@t{n}@@</span><b>Bảng {n}.</b> {cap}</p>')
        elif kind == 'alg':
            out.append(f'<div class="tieu">Thuật toán {n}. {cap}</div>')
    out.append(body[pos:])
    body = ''.join(out)
    body = re.sub(r'\[\[(eq|fig|tab|alg):([a-z0-9_]+)\]\]', lambda m: num[(m.group(1), m.group(2))], body)
    heads = [h for h in re.findall(r'<h([12])[^>]*id="([^"]+)"[^>]*>(.*?)</h\1>', body, flags=re.S) if h[1] != 'muc-luc']
    body = re.sub(r'(<h[12][^>]*id="([^"]+)"[^>]*>)', lambda m: f'{m.group(1)}<span class="mk">@@{m.group(2)}@@</span>', body)

    def dong(cls, text, key):
        pg = (page_of or {}).get(key, '')
        return f'<div class="d {cls}"><span class="t">{text}</span><span class="cham"></span><span>{pg}</span></div>'
    toc = ''
    for lv, hid, inner in heads:
        text = re.sub(r'<span class="nhan">(.*?)</span>', r'\1. ', inner)
        text = re.sub(r'<[^>]+>', '', text).strip()
        toc += dong('c1' if lv == '1' else 'c2', text, hid)
    body = body.replace('<<toc>>', f'<div class="muc-luc">{toc}</div>')
    body = body.replace('<<lof>>', '<div class="muc-luc ds">' + ''.join(dong('', f'Hình {n}. {c}', f'f{n}') for n, c in caps['fig']) + '</div>')
    body = body.replace('<<lot>>', '<div class="muc-luc ds">' + ''.join(dong('', f'Bảng {n}. {c}', f't{n}') for n, c in caps['tab']) + '</div>')
    html = ('<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>Báo cáo dự án: Canh lệch calibration camera '
            f'cho phát hiện vật thể 3D</title><style>{CSS}</style></head><body>{body}</body></html>')
    keys = [h[1] for h in heads] + [f'f{n}' for n, _ in caps['fig']] + [f't{n}' for n, _ in caps['tab']]
    return html, keys


def in_pdf(html_path, pdf_path):
    import time
    ud = TMP / 'edge_in_bao_cao'
    pdf_path = Path(pdf_path)
    if pdf_path.exists():
        pdf_path.unlink()
    subprocess.run([EDGE, '--headless=new', '--disable-gpu', '--no-first-run', f'--user-data-dir={ud}', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf_path}', html_path.resolve().as_uri()], timeout=240,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # Edge có thể trả về trước khi in xong: chờ file xuất hiện và ngừng lớn lên
    t0, last = time.time(), -1
    while time.time() - t0 < 240:
        time.sleep(1.5)
        if pdf_path.exists():
            sz = pdf_path.stat().st_size
            if sz > 0 and sz == last:
                return
            last = sz
    raise RuntimeError(f'Edge không tạo được {pdf_path}')


def do_trang(pdf_path, keys):
    import fitz
    with fitz.open(pdf_path) as doc:
        pages = [re.sub(r'\s+', '', unicodedata.normalize('NFC', p.get_text())) for p in doc]
    page_of = {}
    for k in keys:
        for i, t in enumerate(pages):
            if f'@@{k}@@'.lower() in t.lower():
                page_of[k] = i + 1
                break
    return page_of


def danh_so_trang(src, dst):
    import fitz
    doc = fitz.open(src)
    W = doc[0].rect.width
    cx = (30 + (210 - 30 - 20) / 2) / 25.4 * 72  # giữa khối chữ (lề trái 30 mm, lề phải 20 mm)
    y = (297 - 12) / 25.4 * 72
    for i, pg in enumerate(doc):
        if i == 0:
            continue
        s = str(i + 1)
        w = fitz.get_text_length(s, fontname='Times-Roman', fontsize=11)
        pg.insert_text((cx - w / 2, y), s, fontname='Times-Roman', fontsize=11, color=(0, 0, 0))
    doc.set_metadata({'title': 'Canh lệch calibration camera cho mô hình phát hiện vật thể 3D nhiều camera',
                      'author': 'Đặng Hữu Tâm', 'subject': 'Báo cáo dự án – Chương trình AI Thực Chiến'})
    doc.save(dst, garbage=3, deflate=True)
    doc.close()
    return W


def main():
    p1, p2 = TMP / 'bao_cao_luot1.pdf', TMP / 'bao_cao_luot2.pdf'
    html, keys = assemble()
    HTML_OUT.write_text(html, encoding='utf-8')
    in_pdf(HTML_OUT, p1)
    page_of = do_trang(p1, keys)
    html, _ = assemble(page_of)
    HTML_OUT.write_text(html, encoding='utf-8')
    in_pdf(HTML_OUT, p2)
    page2 = do_trang(p2, keys)
    lech = [k for k in keys if page_of.get(k) != page2.get(k)]
    if lech:  # mục lục dài thêm làm xô trang: in lại một lượt nữa
        html, _ = assemble(page2)
        HTML_OUT.write_text(html, encoding='utf-8')
        in_pdf(HTML_OUT, p2)
        page_of = page2
    danh_so_trang(p2, PDF_OUT)
    import fitz
    with fitz.open(PDF_OUT) as d:
        n = len(d)
    thieu = [k for k in keys if k not in page_of]
    print(f'Đã ghi {PDF_OUT} ({n} trang). Đề mục/hình/bảng không dò được trang: {thieu or "không có"}')


if __name__ == '__main__':
    main()
