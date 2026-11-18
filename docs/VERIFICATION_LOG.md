# Nhật ký xác minh dữ liệu thật

## Cập nhật event_ts — 18/11/2026

Theo đặc tả mới do người dùng cung cấp, U1/U2/U11/U12 đã có quan sát thật; lần làm việc này chỉ kiểm bằng mô phỏng, không chạy lại bằng khóa thật.

- U8: sổ lệnh 3 mức giống tin hợp lệ trước thì loại trùng dù giờ khác; xử lý theo id, chỉ tin hợp lệ cập nhật mốc so sánh. Đã kiểm fixture thứ 14 và tình huống lệch/thứ tự giờ nhận.
- U11: event_ts từ trading_time là trục duy nhất của lưới/nhãn. recv_ts chỉ lưu chẩn đoán, có clock_offset_median; kiểm dịch giờ nhận +571 giây không đổi scores và observations.
- U12: nhãn LOCF tại label.state_at=14:45:30; luồng còn sống khi bất kỳ tin raw có trading_time trong (14:44:00,14:45:30]. Tin trùng/bị loại/MarketFlag có thời gian vẫn tính vào kiểm tra còn sống. Thiếu luồng sống thì loại toàn bộ quan sát của ngày. DEC-1 vẫn tắt.
- Gap theo mọi tin raw có trading_time, không suy từ recv_ts. Hai mốc đầu mỗi phiên 09:15/09:16 và 13:00/13:01 được miễn gap; nghỉ trưa không làm mất chuỗi D của buổi chiều. Khoảng tra cứu vẫn là (t−90s,t].
- TODO cũ về Time và biên gap đã có quy tắc cụ thể; chỉ còn bất nhất imbalance3 rỗng (fixture None, phần diễn giải ghi 0). Không đổi công thức hoặc cố làm S thắng.

## Cập nhật hợp đồng v3 — 17/11/2026

Phần ghi chép cũ bên dưới là lịch sử trước khi tài liệu v3 được cung cấp. Code giai đoạn 0–5 hiện dùng đúng hợp đồng v3 đã cập nhật trong `02_DATA_SPEC.md`: QuoteMessage 10 mức, master_snapshot và daily_ohlc. Chỉ kiểm bằng fixture/mock; không đọc khóa, không chạy bộ thu, không kết nối SSI.

- U1: bên rỗng vẫn theo giả định mock; các dạng rỗng đã kiểm bằng fixture.
- U2/U4/U5/U6/U9: không quan sát thêm; thuộc phần nguồn/thu dữ liệu thật, ngoài phạm vi lần này.
- U3: giá nguyên đồng theo tài liệu đã được người dùng xác minh; đã bỏ price_scale.
- U7: universe từ daily_ohlc, không dùng regex dự phòng; mock kiểm loại CW (152 tin).
- U8/U11: đã kiểm quy tắc trùng/sai thứ tự/lệch giờ bằng giả lập, chưa xác minh thêm bằng dữ liệu thật.
- U10: giữ nguyên volume từ daily_ohlc, chưa biết có gồm thỏa thuận; không giả định đây chỉ là khối lượng khớp lệnh thường.
- U12/DEC-1: nhãn từ quote cuối ngày có recv_ts đạt label.min_recv_time; thiếu nhãn thì loại, label_source='stream'. fallback_rest vẫn false và chưa triển khai bật khi chưa được duyệt. daily_ohlc.close chỉ dùng đối chiếu chất lượng.
- TODO cũ về Time đã được đóng: trading_time sai định dạng phải bị stale_date theo đặc tả v3. Hai điểm về imbalance3 rỗng và biên 90 giây vẫn theo fixture/khoảng thời gian cụ thể.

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
