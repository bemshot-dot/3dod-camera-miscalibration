"""Phân tích không cần nhãn: so dự đoán của một kịch bản lệch với dự đoán của `goc` (cùng mô hình, calib đúng).

Laptop không có nhãn nuScenes trainval, nên dùng dự đoán `goc` làm mốc: với mỗi hộp `goc` (điểm ≥ 0,3) tìm hộp
cùng lớp gần nhất của kịch bản kia (≤ 4 m). Hai đại lượng theo từng (cảnh, khung):
  dich  độ dời trung vị (m) của các hộp ghép được        → lỗi vị trí do lệch
  mat   tỉ lệ hộp `goc` không ghép được                  → vật "biến mất" / đổi chỗ quá xa
Không phải mAP, nhưng không cần nhãn và tính được trên cả 150 cảnh, theo từng khung.

Hai câu hỏi:
  1. tam_thoi_5 (lệch khung 15–19 rồi trở lại đúng): lỗi có kéo dài sang khung 20+ không?  (bộ nhớ thời gian)
  2. co_san_5 → co_san_5_sua: cải thiện theo từng cảnh, cảnh được sửa vs không.

    python so_voi_goc.py
"""
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V = HERE.parent / 'ket_qua_vast'
SUA = HERE / 'ket_qua' / 'ket_qua_sua'
SCORE, MATCH = 0.3, 4.0


def doc(p):
    p = Path(p)
    if not p.exists():
        p = p.with_suffix(p.suffix + '.gz')
    op = gzip.open if str(p).endswith('.gz') else open
    with op(p, 'rt', encoding='utf-8') as f:
        return json.load(f)['results']


def canh_va_khung():
    import sys
    sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent.parent))
    import meta_gon
    m = meta_gon.nap(HERE.parent / 'ket_qua_vast/goi/ket_qua_val/meta_val.json')
    return m.scenes({t: 1 for t in m.ego})


def so(A, B):
    """A = hộp goc, B = hộp kịch bản. Trả (độ dời trung vị, tỉ lệ mất, số hộp A)."""
    A = [a for a in A if a['detection_score'] >= SCORE]
    B = [b for b in B if b['detection_score'] >= SCORE]
    if not A:
        return None
    d = []
    for a in A:
        best = MATCH
        for b in B:
            if b['detection_name'] != a['detection_name']:
                continue
            x = math.hypot(a['translation'][0] - b['translation'][0], a['translation'][1] - b['translation'][1])
            best = min(best, x)
        d.append(best)
    d = np.array(d)
    ok = d < MATCH
    return (float(np.median(d[ok])) if ok.any() else MATCH, float(1 - ok.mean()), len(A))


def main():
    scenes = canh_va_khung()
    goc = doc(V / 'goc/results_nusc.json')
    out = {}

    # ---- 1. tam_thoi_5 theo khung
    tt = doc(V / 'tam_thoi_5/results_nusc.json')
    dn5 = doc(V / 'dot_ngot_5/results_nusc.json')
    kb_tt = json.load(open(V / 'tam_thoi_5/kich_ban.json', encoding='utf-8'))['canh']
    prof = {'tam_thoi_5': defaultdict(list), 'dot_ngot_5': defaultdict(list)}
    for sc, toks in scenes.items():
        if sc not in kb_tt:
            continue
        for k, t in enumerate(toks):
            for tag, P in [('tam_thoi_5', tt), ('dot_ngot_5', dn5)]:
                r = so(goc.get(t, []), P.get(t, []))
                if r:
                    prof[tag][k].append(r)
    L = ['## 1. Lệch tạm thời (khung 15–19) – lỗi có kéo dài sang khi calib đã đúng?', '',
         'So với dự đoán `goc` cùng khung, trung bình trên các cảnh. `dot_ngot_5` (lệch từ khung 20 và giữ nguyên) để đối chiếu.', '',
         '| Khung | tam_thoi_5: độ dời (m) | tam_thoi_5: % hộp mất | dot_ngot_5: độ dời (m) | Trạng thái calib của tam_thoi_5 |', '|---|---|---|---|---|']
    tt_rows = []
    for k in range(10, 36):
        a = prof['tam_thoi_5'].get(k, []); b = prof['dot_ngot_5'].get(k, [])
        if not a:
            continue
        da, ma = np.mean([x[0] for x in a]), 100 * np.mean([x[1] for x in a])
        db = np.mean([x[0] for x in b]) if b else float('nan')
        st = 'lệch 5°' if 15 <= k <= 19 else ('đúng (sau lệch)' if k >= 20 else 'đúng')
        tt_rows.append(dict(k=k, dich=round(float(da), 3), mat=round(float(ma), 1), dich_dn5=round(float(db), 3), n=len(a)))
        L.append(f'| {k} | {da:.2f} | {ma:.0f}% | {db:.2f} | {st} |')
    out['tam_thoi_5'] = tt_rows

    # ---- 2. co_san_5 → co_san_5_sua theo cảnh
    cs = doc(V / 'co_san_5/results_nusc.json')
    cs_s = doc(SUA / 'co_san_5_sua/results_nusc.json')
    sua = json.load(open(HERE / 'sua.json', encoding='utf-8'))['co_san_5']
    truth = json.load(open(V / 'co_san_5/kich_ban.json', encoding='utf-8'))['canh']
    rows = []
    for sc, toks in scenes.items():
        r0 = [so(goc.get(t, []), cs.get(t, [])) for t in toks]
        r1 = [so(goc.get(t, []), cs_s.get(t, [])) for t in toks]
        r0 = [x for x in r0 if x]; r1 = [x for x in r1 if x]
        if not r0:
            continue
        g = truth.get(sc, {}).get('goc', 0.0); th = sua.get(sc)
        rows.append(dict(scene=sc, goc_that=g, theta=th, con_lech=round(abs(g - (th or 0)), 2),
                         dich_truoc=round(float(np.mean([x[0] for x in r0])), 3), dich_sau=round(float(np.mean([x[0] for x in r1])), 3),
                         mat_truoc=round(float(np.mean([x[1] for x in r0])), 3), mat_sau=round(float(np.mean([x[1] for x in r1])), 3)))
    out['co_san_5_sua'] = rows
    sua_r = [r for r in rows if r['theta'] is not None]; khong = [r for r in rows if r['theta'] is None]
    L += ['', '## 2. Sửa calib theo từng cảnh (`co_san_5` → `co_san_5_sua`), so với dự đoán `goc`', '',
          '| Nhóm cảnh | Số cảnh | Độ dời trước (m) | Độ dời sau (m) | % hộp mất trước | % hộp mất sau |', '|---|---|---|---|---|---|']
    for ten, g in [('Được sửa', sua_r), ('Không sửa (chưa đủ tin cậy)', khong), ('Tất cả', rows)]:
        L.append(f"| {ten} | {len(g)} | {np.mean([r['dich_truoc'] for r in g]):.2f} | {np.mean([r['dich_sau'] for r in g]):.2f} | "
                 f"{100 * np.mean([r['mat_truoc'] for r in g]):.0f}% | {100 * np.mean([r['mat_sau'] for r in g]):.0f}% |")
    # theo độ lệch còn lại
    L += ['', '| Lệch còn lại sau sửa (cảnh được sửa) | Số cảnh | Độ dời sau (m) | % hộp mất sau |', '|---|---|---|---|']
    for lo, hi in [(0, 1), (1, 2), (2, 3), (3, 99)]:
        g = [r for r in sua_r if lo <= r['con_lech'] < hi]
        if g:
            L.append(f"| {lo}–{hi if hi < 99 else '…'}° | {len(g)} | {np.mean([r['dich_sau'] for r in g]):.2f} | {100 * np.mean([r['mat_sau'] for r in g]):.0f}% |")
    txt = '\n'.join(L)
    (HERE / 'so_voi_goc.md').write_text('# Phân tích không cần nhãn (so với dự đoán `goc`)\n\n' + txt, encoding='utf-8')
    json.dump(out, open(HERE / 'so_voi_goc.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(txt)


if __name__ == '__main__':
    main()
