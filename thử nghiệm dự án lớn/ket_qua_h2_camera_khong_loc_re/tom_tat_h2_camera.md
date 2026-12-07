# H2 theo từng camera

Ngưỡng |z| = 7.34 (θ̂ trượt 10 khung, chung mọi camera, chọn trên train_base).

| Lần chạy | Góc thật | Camera lệch thật | Camera báo đầu (khung), từng cảnh | Số camera báo | θ̂ CAM_FRONT cuối | θ̂ trung bình 5 camera còn lại |
|---|---|---|---|---|---|---|
| C1_from20 | 1° | ALL | không; CAM_BACK_RIGHT (28) | 0; 1 | +0.30; +0.27 | -0.18; +0.19 |
| C2_from20 | 2° | ALL | CAM_BACK_RIGHT (38); CAM_BACK_RIGHT (28) | 2; 2 | +0.59; +0.95 | +0.59; +0.85 |
| C_from20 | 5° | ALL | CAM_FRONT (31); CAM_BACK_RIGHT (26) | 2; 3 | +3.26; +3.50 | +2.01; +2.16 |
| Cfront2_from20 | 2° | CAM_FRONT | không; CAM_FRONT (35) | 0; 1 | +1.71; +1.40 | -0.33; +0.35 |
| Cfront5_from20 | 5° | CAM_FRONT | CAM_FRONT (30); CAM_FRONT (28) | 2; 2 | +4.34; +3.91 | +0.53; +0.76 |
| D_15to20 | 5° | ALL | không; CAM_FRONT_RIGHT (24) | 0; 2 | -0.23; -0.28 | -0.42; -0.07 |
| nomem_C_from20 | 5° | ALL | không; không | 0; 0 | +3.63; +6.45 | +5.44; -0.98 |
| nomem_D_15to20 | 5° | ALL | không; không | 0; 0 | -0.49; +0.58 | +2.46; -3.85 |
| nomem_yaw_+0 | – | nan | không; không | 0; 0 | -0.49; +0.58 | +2.47; -4.14 |
| nomem_yaw_+5 | 5° | ALL | không; không | 0; 0 | +3.63; +6.45 | +2.65; +3.44 |
| train_base (hiệu chỉnh) | – | nan | không; không; không; không; không; không; không; không | 0; 0; 0; 0; 0; 0; 0; 0 | -0.26; –; -0.18; –; –; –; -0.80; – | +0.07; –; +0.35; +0.97; –; +3.06; +0.53; – |
| yaw_+0 | – | nan | không; CAM_FRONT_RIGHT (24) | 0; 1 | -0.39; -0.18 | -0.41; -0.19 |
| yaw_+1 | 1° | ALL | CAM_BACK (39); CAM_BACK_RIGHT (26) | 1; 3 | +0.31; +0.56 | -0.84; +0.19 |
| yaw_+2 | 2° | ALL | CAM_BACK_RIGHT (38); CAM_BACK_RIGHT (25) | 2; 2 | +0.89; +1.12 | +2.83; +1.01 |
| yaw_+5 | 5° | ALL | CAM_FRONT (30); CAM_FRONT_LEFT (10) | 3; 4 | +3.26; +2.90 | +1.88; +3.42 |