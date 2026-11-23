# Nhật ký xác minh dữ liệu thật

## FR-60 — kiểm chứng live bằng mock, 23/11/2026

- Đã bổ sung SRS FR-60/AC-10, lệnh `hct live` và UI Trực tiếp/Phát lại. Live là bộ xử lý SQLite, không phải bộ thu/API; không sửa `collect_v3.py`, không đọc khóa, chưa làm Giai đoạn 6. Lần này không chạy live hay evaluate trên dữ liệu thật.
- Test chia mock thành nhiều lát có khoảng mất tin, tin trùng và tin lệch thứ tự; khởi động lại bằng kết nối mới, có cả chu kỳ không có tin mới. BookEvent/lưới/các trường tài chính scores và chất lượng cuối phiên khớp batch bằng `==`, không dùng dung sai. ID model live giữ nguyên model từ các ngày trước; model trong DB không bị sửa và các hàm fit bị chặn trong test live.
- Đã kiểm khóa raw SQLite thật và retry `mode=ro`; hash raw không đổi bởi consumer. Lỗi giữa chu kỳ rollback cả kết quả/checkpoint. Cũng kiểm model train cùng ngày bị từ chối, snapshot chốt không đổi khi có model mới, cấu hình/metadata đổi hoặc raw có ngày tương lai không tiến checkpoint, tự dừng 15:00 và CLI truyền đúng `--every 30`.
- AppTest kiểm trực tiếp trống/cũ/bình thường, tuổi dữ liệu theo raw-liveness checkpoint dù sổ lệnh không đổi, đúng nhãn nguồn, nhịp làm mới 30 giây, không xem phút tương lai, đổi về phiên phát lại đã lưu và tốc độ 1x/10x/60x.
- Toàn bộ `pytest -q -p no:cacheprovider`: **195 passed in 428.43s**, gồm golden/evaluate/repro trên mock. Công thức, cấu hình tài chính, 12 mốc, ngưỡng và `fixtures/golden_mock.json` giữ nguyên.
- Điều kiện vận hành: model đúng nguồn có ngày train trước hôm nay; metadata cần có và ổn định trước tiêu thụ. Live không tự huấn luyện, không ghép DB đã có dữ liệu hôm nay mà thiếu checkpoint, không cập nhật nhãn/evaluate trong phiên. Chưa đo tải/độ trễ trên luồng thật; không suy ra xác minh SSI v3 từ test mock.

## Cập nhật 23/11/2026 — mock và đối chiếu chỉ đọc

Phạm vi: sinh mock mới bằng `tools/gen_mock.py`, seed `20261116`, có marker nguồn `application_id=1212372045`; kiểm tra toàn bộ pytest trên fixture/dữ liệu mô phỏng. Evaluate/AUC chỉ chạy trên mock. Không chạy pipeline/evaluate trên dữ liệu thật, không đọc khóa hoặc gọi API; chưa làm Giai đoạn 6.

Mock mới nằm riêng tại `data/mock_validation_20261123_01/`: đã chạy clean → grid → score → evaluate, nguồn được xác nhận là `mock` trước khi evaluate. Khớp `fixtures/golden_mock.json`:

| Kết quả mock | Giá trị |
|---|---:|
| Tin chấp nhận | 69.932 |
| Quan sát train | 420 |
| Quan sát test | 231 |
| Nhãn dương test | 169 |
| AUC S | 0,7720939110517274 (làm tròn 0,7721) |

Không sửa fixture/golden, tham số, công thức, mốc hoặc ngưỡng để đạt các kết quả này.

Toàn bộ `pytest -q -p no:cacheprovider`: **180 passed in 307.65s**, không lọc hoặc loại test. Đã chạy cả evaluate/AUC/golden/reproducibility và AppTest trên fixture/mock. Các trường hợp test mang metadata `real` vẫn dùng dữ liệu tổng hợp trong thư mục tạm; không evaluate dữ liệu thật. Mock mới có kết quả riêng tại `data/mock_validation_20261123_01/summary.json`; DB và dữ liệu sinh thử không commit.

### AMY/BMJ: kiểm tra lịch sử, chưa kết luận nguyên nhân biên giá

Chỉ truy vấn `daily_ohlc` bằng `mode=ro` và `PRAGMA query_only=ON` trên bản sao cố định `data/audit_real_20261120_01/raw_17_20_readonly.db`. Điều kiện: mã AMY/BMJ và ngày chuẩn hóa **trước** `2026-11-20`; không sửa dữ liệu thật hoặc bản sao.

| Mã | Số dòng trước 20/11 | Ngày sớm nhất | Ngày muộn nhất trước 20/11 |
|---|---:|---|---|
| AMY | 0 | Không có trong bản sao | Không có trong bản sao |
| BMJ | 7 | 2026-10-27 | 2026-11-05 |

Cả hai có dòng ngày 20/11 trong bản sao. Master ngày 20/11: AMY trần/sàn/tham chiếu `58600/39150/48900`; BMJ `14250/9520/11900`. Biên tương ứng gần ±20%, nên `ceiling/ref` nằm ngoài dải cảnh báo hiện hành `[1.05, 1.09]` (AMY 299 tin, BMJ 151 tin chấp nhận có cảnh báo). Không đổi ngưỡng, không loại mã.

**Giả thuyết — CHƯA KẾT LUẬN:** “mã mới niêm yết 20/11, biên ±20%”. Không có dòng AMY trước 20/11 trong bản sao không chứng minh ngày niêm yết; có thể lịch sử thu thập chưa đủ. BMJ đã có 7 dòng lịch sử trước đó nên cũng không thể kết luận là mã hoàn toàn mới từ dữ liệu này. Cần đối chiếu thông báo niêm yết/chuyển sàn hoặc ngày giao dịch đầu tiên từ nguồn chính thức; lần này không tra cứu thêm và không dùng giả thuyết để thay tham số/quy tắc.

### Nhãn chính và đối chiếu REST — DEC-1 giữ nguyên

Giá đóng cửa REST bằng giá biên không chứng minh còn hàng chờ; nhãn chính là trạng thái sổ lệnh stream lúc 14:45:30 (DEC-1 = tắt fallback REST).

| Ngày | Mã có REST close bằng trần/sàn master | Trong đó stream không còn hàng chờ (`NONE`) tại 14:45:30 |
|---|---:|---:|
| 2026-11-19 | 16 | 10 |
| 2026-11-20 | 16 | 7 |

Số liệu lấy từ báo cáo offline đã có, không chạy lại evaluate/AUC trên dữ liệu thật. Sổ 3 mức, thời điểm quote thô cuối, BookEvent chấp nhận cuối và lý do từng mã nằm trong [báo cáo chẩn đoán nhãn](OFFLINE_LABEL_DIAGNOSTICS_20261119_20.txt). LOCF, kiểm tra luồng sống và quy tắc loại trùng giữ nguyên; không thay nhãn stream bằng giá đóng cửa REST.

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
