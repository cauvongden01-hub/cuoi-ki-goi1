# Báo cáo giai đoạn 2

- Đã cài `hct/data/clean.py`, `quality.py` và giao diện nguồn `hct/sources/base.py`. Làm sạch đúng thứ tự, đọc trường không phân biệt hoa thường, chấp nhận Content dạng chuỗi hoặc đối tượng, chuẩn hóa giá/khối lượng và lưu sự kiện chuẩn.
- Tệp raw mở chỉ đọc; các bảng làm sạch được dựng lại trong transaction. Chạy lại cho kết quả không đổi, lỗi giữa chừng khôi phục dữ liệu dẫn xuất cũ. Không thay đổi danh mục mã, lịch sử giá và chỉ số chất lượng do giai đoạn khác quản lý. Chỉ số gap, thiếu lịch sử và đối chiếu REST được để cho các giai đoạn tương ứng tính, không ghi số 0 giả định.
- AC-2 xanh: đối chiếu đủ 13 dòng fixture, kiểm tra cả mức giá NULL. `pytest -q`: **105 passed** (57 kiểm thử giai đoạn 2, 48 kiểm thử trước đó). Đã kiểm thêm tính idempotent, raw không đổi, rollback, thứ tự nhận tin, danh sách HOSE S/ST, cảnh báo và trường viết hoa/thường.
- Thống kê từ mock tham chiếu khớp chính xác `golden_mock.json.stats`: 69.932 tin chấp nhận, 723 tin trùng, 5 JSON hỏng, 5 kênh khác. Chưa cài nguồn mock sản phẩm; phần đó thuộc giai đoạn 3.
- `TODO(decision)` mới: `Time` sai định dạng chưa có lý do loại trong đặc tả; hiện giữ tin, đặt `exch_time=NULL` và cảnh báo `warn:invalid_exch_time`. Ngày giao dịch sai/thiếu được loại bằng `stale_date`. `TODO(decision)` về `imbalance3` của giai đoạn 1 vẫn còn, không thay đổi trong giai đoạn này.
- Các mục [U] chạm tới: U1, U2, U3, U7, U8, U9; đã ghi trạng thái và nơi sửa trong `VERIFICATION_LOG.md`. Đã kiểm bằng giả lập, chưa kiểm bằng dữ liệu thật; không đọc khóa và không gọi SSI.
- Đã thêm ngoại lệ `!hct/data/` trong `.gitignore` để lưu mã nguồn làm sạch; thư mục dữ liệu và tệp cơ sở dữ liệu vẫn bị bỏ qua. Các tệp mới được ghi UTF-8.
- Bước tiếp theo: giai đoạn 3 — `MockSource` và lưới phút, đạt AC-3.
