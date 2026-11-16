# 02 — Đặc tả dữ liệu

> **Cảnh báo lỗi thời:** theo cập nhật của người dùng, SSI đã chuyển sang API v3 (`ssi-sdk`). Mục 1, 7, 8 bên dưới mô tả v2 và không được dùng để triển khai. Trong phạm vi giai đoạn 0–5 chỉ dùng fixture và mock; không viết kết nối SSI và không suy đoán định dạng v3. Mục 2–6 về canonical schema, làm sạch, lưới và mock vẫn áp dụng. `reference/collect_raw.py` cũng đã lỗi thời.

Nhãn xác minh dùng xuyên suốt tài liệu:

| Nhãn | Nghĩa |
|---|---|
| **[V-lib]** | Đã xác minh từ mã nguồn thư viện chính thức `ssi-fc-data` v2.2.2 |
| **[V-doc]** | Chỉ có trong tài liệu SSI do người dùng cung cấp, **chưa kiểm bằng dữ liệu thật** |
| **[V-run]** | Đã xác minh bằng lần chạy thật của người dùng |
| **[U]** | **Chưa biết**, phải kiểm bằng dữ liệu thật. Mỗi mục [U] chỉ được sửa ở **một nơi** (cột "Nơi sửa" mục 8) |
| **[M]** | Giả định của dữ liệu mock |

Quy tắc cứng: không bịa endpoint, trường, giới hạn. Gặp điều chưa có ở đây thì dùng giá trị mặc định ghi trong tài liệu, ghi `WARN` vào nhật ký, và nêu trong báo cáo cuối công việc.

## 1. Nguồn SSI FastConnect Data (chỉ đọc dữ liệu thị trường, **không** dùng FCTrading)

| Mục | Nội dung | Nhãn |
|---|---|---|
| REST gốc | `https://fc-data.ssi.com.vn/` + `api/v2/Market/...` | [V-lib] |
| Lấy token | `POST api/v2/Market/AccessToken`, body `{consumerID, consumerSecret}` → `data.accessToken` | [V-lib] |
| Streaming | SignalR `https://fc-datahub.ssi.com.vn/v2.0/signalr`, hub `FcMarketDataV2Hub`, lệnh `SwitchChannels` (ví dụ `X:ALL`), sự kiện `Broadcast` và `Error` | [V-lib] |
| Thư viện | `pip install ssi-fc-data`; token hết hạn đọc từ JWT; **không tự nối lại** khi đứt | [V-lib] |
| Python/Windows | Cài được trên Python 3.13 Windows; cần thêm `tzdata` | [V-run] |
| Key hiện tại của người dùng | Bị từ chối "This connection is invalid" ở bước AccessToken (không phải key SSI hợp lệ) | [V-run] |
| Cấp key | Cần tài khoản giao dịch SSI, đăng ký tại quầy/qua môi giới, chờ duyệt, tạo key trên iBoard (key chỉ hiện một lần), có đăng ký IP cố định | [V-doc] trang đăng ký SSI |
| Phong bì tin nhắn | `{"DataType": "X", "Content": "<chuỗi JSON>" hoặc <object>}`. **Phải chấp nhận cả hai dạng Content** | [V-doc] |
| Kênh X | Trường: `Ceiling, Floor, RefPrice, Open, High, Low, Close, AvgPrice(bảng ghi Avg), LastPrice, LastVol, TotalVol, TotalVal, BidPrice1..10, BidVol1..10, AskPrice1..10, AskVol1..10, MarketId, Exchange, TradingSession, TradingStatus, Time (HH:MM:SS), TradingDate (DD/MM/YYYY), Symbol`. HOSE 3 mức, HNX/UPCoM 10 mức | [V-doc] |
| Streaming chỉ gửi khi có thay đổi | Mã yên ắng ở trần có rất ít tin ⇒ **không** tính D/T theo số tin (xem mục 5) | [V-doc] + suy luận; [U] mức độ thưa |
| Số kết nối, giới hạn REST/giây, hạn token Data, giờ REST cuối ngày có dữ liệu | Không nêu trong tài liệu | [U] |

Tài liệu SSI tự mâu thuẫn (đã biết, đừng "sửa" theo bên nào): `Ceiling` mô tả "Giá cao nhất"; `Avg` vs `AvgPrice`; đường dẫn `v2.0/Market` vs `api/v2/Market`; `status` 200 vs `"Success"`; `repeatedinfoList` vs `RepeatedInfo`; `SecType` "ST" vs ví dụ "S"; tên trường `Totalmatchvol` vs `TotalMatchVol` giữa mục bảng và ví dụ. ⇒ **Mọi bộ phân tích trường phải không phân biệt hoa thường** và chấp nhận cả `SecType ∈ {ST, S}`.

### REST dùng trong dự án (chỉ ba việc)
| Việc | Endpoint (GET, `api/v2/Market/…`) | Tham số | Nhãn |
|---|---|---|---|
| Danh sách mã HOSE | `Securities` hoặc `SecuritiesDetails` | `market=HOSE`, `pageIndex` 1–10, `pageSize` ∈ {10,20,50,100,1000} | [V-doc] |
| Lịch sử khối lượng cho R | `DailyStockPrice` | `fromDate`,`toDate` (`dd/mm/yyyy`), `market`, `symbol`, `pageIndex`,`pageSize`. Lấy `Totalmatchvol` (khối lượng **khớp lệnh thường**) và `Totaldealvol` (thỏa thuận; **không** dùng cho R) | [V-doc] |
| Đối chiếu nhãn | `DailyStockPrice`: `Closeprice` so `Ceilingprice`/`Floorprice` | như trên | [V-doc]; chỉ để đối chiếu |

Giãn cách gọi REST ≥ 0,3 giây giữa hai lần gọi (giá trị phòng ngừa, giới hạn thật [U]). Mọi giá trị trong phản hồi REST là chuỗi, phải ép kiểu. Không gọi `DailyOhlc/IntradayOhlc/DailyIndex/IndexComponents` (không cần).

## 2. Sự kiện sổ lệnh chuẩn (canonical `BookEvent`)

Mọi nguồn (Mock, SSI, về sau NEO) phải chuyển về một dạng này. Phần còn lại của hệ thống **không** được biết SSI.

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `raw_id` | int | khóa `raw_messages.id` |
| `symbol` | str | chữ hoa |
| `trading_date` | `YYYY-MM-DD` | từ `TradingDate` (DD/MM/YYYY) |
| `recv_ts` | `YYYY-MM-DD HH:MM:SS.mmm` | giờ Việt Nam (UTC+7), **đồng hồ thời gian chuẩn của hệ thống** |
| `exch_time` | `HH:MM:SS` | từ `Time`; chỉ dùng để khử trùng/thứ tự, **không** dùng làm trục thời gian |
| `ceiling, floor, ref` | int | giá nguyên theo đơn vị nguồn × `price_scale` |
| `last_price, total_vol` | int hoặc NULL | |
| `bid[1..3]`, `ask[1..3]` | (price:int hoặc NULL, vol:int hoặc NULL) | rỗng = NULL |
| `trading_session`, `trading_status` | str hoặc NULL | giữ nguyên chữ, giá trị thật [U] |

**Chuẩn hóa mức giá/khối lượng:** giá trị `0`, `""`, thiếu trường, không phải số (ví dụ `"ATO"`,`"ATC"`) ⇒ `NULL`; khối lượng ≤ 0 ⇒ `NULL`; ép kiểu bằng `round(float(x) × price_scale)` với giá. `price_scale` mặc định 1; nếu dữ liệu thật có giá thập phân (ví dụ 28.6 nghìn đồng) thì đặt 1000 (đơn vị giá streaming là [U]). Bộ làm sạch ghi cảnh báo `warn:fractional_price` khi `price_scale=1` mà giá có phần thập phân.

Giao diện nguồn (`hct/sources/base.py`):
```python
class Source(Protocol):
    def messages(self) -> Iterator[RawMessage]: ...      # chỉ dùng khi phát lại/mock
    def to_book_event(self, raw: RawMessage) -> BookEvent | Reject: ...
```
`Reject` mang `reason` thuộc bảng mục 3 và `detail`.

## 3. Quy tắc làm sạch (áp theo thứ tự, mỗi tin ra đúng một kết quả)

Đầu vào: bảng `raw_messages` (ghi nguyên văn, không bao giờ sửa). Đầu ra: `book_events` hoặc `rejected_messages`. Chạy lại phải cho kết quả y hệt (idempotent): xóa và dựng lại bảng đích.

| # | Kết quả | Điều kiện | Dòng fixture |
|---|---|---|---|
| 1 | `rejected:bad_json` | không parse được JSON (cả phong bì lẫn `Content` dạng chuỗi) | `bad_json` |
| 2 | `skipped:other_channel` | `DataType` ≠ `X` (đếm, không phải lỗi) | `other_channel` |
| 3 | `rejected:missing_symbol` | thiếu/rỗng `Symbol` | — |
| 4 | `rejected:not_in_scope` | `Exchange` ≠ `HOSE` hoặc mã không thuộc danh sách cổ phiếu HOSE (bảng `securities`; nếu chưa có thì regex `^[A-Z]{3}$` + cảnh báo) | `non_hose` |
| 5 | `rejected:missing_reference_prices` | thiếu `Ceiling`/`Floor`/`RefPrice` hoặc ≤ 0 | `missing_ceiling` |
| 6 | `rejected:price_order` | không thỏa `floor ≤ ref ≤ ceiling` | `price_order` |
| 7 | `rejected:negative_volume` | có khối lượng mức 1–3 < 0 | `negative_volume` |
| 8 | `rejected:stale_date` | `TradingDate` ≠ ngày của `recv_ts` | `stale_date` |
| 9 | `rejected:duplicate` | cùng (`symbol`, ngày) và bộ (`exch_time`,`total_vol`,`last_price`, 3 mức mua, 3 mức bán) **giống hệt tin hợp lệ liền trước** của mã đó | `dup_of_ok_1` |
| 10 | `rejected:out_of_order` | `exch_time` nhỏ hơn `exch_time` của tin hợp lệ liền trước cùng mã/ngày (cấu hình `reject_out_of_order`, mặc định bật; hành vi thật [U]) | `out_of_order` |
| 11 | `accepted` | còn lại. Mức giá không phải số ⇒ lưu `NULL` (tính là `accepted`) | `ok_*`, `object_content`, `non_numeric_level` |

Cảnh báo (không loại): `|recv_ts − exch_time| > 120 s` (đếm vào `data_quality.clock_skew`); giá trần/ref ngoài khoảng 1,05–1,09 với HOSE (đếm `band_unexpected`; biên độ HOSE ±7% là kiến thức chung, **không** từ SSI).

Thứ tự trong chuỗi: `ORDER BY recv_ts, id`. Khóa trùng là quy tắc ngầm vì tin không có mã duyệt riêng [U].

Tệp `fixtures/raw_sample.jsonl` (13 dòng, thứ tự = số dòng) và `fixtures/expected_clean.json` cho đáp án từng dòng. Mỗi dòng JSON có `recv_ts, trading_day, channel, payload` như một hàng `raw_messages`.

## 4. Lược đồ SQLite

Hai tệp tách biệt để bộ thu không bao giờ bị khóa: `data/raw.db` (chỉ bộ thu ghi) và `data/hct.db` (dữ liệu dẫn xuất; giao diện mở **chỉ đọc**: `sqlite3.connect("file:data/hct.db?mode=ro", uri=True)`). Cả hai bật `PRAGMA journal_mode=WAL`. Thời gian lưu dạng chuỗi giờ Việt Nam không hậu tố múi giờ. Đơn vị giá/khối lượng: số nguyên.

**raw.db** (giữ nguyên như `reference/collect_raw.py`):
```sql
CREATE TABLE raw_messages(id INTEGER PRIMARY KEY AUTOINCREMENT, recv_ts TEXT NOT NULL, trading_day TEXT NOT NULL, channel TEXT, payload TEXT NOT NULL);
CREATE INDEX ix_raw_day ON raw_messages(trading_day, recv_ts);
CREATE TABLE collector_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, level TEXT, event TEXT, detail TEXT);
```
`daily_prices` mock được sinh ngay trong `raw.db` mock cho tiện; với dữ liệu thật nó được nạp vào `hct.db` (bảng dưới). Bộ đọc chấp nhận bảng ở một trong hai tệp.

**hct.db**:
```sql
CREATE TABLE securities(symbol TEXT PRIMARY KEY, market TEXT, sec_type TEXT, name TEXT, loaded_at TEXT);
CREATE TABLE daily_prices(trading_date TEXT, symbol TEXT, ceiling INTEGER, floor INTEGER, ref INTEGER, close INTEGER,
  total_match_vol INTEGER, total_deal_vol INTEGER, source TEXT, PRIMARY KEY(trading_date, symbol));
CREATE TABLE book_events(raw_id INTEGER PRIMARY KEY, symbol TEXT NOT NULL, trading_date TEXT NOT NULL, recv_ts TEXT NOT NULL,
  exch_time TEXT, ceiling INTEGER NOT NULL, floor INTEGER NOT NULL, ref INTEGER NOT NULL, last_price INTEGER, total_vol INTEGER,
  bid1_p INTEGER, bid1_v INTEGER, bid2_p INTEGER, bid2_v INTEGER, bid3_p INTEGER, bid3_v INTEGER,
  ask1_p INTEGER, ask1_v INTEGER, ask2_p INTEGER, ask2_v INTEGER, ask3_p INTEGER, ask3_v INTEGER,
  trading_session TEXT, trading_status TEXT);
CREATE INDEX ix_be ON book_events(symbol, trading_date, recv_ts);
CREATE TABLE rejected_messages(raw_id INTEGER PRIMARY KEY, reason TEXT NOT NULL, detail TEXT);
CREATE TABLE grid_states(trading_date TEXT, symbol TEXT, slot TEXT, state TEXT, q INTEGER, gap INTEGER,
  bid1_v INTEGER, bid2_v INTEGER, bid3_v INTEGER, ask1_v INTEGER, ask2_v INTEGER, ask3_v INTEGER,
  PRIMARY KEY(trading_date, symbol, slot));             -- state ∈ CEIL|FLOOR|CONTESTED|NONE
CREATE TABLE scores(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, status TEXT, q INTEGER, r REAL, t REAL, d INTEGER,
  f_r REAL, f_t REAL, f_d REAL, s REAL, band TEXT, delta_s REAL, alert INTEGER, model_id TEXT,
  PRIMARY KEY(trading_date, symbol, slot));              -- status = OK | NOT_SCORED_<GAP|CONTESTED|YOUNG|NO_HISTORY>
CREATE TABLE models(model_id TEXT PRIMARY KEY, created_at TEXT, config_json TEXT, train_days TEXT, params_json TEXT);
CREATE TABLE observations(trading_date TEXT, symbol TEXT, slot TEXT, side TEXT, q INTEGER, r REAL, t REAL, d INTEGER, s REAL,
  imb3 REAL, y INTEGER, final_state TEXT, PRIMARY KEY(trading_date, symbol, slot));
CREATE TABLE eval_results(model_id TEXT, scope TEXT, name TEXT, metric TEXT, value REAL, ci_low REAL, ci_high REAL,
  n_events INTEGER, n_clusters INTEGER, note TEXT);       -- value NULL + note='chua_ket_luan'|'khong_tinh_duoc' khi cần
CREATE TABLE data_quality(trading_date TEXT, metric TEXT, value REAL, PRIMARY KEY(trading_date, metric));
```
`data_quality.metric` tối thiểu: `raw_total, accepted, rejected:<lý do>, skipped:other_channel, clock_skew, gap_slots, symbols_seen, symbols_no_history, rest_close_agreement` (tỷ lệ mã có nhãn streaming = nhãn REST).

## 5. Trục thời gian, lưới và mất dữ liệu

- Múi giờ: `Asia/Ho_Chi_Minh`; nếu hệ thống thiếu tzdata thì dùng UTC+7 cố định (Việt Nam không có giờ mùa hè). **Không** để lỗi `ZoneInfoNotFoundError` làm dừng chương trình.
- Phiên khớp lệnh liên tục HOSE (cấu hình `grid.sessions`): `09:15–11:30`, `13:00–14:30`. ATO/ATC nằm ngoài lưới. Các giờ này là kiến thức chung, **hành vi sổ lệnh lúc ATO/ATC và giá trị `TradingSession` thật là [U]**.
- Lưới: mỗi phút, các mốc `HH:MM:00` từ đầu đến cuối mỗi phiên (gồm **cả hai đầu**: 09:15…11:30 và 13:00…14:30). Chuỗi mốc hợp lệ bỏ qua nghỉ trưa: mốc 11:30 liền kề 13:00 trong chuỗi chỉ số.
- Trạng thái tại mốc `t` = tin hợp lệ **cuối cùng của mã có `recv_ts ≤ t`** (giữ giá trị cuối, LOCF). Tin lúc đúng `10:00:00.000` thấy được ở mốc 10:00; tin lúc `10:00:00.001` thì không. Chưa có tin nào ⇒ `state=NONE`.
- **Mốc mất dữ liệu (`gap=1`)**: không có **bất kỳ** tin nào (mọi mã, mọi kênh, kể cả tin bị loại) trong `(t − 90s, t]`. Chỉ dựa vào `raw_messages`, không cần nhật ký. Mốc `gap` không cộng, không làm đứt chuỗi D, nhưng chuỗi nào đi qua mốc `gap` bị đánh `has_gap` và bị loại khỏi huấn luyện/kiểm chứng (`NOT_SCORED_GAP`).
- Nhãn cuối phiên: trạng thái của **tin hợp lệ cuối cùng trong ngày** nếu `recv_ts ≥ 14:45:00`; nếu bộ thu dừng sớm hơn thì `label_missing` và quan sát đó bị loại.

## 6. Dữ liệu mock

- `tools/gen_mock.py` sinh `raw.db` giả (100 mã `ZAA…ZDV`, **không phải mã thật**), 5 phiên, có lỗi cố ý: tin trùng (~1%), JSON hỏng, kênh khác, mất kết nối 3 phút lúc 10:20–10:23 ở phiên thứ hai. Cố định `--seed 20261116`; chạy hai lần phải cho tệp giống hệt.
- Dạng tin nhắn mock **theo giả định** (mục [M]); mọi chỗ khác dữ liệu thật phải sửa ở `sources/ssi.py` (mục 8), không sửa ở nơi khác.
- Mock có thật sự có tín hiệu: mỗi đợt kẹt trần/sàn có "sức mạnh ẩn" θ làm hàng chờ lớn hơn và ít vỡ hơn. Số liệu vàng (`fixtures/golden_mock.json`) cho từng bước, xem `03_FINANCE_SPEC.md` mục 7.

## 7. Bộ thu và nối lại (`hct/collector.py`)

Bắt đầu từ `reference/collect_raw.py` (đã chạy thử bằng luồng giả; đã thêm dự phòng UTC+7). Giữ nguyên hành vi: ghi nguyên văn trước, hàng đợi + luồng ghi theo lô, nối lại lùi lũy tiến 2→60 giây, xin token mới mỗi lần nối, giám sát im lặng >90 giây trong giờ giao dịch, tự dừng sau 15:00, nhật ký mỗi phút. Chuyển hằng số sang `config.yaml`; đọc khóa từ `.env` (`SSI_CONSUMER_ID`, `SSI_CONSUMER_SECRET`) hoặc biến môi trường. Thêm: (a) trước 09:00, gọi REST `DailyStockPrice` nạp lịch sử khối lượng (xem mục 1) vào `daily_prices`; (b) sau 15:00, nạp `DailyStockPrice` trong ngày để đối chiếu nhãn (có thể chưa có dữ liệu [U]: thử lại 3 lần cách 10 phút, thất bại thì ghi `WARN`, **không** chặn quy trình). Phần REST/token **chỉ chạy được khi có khóa hợp lệ**; không có khóa thì dùng `MockSource` và đánh dấu "chưa kiểm bằng dữ liệu thật".

## 8. Danh sách [U] và nơi sửa

| ID | Chưa biết | Cách kiểm bằng dữ liệu thật (`--show 50`) | Nơi sửa duy nhất |
|---|---|---|---|
| U1 | Bên rỗng khi kịch trần là `0`, `""`, thiếu, hay `null` | xem tin của mã đang kịch trần | `finance.book_state` đã chịu cả bốn; chỉ cần thêm fixture |
| U2 | Hành vi sổ lệnh lúc ATO/ATC; giá trị `TradingSession`/`TradingStatus` | đếm giá trị khác nhau theo giờ | `sources/ssi.py` (ánh xạ) |
| U3 | Đơn vị giá streaming (đồng hay nghìn đồng) | so `Ceiling/RefPrice` ≈ 1,07 và phần thập phân | `config.price_scale` |
| U4 | Số tin/phút của `X:ALL`, dung lượng/phiên | đếm `rate` trong `collector_log` | `config.collector` |
| U5 | Hạn token Data; giới hạn REST; số kết nối | quan sát lỗi, thời điểm token hết | `ssi_api` (làm mới token mỗi 4 giờ là phỏng đoán an toàn) |
| U6 | Giờ REST cuối ngày có dữ liệu | thử `DailyStockPrice` lúc 15:05, 15:30, 16:00 | `collector.eod_retry` |
| U7 | `Exchange`/`MarketId` HOSE viết thế nào; mã CW/ETF lọt vào X:ALL | đếm giá trị | `cleaning.in_scope` |
| U8 | Có tin trùng thật không; `Time` có đơn điệu không | đếm kết quả `duplicate`, `out_of_order` | `config.reject_out_of_order` |
| U9 | Lệnh `ATO/ATC` hiển thị trong giá mức 1 | xem tin 09:00–09:15, 14:30–14:45 | `cleaning` (đã chuẩn hóa chuỗi → NULL) |
| U10 | Nhãn REST có khớp nhãn streaming | `data_quality.rest_close_agreement` | chỉ báo cáo |

Điều kiện hoàn thành khi chuyển sang dữ liệu thật: mỗi dòng U1–U10 được đánh dấu "đã quan sát: <giá trị>" hoặc "vẫn chưa quan sát" trong tệp `docs/VERIFICATION_LOG.md` (Codex tạo, người dùng điền sau khi chạy thật).
