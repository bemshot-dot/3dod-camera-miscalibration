"""Ước lượng góc lệch yaw cho CẢ CẢNH bằng H2 (trung bình có trọng số theo nghịch đảo phương sai), chỉ CPU.

Với mỗi (kịch bản, cảnh):
  - khớp H2 từng khung (y như bộ giám sát),
  - gộp mọi khung từ `--tu-khung` (mặc định: khung lệch thật, coi như đã biết lúc lệch — chế độ "ngoại tuyến"),
  - θ̂_xe  : gộp cả 6 camera (giả thuyết cả xe lệch cùng một góc),
  - θ̂_cam : gộp riêng từng camera.
Quyết định sửa: chỉ sửa khi |θ̂| / SE > --z (mặc định 3), để không "sửa hỏng" cảnh không lệch.

Chạy:  python uoc_luong_canh.py --results ../ket_qua_vast --meta ../ket_qua_vast/goi/ket_qua_val/meta_val.json
"""
import argparse
import gzip
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE.parent))
import phat_hien_lech as P  # noqa: E402
import uoc_luong_lech_h2_camera as H2  # noqa: E402
import meta_gon  # noqa: E402
from giam_sat_val import H2_ARGS  # noqa: E402

_META = None


def _init(path):
    global _META
    _META = meta_gon.nap(path)


def doc(path):
    op = gzip.open if str(path).endswith('.gz') else open
    with op(path, 'rt', encoding='utf-8') as f:
        return json.load(f)['results']


def chay_tag(job):
    tag, path = job
    preds = doc(path)
    a = argparse.Namespace(**H2_ARGS)
    out = {}
    for sc, toks in _META.scenes(preds).items():
        if len(toks) < 3:
            continue
        out[sc] = [dict(idx=f['idx'], fits={c: list(v) for c, v in f['fits'].items()}) for f in H2.scene_fits(_META, preds, toks, a)]
    return tag, out


def gop(frames, cams, s2_floor, tu=0, den=10 ** 9):
    w = t = 0.0
    for f in frames:
        if not (tu <= f['idx'] < den):
            continue
        for c in cams:
            if c in f['fits']:
                th, cvar, s2 = f['fits'][c]
                wi = 1.0 / (cvar * max(s2, s2_floor))
                w += wi; t += wi * th
    if w == 0:
        return None, None
    m = t / w
    return m, math.degrees(1 / math.sqrt(w))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', required=True)
    ap.add_argument('--meta', required=True)
    ap.add_argument('--tags', default='goc,co_san_2,co_san_5,dot_ngot_2,dot_ngot_5,mot_cam_5,tam_thoi_5')
    ap.add_argument('--out', default='.')
    ap.add_argument('--jobs', type=int, default=6)
    a = ap.parse_args()
    tags = a.tags.split(',')
    jobs = []
    for t in tags:
        p = Path(a.results) / t / 'results_nusc.json.gz'
        if not p.exists():
            p = Path(a.results) / t / 'results_nusc.json'
        jobs.append((t, str(p)))
    with ProcessPoolExecutor(min(a.jobs, len(jobs)), initializer=_init, initargs=(a.meta,)) as ex:
        fits = dict(ex.map(chay_tag, jobs))
    # sàn phương sai như bộ giám sát: phân vị 25 của s2 trên `goc`
    s2_floor = float(np.percentile([v[2] for fr in fits['goc'].values() for f in fr for v in f['fits'].values()], 25))
    rows = []
    for t in tags:
        truth = json.load(open(Path(a.results) / t / 'kich_ban.json', encoding='utf-8'))['canh']
        for sc, fr in fits[t].items():
            tr = truth.get(sc)
            tu = tr['khung_lech'] if tr else 0
            den = (tr or {}).get('khung_het') or 10 ** 9
            m, se = gop(fr, P.CAMS, s2_floor, tu, den)
            per = {}
            for c in P.CAMS:
                mc, sec = gop(fr, [c], s2_floor, tu, den)
                per[c] = None if mc is None else [round(mc, 3), round(sec, 3)]
            # bền hơn: gộp 6 camera trong từng khung, rồi lấy trung vị theo khung
            pf = [gop([f], P.CAMS, s2_floor, tu, den)[0] for f in fr]
            pf = [x for x in pf if x is not None]
            rows.append(dict(tag=t, scene=sc, goc_that=tr['goc'] if tr else 0.0,
                             theta_tv=None if len(pf) < 3 else round(float(np.median(pf)), 3), so_khung_dung=len(pf),
                             mad_tv=None if len(pf) < 3 else round(float(1.4826 * np.median(np.abs(np.array(pf) - np.median(pf))) / math.sqrt(len(pf))), 3),
                             camera_that=tr['camera'] if tr else [], khung_lech=tu,
                             theta_xe=None if m is None else round(m, 3), se_xe=None if se is None else round(se, 3),
                             theta_cam=per))
    Path(a.out).mkdir(parents=True, exist_ok=True)
    json.dump(dict(s2_floor=s2_floor, rows=rows), open(Path(a.out) / 'uoc_luong_canh.json', 'w', encoding='utf-8'),
              ensure_ascii=False)
    print('xong', len(rows), 'cặp')


if __name__ == '__main__':
    main()
