"""H2: ước lượng góc lệch yaw của camera (kể cả lệch có sẵn từ đầu) từ đầu ra của mô hình 3DOD.

Cơ sở
-----
Giả sử mô hình nhìn mọi vật bị xoay một góc θ quanh xe (camera lệch yaw θ). Với một vật đứng yên, so vị trí
dự đoán ở khung t-1 (đưa sang hệ tọa độ xe ở khung t) và vị trí dự đoán ở khung t:

    b - a = (R_θ - I) · v        với  v = R_t^T (e_{t-1} - e_t)   (quãng xe vừa đi, trong hệ xe khung t)

(các phép xoay 2D giao hoán nên xe rẽ cũng không ảnh hưởng). Đổi sang góc phương vị, với vật ở p = (x, y), r = |p|:

    δ_i ≈ c + θ · a_i,     a_i = (p_i · v) / r_i²        (radian)

- θ (độ dốc): góc lệch **hiện tại** của camera. Chỉ đo được khi xe di chuyển (v ≠ 0); vật phía trước và phía sau
  có a_i trái dấu nên trôi ngược chiều nhau. Đây là giả thuyết H2.
- c (hệ số tự do): phần xoay **thay đổi** giữa hai khung, tức cú nhảy khi camera vừa bị lệch (giả thuyết H1).

Mỗi khung khớp hồi quy tuyến tính có loại ngoại lai cho (c, θ); cộng dồn θ theo trọng số qua các khung để có ước
lượng góc lệch và sai số chuẩn. Báo động khi |θ̂| / SE vượt ngưỡng chọn trên dữ liệu không lệch (train_base).

Chỉ dùng vật gần như đứng yên và không đẩy theo vận tốc dự đoán (xem KET_QUA_SO_BO.md, mục 1).

Cách chạy
---------
    python uoc_luong_lech_h2.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_h2
"""
import argparse
import json
import math
import re
from pathlib import Path

import numpy as np

from phat_hien_lech import NuscMeta, FRAME_SEC, wrap_deg


def frame_fit(meta, preds, tok_prev, tok, a):
    """Khớp δ_i = c + θ·a_i cho một cặp khung. Trả về dict hoặc None nếu không đủ dữ liệu."""
    P = [b for b in preds.get(tok_prev, []) if b['detection_score'] >= a.score]
    Q = [b for b in preds.get(tok, []) if b['detection_score'] >= a.score]
    R_t, e_t = meta.ego[tok]
    _, e_p = meta.ego[tok_prev]
    v = (R_t.T @ (e_p - e_t))[:2]
    d = float(np.hypot(*v))
    if d < a.min_move:
        return None
    to_ego = lambda g: (R_t.T @ (np.asarray(g, float) - e_t))[:2]
    used, rows = set(), []
    for p in sorted(P, key=lambda b: -b['detection_score']):
        vp = np.array(p.get('velocity', [0.0, 0.0])[:2], float)
        if not np.all(np.isfinite(vp)) or np.hypot(*vp) > a.vmax:
            continue
        g = p['translation']
        best, bd = None, a.match
        for j, q in enumerate(Q):
            if j in used or q['detection_name'] != p['detection_name']:
                continue
            vq = np.array(q.get('velocity', [0.0, 0.0])[:2], float)
            if np.all(np.isfinite(vq)) and np.hypot(*vq) > a.vmax:
                continue
            dist = math.hypot(q['translation'][0] - g[0], q['translation'][1] - g[1])
            if dist < bd:
                best, bd = j, dist
        if best is None:
            continue
        used.add(best)
        pa, pb = to_ego(g), to_ego(Q[best]['translation'])
        r = float(np.hypot(*pb))
        if not (a.rmin <= r <= a.rmax):
            continue
        delta = math.radians(wrap_deg(math.degrees(math.atan2(pb[1], pb[0]) - math.atan2(pa[1], pa[0]))))
        rows.append((delta, float(pb @ v) / r ** 2))
    if len(rows) < a.min_pairs:
        return None
    D = np.array(rows)
    y, x = D[:, 0], D[:, 1]
    keep = np.ones(len(y), bool)
    for _ in range(2):  # khớp, bỏ ngoại lai (> 3 MAD), khớp lại
        X = np.c_[np.ones(keep.sum()), x[keep]]
        coef, *_ = np.linalg.lstsq(X, y[keep], rcond=None)
        res = y - (coef[0] + coef[1] * x)
        mad = 1.4826 * np.median(np.abs(res[keep])) + 1e-6
        keep = np.abs(res) <= 3 * mad
        if keep.sum() < a.min_pairs:
            return None
    X = np.c_[np.ones(keep.sum()), x[keep]]
    coef, *_ = np.linalg.lstsq(X, y[keep], rcond=None)
    res = y[keep] - X @ coef
    n = int(keep.sum())
    sxx = float(np.sum((x[keep] - x[keep].mean()) ** 2))
    if sxx <= 0 or n < 4:
        return None
    s2 = float(np.sum(res ** 2) / max(n - 2, 1))
    return dict(c=math.degrees(coef[0]), theta=math.degrees(coef[1]), sxx=sxx, s2=s2, n=n, move=d)


def scene_series(meta, preds, toks, a):
    out = []
    for k in range(1, len(toks)):
        f = frame_fit(meta, preds, toks[k - 1], toks[k], a)
        out.append(dict(idx=k, **(f or dict(c=np.nan, theta=np.nan, sxx=0.0, s2=np.nan, n=0, move=np.nan))))
    return out


def running(series, s2_floor):
    """Ước lượng θ cộng dồn theo trọng số nghịch đảo phương sai, kèm sai số chuẩn và thống kê z = θ̂/SE."""
    num = den = 0.0
    th, se, z = [], [], []
    for f in series:
        if np.isfinite(f['theta']) and f['sxx'] > 0:
            w = f['sxx'] / max(f['s2'], s2_floor)  # 1 / var(θ_t) (theo radian; tỉ lệ không ảnh hưởng z)
            num += w * f['theta']; den += w
        if den > 0:
            m = num / den; s = math.degrees(1 / math.sqrt(den))
            th.append(m); se.append(s); z.append(m / s)
        else:
            th.append(np.nan); se.append(np.nan); z.append(0.0)
    return np.array(th), np.array(se), np.array(z)


def true_angle(tag):
    """(góc thật, khung bắt đầu lệch) suy từ tên tag; (None, None) nếu không lệch."""
    m = re.search(r'(?:yaw|pitch|roll)_\+(\d+)', tag)
    if m:
        return (float(m.group(1)), 0) if int(m.group(1)) > 0 else (None, None)  # lệch từ khung 0
    m = re.search(r'D_(\d+)to(\d+)', tag)
    if m:
        return 5.0, int(m.group(1))
    m = re.search(r'(?:C|pitch|roll)(?:front)?(\d*)_from(\d+)', tag)
    if m:
        return float(m.group(1) or 5), int(m.group(2))
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--results', required=True)
    ap.add_argument('--dataroot', required=True)
    ap.add_argument('--out', default='ket_qua_h2')
    ap.add_argument('--calib-tags', default='train_base')
    ap.add_argument('--score', type=float, default=0.3)
    ap.add_argument('--match', type=float, default=4.0)
    ap.add_argument('--rmin', type=float, default=6.0)
    ap.add_argument('--rmax', type=float, default=45.0)
    ap.add_argument('--vmax', type=float, default=1.0, help='chỉ dùng vật có vận tốc dự đoán nhỏ hơn (m/s)')
    ap.add_argument('--min-move', type=float, default=1.0, help='bỏ khung xe đi ít hơn (m)')
    ap.add_argument('--min-pairs', type=int, default=6)
    ap.add_argument('--min-frames', type=int, default=4, help='không báo động trước khi có đủ số khung dùng được')
    ap.add_argument('--margin', type=float, default=1.2)
    a = ap.parse_args()

    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    meta = NuscMeta(a.dataroot)
    runs = {f.parent.name: json.load(open(f, encoding='utf-8'))['results']
            for f in sorted(Path(a.results).glob('*/results_nusc.json'))}
    ser = {t: {sc: scene_series(meta, p, toks, a) for sc, toks in meta.scenes(p).items()} for t, p in runs.items()}

    calib = [t for t in a.calib_tags.split(',') if t in ser]
    assert calib, 'Thiếu dữ liệu hiệu chỉnh'
    s2_all = [f['s2'] for t in calib for s in ser[t].values() for f in s if np.isfinite(f['s2'])]
    s2_floor = float(np.percentile(s2_all, 25))  # tránh khung "quá tự tin" vì ít vật

    def zmax(series):
        _, _, z = running(series, s2_floor)
        usable = np.cumsum([np.isfinite(f['theta']) for f in series])
        z = np.where(usable >= a.min_frames, np.abs(z), 0)
        return z
    h = a.margin * max(max(zmax(s).max() for s in ser[t].values()) for t in calib)
    print(f'Ngưỡng |z| = {h:.2f} (chọn trên {", ".join(calib)})')

    rows = []
    for tag, scenes in ser.items():
        ang, onset = true_angle(tag)
        for sc, s in scenes.items():
            th, se, z = running(s, s2_floor)
            zz = zmax(s)
            al = int(np.argmax(zz > h)) if (zz > h).any() else None
            al_frame = s[al]['idx'] if al is not None else None
            usable = int(sum(np.isfinite(f['theta']) for f in s))
            row = dict(tag=tag, scene=sc, bo_nho='-' if tag.startswith('nomem') else '+', goc_that=ang, khung_lech=onset,
                       so_khung_dung_duoc=usable, theta_cuoi=round(float(th[-1]), 2) if np.isfinite(th[-1]) else None,
                       se_cuoi=round(float(se[-1]), 2) if np.isfinite(se[-1]) else None, khung_bao_dong=al_frame)
            if ang is None:
                row['bao_nham'] = al_frame is not None
            else:
                row['bao_nham'] = al_frame is not None and onset is not None and al_frame < onset
                row['phat_hien'] = al_frame is not None and (onset is None or al_frame >= onset)
                row['do_tre_khung'] = (al_frame - onset) if row['phat_hien'] and onset is not None else None
            rows.append(row)

            fig, ax = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
            idx = [f['idx'] for f in s]
            ax[0].plot(idx, [f['theta'] for f in s], 'o', ms=3, color='#999', label='θ từng khung')
            ax[0].plot(idx, th, color='#2459c4', lw=2, label='θ̂ cộng dồn')
            ax[0].fill_between(idx, th - 2 * se, th + 2 * se, color='#2459c4', alpha=0.15, label='±2 SE')
            if ang is not None:
                ax[0].axhline(ang, color='#c94a12', ls=':', label=f'góc thật {ang:g}°')
            ax[0].axhline(0, color='#444', lw=0.8)
            ax[0].set_ylabel('Góc lệch ước lượng (độ)')
            ax[0].set_ylim(-max(3, (ang or 0) * 1.6), max(3, (ang or 0) * 1.6))
            ax[1].plot(idx, zz, color='#16202b', label='|θ̂| / SE')
            ax[1].axhline(h, color='#c94a12', ls='--', label='ngưỡng')
            for axx in ax:
                if onset:
                    axx.axvline(onset, color='#c94a12', lw=1)
                if al_frame is not None:
                    axx.axvline(al_frame, color='#1d7f47', ls='--', lw=1.5, label='báo động')
                axx.grid(alpha=0.3)
            ax[0].legend(fontsize=8, loc='upper left'); ax[1].legend(fontsize=8, loc='upper left')
            ax[1].set_xlabel('Khung thứ'); ax[1].set_ylabel('Thống kê z')
            fig.suptitle(f'H2 | {tag} | {sc}'); fig.tight_layout(); fig.savefig(out / f'{tag}__{sc}.png', dpi=110); plt.close(fig)

    res = pd.DataFrame(rows)
    res.to_csv(out / 'ket_qua_h2.csv', index=False, encoding='utf-8-sig')
    lines = ['# H2: ước lượng góc lệch camera', '', f'Ngưỡng |z| = {h:.2f}, chọn trên {", ".join(calib)} (margin {a.margin}).', '',
             '| Lần chạy | Bộ nhớ | Góc thật | Từ khung | θ̂ cuối (± SE), từng cảnh | Báo động (khung), từng cảnh |', '|---|---|---|---|---|---|']
    for tag, g in res.groupby('tag', sort=False):
        th_s = '; '.join(f"{r.theta_cuoi:+.2f} (±{r.se_cuoi:.2f})" if r.theta_cuoi is not None else '–' for r in g.itertuples())
        al_s = '; '.join(str(int(r.khung_bao_dong)) if pd.notna(r.khung_bao_dong) else 'không' for r in g.itertuples())
        lines.append(f"| {tag}{' (hiệu chỉnh)' if tag in calib else ''} | {g.bo_nho.iloc[0]} | "
                     f"{'–' if pd.isna(g.goc_that.iloc[0]) else f'{g.goc_that.iloc[0]:g}°'} | "
                     f"{'–' if pd.isna(g.khung_lech.iloc[0]) else int(g.khung_lech.iloc[0])} | {th_s} | {al_s} |")
    (out / 'tom_tat_h2.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
