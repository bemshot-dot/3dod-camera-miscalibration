# H2 theo từng camera

Ngưỡng |z| = 7.68 (θ̂ trượt 10 khung, chung mọi camera, chọn trên train_base).

| Lần chạy | Góc thật | Camera lệch thật | Camera báo đầu (khung), từng cảnh | Số camera báo | θ̂ CAM_FRONT cuối | θ̂ trung bình 5 camera còn lại |
|---|---|---|---|---|---|---|
| C1_from20 | 1° | ALL | không; CAM_BACK_RIGHT (29) | 0; 1 | +0.30; +0.34 | -0.17; +0.30 |
| C2_from20 | 2° | ALL | CAM_BACK_RIGHT (38); CAM_BACK_RIGHT (28) | 2; 2 | +0.59; +0.92 | +0.59; +0.75 |
| C_from20 | 5° | ALL | CAM_FRONT (31); CAM_BACK_RIGHT (26) | 2; 3 | +3.26; +3.36 | +2.01; +1.93 |
| Cfront2_from20 | 2° | CAM_FRONT | không; CAM_FRONT (34) | 0; 1 | +1.71; +1.40 | -0.39; +0.18 |
| Cfront5_from20 | 5° | CAM_FRONT | CAM_FRONT (30); CAM_FRONT (28) | 2; 2 | +4.34; +4.00 | +0.50; +0.58 |
| D_15to20 | 5° | ALL | không; CAM_BACK_RIGHT (28) | 0; 1 | -0.23; -0.21 | -0.42; +0.42 |
| nomem_C_from20 | 5° | ALL | không; không | 0; 0 | +3.63; +7.28 | +5.44; -1.37 |
| nomem_D_15to20 | 5° | ALL | không; không | 0; 0 | -0.49; +1.80 | +2.46; -4.18 |
| nomem_yaw_+0 | – | nan | không; không | 0; 0 | -0.49; +1.80 | +2.47; -4.18 |
| nomem_yaw_+5 | 5° | ALL | không; không | 0; 0 | +3.63; +7.28 | +2.65; +4.23 |
| train_base (hiệu chỉnh) | – | nan | không; không; không; không; không; không; không; không | 0; 0; 0; 0; 0; 0; 0; 0 | -0.29; –; -0.18; –; –; –; –; – | -0.08; –; +0.34; +0.97; –; +2.95; +0.63; – |
| yaw_+0 | – | nan | không; không | 0; 0 | -0.39; -0.17 | -0.42; +0.33 |
| yaw_+1 | 1° | ALL | CAM_BACK (39); CAM_BACK_RIGHT (28) | 1; 1 | +0.31; +0.75 | -0.84; +0.10 |
| yaw_+2 | 2° | ALL | CAM_BACK_RIGHT (38); CAM_BACK_RIGHT (27) | 2; 2 | +0.89; +1.08 | +2.83; +0.67 |
| yaw_+5 | 5° | ALL | CAM_FRONT (30); CAM_BACK_RIGHT (27) | 3; 3 | +3.26; +2.82 | +1.88; +2.42 |