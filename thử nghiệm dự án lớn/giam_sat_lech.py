"""Bộ giám sát lệch camera gộp H1 + H2.

- H1 (lệch ĐỘT NGỘT): CUSUM trên trung vị lệch phương vị của mọi vật đứng yên giữa hai khung liên tiếp
  (như phat_hien_lech.py với --static-only --no-prop). Bắt cú nhảy lúc camera vừa bị va.
- H2 (lệch KÉO DÀI, kể cả có sẵn từ đầu): ước lượng góc lệch riêng từng camera bằng hồi quy, trượt 10 khung
  (như uoc_luong_lech_h2_camera.py, có lọc rẽ gắt). Cho biết camera nào lệch và lệch bao nhiêu.
- Báo động chung = lần báo sớm nhất của hai nhánh. Camera nghi lệch lấy từ H2 nếu có.

Ngưỡng của cả hai nhánh chọn trên train_base (không lệch). Chạy:
    python giam_sat_lech.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_giam_sat
"""
import argparse
import json
from pathlib import Path

import numpy as np

import phat_hien_lech as P
import uoc_luong_lech_h2_camera as H2
from uoc_luong_lech_h2 import true_angle

FRAME_SEC = 0.5


def h1_signal(meta, preds, toks):
    a = argparse.Namespace(score=0.3, match=4.0, rmin=8.0, rmax=45.0, static_only=True, vmax=1.0, min_pairs=3, no_prop=True)
    rows = P.scene_signal(meta, preds, toks, a)
    return np.array([r['ALL'] for r in rows]), np.array([r['n_ALL'] for r in rows]), np.array([r['idx'] for r in rows])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--results', required=True)
    ap.add_argument('--dataroot', required=True)
    ap.add_argument('--out', default='ket_qua_giam_sat')
    ap.add_argument('--calib-tags', default='train_base')
    ap.add_argument('--margin', type=float, default=1.2)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)

    meta = P.NuscMeta(a.dataroot)
    runs = {f.parent.name: json.load(open(f, encoding='utf-8'))['results'] for f in sorted(Path(a.results).glob('*/results_nusc.json'))}
    runs = {t: v for t, v in runs.items() if not t.startswith('nomem')}  # bộ giám sát dành cho mô hình chạy bình thường (có bộ nhớ)
    calib = [t for t in a.calib_tags.split(',') if t in runs]

    # ---------- H1: chuẩn hoá theo số cặp, CUSUM, ngưỡng trên dữ liệu hiệu chỉnh ----------
    NMAX, ZCLIP, K = 30, 4.0, 0.5
    h1 = {t: {sc: h1_signal(meta, p, toks) for sc, toks in meta.scenes(p).items()} for t, p in runs.items()}
    v = np.concatenate([x * np.sqrt(np.minimum(n, NMAX)) for t in calib for x, n, _ in h1[t].values()])
    v = v[np.isfinite(v)]
    scale = max(1.4826 * float(np.median(np.abs(v - np.median(v)))), 0.05)
    z1 = lambda x, n: np.clip(np.nan_to_num(x * np.sqrt(np.minimum(n, NMAX)) / scale), -ZCLIP, ZCLIP)
    h1_thr = a.margin * max(P.cusum(z1(x, n), K)[0].max() for t in calib for x, n, _ in h1[t].values())

    # ---------- H2 theo camera ----------
    ha = argparse.Namespace(score=0.3, match=4.0, rmin=6.0, rmax=45.0, vmax=1.0, min_move=1.0, min_pairs=5,
                            min_frames=4, window=10, turn_max=5.0, turn_cooldown=4, se_max=1.0)
    h2 = {t: {sc: H2.scene_fits(meta, p, toks, ha) for sc, toks in meta.scenes(p).items()} for t, p in runs.items()}
    s2_floor = float(np.percentile([f['fits'][c][2] for t in calib for s in h2[t].values() for f in s for c in f['fits']], 25))

    def zcam(series, c):
        _, _, thw, zw, n, sew = H2.track(series, c, s2_floor, ha.window)
        return thw, np.where((n >= ha.min_frames) & (sew <= ha.se_max), np.abs(zw), 0.0)
    h2_thr = a.margin * max(zcam(s, c)[1].max() for t in calib for s in h2[t].values() for c in P.CAMS)
    print(f'Ngưỡng H1 (CUSUM) = {h1_thr:.2f}; ngưỡng H2 (|z| trượt) = {h2_thr:.2f}')

    rows = []
    for tag in runs:
        ang, onset = true_angle(tag)
        cam_true = 'CAM_FRONT' if 'front' in tag else ('cả xe' if ang else '–')
        for sc in h1[tag]:
            x, n, idx = h1[tag][sc]
            stat = P.cusum(z1(x, n), K)[0]
            al1 = P.first_alarm(stat, h1_thr)
            f1 = int(idx[al1]) if al1 is not None else None
            series = h2[tag][sc]
            idx2 = [f['idx'] for f in series]
            f2, cam2, th2 = None, None, None
            for c in P.CAMS:
                thw, zz = zcam(series, c)
                hit = np.nonzero(zz > h2_thr)[0]
                if len(hit) and (f2 is None or idx2[hit[0]] < f2):
                    f2, cam2, th2 = idx2[hit[0]], c, float(thw[hit[0]])
            cands = [(f, s) for f, s in [(f1, 'H1'), (f2, 'H2')] if f is not None]
            fa, src = min(cands) if cands else (None, None)
            row = dict(tag=tag, scene=sc, goc_that=ang, khung_lech=onset, camera_that=cam_true,
                       H1=f1, H2=f2, H2_camera=cam2, H2_goc=None if th2 is None else round(th2, 2), bao_dong=fa, nhanh=src)
            if ang is None:
                row['ket_qua'] = 'BÁO NHẦM' if fa is not None else 'đúng (không báo)'
            elif fa is None:
                row['ket_qua'] = 'bỏ sót'
            elif onset is not None and fa < onset:
                row['ket_qua'] = 'BÁO TRƯỚC KHI LỆCH'
            else:
                row['ket_qua'] = f'phát hiện, trễ {fa - (onset or 0)} khung ({(fa - (onset or 0)) * FRAME_SEC:.1f} s)'
            rows.append(row)

    import pandas as pd
    res = pd.DataFrame(rows)
    res.to_csv(out / 'ket_qua_giam_sat.csv', index=False, encoding='utf-8-sig')
    cell = lambda v: '–' if v is None or (isinstance(v, float) and np.isnan(v)) else str(int(v)) if isinstance(v, (int, float, np.integer)) else str(v)
    lines = ['# Bộ giám sát gộp H1 + H2', '', f'Ngưỡng H1 = {h1_thr:.2f}, ngưỡng H2 = {h2_thr:.2f} (chọn trên {", ".join(calib)}).', '',
             '| Lần chạy | Cảnh | Lệch thật | Từ khung | H1 báo (khung) | H2 báo (khung, camera, góc) | Báo động chung | Kết quả |',
             '|---|---|---|---|---|---|---|---|']
    for r in res.itertuples():
        h2s = '–' if pd.isna(r.H2) else f'{int(r.H2)}, {r.H2_camera}, {r.H2_goc:+.1f}°'
        lines.append(f"| {r.tag}{' (hiệu chỉnh)' if r.tag in calib else ''} | {r.scene} | "
                     f"{'–' if pd.isna(r.goc_that) else f'{r.goc_that:g}° ({r.camera_that})'} | {cell(r.khung_lech)} | "
                     f"{cell(r.H1)} | {h2s} | {cell(r.bao_dong)}{'' if pd.isna(r.bao_dong) else ' (' + r.nhanh + ')'} | {r.ket_qua} |")
    ev = res[~res.tag.isin(calib)]
    n_fa = int((ev.ket_qua == 'BÁO NHẦM').sum()) + int((ev.ket_qua == 'BÁO TRƯỚC KHI LỆCH').sum())
    n_det = int(ev.ket_qua.str.startswith('phát hiện').sum()); n_need = int(ev.goc_that.notna().sum())
    lines += ['', f'Tổng trên các lần chạy đánh giá: phát hiện {n_det}/{n_need} trường hợp có lệch; báo nhầm hoặc báo sớm: {n_fa}.']
    (out / 'tom_tat_giam_sat.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
