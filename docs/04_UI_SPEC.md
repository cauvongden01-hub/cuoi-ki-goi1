# 04 — Đặc tả giao diện (Streamlit)

Một ứng dụng, điểm vào `hct/app/main.py`, 3 tab. Giao diện **chỉ đọc** `data/hct.db` (mở `mode=ro`) và `config.yaml`; không gọi API, không ghi gì. Mọi chuỗi chữ nằm trong `hct/app/strings_vi.py` (khóa → câu tiếng Việt) để dễ sửa. Dùng `st.cache_data(ttl=10)` cho truy vấn; nút "Làm mới" xóa cache.

## Chế độ Trực tiếp / Phát lại (FR-60)

- Chọn **Trực tiếp**: fragment kiểm tra trạng thái và yêu cầu đọc lại toàn trang mỗi 30 giây. Chọn ngày khóa vào hôm nay (UTC+7); bảng dùng phút gần nhất đã được live ghi, không lấy mốc tương lai. Hiển thị `● Trực tiếp, cập nhật lúc HH:MM:SS`; trống thì dùng dấu `—` và thông báo chưa có dữ liệu.
- Cảnh báo khi giờ sàn mới nhất cũ hơn 3 phút, kể cả ngoài khoảng giao dịch. Nếu có checkpoint live, giờ sàn lấy từ mọi raw có `trading_time` hợp lệ, gồm tin trùng/kênh khác; không dựa vào giờ của BookEvent cuối để suy ra mất kết nối. Không có checkpoint thì dùng BookEvent của hôm nay làm phương án hiển thị trạng thái.
- Chọn **Phát lại**: chọn các phiên đã lưu và tốc độ trong sidebar `1x`, `10x`, `60x`; nút Phát/Dừng giữ nguyên. Một bước 15 phút giao dịch chạy trong 900/90/15 giây thực; bỏ nghỉ trưa. Chế độ này vẫn dùng đúng 12 mốc quan sát, không thay dữ liệu hoặc kết quả kiểm chứng.
- Backend chạy riêng: `python -m hct live --raw data/raw_v3.db --db data/hct.db --every 30`. Cần có model cùng nguồn được huấn luyện trước hôm nay, và master/universe/lịch sử của đầu vào. Không dùng DB đã có dữ liệu hôm nay nhưng chưa có checkpoint; không chạy clean/batch cùng lúc vào DB đang được live quản lý. UI không khởi chạy bộ thu hay tiến trình này.
- Lệnh live chạy liên tục, không mở trình duyệt. Console báo bắt đầu chu kỳ, tiến độ mỗi 10.000 tin, kết quả commit (tin mới/điểm/ID/giờ sàn) và thời gian chờ. Mở terminal khác chạy `streamlit run hct/app/main.py`, chọn **Trực tiếp** để xem. Ctrl+C dừng backend; chạy lại cùng raw/DB sẽ tiếp tục checkpoint, không cần fit lại.
- Nhãn mô phỏng/thật lấy từ model/cờ nguồn đã lưu; cả hai chế độ giữ câu miễn trừ ở cả ba chương. Không có model thì backend không tự fit trong phiên. Giai đoạn 6 vẫn ngoài phạm vi.

**Thanh đầu trang (mọi tab):** tên sản phẩm; chọn ngày (`SELECT DISTINCT trading_date FROM scores`, mặc định ngày mới nhất); nhãn nguồn: `DỮ LIỆU THẬT` hoặc `DỮ LIỆU MÔ PHỎNG` (đọc từ `models.config_json.source` hoặc `data_quality`; **bắt buộc** hiển thị nổi bật màu cảnh báo khi là mô phỏng); câu miễn trừ cố định (`03` mục 6.4).

## Tab 1 — "Đang kẹt trần/sàn"

Mục đích: ở thời điểm đã chọn, mã nào đang kẹt, hàng chờ chắc cỡ nào.

1. **Hộp tóm tắt** 4 con số: số mã kẹt trần, số mã kẹt sàn, số mã "Mỏng", số mã đang cảnh báo.
2. **Bộ chọn thời điểm**: thanh trượt theo mốc phút của ngày (`SELECT DISTINCT slot`). Mặc định mốc mới nhất.
3. **Bảng** (một dòng mỗi mã `status='OK'` tại mốc đó): Mã, Phía (Trần/Sàn), Q, R, T, D (phút), S, Mức, ΔS, Cảnh báo. Sắp theo S giảm dần; lọc theo phía và theo mức. Truy vấn: `SELECT * FROM scores WHERE trading_date=? AND slot=? AND status='OK'`.
4. **Bảng "Chưa chấm điểm"** (gập): mã đang kẹt nhưng `status` ≠ OK, kèm lý do bằng tiếng Việt (`YOUNG`: "mới kẹt chưa đủ w phút", `NO_HISTORY`: "thiếu lịch sử khối lượng", `CONTESTED`: "còn lệnh đối ứng ở giá trần/sàn", `GAP`: "mất dữ liệu quanh thời điểm này").
5. **Hộp trạng thái dữ liệu**: số tin nhận/chấp nhận/loại theo lý do, số mốc `gap` trong ngày (`data_quality`), thời gian của tin mới nhất. Nếu mốc mới nhất cách giờ hiện tại > 5 phút trong giờ giao dịch: banner "Dữ liệu có thể đã cũ".
6. **Hướng dẫn đọc** (gập): nghĩa của R/T/D/S, màu, "điểm cao ở sàn nghĩa là kẹt sàn chắc, không phải tin tốt".

Màu: kẹt trần dùng sắc xanh/tím, kẹt sàn dùng sắc cam/đỏ nâu; mức hiển thị bằng chữ + biểu tượng, **không chỉ bằng màu**. Ở phía Sàn thay chữ "Vững" bằng "Kẹt chắc", "Mỏng" bằng "Dễ thoát sàn".

## Tab 2 — "Chi tiết một mã"

Chọn mã + ngày (mặc định mã có S cao nhất). Hiển thị:
- Biểu đồ Plotly 2 hàng dùng chung trục thời gian: (a) Q theo mốc; (b) S, kèm các đường `q33`, `q67`; đánh dấu mốc `gap` và mốc cảnh báo; tô nền khoảng thời gian đang kẹt.
- Bảng chuỗi D/T/R/S theo mốc (từ `scores`).
- Câu giải thích tự động từ số thật, ví dụ: *"ZAB đang kẹt trần 42 phút, hàng chờ gấp 1,8 lần khối lượng bình quân một phiên, mỏng đi 12% trong 5 phút qua ⇒ S = 63 (Trung bình)."* Không dùng từ gợi ý mua/bán.
- Nếu mã không kẹt trong ngày: thông báo "Mã không kẹt trần/sàn trong ngày".

## Tab 3 — "Kiểm chứng"

1. **Tóm tắt kết luận**: một câu tự động theo quy tắc `03` mục 6 (ví dụ: "Trên 2 phiên kiểm tra, S **chưa** tốt hơn `raw_Q`: AUC 0,61 so với 0,74. Khoảng tin cậy rộng; chưa kết luận.").
2. **Bảng AUC & Brier** bốn phương án (`S`, `raw_Q`, `logit_RTD`, `imbalance3`), cột: AUC, khoảng tin cậy 95% (chỉ cho `S`), Brier, số quan sát, số cụm. Dòng/nhóm `chua_ket_luan` hiện chữ "Chưa kết luận (< 20 quan sát)" thay vì số.
3. **AUC theo mốc quan sát** và **theo phía** (CEIL/FLOOR), biểu đồ cột.
4. **Đánh giá cảnh báo**: số cảnh báo, độ chính xác, tỷ lệ nền, số phút báo trước trung bình.
5. **Độ nhạy**: bảng AUC của `S` theo trọng số và theo `w`.
6. **Chất lượng dữ liệu**: bảng `data_quality` theo ngày; tỷ lệ khớp nhãn REST.
7. **Giới hạn** (luôn hiện): ít phiên, chỉ HOSE, mã cùng phiên chịu tác động chung, mô tả thống kê không phải nhân quả, không khuyến nghị đầu tư.
Nút tải CSV cho từng bảng.

## Trạng thái bắt buộc xử lý (mỗi trạng thái có test `T-UI`)

| Tình huống | Hiển thị |
|---|---|
| `hct.db` không tồn tại | Trang hướng dẫn: "Chưa có dữ liệu. Chạy `python -m hct demo` (mô phỏng) hoặc quy trình thu dữ liệu thật"; không văng lỗi |
| Bảng rỗng cho ngày chọn | "Không có dữ liệu cho ngày này" |
| Chưa có mô hình (`models` rỗng) | Tab 1 vẫn hiện Q, D; cột R/T/S để trống kèm giải thích; Tab 3 báo "Chưa chạy `evaluate`" |
| Nhóm < 20 quan sát / AUC không tính được | chữ "Chưa kết luận" / "Không tính được (chỉ một lớp)" |
| Dữ liệu mô phỏng | nhãn nổi bật toàn trang |
| Mốc `gap` | hiển thị biểu tượng và chú thích, không nội suy |
| Lỗi truy vấn bất ngờ | `st.error` với câu ngắn, ghi chi tiết ra log, không lộ đường dẫn/khóa |

## Chấp nhận (T-UI, dùng `streamlit.testing.v1.AppTest`)
Với `hct.db` sinh từ mock: ứng dụng chạy không ngoại lệ; có đủ 3 tab; Tab 1 có ≥ 1 dòng ở một mốc có mã `OK`; nhãn `DỮ LIỆU MÔ PHỎNG` xuất hiện; Tab 3 có bảng bốn phương án; xóa tệp `hct.db` thì ra trang hướng dẫn, không ngoại lệ; xóa bảng `models` thì Tab 3 báo "Chưa chạy `evaluate`".
