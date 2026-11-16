# Báo cáo giai đoạn 4

- Đã kiểm lại nền tảng giai đoạn 0–3, giữ nguyên công thức và fixture. Bổ sung chia ngày, ECDF riêng từng phía, ngưỡng/mức/ΔS, bốn mô hình xác suất chỉ fit trên train, nhãn cuối phiên, bootstrap theo cụm, cảnh báo, độ nhạy và xuất CSV/PNG. CLI mô phỏng chạy đầy đủ `mock → clean → grid → score → evaluate → export`, có `demo`.
- Kiểm thử giai đoạn 4: **16 passed**; AC-4 (thay đổi/xóa tin tương lai không đổi S), AC-5 (golden), AC-7 (chạy lại demo không đổi scores/observations/eval_results) xanh. Có kiểm chia tập, thiếu lớp, nhóm nhỏ, bootstrap, mô hình đóng băng, xuất bảng/hình và độ nhạy.
- Golden khớp: 85/46 quan sát train/test, 27 nhãn dương; q33=40,3384616; q67=59,8013753; p10=−17,0431744; AUC(S)=0,6062378; raw_Q=0,7387914; imbalance3=0,7368421; logit_RTD=0,5302144. Brier khớp dung sai; bootstrap 35 cụm, khoảng [0,4210; 0,7824]. Cảnh báo: 188, độ chính xác 0,1276596, tỷ lệ nền 0,1084044, báo trước 8,4167 phút.
- Báo cáo nói rõ S thua raw_Q và imbalance3. Nhóm <20 được lưu NULL kèm `chua_ket_luan`; không chọn lại tham số để S thắng. Cấu hình đầy đủ và tham số fit được lưu trong models, nguồn luôn là mô phỏng.
- Đã bỏ phụ thuộc SSI v2 khỏi requirements, thêm cảnh báo lỗi thời vào tài liệu. Không cài SDK SSI, không viết kết nối SSI, không đọc `.env` khi chạy mock. Các tệp probe/bộ thu của người dùng không bị sửa hoặc commit. Tệp mock không ghi đè cơ sở dữ liệu chưa xác định là mô phỏng.
- `TODO(decision)` vẫn còn ba điểm đã ghi: imbalance3 rỗng (theo fixture), Time sai định dạng (NULL/cảnh báo), biên gap đúng 90 giây (theo khoảng cụ thể trong đặc tả). Các chỉ số nguồn thật và đối chiếu REST chưa có; không suy đoán định dạng v3. Không có xác minh [U] bằng dữ liệu thật.
- Bước tiếp theo: giai đoạn 5 — giao diện Streamlit ba tab, chỉ đọc SQLite.
