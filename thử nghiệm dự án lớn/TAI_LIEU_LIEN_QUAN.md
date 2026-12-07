# Tài liệu liên quan và định vị dự án

Cập nhật 18/11/2026, sau khoảng 8 lượt tìm kiếm. **Chưa phải khảo sát đầy đủ.** Mục 5 ghi những gì còn phải kiểm tra.

## 1. Gần nhất về nguyên lý (cần trích dẫn bắt buộc)

| Tài liệu | Làm gì | Giống H2 ở đâu | Khác H2 ở đâu |
|---|---|---|---|
| **FlowCalib** (Tahiraj và cộng sự, arXiv 2601.23107, 1/2026) | Phát hiện **LiDAR** lệch so với xe từ scene flow của điểm đứng yên | Cùng vật lý: lệch xoay tạo độ lệch có hệ thống, phụ thuộc khoảng cách và chuyển động tiến của xe | LiDAR; mạng phân loại có/không phải huấn luyện; không ra góc; loại vật động bằng nhãn thật |
| **Bằng sáng chế US 11,431,958** (Veoneer, ưu tiên 2016, cấp 2022; nay thuộc Qualcomm) | Ước lượng **độ lệch yaw giữa hai camera của cặp stereo** (squint), làm sai disparity. Theo dõi một vật đứng yên (ví dụ cột) qua nhiều khung; mỗi khung cho một phương trình giữa thời gian, disparity, sai số yaw, tiêu cự, baseline và tốc độ xe; giải bình phương tối thiểu phi tuyến. Cần xe chạy **thẳng, đều tốc**; bỏ khung không thoả | Cùng ý: vật đứng yên + chuyển động của xe ra một con số sai số yaw | **Đã đọc toàn văn:** chỉ mô tả **stereo**; đại lượng ước lượng là lệch **giữa hai camera với nhau**, không phải camera so với xe; không nói tới mô hình 3DOD học sâu, surround-view hay BEV |
| **Bằng sáng chế US 11,798,192** (họ "calibrating stereo imagery using motion of vehicle") | Sửa yaw stereo bằng cách kiểm tra chuyển động biểu kiến của vật đứng yên có khớp với nghịch đảo chuyển động của xe không | Cùng nguyên lý | Stereo; có thể dùng radar/LiDAR để hỗ trợ |
| **Calibration nhiều LiDAR bằng thông tin vật đứng yên** (arXiv 2211.02614) | Ước lượng yaw của LiDAR bằng cách khớp cột (pole) qua các khung với chuyển động của xe | Cùng ý: vật đứng yên + ego-motion ra yaw | LiDAR |

**Hệ quả:** ý tưởng "vật đứng yên + chuyển động của xe thì suy ra được sai số yaw" **đã có người dùng** (LiDAR, camera stereo). **Không được** trình bày H2 như một nguyên lý mới.

## 2. Calibration camera–xe online (cách khác)

| Nhóm | Ví dụ | Ghi chú |
|---|---|---|
| Hand-eye với visual odometry | Surround-view (arXiv 1708.09839); **OpenGV 2.0** (arXiv 2503.03230, 2025); AutoVision (arXiv 1809.05477) | So chuyển động camera (từ ảnh) với odometry của xe. Mặt phẳng thì không đo được chiều cao |
| Điểm tụ của vạch kẻ đường | Bằng sáng chế US 10,694,175 (Intel); ISPRS 2022 | Phổ biến cho camera trước. Thường giả sử roll bằng 0; cần có vạch kẻ |
| Không cần mẫu, cho surround-view | arXiv 2305.16840 (2023, online, dùng vùng chồng BEV); Click-Calib (arXiv 2501.01557, 2025, offline) | |
| Học sâu, nhiều cảm biến | RLCNet (arXiv 2512.08262): dự đoán sai số biến đổi để theo dõi liên tục; GMAC (arXiv 2602.01033): nhiều camera, nhất quán vòng | Cần huấn luyện |
| Học tự giám sát | arXiv 2308.08495 (2023) | |
| Tự chẩn đoán | ICAIIC 2026: phát hiện **intrinsic** fisheye bị trôi; SciTePress 2024: chỉ số chất lượng calibration cho hệ nhiều camera chồng vùng nhìn (đường sắt) | |

## 2b. Công nghiệp: tự hiệu chỉnh camera khi xe chạy

| Nguồn | Nội dung |
|---|---|
| **Tesla** (sổ tay chủ xe Model S/X/Y, sổ tay dịch vụ Model 3/Y) | Camera phải **tự hiệu chỉnh** trước khi dùng Autopilot lần đầu, sau khi sửa chữa, và đôi khi sau cập nhật phần mềm. Người lái phải **tự lái**: thường **32–40 km**, có thể tới **160 km**. Cần **vạch kẻ đường rõ** ở làn hiện tại và làn bên, nhanh hơn trên đường thẳng nhiều làn. Khi camera bị dời khỏi vị trí gốc, thợ phải xoá dữ liệu calibration cũ. Nghĩa là: (1) công nghiệp **coi trọng** việc này; (2) quy trình hiện tại **chậm** và **phụ thuộc vạch kẻ**; (3) tài liệu không nói xe tự **phát hiện** camera bị va lệch khi đang chạy |
| **Mobileye** (bằng sáng chế US 9,729,858, "Stereo auto-calibration from structure-from-motion") | Tự hiệu chỉnh camera stereo sau kính chắn gió, cập nhật tham số online từ ảnh khi xe chạy, dựa trên structure-from-motion. Không tìm được tài liệu sản phẩm EyeQ chính thức |
| Các bằng sáng chế "targetless vehicular camera calibration" (US 9,563,951; 9,979,957; 10,567,748; 11,109,018; 11,597,319; 11,919,449) | Hiệu chỉnh camera không cần mẫu khi xe chạy bình thường. Đi thẳng thì chỉ hiệu chỉnh được 4 bậc tự do; có rẽ thì đủ 6 |
| Surround-view (AVM) | ROECS (ACM MM 2021, sửa extrinsic online); Qin và cộng sự (arXiv 2312.16499, 2023, benchmark và tự hiệu chỉnh bằng vạch kẻ cho fisheye); "Extrinsic Self-Calibration of the Surround-View System: A Weakly Supervised Approach" (IEEE TMM 2023, chưa đọc) |

## 3. Chịu đựng lệch trong mô hình 3DOD

- **NCGR** (arXiv 2608.03895, 8/2026): BEVFormer + độ dời sửa điểm chiếu + "sức khoẻ camera" học từ ảnh; cần huấn luyện; q̂ không được đánh giá như bộ phát hiện.
- **CAPE** (CVPR 2023), CFT, CBR, RoboBEV (benchmark, không có lệch extrinsic).

## 4. Định vị dự án (bản trung thực)

Nguyên lý "vật đứng yên + chuyển động của xe" **không mới**. Phần đóng góp có thể bảo vệ:

1. **Áp dụng trên đầu ra của mô hình 3DOD học sâu nhiều camera** (truy vấn thưa, có bộ nhớ thời gian), không cần visual odometry, vạch kẻ hay disparity stereo riêng. Dùng được cho mọi camera quanh xe, kể cả camera sau và bên.
2. **Ra góc ước lượng có sai số chuẩn**, không cần huấn luyện (khác FlowCalib, NCGR, RLCNet).
3. **Phát hiện về tương tác với bộ nhớ thời gian:** vận tốc dự đoán "nuốt" độ trôi do lệch; bộ nhớ làm góc ước lượng co lại còn khoảng 60%. Đây là hiện tượng riêng của mô hình 3DOD có bộ nhớ, chưa thấy ai mô tả.
4. **Đo được hậu quả lên khâu nhận thức** cùng lúc (mất 40–50% mAP ở 5°), nối việc giám sát calibration với an toàn của chính mô hình.

Câu định vị đề xuất:
> Dựa trên nguyên lý đã biết (vật đứng yên và chuyển động của xe, như trong FlowCalib cho LiDAR và các phương pháp ước lượng yaw cho camera stereo), dự án ước lượng góc lệch yaw của từng camera trong hệ nhiều camera quanh xe **trực tiếp từ đầu ra của mô hình 3DOD có bộ nhớ thời gian**, không cần huấn luyện, và phân tích vì sao bộ nhớ làm tín hiệu yếu đi.

## 5. Đã kiểm tra (18/11)

- [x] Toàn văn US 11,431,958: **chỉ stereo**, ước lượng lệch **giữa hai camera của cặp stereo**, không phải camera so với xe; không có mô hình 3DOD học sâu hay surround-view. Định vị ở mục 4 **giữ nguyên**.
- [x] Tài liệu hãng: Tesla (sổ tay chính thức) và Mobileye (bằng sáng chế) có tự hiệu chỉnh khi xe chạy, dựa trên vạch kẻ hoặc structure-from-motion. **Không tìm được** tài liệu chính thức của Bosch, Continental, hay mô tả chi tiết của EyeQ.
- [x] Từ khoá còn lại: không tìm thấy bài nào ước lượng extrinsic camera so với xe **từ đầu ra mô hình 3DOD**, cũng không thấy bài 2025 nào về **phát hiện** (không chỉ sửa) extrinsic bị suy giảm cho AVM.

**Còn mở:** IEEE TMM 2023 "Extrinsic Self-Calibration of the Surround-View System: A Weakly Supervised Approach" chưa đọc được nội dung.

## 6. Ý nghĩa cho cách trình bày

- **Bài toán là thật và công nghiệp đang làm:** Tesla bắt camera tự hiệu chỉnh sau sửa chữa, mất 32–160 km và cần vạch kẻ rõ.
- **Không so độ chính xác trực tiếp** với hệ thương mại: họ dùng hàng nghìn điểm ảnh và hướng tới độ chính xác rất nhỏ; H2 hiện có sàn nhiễu khoảng 1°. Điểm mạnh của H2 nằm ở chỗ khác: **không cần vạch kẻ**, dùng được cho **mọi camera quanh xe**, chạy **liên tục** trên đầu ra sẵn có, và có thể làm **lớp giám sát** báo "camera vừa bị va lệch" giữa các lần hiệu chỉnh đầy đủ.

## Nguồn

- FlowCalib: https://arxiv.org/abs/2601.23107
- NCGR: https://arxiv.org/abs/2608.03895
- CAPE: https://arxiv.org/abs/2303.10209
- US 11,431,958 "Vision system and method for a motor vehicle": https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11431958
- Multi-LiDAR static objects: https://arxiv.org/pdf/2211.02614
- Surround-view hand-eye: https://arxiv.org/pdf/1708.09839
- OpenGV 2.0: https://arxiv.org/html/2503.03230v1
- AutoVision: https://arxiv.org/pdf/1809.05477
- US 10,694,175 (vanishing point): https://patents.justia.com/patent/10694175
- ISPRS 2022: https://isprs-archives.copernicus.org/articles/XLIII-B2-2022/687/2022/isprs-archives-XLIII-B2-2022-687-2022.pdf
- Automatic surround camera calibration: https://arxiv.org/pdf/2305.16840
- Click-Calib: https://arxiv.org/html/2501.01557v3
- RLCNet: https://arxiv.org/pdf/2512.08262
- GMAC: https://arxiv.org/pdf/2602.01033v2
- Self-supervised online camera calibration: https://arxiv.org/pdf/2308.08495
- ICAIIC 2026 (intrinsic drift): https://di0zxmb8pwajl.cloudfront.net/kics/conference/icaiic2026/presentation/1571230675.pdf
- SciTePress 2024: https://www.scitepress.org/Papers/2024/123080/123080.pdf
- US 11,431,958 (Google Patents, toàn văn): https://patents.google.com/patent/US11431958B2/en
- US 11,798,192: https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11798192
- Tesla Model S, Calibrating Cameras: https://service.tesla.com/docs/Public/diy/models/en_us/GUID-D6F7D1BC-193D-4A2E-99B0-E3BA3D41BDE2.html
- Tesla Model Y owner's manual: https://www.tesla.com/ownersmanual/modely/en_cl/GUID-682FF4A7-D083-4C95-925A-5EE3752F4865.html
- Tesla Model 3 service manual: https://service.tesla.com/docs/Model3/ServiceManual/2024/en-us/GUID-E473ED74-9C48-4106-936F-C6A8806AAF5B.html
- Mobileye US 9,729,858: https://patents.google.com/patent/US9729858
- Targetless vehicular camera calibration (ví dụ): https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11597319
- Qin và cộng sự, surround-view benchmark: https://arxiv.org/pdf/2312.16499
- ROECS: https://bohrium.dp.tech/paper/arxiv/6173f1c391e0118698c04cb0
