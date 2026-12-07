"""H2 theo từng camera: ước lượng góc lệch yaw riêng cho mỗi camera, để bắt trường hợp chỉ một camera bị lệch.

Khác uoc_luong_lech_h2.py ở đâu
-------------------------------
- uoc_luong_lech_h2.py khớp MỘT góc θ cho cả xe: khi chỉ CAM_FRONT lệch, 5 camera còn lại kéo θ̂ về gần 0.
- Ở đây, mỗi khung, mỗi camera khớp riêng δ_i = c_k + θ_k · a_i chỉ với các vật nằm trong vùng nhìn của camera k
  (a_i = (p_i · v) / r_i², xem uoc_luong_lech_h2.py). Trong một camera, a_i vẫn thay đổi theo khoảng cách nên
  tách được c_k và θ_k.
- Ngoài θ̂ cộng dồn từ đầu cảnh còn có θ̂ TRƯỢT (chỉ W khung dùng được gần nhất), để theo kịp khi camera vừa lệch.

Báo động: camera k báo khi |θ̂_k| / SE_k (trượt) vượt ngưỡng chung h, chọn trên dữ liệu không lệch (train_base).
Camera nghi bị lệch = camera báo động đầu tiên (hoặc có |z| lớn nhất ở cuối cảnh).

Cách chạy
---------
    python uoc_luong_lech_h2_camera.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_h2_camera
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from phat_hien_lech import NuscMeta, CAMS, wrap_deg
from uoc_luong_lech_h2 import true_angle


# ---------------------------------------------------------------- dữ liệu từng khung
def frame_pairs(meta, preds, tok_prev, tok, a):
    """Các cặp vật đứng yên khớp giữa khung t-1 và t: (δ rad, a_i, camera). None nếu xe gần như đứng yên."""
    P = [b for b in preds.get(tok_prev, []) if b['detection_score'] >= a.score]
    Q = [b for b in preds.get(tok, []) if b['detection_score'] >= a.score]
    R_t, e_t = meta.ego[tok]
    _, e_p = meta.ego[tok_prev]
    v = (R_t.T @ (e_p - e_t))[:2]
    if float(np.hypot(*v)) < a.min_move:
        return None
    static = lambda b: np.all(np.isfinite(b.get('velocity', [0, 0])[:2])) and np.hypot(*b.get('velocity', [0, 0])[:2]) <= a.vmax
    used, out = set(), []
    for p in sorted(P, key=lambda b: -b['detection_score']):
        if not static(p):
            continue
        g = p['translation']
        best, bd = None, a.match
        for j, q in enumerate(Q):
            if j in used or q['detection_name'] != p['detection_name'] or not static(q):
                continue
            dist = math.hypot(q['translation'][0] - g[0], q['translation'][1] - g[1])
            if dist < bd:
                best, bd = j, dist
        if best is None:
            continue
        used.add(best)
        pa = (R_t.T @ (np.asarray(g, float) - e_t))
        pb = (R_t.T @ (np.asarray(Q[best]['translation'], float) - e_t))
        r = float(np.hypot(pb[0], pb[1]))
        if not (a.rmin <= r <= a.rmax):
            continue
        cam = meta.camera_of(tok, pb)
        if cam is None:
            continue
        delta = math.radians(wrap_deg(math.degrees(math.atan2(pb[1], pb[0]) - math.atan2(pa[1], pa[0]))))
        out.append((delta, float(pb[:2] @ v) / r ** 2, cam))
    return out


def joint_fit(y, x, cams, min_pairs):
    """Khớp chung cho cả xe: y_i = c + θ_{cam(i)} · x_i.

    Một hệ số tự do c chung (phần xoay thay đổi giữa hai khung, xác định nhờ vật ở mọi phía), mỗi camera một độ dốc.
    Khớp riêng từng camera không được: trong một camera mọi vật cùng một phía nên c và θ gần như trùng nhau.
    Loại ngoại lai > 3 MAD hai lần. Trả về dict camera -> (θ độ, phương sai θ theo radian²).
    """
    use = [c for c in CAMS if np.sum(cams == c) >= min_pairs]
    if not use:
        return {}
    m = np.isin(cams, use)
    y, x, cams = y[m], x[m], cams[m]
    X = np.zeros((len(y), 1 + len(use)))
    X[:, 0] = 1.0
    for j, c in enumerate(use):
        X[cams == c, 1 + j] = x[cams == c]
    keep = np.ones(len(y), bool)
    for _ in range(2):
        coef, *_ = np.linalg.lstsq(X[keep], y[keep], rcond=None)
        res = y - X @ coef
        keep = np.abs(res) <= 3 * (1.4826 * np.median(np.abs(res[keep])) + 1e-6)
    Xk, yk = X[keep], y[keep]
    if len(yk) <= X.shape[1] + 2:
        return {}
    coef, *_ = np.linalg.lstsq(Xk, yk, rcond=None)
    s2 = float(np.sum((yk - Xk @ coef) ** 2) / (len(yk) - X.shape[1]))
    try:
        cov = np.linalg.inv(Xk.T @ Xk)
    except np.linalg.LinAlgError:
        return {}
    fits = {}
    for j, c in enumerate(use):
        if np.sum(cams[keep] == c) >= min_pairs and cov[1 + j, 1 + j] > 0:
            fits[c] = (math.degrees(coef[1 + j]), cov[1 + j, 1 + j], s2)
    return fits


def scene_fits(meta, preds, toks, a):
    """Mỗi khung: dict camera -> (θ, hệ số phương sai, s2) cho các camera đủ dữ liệu.

    Bỏ khung xe đang rẽ gắt (> turn_max °/khung) và `turn_cooldown` khung ngay sau đó: trên cả train_base và val,
    các khung sau khi rẽ gắt có tỉ lệ |z| > 4 cao gấp 2–3 lần (có thể do bộ nhớ của mô hình "lắng lại" sau khi rẽ).
    """
    yaw = [math.degrees(math.atan2(meta.ego[t][0][1, 0], meta.ego[t][0][0, 0])) for t in toks]
    dyaw = [0.0] + [abs(wrap_deg(yaw[k] - yaw[k - 1])) for k in range(1, len(toks))]
    out = []
    for k in range(1, len(toks)):
        if any(dyaw[j] > a.turn_max for j in range(max(1, k - a.turn_cooldown), k + 1)):
            out.append(dict(idx=k, fits={}))
            continue
        pairs = frame_pairs(meta, preds, toks[k - 1], toks[k], a)
        fits = {}
        if pairs:
            y = np.array([d for d, _, _ in pairs]); x = np.array([v for _, v, _ in pairs])
            cams = np.array([c for _, _, c in pairs])
            fits = joint_fit(y, x, cams, a.min_pairs)
        out.append(dict(idx=k, fits=fits))
    return out


# ---------------------------------------------------------------- cộng dồn / trượt
def track(series, cam, s2_floor, window):
    """θ̂ và z = θ̂/SE cho một camera: cộng dồn từ đầu và trượt trên `window` khung dùng được gần nhất."""
    hist = []  # (θ, w)
    th_c, z_c, th_w, z_w, n_used, se_w = [], [], [], [], [], []
    for f in series:
        if cam in f['fits']:
            th, cvar, s2 = f['fits'][cam]
            hist.append((th, 1.0 / (cvar * max(s2, s2_floor))))  # trọng số = 1 / phương sai của θ (radian²)
        def agg(h):
            if not h:
                return np.nan, 0.0, np.inf
            w = np.array([x[1] for x in h]); t = np.array([x[0] for x in h])
            m = float(np.sum(w * t) / np.sum(w)); se = math.degrees(1 / math.sqrt(np.sum(w)))
            return m, m / se, se
        m, z, _ = agg(hist); th_c.append(m); z_c.append(z)
        m, z, se = agg(hist[-window:]); th_w.append(m); z_w.append(z); se_w.append(se)
        n_used.append(len(hist))
    return np.array(th_c), np.array(z_c), np.array(th_w), np.array(z_w), np.array(n_used), np.array(se_w)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--results', required=True)
    ap.add_argument('--dataroot', required=True)
    ap.add_argument('--out', default='ket_qua_h2_camera')
    ap.add_argument('--calib-tags', default='train_base')
    ap.add_argument('--score', type=float, default=0.3)
    ap.add_argument('--match', type=float, default=4.0)
    ap.add_argument('--rmin', type=float, default=6.0)
    ap.add_argument('--rmax', type=float, default=45.0)
    ap.add_argument('--vmax', type=float, default=1.0)
    ap.add_argument('--min-move', type=float, default=1.0)
    ap.add_argument('--min-pairs', type=int, default=5, help='số cặp tối thiểu cho một camera trong một khung')
    ap.add_argument('--min-frames', type=int, default=4, help='số khung dùng được tối thiểu trước khi được báo động')
    ap.add_argument('--window', type=int, default=10, help='số khung dùng được cho θ̂ trượt')
    ap.add_argument('--margin', type=float, default=1.2)
    ap.add_argument('--turn-max', type=float, default=5.0, help='bỏ khung xe quay hơn bao nhiêu độ mỗi khung')
    ap.add_argument('--turn-cooldown', type=int, default=4, help='bỏ thêm bao nhiêu khung sau khi rẽ gắt (0 = tắt)')
    ap.add_argument('--se-max', type=float, default=1.0,
                    help='chỉ báo động khi sai số chuẩn của θ̂ trượt ≤ giá trị này (độ). Camera bên hông thường không đạt: '
                         'khi xe đi thẳng, vật bên hông gần như không đổi phương vị vì lệch camera')
    a = ap.parse_args()

    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    meta = NuscMeta(a.dataroot)
    runs = {f.parent.name: json.load(open(f, encoding='utf-8'))['results']
            for f in sorted(Path(a.results).glob('*/results_nusc.json'))}
    print('Đang khớp hồi quy theo từng camera cho', len(runs), 'lần chạy...')
    ser = {t: {sc: scene_fits(meta, p, toks, a) for sc, toks in meta.scenes(p).items()} for t, p in runs.items()}

    calib = [t for t in a.calib_tags.split(',') if t in ser]
    assert calib, 'Thiếu dữ liệu hiệu chỉnh'
    s2_all = [f['fits'][c][2] for t in calib for s in ser[t].values() for f in s for c in f['fits']]
    s2_floor = float(np.percentile(s2_all, 25))

    def zstat(series, cam):
        _, _, _, zw, n, sew = track(series, cam, s2_floor, a.window)
        ok = (n >= a.min_frames) & (sew <= a.se_max)  # chỉ xét khi camera có đủ thông tin
        return np.where(ok, np.abs(zw), 0.0)

    # Một ngưỡng chung cho mọi camera: lớn nhất trên dữ liệu không lệch, nhân margin
    h = a.margin * max(zstat(s, c).max() for t in calib for s in ser[t].values() for c in CAMS)
    print(f'Ngưỡng |z| (trượt {a.window} khung, chung mọi camera) = {h:.2f}')

    rows = []
    for tag, scenes in ser.items():
        ang, onset = true_angle(tag)
        cam_true = 'CAM_FRONT' if 'front' in tag else ('ALL' if ang is not None else None)
        for sc, s in scenes.items():
            idx = np.array([f['idx'] for f in s])
            first = {}
            last = {}
            for c in CAMS:
                thc, zc, thw, zw, n, sew = track(s, c, s2_floor, a.window)
                zz = np.where((n >= a.min_frames) & (sew <= a.se_max), np.abs(zw), 0.0)
                hit = np.nonzero(zz > h)[0]
                if len(hit):
                    first[c] = int(idx[hit[0]])
                last[c] = (thc[-1], zc[-1], thw[-1])
            flagged = sorted(first, key=first.get)
            top_end = max(CAMS, key=lambda c: abs(last[c][1]) if np.isfinite(last[c][1]) else -1)
            first_frame = first[flagged[0]] if flagged else None
            row = dict(tag=tag, scene=sc, goc_that=ang, khung_lech=onset, camera_that=cam_true,
                       camera_bao_dau=flagged[0] if flagged else None, khung_bao_dau=first_frame,
                       so_camera_bao=len(flagged), camera_z_lon_nhat_cuoi=top_end,
                       **{f'theta_{c}': round(float(last[c][2]), 2) if np.isfinite(last[c][2]) else None for c in CAMS})
            if ang is None:
                row['bao_nham'] = bool(flagged)
            else:
                row['bao_nham'] = first_frame is not None and onset is not None and first_frame < onset
                row['phat_hien'] = first_frame is not None and (onset is None or first_frame >= onset)
                row['do_tre_khung'] = (first_frame - onset) if row['phat_hien'] and onset is not None else None
                if cam_true == 'CAM_FRONT':
                    row['dung_camera'] = flagged[:1] == ['CAM_FRONT']
            rows.append(row)

            # đồ thị: θ̂ trượt của 6 camera và thống kê z
            fig, ax = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
            colors = dict(zip(CAMS, ['#c94a12', '#2459c4', '#0d8f7d', '#7a4cc2', '#b8860b', '#555555']))
            for c in CAMS:
                thc, zc, thw, zw, n, sew = track(s, c, s2_floor, a.window)
                lw = 2.4 if c == 'CAM_FRONT' else 1.2
                ax[0].plot(idx, thw, color=colors[c], lw=lw, label=c)
                ax[1].plot(idx, np.where((n >= a.min_frames) & (sew <= a.se_max), np.abs(zw), np.nan), color=colors[c], lw=lw)
            if ang is not None:
                ax[0].axhline(ang, color='#c94a12', ls=':', lw=1)
            ax[0].axhline(0, color='#444', lw=0.8)
            ax[1].axhline(h, color='#c94a12', ls='--', lw=1, label='ngưỡng')
            for axx in ax:
                if onset:
                    axx.axvline(onset, color='#c94a12', lw=1)
                if first_frame is not None:
                    axx.axvline(first_frame, color='#1d7f47', ls='--', lw=1.5)
                axx.grid(alpha=0.3)
            ax[0].set_ylabel(f'θ̂ trượt {a.window} khung (độ)')
            lim = max(3, (ang or 0) * 1.6); ax[0].set_ylim(-lim, lim)
            ax[1].set_ylabel('|θ̂| / SE'); ax[1].set_xlabel('Khung thứ')
            ax[0].legend(fontsize=8, ncol=3, loc='upper left'); ax[1].legend(fontsize=8, loc='upper left')
            fig.suptitle(f'H2 theo camera | {tag} | {sc} | báo đầu: {flagged[0] if flagged else "không"}')
            fig.tight_layout(); fig.savefig(out / f'{tag}__{sc}.png', dpi=110); plt.close(fig)

    res = pd.DataFrame(rows)
    res.to_csv(out / 'ket_qua_h2_camera.csv', index=False, encoding='utf-8-sig')
    lines = ['# H2 theo từng camera', '', f'Ngưỡng |z| = {h:.2f} (θ̂ trượt {a.window} khung, chung mọi camera, chọn trên {", ".join(calib)}).', '',
             '| Lần chạy | Góc thật | Camera lệch thật | Camera báo đầu (khung), từng cảnh | Số camera báo | θ̂ CAM_FRONT cuối | θ̂ trung bình 5 camera còn lại |',
             '|---|---|---|---|---|---|---|']
    others = [c for c in CAMS if c != 'CAM_FRONT']
    for tag, g in res.groupby('tag', sort=False):
        first_s = '; '.join(f"{r.camera_bao_dau} ({int(r.khung_bao_dau)})" if pd.notna(r.khung_bao_dau) else 'không' for r in g.itertuples())
        nf = '; '.join(str(int(x)) for x in g['so_camera_bao'])
        tf = '; '.join('–' if pd.isna(x) else f'{x:+.2f}' for x in g['theta_CAM_FRONT'])
        to = '; '.join('–' if np.isnan(v) else f'{v:+.2f}' for v in g[[f'theta_{c}' for c in others]].astype(float).mean(axis=1, skipna=True))
        lines.append(f"| {tag}{' (hiệu chỉnh)' if tag in calib else ''} | "
                     f"{'–' if pd.isna(g.goc_that.iloc[0]) else f'{g.goc_that.iloc[0]:g}°'} | {g.camera_that.iloc[0] or '–'} | "
                     f"{first_s} | {nf} | {tf} | {to} |")
    (out / 'tom_tat_h2_camera.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
