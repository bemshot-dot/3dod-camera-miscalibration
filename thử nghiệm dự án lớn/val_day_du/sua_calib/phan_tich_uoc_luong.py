"""Bước 1 của "phát hiện rồi sửa calib": θ̂ của H2 ước lượng góc lệch tốt tới đâu? (chỉ CPU)

Đầu vào: chuoi.json của bộ giám sát (θ̂ trượt 10 khung, từng camera, từng khung, 100 cảnh đánh giá × 9 kịch bản).
So sánh các cách ước lượng một góc sửa cho cả cảnh với góc thật:
  bao_dong  θ̂ của camera báo động, tại khung báo động (chỉ có ở cảnh được báo)
  trung_vi  trung vị mọi θ̂ (6 camera, mọi khung) từ khung lệch trở đi — ước lượng ngoại tuyến cả cảnh

Chạy:  python phan_tich_uoc_luong.py <chuoi.json> [--out thư_mục]
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np


def uoc_luong(it, cams, h2_thr):
    idx = np.array(it['idx2'])
    th = {c: np.array([np.nan if v is None else v for v in it['h2'][c]['theta']], float) for c in cams}
    z = {c: np.array([0.0 if v is None else v for v in it['h2'][c]['z']], float) for c in cams}
    tr = it['truth']
    on = tr['khung_lech'] if tr else 0
    het = (tr or {}).get('khung_het') or 10 ** 9
    # báo động H2: khung đầu tiên có |z| > ngưỡng, camera tương ứng
    f2 = cam = None
    for c in cams:
        h = np.nonzero(z[c] > h2_thr)[0]
        if len(h) and (f2 is None or idx[h[0]] < idx[f2]):
            f2, cam = h[0], c
    est_bd = None if f2 is None else float(th[cam][f2])
    m = (idx >= on) & (idx < het)
    tat_ca = np.concatenate([th[c][m] for c in cams]) if m.any() else np.array([])
    tat_ca = tat_ca[np.isfinite(tat_ca)]
    est_tv = float(np.median(tat_ca)) if len(tat_ca) else None
    return dict(bao_dong=est_bd, khung_bao=None if f2 is None else int(idx[f2]), camera_bao=cam, trung_vi=est_tv,
                so_mau=int(len(tat_ca)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('chuoi')
    ap.add_argument('--out', default='.')
    a = ap.parse_args()
    d = json.load(open(a.chuoi, encoding='utf-8'))
    cams, thr = d['cams'], d['h2']
    rows = []
    for it in d['items']:
        tr = it['truth']
        e = uoc_luong(it, cams, thr)
        rows.append(dict(tag=it['tag'], scene=it['scene'], goc_that=0.0 if tr is None else tr['goc'],
                         so_cam_lech=0 if tr is None else len(tr['camera']), **e))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    json.dump(rows, open(Path(a.out) / 'uoc_luong_theo_canh.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    by = defaultdict(list)
    for r in rows:
        by[r['tag']].append(r)
    L = ['| Kịch bản | Góc thật | Cảnh có θ̂ trung vị | θ̂ trung vị (TB ± ĐLC, đã đổi về dấu +) | Sai số tuyệt đối trung vị | Còn lệch sau sửa ≤1° | Cảnh báo động | θ̂ lúc báo (TB, dấu +) |',
         '|---|---|---|---|---|---|---|---|']
    for tag in ['goc', 'co_san_2', 'co_san_5', 'dot_ngot_1', 'dot_ngot_2', 'dot_ngot_5', 'mot_cam_2', 'mot_cam_5', 'tam_thoi_5']:
        g = by.get(tag, [])
        if not g:
            continue
        ang = max(abs(r['goc_that']) for r in g)
        s = lambda r: 1.0 if r['goc_that'] >= 0 else -1.0
        tv = [(r['trung_vi'] * s(r), r['trung_vi'] - r['goc_that']) for r in g if r['trung_vi'] is not None]
        bd = [r['bao_dong'] * s(r) for r in g if r['bao_dong'] is not None]
        if tv:
            v = np.array([x for x, _ in tv]); err = np.abs([e for _, e in tv])
            L.append(f"| {tag} | {ang:g}° | {len(tv)}/{len(g)} | {v.mean():+.2f} ± {v.std():.2f} | {np.median(err):.2f}° | "
                     f"{int(np.sum(err <= 1))}/{len(tv)} | {len(bd)}/{len(g)} | {np.mean(bd) if bd else float('nan'):+.2f} |")
    txt = '\n'.join(L)
    (Path(a.out) / 'uoc_luong.md').write_text(txt, encoding='utf-8')
    print(txt)


if __name__ == '__main__':
    main()
