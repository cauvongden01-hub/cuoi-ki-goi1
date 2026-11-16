# Nhật ký xác minh dữ liệu thật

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
