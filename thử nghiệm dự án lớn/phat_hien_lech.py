"""Phát hiện camera vừa bị lệch yaw, chỉ từ đầu ra của mô hình 3DOD (results_nusc.json).

Ý tưởng
-------
Một vật được dự đoán ở khung t-1 (đẩy tới khung t bằng vận tốc dự đoán) và được dự đoán lại ở khung t
phải nằm ở cùng một chỗ trong hệ tọa độ thế giới. Khi camera đột ngột bị xoay yaw một góc θ, mọi vật
camera đó thấy bị xoay theo, nên **góc phương vị** (nhìn từ xe) của các cặp khớp nhau lệch có hệ thống
về một phía. Bộ nhớ của StreamPETR làm cú nhảy này trải ra vài khung, nên ta **cộng dồn** độ lệch
bằng CUSUM hai phía cho từng camera và cho toàn bộ xe.

Giới hạn: cách này phát hiện **sự thay đổi** calibration (camera bị va khi đang chạy), không phát hiện
được camera đã lệch sẵn từ đầu.

Cách chạy
---------
    python phat_hien_lech.py --results streampetr_results --dataroot D:/3DOD/data/nuscenes --out ket_qua_phat_hien

Thư mục --results chứa các thư mục con <tag>/results_nusc.json (giải nén từ streampetr_results.zip).
Ngưỡng được chọn trên các lần chạy hiệu chỉnh (mặc định: train_base), rồi đánh giá trên các lần chạy còn lại.
Chỉ cần numpy, pandas, matplotlib; đọc trực tiếp các bảng JSON của nuScenes.
"""
import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

CAMS = ['CAM_FRONT', 'CAM_FRONT_RIGHT', 'CAM_BACK_RIGHT', 'CAM_BACK', 'CAM_BACK_LEFT', 'CAM_FRONT_LEFT']
STREAMS = ['ALL'] + CAMS
FRAME_SEC = 0.5  # khung chính nuScenes cách nhau khoảng 0,5 s


def qmat(q):
    """Quaternion (w, x, y, z) -> ma trận xoay 3x3."""
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def wrap_deg(a):
    return (a + 180.0) % 360.0 - 180.0


class NuscMeta:
    """Đọc thứ tự khung, ego pose và calibration camera trực tiếp từ JSON của nuScenes."""

    def __init__(self, dataroot, version='v1.0-mini'):
        d = Path(dataroot) / version
        load = lambda n: json.load(open(d / f'{n}.json', encoding='utf-8'))
        self.sample = {s['token']: s for s in load('sample')}
        self.scene_name = {s['token']: s['name'] for s in load('scene')}
        sensor = {s['token']: s['channel'] for s in load('sensor')}
        calib = {c['token']: c for c in load('calibrated_sensor')}
        ego = {e['token']: e for e in load('ego_pose')}
        self.ego, self.ts, self.cams = {}, {}, defaultdict(dict)
        for sd in load('sample_data'):
            if not sd['is_key_frame']:
                continue
            c = calib[sd['calibrated_sensor_token']]
            ch = sensor[c['sensor_token']]
            tok = sd['sample_token']
            if ch == 'LIDAR_TOP':
                e = ego[sd['ego_pose_token']]
                self.ego[tok] = (qmat(e['rotation']), np.array(e['translation'], float))
                self.ts[tok] = sd['timestamp'] * 1e-6
            elif ch in CAMS:
                self.cams[tok][ch] = dict(R=qmat(c['rotation']), t=np.array(c['translation'], float),
                                          K=np.array(c['camera_intrinsic'], float), w=sd['width'], h=sd['height'])

    def scenes(self, tokens):
        """{tên cảnh: [token theo thứ tự thời gian]} cho các khung có trong tokens."""
        by = defaultdict(list)
        for t in tokens:
            if t in self.sample:
                by[self.scene_name[self.sample[t]['scene_token']]].append(t)
        return {k: sorted(v, key=lambda t: self.sample[t]['timestamp']) for k, v in sorted(by.items())}

    def to_ego(self, tok, p_global):
        R, t = self.ego[tok]
        return R.T @ (np.asarray(p_global, float) - t)

    def camera_of(self, tok, p_ego):
        """Camera nhìn thấy điểm (tâm vật trong hệ xe); vùng chồng lấn thì chọn camera điểm gần giữa ảnh hơn."""
        best, best_off = None, None
        for ch, c in self.cams[tok].items():
            pc = c['R'].T @ (p_ego - c['t'])
            if pc[2] < 1.0:
                continue
            u, v = (c['K'] @ pc)[:2] / pc[2]
            if 0 <= u < c['w'] and 0 <= v < c['h']:
                off = abs(u - c['w'] / 2) / c['w']
                if best is None or off < best_off:
                    best, best_off = ch, off
        return best


def frame_residuals(meta, preds, tok_prev, tok, a):
    """Độ lệch góc phương vị (độ) của các cặp vật khớp giữa khung trước (đẩy tới bằng vận tốc) và khung này."""
    dt = meta.ts[tok] - meta.ts[tok_prev]
    P = [b for b in preds.get(tok_prev, []) if b['detection_score'] >= a.score]
    Q = [b for b in preds.get(tok, []) if b['detection_score'] >= a.score]
    used, out = set(), []
    for p in sorted(P, key=lambda b: -b['detection_score']):
        v = np.array(p.get('velocity', [0.0, 0.0])[:2], float)
        if not np.all(np.isfinite(v)):
            v = np.zeros(2)
        if a.static_only and np.hypot(*v) > a.vmax:
            continue
        g = np.array(p['translation'], float)
        if not a.no_prop:  # với --no-prop: coi vật là đứng yên, không đẩy theo vận tốc dự đoán
            g[:2] += v * dt
        best, bd = None, a.match
        for j, q in enumerate(Q):
            if j in used or q['detection_name'] != p['detection_name']:
                continue
            d = math.hypot(q['translation'][0] - g[0], q['translation'][1] - g[1])
            if d < bd:
                best, bd = j, d
        if best is None:
            continue
        used.add(best)
        e_prev = meta.to_ego(tok, g)
        e_now = meta.to_ego(tok, Q[best]['translation'])
        r = math.hypot(e_now[0], e_now[1])
        if not (a.rmin <= r <= a.rmax):
            continue
        dazi = wrap_deg(math.degrees(math.atan2(e_now[1], e_now[0]) - math.atan2(e_prev[1], e_prev[0])))
        out.append((meta.camera_of(tok, e_now), dazi))
    return out


def scene_signal(meta, preds, toks, a):
    """Mỗi khung, mỗi luồng (ALL và từng camera): trung vị độ lệch góc, NaN nếu quá ít cặp."""
    rows = []
    for k in range(1, len(toks)):
        res = frame_residuals(meta, preds, toks[k - 1], toks[k], a)
        row = {'idx': k}
        for s in STREAMS:
            vals = [d for cam, d in res if s == 'ALL' or cam == s]
            row[s] = float(np.median(vals)) if len(vals) >= a.min_pairs else np.nan
            row[f'n_{s}'] = len(vals)
        rows.append(row)
    return rows


def cusum(x, k):
    """CUSUM hai phía. Trả về (thống kê max(S+, S-), S+, S-). NaN được coi là không có thông tin (0)."""
    sp = sn = 0.0
    stat, SP, SN = [], [], []
    for v in x:
        v = 0.0 if not np.isfinite(v) else v
        sp = max(0.0, sp + v - k)
        sn = max(0.0, sn - v - k)
        SP.append(sp); SN.append(sn); stat.append(max(sp, sn))
    return np.array(stat), np.array(SP), np.array(SN)


def first_alarm(stat, h):
    hit = np.nonzero(stat > h)[0]
    return int(hit[0]) if len(hit) else None


def angle_estimate(x, SP, SN, alarm):
    """Ước lượng góc lệch: cộng các trung vị từ lần cuối CUSUM về 0 (điểm bắt đầu thay đổi) tới hết chuỗi."""
    S = SP if SP[alarm] >= SN[alarm] else SN
    zeros = np.nonzero(S[:alarm + 1] == 0)[0]
    start = int(zeros[-1]) + 1 if len(zeros) else 0
    return float(np.nansum(x[start:])), start


def onset_of(tag):
    """Khung bắt đầu lệch và camera bị lệch, suy từ tên tag (quy ước trong notebook)."""
    m = re.search(r'from(\d+)', tag)
    if m:
        return int(m.group(1)), ('CAM_FRONT' if 'front' in tag else 'ALL'), ('-' if 'nomem' in tag else '+')
    m = re.search(r'D_(\d+)to(\d+)', tag)
    if m:
        return int(m.group(1)), 'ALL', ('-' if 'nomem' in tag else '+')
    return None, None, ('-' if 'nomem' in tag else '+')


def true_angle(tag):
    m = re.search(r'C(?:front)?(\d+)_from', tag)
    if m:
        return float(m.group(1))
    if re.search(r'(^|_)C_from|D_\d+to', tag):
        return 5.0
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--results', required=True, help='thư mục chứa <tag>/results_nusc.json')
    ap.add_argument('--dataroot', required=True, help='thư mục nuScenes (chứa v1.0-mini/)')
    ap.add_argument('--out', default='ket_qua_phat_hien')
    ap.add_argument('--calib-tags', default='train_base', help='các tag dùng để chọn ngưỡng, cách nhau bởi dấu phẩy')
    ap.add_argument('--score', type=float, default=0.3, help='ngưỡng điểm tin cậy của dự đoán')
    ap.add_argument('--match', type=float, default=4.0, help='khoảng cách tối đa (m) để khớp vật giữa hai khung')
    ap.add_argument('--rmin', type=float, default=8.0, help='bỏ vật quá gần (góc phương vị nhiễu)')
    ap.add_argument('--rmax', type=float, default=45.0)
    ap.add_argument('--static-only', action='store_true', help='chỉ dùng vật gần như đứng yên')
    ap.add_argument('--vmax', type=float, default=1.0, help='tốc độ tối đa (m/s) khi dùng --static-only')
    ap.add_argument('--no-prop', action='store_true',
                    help='không đẩy vị trí khung trước theo vận tốc dự đoán (dùng cùng --static-only). '
                         'Lý do: mô hình có bộ nhớ có thể "giải thích" độ trôi do camera lệch thành vận tốc của vật')
    ap.add_argument('--min-pairs', type=int, default=3, help='số cặp tối thiểu để tính trung vị trong một khung')
    ap.add_argument('--k', type=float, default=0.5, help='độ trôi cho phép của CUSUM, tính theo đơn vị độ lệch chuẩn nhiễu')
    ap.add_argument('--margin', type=float, default=1.2, help='ngưỡng h = margin x giá trị CUSUM lớn nhất trên dữ liệu hiệu chỉnh')
    ap.add_argument('--nmax', type=int, default=30, help='số cặp tối đa được tính khi chuẩn hoá một khung')
    ap.add_argument('--zclip', type=float, default=4.0, help='cắt giá trị chuẩn hoá ở ±zclip')
    a = ap.parse_args()

    import pandas as pd
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    meta = NuscMeta(a.dataroot)
    runs = {}
    for f in sorted(Path(a.results).glob('*/results_nusc.json')):
        runs[f.parent.name] = json.load(open(f, encoding='utf-8'))['results']
    assert runs, f'Không thấy */results_nusc.json trong {a.results}'
    print('Các lần chạy:', ', '.join(runs))

    # Tín hiệu theo khung cho mọi lần chạy
    sig = {}
    for tag, preds in runs.items():
        sig[tag] = {sc: pd.DataFrame(scene_signal(meta, preds, toks, a)) for sc, toks in meta.scenes(preds).items()}

    # Trên dữ liệu hiệu chỉnh (không có thay đổi calibration): đo mức nhiễu của từng luồng, rồi chọn ngưỡng h.
    # Mỗi luồng được chuẩn hoá z = x / sigma (sigma ước lượng bền bằng MAD), vì camera ít vật thì nhiễu hơn.
    calib = [t for t in a.calib_tags.split(',') if t in sig]
    assert calib, f'Không có tag hiệu chỉnh nào trong {a.calib_tags}'
    # Trung vị của n cặp có độ lệch chuẩn khoảng 1,25·sigma_vật/√n, nên ta chuẩn hoá từng khung bằng √n:
    # z = trung_vị · √n / s, với s ước lượng bền (MAD) trên dữ liệu hiệu chỉnh. Khung ít vật vì vậy được tin ít hơn.
    def zscore(df, s):
        # Giới hạn số cặp (khung quá đông không được tin quá mức) và cắt giá trị cực đoan (cặp khớp nhầm).
        n = np.minimum(df[f'n_{s}'].values, a.nmax)
        return np.clip(df[s].values * np.sqrt(n) / scale[s], -a.zclip, a.zclip)

    scale = {}
    for s in STREAMS:
        v = np.concatenate([df[s].values * np.sqrt(np.minimum(df[f'n_{s}'].values, a.nmax))
                            for t in calib for df in sig[t].values()])
        v = v[np.isfinite(v)]
        scale[s] = max(1.4826 * float(np.median(np.abs(v - np.median(v)))), 0.05) if len(v) >= 10 else 1.0
    # Chỉ luồng tổng (ALL) dùng để báo động: luồng từng camera quá ít dữ liệu để đặt ngưỡng tin cậy.
    h_all = a.margin * max(max(cusum(zscore(df, 'ALL'), a.k)[0].max() for t in calib for df in sig[t].values()), 1.0)
    print('Nhiễu theo vật (độ):', {s: round(v / 1.2533, 2) for s, v in scale.items()})
    print(f'Ngưỡng báo động h = {h_all:.2f} (đơn vị độ lệch chuẩn, luồng ALL)')

    # Đánh giá
    rows = []
    for tag, scenes in sig.items():
        onset, cam_true, mem = onset_of(tag)
        for sc, df in scenes.items():
            stat, SP, SN = cusum(zscore(df, 'ALL'), a.k)
            al = first_alarm(stat, h_all)
            row = dict(tag=tag, scene=sc, bo_nho=mem, so_khung=len(df) + 1, khung_bat_dau_lech=onset,
                       camera_bi_lech=cam_true, goc_that=true_angle(tag))
            al_frame = int(df['idx'].iloc[al]) if al is not None else None  # idx = chỉ số khung trong cảnh
            row['khung_bao_dong'] = al_frame
            top_cam = None
            if al is not None:
                # Điểm bắt đầu thay đổi theo CUSUM; xác định camera: z trung bình lớn nhất từ đó tới lúc báo động (+2 khung)
                est, start = angle_estimate(df['ALL'].values, SP, SN, al)
                row['goc_uoc_luong'] = round(est, 2)
                seg = slice(start, min(al + 3, len(df)))
                cam_score = {c: float(np.nanmean(zscore(df, c)[seg])) for c in CAMS if np.isfinite(zscore(df, c)[seg]).any()}
                if cam_score:
                    top_cam = max(cam_score, key=lambda c: abs(cam_score[c]))
                    row['goc_uoc_luong_camera'] = round(float(np.nansum(df[top_cam].values[start:])), 2)
            row['camera_lech_nhat'] = top_cam
            if onset is None:
                row['bao_nham'] = al_frame is not None
            else:
                row['bao_nham'] = al_frame is not None and al_frame < onset
                row['phat_hien'] = al_frame is not None and al_frame >= onset
                row['do_tre_khung'] = (al_frame - onset) if row['phat_hien'] else None
                row['do_tre_giay'] = row['do_tre_khung'] * FRAME_SEC if row['do_tre_khung'] is not None else None
                row['dung_camera'] = (top_cam == cam_true) if (cam_true != 'ALL' and row['phat_hien']) else None
            rows.append(row)
            first_any = al_frame
            h = {'ALL': h_all, 'CAM_FRONT': np.nan}
            alarms = {'ALL': (al, stat), 'CAM_FRONT': (None, cusum(zscore(df, 'CAM_FRONT'), a.k)[0])}

            # Đồ thị cho từng cảnh
            fig, ax = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
            for s, col in [('ALL', '#444'), ('CAM_FRONT', '#2a7de1')]:
                ax[0].plot(df['idx'], df[s], marker='o', ms=3, color=col, label=s)
                ax[1].plot(df['idx'], alarms[s][1], color=col, label=f'CUSUM {s}')
                if np.isfinite(h[s]):
                    ax[1].axhline(h[s], color=col, ls=':', lw=1, label='ngưỡng báo động')
            for axx in ax:
                if onset is not None:
                    axx.axvline(onset, color='#c2416b', lw=1, label='bắt đầu lệch')
                if first_any is not None:
                    axx.axvline(first_any, color='#3aa66b', lw=1.5, ls='--', label='báo động')
                axx.grid(alpha=0.3)
            ax[0].set_ylabel('Lệch phương vị\n(trung vị, độ)')
            ax[1].set_ylabel('CUSUM (đơn vị sigma)')
            ax[1].set_xlabel('Khung thứ')
            ax[0].legend(fontsize=8, loc='upper left'); ax[1].legend(fontsize=8, loc='upper left')
            fig.suptitle(f'{tag} | {sc}')
            fig.tight_layout(); fig.savefig(out / f'{tag}__{sc}.png', dpi=110); plt.close(fig)

    res = pd.DataFrame(rows)
    res.to_csv(out / 'ket_qua_theo_canh.csv', index=False, encoding='utf-8-sig')

    # Tóm tắt
    lines = ['# Kết quả phát hiện lệch calibration', '',
             f'Tham số: score≥{a.score}, khớp ≤{a.match} m, {a.rmin}–{a.rmax} m, k={a.k} sigma, '
             f'margin={a.margin}, {"chỉ vật đứng yên" if a.static_only else "mọi vật (bù vận tốc)"}',
             f'Ngưỡng chọn trên: {", ".join(calib)}', '',
             '| Lần chạy | Số cảnh | Báo nhầm | Phát hiện | Độ trễ TB (khung) | Camera lệch nhất | Góc thật | Góc ước lượng (tổng / camera đó) |',
             '|---|---|---|---|---|---|---|---|']
    col = lambda g, c: g[c].dropna() if c in g else pd.Series(dtype=float)
    for tag, g in res.groupby('tag', sort=False):
        has_onset = g['khung_bat_dau_lech'].notna().any()
        det = int(col(g, 'phat_hien').sum())
        delay = col(g, 'do_tre_khung').mean()
        cams = ', '.join(col(g, 'camera_lech_nhat').astype(str)) or '–'
        est, est_c = col(g, 'goc_uoc_luong').mean(), col(g, 'goc_uoc_luong_camera').mean()
        lines.append(f"| {tag}{' (hiệu chỉnh)' if tag in calib else ''} | {len(g)} | {int(g['bao_nham'].sum())} | "
                     f"{f'{det}/{len(g)}' if has_onset else '–'} | "
                     f"{'–' if not np.isfinite(delay) else f'{delay:.1f}'} | {cams} | "
                     f"{'–' if g['goc_that'].isna().all() else g['goc_that'].iloc[0]} | "
                     f"{'–' if not np.isfinite(est) else f'{est:.2f}'} / {'–' if not np.isfinite(est_c) else f'{est_c:.2f}'} |")
    n_frames = res[res['khung_bat_dau_lech'].isna() & ~res['tag'].isin(calib)]['so_khung'].sum()
    n_fa = res[res['khung_bat_dau_lech'].isna() & ~res['tag'].isin(calib)]['bao_nham'].sum()
    lines += ['', f'Báo nhầm trên các lần chạy không đổi calibration (ngoài tập hiệu chỉnh): '
                  f'{int(n_fa)} cảnh có báo động, trên tổng {int(n_frames)} khung.', '',
              'Lưu ý: "hằng 5°" lệch từ đầu cảnh nên không có thay đổi để phát hiện; báo động ở đó được tính là báo nhầm.']
    (out / 'tom_tat.md').write_text('\n'.join(lines), encoding='utf-8')
    print('\n'.join(lines))
    print(f'\nĐã lưu bảng, đồ thị và tóm tắt vào {out.resolve()}')


if __name__ == '__main__':
    main()
