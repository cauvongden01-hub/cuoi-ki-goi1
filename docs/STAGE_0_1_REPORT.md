# Giai đoạn 0 và 1

- GĐ0: cấu hình YAML và nạp `.env` (ưu tiên biến môi trường), múi giờ UTC+7 dự phòng, đủ hai lược đồ SQLite/WAL; đã tạo `data/hct.db` rỗng. AC-9 xanh.
- GĐ1: các hàm thuần `book_state`, D/T/R, ECDF, S, mức, AUC, Brier, `imbalance3`; khớp toàn bộ `finance_cases.json`. AC-1 xanh. Không import oracle vào `hct`.
- Kiểm tra: `python -m pytest -q` và `pytest -q`: **48 test xanh**; gồm fixture, thời gian thiếu tzdata, cấu hình/`.env`, lược đồ idempotent, bảo mật và không dùng dữ liệu tương lai trong hàm thuần.
- Công cụ tham chiếu đã chạy trước khi viết mã: `make_fixtures`, `gen_mock`, `reference_pipeline`. Kết quả: 69.932 tin chấp nhận, 723 tin trùng, 5 tin JSON hỏng, 5 tin thuộc kênh khác; các số liệu khớp `golden_mock`. Đây chỉ là kiểm tra bộ tham chiếu, chưa phải quy trình xử lý của sản phẩm (giai đoạn 2 trở đi).
- `TODO(decision)`: khi tổng khối lượng bằng 0, mục 5 của tài liệu `03_FINANCE_SPEC.md` ghi `imbalance3` bằng 0 nhưng fixture/oracle ghi `null`. Hiện theo fixture: trả `None`. Chưa sửa đặc tả hay fixture.
- Các mục [U] đã chạm tới: U1 (bên rỗng: 0, chuỗi rỗng, thiếu, `null`) đã kiểm bằng fixture; U3 giữ `price_scale=1` theo mặc định. Chưa kiểm bằng dữ liệu thật, không gọi SSI và không cần khóa.
- Bước tiếp theo: giai đoạn 2 — làm sạch và chất lượng dữ liệu, AC-2.
