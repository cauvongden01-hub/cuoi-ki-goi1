# 02 — Đặc tả dữ liệu (SSI FastConnect **v3**)

Nhãn xác minh dùng xuyên suốt:

| Nhãn | Nghĩa |
|---|---|
| **[V-run]** | Đã quan sát bằng lần chạy thật với khóa SSI v3 của người dùng (ngày 16–17/11/2026) |
| **[V-src]** | Có trong mã mẫu chính thức của SSI (`github.com/SSI-Securities-Inc/ssi-fastconnect-v3-tutorials`) nhưng chưa chạy thật |
| **[U]** | **Chưa biết**; phải kiểm bằng dữ liệu thật. Mỗi mục [U] chỉ được sửa ở **một nơi** (mục 8) |
| **[M]** | Giả định của dữ liệu mô phỏng |

Quy tắc cứng: không bịa endpoint, tên trường, giới hạn. Điều chưa có ở đây thì dùng mặc định trong tài liệu, ghi `WARN`, và nêu trong báo cáo công việc. **Chỉ đọc dữ liệu thị trường**: tuyệt đối không dùng `Trading`, `trading_ws`, đặt/sửa/hủy lệnh, `subscribe_orders/positions`, `private_key`.

> SSI v2 (`ssi-fc-data`, `fc-data.ssi.com.vn`, SignalR, kênh `X:ALL`) **đã ngừng**. Mọi nội dung v2 trước đây bị thay hoàn toàn bởi tài liệu này.

## 1. Nguồn SSI v3 — sự thật đã quan sát

| Mục | Nội dung | Nhãn |
|---|---|---|
| Thư viện | `pip install ssi-sdk` (mô-đun `ssi_sdk`: `Config, Auth, Data, Stream`; `ssi_sdk.enums.Board`) | [V-run] |
| Đăng nhập | `Auth(Config(client_id="", api_key=…, api_secret=…, private_key="<NONE>", log_level="WARNING")).authenticate()` **không cần OTP, không cần `client_id`/`private_key`** cho dữ liệu thị trường | [V-run] |
| Nơi lấy khóa | Developer Portal v3 → Quản lý API Key (v2/iBoard không còn dùng được) | người dùng báo |
| Danh sách mã | `Data(auth).market_data.get_securities_info_by_board(Board.HOSE)` → 410 mã; trường gồm `symbol, board, stock_type ('Stock'), lot_size, listed_shares…` (**không** có trần/sàn) | [V-run] |
| **Trần/sàn/tham chiếu** | `market_data.get_master_data()` → mọi sàn (2.120 mã lúc 14:17); mỗi phần tử: `board, symbol, trading_date ('YYYY/MM/DD'), ceiling, floor, ref_price` (số nguyên đồng). **Trả về rỗng lúc 07:07**, có dữ liệu lúc 14:17; thời điểm có dữ liệu trong ngày [U6] | [V-run] |
| Lịch sử ngày | `market_data.get_ohlc_1day_historical(symbol, from_date="YYYY/MM/DD 00:00:00", to_date="YYYY/MM/DD 23:59:59")` → danh sách nến: `trading_date ('YYYY/MM/DD'), open_price, high_price, low_price, close_price, volume, value`. Gọi 410 mã cách nhau 0,3 giây chạy ổn (~3 phút) | [V-run] |
| Stream | `ws = Stream(auth).streaming; ws.on_data = cb; ws.connect(); ws.subscribe_board([Board.HOSE])`; SDK có `on_connection`, tự nối lại lùi lũy tiến, `is_token_expired`, `refresh()` | [V-src]; `connect/subscribe_board/on_data` [V-run] |
| Loại tin trong `on_data` (phiên 17/11) | `QuoteMessage`, `TradeMessage`, `ForeignRoomMessage` (**bỏ**), `MarketFlagMessage` (27 tin/ngày; nội dung [U2]), `dict` (xác nhận đăng ký: `{'method':'subscribe','channel':'DATA','status':'ok','message':'Subscribed to N topic(s)'}`) | [V-run] |
| **QuoteMessage** | `type='quote'`, `trading_time='YYYY/MM/DD HH:MM:SS'` (độ phân giải giây), `symbol`, `bid_prices[10]`, `bid_volumes[10]`, `ask_prices[10]`, `ask_volumes[10]`; mức trống = `0`; giá là **số nguyên đồng**, khối lượng là **cổ phiếu** | [V-run] |
| Khối lượng tin | Cả board HOSE gồm cả **chứng quyền (CW, vd `CVIC2607`)**: ~990.000 `QuoteMessage` và ~270.000 `TradeMessage` đến 14:19 (≈ 3.700 tin/phút). ≈ 1,3 triệu tin/ngày | [V-run] |
| Không có trong QuoteMessage | giá trần/sàn/tham chiếu (lấy từ master), giá khớp, tổng khối lượng, trạng thái phiên | [V-run] |
| Giới hạn REST/giây, số kết nối, hạn token | Không nêu trong tài liệu đã đọc | [U5] |

## 2. Sự kiện sổ lệnh chuẩn (`BookEvent`)

Mọi nguồn (Mock, SSI) chuyển về một dạng; phần còn lại của hệ thống **không** biết SSI.

| Trường | Kiểu | Lấy từ (v3) |
|---|---|---|
| `raw_id` | int | `raw_messages.id` |
| `symbol` | str | `symbol` |
| `trading_date` | `YYYY-MM-DD` | phần ngày của `trading_time` |
| `recv_ts` | `YYYY-MM-DD HH:MM:SS.mmm` giờ Việt Nam | thời điểm bộ thu nhận tin; **trục thời gian chuẩn của hệ thống** |
| `exch_time` | `HH:MM:SS` | phần giờ của `trading_time`; chỉ để khử trùng/thứ tự |
| `ceiling, floor, ref` | int | bản ghi **mới nhất** của (`trading_day`, `symbol`) trong `master_snapshot` có `board='HOSE'` |
| `bid[1..3]`, `ask[1..3]` | (price:int hoặc NULL, vol:int hoặc NULL) | phần tử 0..2 của `bid_prices/bid_volumes/ask_prices/ask_volumes`; giá trị `0`, rỗng, thiếu, không phải số ⇒ `NULL`; mảng ngắn hơn 3 ⇒ phần thiếu là `NULL`. Chỉ dùng 3 mức đầu (đủ cho công thức); không lưu mức 4–10 |

Giao diện nguồn (`hct/sources/base.py`):
```python
class Source(Protocol):
    def to_book_event(self, raw: RawMessage, ctx: Context) -> BookEvent | Reject | Skip: ...
# ctx: master theo (ngày, mã), universe, ... ; Reject mang reason (mục 3) và detail
```

## 3. Quy tắc làm sạch (áp theo thứ tự; mỗi tin đúng một kết quả)

Đầu vào: `raw_messages` (ghi nguyên văn, **không bao giờ sửa**) + `master_snapshot` + `daily_ohlc`. Đầu ra: `book_events` hoặc `rejected_messages`. Idempotent: xóa-dựng-lại, chạy lại ra y hệt.

**Universe** = tập `symbol` có trong `daily_ohlc` (bộ thu chỉ nạp cổ phiếu HOSE `stock_type='Stock'`). Chứng quyền/ETF/trái phiếu bị loại ở bước 4.

| # | Kết quả | Điều kiện | Dòng fixture |
|---|---|---|---|
| 1 | `rejected:bad_json` | `payload` không parse được | `bad_json` |
| 2 | `skipped:other_channel` | `_type` ≠ `QuoteMessage` (đếm, không phải lỗi; gồm `TradeMessage`, `MarketFlagMessage`, `dict`) | `other_channel` |
| 3 | `rejected:missing_symbol` | thiếu/rỗng `symbol` | — |
| 4 | `rejected:not_in_scope` | `symbol` ∉ universe | `not_in_scope_cw` |
| 5 | `rejected:missing_reference_prices` | không có bản ghi master HOSE của (ngày, mã) hoặc `ceiling/floor/ref_price` ≤ 0 | `missing_reference` |
| 6 | `rejected:price_order` | không thỏa `floor ≤ ref ≤ ceiling` | `price_order` |
| 7 | `rejected:negative_volume` | có khối lượng mức 1–3 < 0 | `negative_vol` |
| 8 | `rejected:stale_date` | ngày của `trading_time` ≠ `trading_day` của dòng thô, hoặc `trading_time` sai định dạng | `stale_date` |
| 9 | `rejected:duplicate` | cùng (`symbol`, ngày) và bộ (`exch_time`, 3 mức mua, 3 mức bán) **giống hệt tin hợp lệ liền trước** của mã | `dup_of_ok_1` |
| 10 | `rejected:out_of_order` | `exch_time` < `exch_time` của tin hợp lệ liền trước cùng mã/ngày (cấu hình `cleaning.reject_out_of_order`, mặc định bật; hành vi thật [U8]) | `out_of_order` |
| 11 | `accepted` | còn lại | `ok_*`, `short_levels` |

Cảnh báo (không loại): `|recv_ts − trading_time| > 120 s` ⇒ đếm `data_quality.clock_skew`; `ceiling/ref` ngoài [1,05; 1,09] ⇒ `band_unexpected` (biên độ HOSE ±7% là kiến thức chung, không từ SSI).

Thứ tự xử lý: `ORDER BY recv_ts, id`. Fixture: `fixtures/raw_sample.jsonl` (13 dòng, thứ tự = số dòng), ngữ cảnh `fixtures/raw_sample_context.json` (master + universe), đáp án `fixtures/expected_clean.json`.

## 4. Lược đồ SQLite

Hai tệp: **`data/raw_v3.db`** (bộ thu ghi; đúng như `reference/collect_v3.py` đã chạy thật) và **`data/hct.db`** (dẫn xuất; giao diện mở chỉ đọc `sqlite3.connect("file:data/hct.db?mode=ro", uri=True)`). Cả hai WAL. Thời gian là chuỗi giờ Việt Nam không hậu tố. Giá/khối lượng là số nguyên.

**raw_v3.db** (giữ nguyên; `payload` là JSON của tin, có thêm khóa `_type`):
```sql
raw_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, channel TEXT, payload TEXT NOT NULL)
collector_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, level TEXT, event TEXT, detail TEXT)
master_snapshot(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, symbol TEXT, payload TEXT NOT NULL)
  -- payload = {"board","symbol","trading_date","ceiling","floor","ref_price"}
daily_ohlc(trading_date TEXT, symbol TEXT, open INT, high INT, low INT, close INT, volume INT, value REAL, PRIMARY KEY(trading_date, symbol))
  -- trading_date dạng 'YYYY-MM-DD' (bộ thu đã đổi '/' thành '-'); bộ đọc vẫn phải chấp nhận '/'
```

**hct.db**:
```sql
CREATE TABLE securities(symbol TEXT PRIMARY KEY, board TEXT, loaded_at TEXT);
CREATE TABLE daily_volume(trading_date TEXT, symbol TEXT, volume INTEGER, close INTEGER, source TEXT, PRIMARY KEY(trading_date, symbol));
CREATE TABLE reference_prices(trading_date TEXT, symbol TEXT, ceiling INTEGER, floor INTEGER, ref INTEGER, PRIMARY KEY(trading_date, symbol));
CREATE TABLE book_events(raw_id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, trading_date TEXT NOT NULL, recv_ts TEXT NOT NULL, exch_time TEXT,
  ceiling INTEGER NOT NULL, floor INTEGER NOT NULL, ref INTEGER NOT NULL,
  bid1_p INTEGER, bid1_v INTEGER, bid2_p INTEGER, bid2_v INTEGER, bid3_p INTEGER, bid3_v INTEGER,
  ask1_p INTEGER, ask1_v INTEGER, ask2_p INTEGER, ask2_v INTEGER, ask3_p INTEGER, ask3_v INTEGER);
CREATE INDEX ix_be ON book_events(symbol, trading_date, recv_ts);
CREATE TABLE rejected_messages(raw_id INTEGER PRIMARY KEY, reason TEXT NOT NULL, detail TEXT);
CREATE TABLE grid_states(trading_date TEXT, symbol TEXT, slot TEXT, state TEXT, q INTEGER, gap INTEGER,
  bid1_v INTEGER, bid2_v INTEGER, bid3_v INTEGER, ask1_v INTEGER, ask2_v INTEGER, ask3_v INTEGER,
  PRIMARY KEY(trading_date, symbol, slot));                -- state ∈ CEIL|FLOOR|CONTESTED|NONE
CREATE TABLE scores(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, status TEXT, q INTEGER, r REAL, t REAL, d INTEGER,
  f_r REAL, f_t REAL, f_d REAL, s REAL, band TEXT, delta_s REAL, alert INTEGER, model_id TEXT,
  PRIMARY KEY(trading_date, symbol, slot));                -- status = OK | NOT_SCORED_<GAP|CONTESTED|YOUNG|NO_HISTORY>
CREATE TABLE models(model_id TEXT PRIMARY KEY, created_at TEXT, config_json TEXT, train_days TEXT, params_json TEXT);
CREATE TABLE observations(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, q INTEGER, r REAL, t REAL, d INTEGER, s REAL,
  imb3 REAL, y INTEGER, final_state TEXT, label_source TEXT, PRIMARY KEY(trading_date, symbol, slot));
CREATE TABLE eval_results(model_id TEXT, scope TEXT, name TEXT, metric TEXT, value REAL, ci_low REAL, ci_high REAL,
  n_events INTEGER, n_clusters INTEGER, note TEXT);        -- value NULL + note='chua_ket_luan'|'khong_tinh_duoc' khi cần
CREATE TABLE data_quality(trading_date TEXT, metric TEXT, value REAL, PRIMARY KEY(trading_date, metric));
```
`data_quality.metric` tối thiểu: `raw_total, accepted, rejected:<lý do>, skipped:other_channel, clock_skew, gap_slots, symbols_seen, symbols_no_history, rest_close_agreement` (tỷ lệ mã có nhãn streaming = `close_price` REST).

## 5. Trục thời gian, lưới và mất dữ liệu

- Múi giờ `Asia/Ho_Chi_Minh`; thiếu tzdata thì dùng UTC+7 cố định. Không để `ZoneInfoNotFoundError` làm dừng chương trình.
- Phiên khớp lệnh liên tục HOSE (`grid.sessions`): `09:15–11:30`, `13:00–14:30`. ATO/ATC nằm ngoài lưới. Các giờ này là kiến thức chung; **hành vi sổ lệnh lúc ATO/ATC [U9] và nội dung `MarketFlagMessage` [U2] chưa biết**.
- Lưới: mỗi phút, mốc `HH:MM:00` từ đầu đến cuối mỗi phiên, gồm **cả hai đầu** (09:15…11:30 và 13:00…14:30). Chuỗi mốc hợp lệ bỏ nghỉ trưa: 11:30 liền kề 13:00 trong chuỗi chỉ số.
- Trạng thái tại mốc `t` = tin hợp lệ **cuối cùng của mã có `recv_ts ≤ t`** (LOCF). Tin lúc đúng `10:00:00.000` thấy ở mốc 10:00; `10:00:00.001` thì không. Chưa có tin ⇒ `NONE`.
- **Mốc mất dữ liệu (`gap=1`)**: không có **bất kỳ** dòng nào trong `raw_messages` (mọi mã, mọi loại tin, kể cả bị loại) trong `(t − 90s, t]`. Chỉ dựa vào `raw_messages`. Mốc `gap` không cộng, không làm đứt D, nhưng chuỗi nào đi qua `gap` bị đánh `has_gap` ⇒ `NOT_SCORED_GAP`.
- **Nhãn cuối phiên**: trạng thái của tin hợp lệ cuối cùng trong ngày **nếu `recv_ts ≥ label.min_recv_time` (mặc định `14:45:00`)**; không có ⇒ `label_missing` và quan sát bị loại. **Rủi ro [U12]**: chưa biết luồng báo giá còn chạy sau 14:45 không. Phương án dự phòng `label.fallback_rest` (mặc định **tắt**): nhãn = (`daily_ohlc.close == ceiling/floor` của ngày), ghi `label_source='rest'`. Bật dự phòng là **quyết định cần người dùng xác nhận (DEC-1)** sau khi thấy dữ liệu thật; đừng tự bật.

## 6. Dữ liệu mô phỏng

- `tools/gen_mock.py` sinh `raw_v3.db` giả (100 mã `ZAA…ZDV`, không phải mã thật) **theo đúng định dạng thật ở mục 1**: `QuoteMessage` 10 mức, `master_snapshot`, `daily_ohlc` (25 phiên lịch sử + 5 phiên). Lỗi cố ý: tin trùng (~1%), JSON hỏng, `TradeMessage`, 30 tin/ngày của chứng quyền `CZZ2601` (phải bị `not_in_scope`), mất kết nối 3 phút lúc 10:20–10:23 ở phiên thứ hai. `--seed 20261116` cố định; chạy hai lần phải ra tệp giống hệt.
- **Giả định [M] duy nhất**: khi kịch trần, bên bán rỗng = toàn số 0 (chưa thấy bằng dữ liệu thật, mục U1). Hàm `book_state` đã chịu cả `0`, rỗng, thiếu, `None`.
- Mock có tín hiệu thật: mỗi đợt kẹt trần/sàn có "sức mạnh ẩn" θ làm hàng chờ lớn hơn và ít vỡ hơn. Số liệu vàng `fixtures/golden_mock.json`, xem `03` mục 7.

## 7. Bộ thu (`hct/collector.py`) — dựa trên `reference/collect_v3.py` (đã chạy thật 17/11)

Hành vi đã kiểm bằng dữ liệu thật: đăng nhập → chụp master (`master_snapshot`) → tải `daily_ohlc` 45 ngày cho mọi cổ phiếu HOSE → `subscribe_board([Board.HOSE])` + `subscribe_session_flag()` → ghi **nguyên văn** mọi tin (trừ `ForeignRoomMessage`) vào `raw_messages` bằng hàng đợi + luồng ghi theo lô → watchdog im lặng > 90 giây trong giờ giao dịch → dựng lại phiên kết nối; tự dừng 15:00; nhật ký mỗi phút. `reference/snapshot_master.py` chụp lại master sau 09:00.

Việc Codex phải làm ở giai đoạn 6 (không đổi hành vi ghi nguyên văn):
1. Chuyển hằng số sang `config.yaml`; khóa chỉ đọc từ `.env` (`SSI_API_KEY`, `SSI_API_SECRET`; `SSI_CLIENT_ID`, `SSI_PRIVATE_KEY` tùy chọn, mặc định trống).
2. **Chụp master lặp lại**: lúc khởi động nếu rỗng, thử lại 08:50, 09:05, 09:20 cho đến khi có ≥ 1.000 dòng (ngày 17/11 lúc 07:07 trả về rỗng). Ghi mỗi lần thành công; bộ đọc dùng bản mới nhất.
3. `daily_ohlc`: chỉ chạy một lần mỗi ngày (kiểm `max(trading_date)` đã có ngày làm việc liền trước thì bỏ qua) và lưu `trading_date` dạng `YYYY-MM-DD`.
4. Thử lại khi `is_token_expired` (đã có): thử `auth.refresh()` trước, thất bại mới `authenticate()`.
5. Tùy chọn (hỏi người dùng): lọc ngay lúc thu để chỉ ghi `QuoteMessage` của cổ phiếu HOSE (giảm ~1,3 triệu tin/ngày xuống nhiều lần). **Mặc định không lọc** (nguyên tắc thô trước).
6. Kiểm bằng SDK giả (`ssi_sdk` giả định nghĩa trong `tests/`): ngắt giữa chừng, im lặng, token hết hạn, master rỗng rồi có.
Chỉ khi người dùng có khóa mới chạy thật được.

`tools/inspect_v3.py` in báo cáo tóm tắt `raw_v3.db` (số tin, bên đối diện khi kịch trần/sàn, tin sau 14:31, lệch giờ, tin trùng) để chốt các mục [U].

## 8. Danh sách [U] và nơi sửa

| ID | Chưa biết | Cách kiểm | Nơi sửa duy nhất |
|---|---|---|---|
| U1 | Bên đối diện **khi kịch trần/sàn** là toàn `0` (giả định) hay giá/khối lượng khác | `inspect_v3.py` mục 9 | `finance/book.py` (đã chịu `0`/rỗng/`None`); thêm fixture |
| U2 | Nội dung `MarketFlagMessage` (cờ ATO/LO/ATC?) | `inspect_v3.py` mục 3 | `sources/ssi.py` |
| U3 | ~~Đơn vị giá~~ **Đã xác minh**: số nguyên đồng | — | — |
| U4 | Dung lượng DB mỗi phiên; ~1,3 triệu tin/ngày | kích thước `raw_v3.db` | `collector` (tùy chọn lọc) |
| U5 | Hạn token, giới hạn REST/giây, số kết nối | quan sát lỗi | `collector` |
| U6 | Giờ `get_master_data()` bắt đầu có dữ liệu (trống 07:07; có 14:17) | thử lúc 08:30/08:50/09:05 | `config.collector.master_retry_times` |
| U7 | ~~Lọc CW/ETF~~ **Đã giải quyết** bằng universe (`daily_ohlc`) | — | — |
| U8 | Có tin trùng/`trading_time` đi lùi thật không | đếm kết quả `duplicate`, `out_of_order` | `config.cleaning.reject_out_of_order` |
| U9 | Hành vi sổ lệnh lúc ATO (09:00–09:15) và ATC (14:30–14:45) | `inspect_v3.py` mục 7, 10 | `config.grid.sessions` |
| U10 | `daily_ohlc.volume` có gồm thỏa thuận không; đủ trùng khớp với khối lượng khớp lệnh không | so với `TradeMessage` cộng dồn (nếu cần) | báo cáo; `daily_volume` giữ nguyên |
| U11 | Độ lệch `recv_ts − trading_time` | `inspect_v3.py` mục 8 | `data_quality.clock_skew` |
| U12 | Luồng báo giá còn chạy sau 14:45 không; trạng thái sổ lệnh cuối ngày | `inspect_v3.py` mục 10 | `config.label` + **DEC-1** |

Điều kiện hoàn thành khi chuyển sang dữ liệu thật: mỗi dòng U1–U12 đánh dấu "đã quan sát: <giá trị>" hoặc "vẫn chưa quan sát" trong `docs/VERIFICATION_LOG.md` (Codex tạo bản mẫu, người dùng/Claude điền).
