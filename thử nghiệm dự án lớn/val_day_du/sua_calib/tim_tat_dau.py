"""Tìm cảnh "xe tạt đầu" trong nuScenes val chỉ từ dự đoán `goc` (không cần nhãn).

Tạt đầu: một xe (car/truck/bus/motorcycle) ở phía trước 3–25 m, lúc đầu ở làn bên (|y| ≥ 2,3 m trong hệ xe mình),
trong ≤ 3 s chuyển vào làn mình (|y| ≤ 1,0 m), còn ego đang chạy (> 2 m/s).
Theo dõi bằng ghép gần nhất giữa hai khung liên tiếp (cùng lớp, ≤ 3 m sau khi bù chuyển động bằng vận tốc dự đoán).

    python tim_tat_dau.py
"""
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE.parent.parent))
import meta_gon  # noqa: E402

LOP = {'car', 'truck', 'bus', 'motorcycle', 'bicycle'}


def main():
    meta = meta_gon.nap(HERE.parent / 'ket_qua_vast/goi/ket_qua_val/meta_val.json')
    with gzip.open(HERE.parent / 'ket_qua_vast/goc/results_nusc.json.gz', 'rt', encoding='utf-8') as f:
        P = json.load(f)['results']
    demo = set(json.load(open(HERE.parent.parent / 'web_val/data.json', encoding='utf-8'))['scenes'])
    found = []
    for sc, toks in meta.scenes(P).items():
        tracks = []  # mỗi track: list (k, x_ego, y_ego, lớp, x_w, y_w)
        prev = []
        for k, t in enumerate(toks):
            R, e = meta.ego[t]
            cur = []
            for b in P.get(t, []):
                if b['detection_score'] < 0.35 or b['detection_name'] not in LOP:
                    continue
                w = np.array(b['translation'], float)
                p = R.T @ (w - e)
                cur.append([b['detection_name'], w[0], w[1], p[0], p[1], b.get('velocity', [0, 0])])
            used = set(); nxt = []
            for tr in prev:
                last = tr[-1]
                best, bj = 3.0, None
                for j, c in enumerate(cur):
                    if j in used or c[0] != last[3]:
                        continue
                    pred_x = last[4] + last[6][0] * .5; pred_y = last[5] + last[6][1] * .5
                    d = math.hypot(c[1] - pred_x, c[2] - pred_y)
                    if d < best:
                        best, bj = d, j
                if bj is not None:
                    used.add(bj); c = cur[bj]; tr.append((k, c[3], c[4], c[0], c[1], c[2], c[5])); nxt.append(tr)
                else:
                    tracks.append(tr)
            for j, c in enumerate(cur):
                if j not in used:
                    nxt.append([(k, c[3], c[4], c[0], c[1], c[2], c[5])])
            prev = nxt
        tracks += prev
        sp = [0.0] + [float(np.linalg.norm(meta.ego[toks[i]][1][:2] - meta.ego[toks[i - 1]][1][:2]) / max(meta.ts[toks[i]] - meta.ts[toks[i - 1]], .1))
                      for i in range(1, len(toks))] if hasattr(meta, 'ts') else None
        for tr in tracks:
            if len(tr) < 4:
                continue
            for i in range(len(tr)):
                k0, x0, y0 = tr[i][:3]
                if not (3 <= x0 <= 25 and abs(y0) >= 2.3):
                    continue
                for j in range(i + 1, min(len(tr), i + 7)):
                    k1, x1, y1 = tr[j][:3]
                    if 2 <= x1 <= 25 and abs(y1) <= 1.0 and np.sign(y0) != 0:
                        v = sp[k1] if sp else None
                        if v is None or v > 2:
                            found.append(dict(scene=sc, lop=tr[i][3], khung_dau=k0, khung_vao=k1, y_truoc=round(y0, 1), y_sau=round(y1, 1),
                                              x=round(x1, 1), toc_do_ego_kmh=None if v is None else round(v * 3.6), demo=sc in demo))
                        break
                else:
                    continue
                break
    found.sort(key=lambda r: (not r['demo'], r['x']))
    for r in found:
        print(r)
    json.dump(found, open(HERE / 'tat_dau.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


if __name__ == '__main__':
    main()
