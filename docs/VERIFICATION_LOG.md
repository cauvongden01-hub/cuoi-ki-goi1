# Nhật ký xác minh dữ liệu thật

> Cập nhật phạm vi: toàn bộ bảng U1–U10 gốc bên dưới chỉ là ghi chép lịch sử v2, không phải đặc tả v3. Dữ liệu thật v3 chưa biết; không quan sát hoặc kết nối SSI trong giai đoạn 0–5. Các kiểm thử chỉ xác nhận hành vi của fixture/mock, không xác nhận giao thức thật.

Giai đoạn 2 chỉ kiểm bằng fixture và dữ liệu mô phỏng, chưa kiểm bằng dữ liệu thật. Không đọc khóa hoặc gọi API SSI.

| ID | Trạng thái hiện tại | Nơi sửa theo đặc tả |
|---|---|---|
| U1 | Vẫn chưa quan sát thật; fixture đã kiểm các dạng bên rỗng | `finance.book_state`; thêm fixture khi có tin mẫu |
| U2 | Vẫn chưa quan sát; giữ nguyên `TradingSession` và `TradingStatus`, không suy đoán ánh xạ | `sources/ssi.py` |
| U3 | Vẫn chưa quan sát; `price_scale=1`, kiểm giả lập hệ số 1000 và cảnh báo giá thập phân | `config.price_scale` |
| U4 | Vẫn chưa quan sát | `config.collector` |
| U5 | Vẫn chưa quan sát | `ssi_api` |
| U6 | Vẫn chưa quan sát | `collector.eod_retry` |
| U7 | Vẫn chưa quan sát; kiểm giả lập danh sách HOSE, loại ETF và chấp nhận S/ST; thiếu danh sách dùng regex và cảnh báo | `hct/data/clean.py:in_scope` |
| U8 | Vẫn chưa quan sát; kiểm giả lập trùng và sai thứ tự theo tin hợp lệ liền trước, mặc định loại sai thứ tự | `config.yaml:cleaning.reject_out_of_order` |
| U9 | Vẫn chưa quan sát; fixture kiểm giá ATO/ATC không phải số được chuẩn hóa thành NULL | `hct/data/clean.py` |
| U10 | Vẫn chưa quan sát; chưa có đối chiếu REST | `data_quality.rest_close_agreement` |

`TODO(decision)` của giai đoạn 2: đặc tả không có lý do loại riêng cho trường `Time` sai định dạng. Hiện giữ tin, đặt `exch_time=NULL` và cảnh báo `warn:invalid_exch_time`, tương tự trường thời gian tùy chọn bị thiếu. Ngày giao dịch sai/thiếu được loại bằng `stale_date`.

Giai đoạn 3: U4 vẫn chưa quan sát thật. Kiểm giả lập khoảng ngắt 10:20–10:23 ngày 2026-11-03; cờ `gap` dùng mọi tin raw, kể cả tin bị loại và kênh khác. Không dùng mức độ thưa của riêng một mã để suy ra mất dữ liệu. U2 vẫn theo giả định mock, không suy đoán hành vi thật lúc ATO/ATC.

`TODO(decision)` của giai đoạn 3: câu “im lặng >90 giây” không trùng hoàn toàn với khoảng được định nghĩa cụ thể `(t−90s, t]`. Hiện theo khoảng này và công cụ tham chiếu: tin đúng tại `t−90s` không nằm trong cửa sổ. Đã có kiểm thử biên tại 90 giây và lệch 1 mili giây. `gap_slots` đếm mốc thiếu dữ liệu toàn thị trường một lần mỗi ngày, không nhân với số mã.
