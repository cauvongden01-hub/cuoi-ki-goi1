# Gói tài liệu cho Codex — "Sức mạnh hàng chờ trần/sàn" (HOSE)

Giao diện 28/11: **Be Vietnam Pro** cục bộ, tím-kem, hero Bull & Bear,
ba chương ở thanh bên và tab con có câu tóm tắt từ dữ liệu, giải thích
ngay cạnh số. Footer theo luồng, không đè biểu đồ. Bảng dài cuộn trong
khung để mỗi tab vừa màn hình desktop. Audit: `out/ui_check/UX_AUDIT.md`;
ảnh trước/sau tại `out/ui_check/chapters/ux_before/` và `ux_after/`.
Sau khi cập nhật theme, dừng phiên Streamlit cũ bằng `Ctrl+C`, chạy lại
`streamlit run hct/app/main.py` và tải lại trang bằng `Ctrl+F5`.

Gói này đủ để một lập trình viên mới xây sản phẩm mà không phải đoán quyết định nghiệp vụ. Phát triển bằng **dữ liệu mô phỏng trước**; phần dữ liệu thật chờ khóa SSI.

Code giai đoạn 0–5 hiện dùng `event_ts` (giờ sàn), gap có miễn 90 giây đầu phiên, và nhãn LOCF tại `label.state_at=14:45:30` khi luồng còn sống. Chạy mô phỏng vào tệp riêng, không đụng raw đang thu thật:

```powershell
python -m hct demo --raw data/demo_event_time_raw.db --db data/demo_event_time_hct.db --out out/
$env:HCT_DB = "data/demo_event_time_hct.db"
streamlit run hct/app/main.py
pytest -q -p no:cacheprovider
```

Không cần `.env` hay SDK để chạy mô phỏng. Collector đã triển khai và được
kiểm bằng SDK giả; `label.fallback_rest` vẫn tắt (DEC-1).

## Nội dung
| Tệp | Dùng để |
|---|---|
| `AGENTS.md` | **Bắt đầu từ đây.** Quy tắc, cấu trúc, lệnh, 8 giai đoạn có điều kiện hoàn thành |
| `docs/01_SRS.md` | Quyết định đã chốt D1–D12, yêu cầu FR/NFR, tiêu chí nghiệm thu AC-1…AC-9 |
| `docs/02_DATA_SPEC.md` | Sự thật về SSI (có nhãn đã/chưa xác minh), sự kiện chuẩn, quy tắc làm sạch, SQL, lưới thời gian, danh sách "chưa biết" U1–U13 |
| `docs/03_FINANCE_SPEC.md` | Công thức R, T, D, S, mức, cảnh báo, nhãn, chia dữ liệu, kiểm chứng, số liệu vàng cho mock |
| `docs/04_UI_SPEC.md` | 3 chương ở thanh bên, hero, tab con một màn hình, truy vấn chỉ đọc, trạng thái lỗi |
| `fixtures/` | `finance_cases.json` (đáp án tính sẵn), `raw_sample.jsonl` + `raw_sample_context.json` + `expected_clean.json`, `golden_mock.json` |
| `tools/` | `oracle.py`, `reference_pipeline.py` (đối chiếu), `make_fixtures.py`, `gen_mock.py` (sinh dữ liệu mô phỏng cùng định dạng thật), `inspect_v3.py` (báo cáo từ dữ liệu thật) |
| `reference/` | `collect_v3.py` (bộ thu SSI v3, **đã chạy thật 17/11**), `snapshot_master.py`, `probe_v3.py` |
| `.env.example`, `.gitignore`, `requirements.txt` | Mẫu cấu hình |

## Kiểm tra gói này chạy được (30 giây)
```
pip install numpy
python tools/make_fixtures.py
python tools/gen_mock.py --db data/mock_raw_v3.db
python tools/reference_pipeline.py --db data/mock_raw_v3.db --out out.json
```
Kết quả phải khớp `fixtures/golden_mock.json` (số liệu vàng, `03` mục 7).

## Cấu hình mặc định (`config.yaml`)
```yaml
timezone: Asia/Ho_Chi_Minh        # dự phòng UTC+7 cố định
market: HOSE
paths: {raw_db: data/raw_v3.db, hct_db: data/hct.db}
grid: {sessions: [["09:15","11:30"],["13:00","14:30"]], gap_silence_seconds: 90}
features: {w_minutes: 5, vbar_days: 20, vbar_min_days: 10}
model:
  weights: [0.3333333333333333, 0.3333333333333333, 0.3333333333333333]
  observation_slots: ["09:45","10:00","10:15","10:30","10:45","11:00","11:15","13:15","13:30","13:45","14:00","14:15"]
  band_percentiles: [33, 67]
  alert_percentile: 10
  alert_horizon_minutes: 15
validation:
  n_train_days: 3
  n_test_days: 2
  min_events_per_group: 20
  bootstrap: {B: 1000, seed: 42, ci: [2.5, 97.5], min_clusters: 20}
sensitivity: {weights: [[0.3333333,0.3333333,0.3333333],[0.5,0.25,0.25],[0.25,0.5,0.25],[0.25,0.25,0.5]], w_minutes: [3,5,10]}
cleaning: {reject_out_of_order: true}
collector: {board: HOSE, stop_at: "15:00", silence_limit_seconds: 90, batch_size: 500, flush_every_seconds: 2.0, rest_min_interval_seconds: 0.3, ohlc_days_back: 45, master_retry_seconds: 300, master_min_rows: 1000}
label: {state_at: "14:45:30", fallback_rest: false}   # theo giờ sàn; fallback_rest: DEC-1, chưa được người dùng duyệt
```

## Còn thiếu / chưa biết (không chặn việc viết mã)
- Khóa SSI v3 **chỉ nằm trên máy người dùng** (`.env`); Codex không có và không cần. Mọi lần kiểm bằng dữ liệu thật do người dùng chạy.
- Các mục [U] còn mở (U5, U6, U8–U10, U13) trong `docs/02_DATA_SPEC.md` mục 8, chỉ biết được sau khi xem dữ liệu thật (dùng `tools/inspect_v3.py`).
- **DEC-1** (nhãn dự phòng bằng `daily_ohlc.close`) chờ người dùng quyết.
- Mọi kết quả từ mock phải gắn nhãn "mô phỏng"; không đưa vào báo cáo như dữ liệu thật.

## Hai mức xác minh (dùng trong báo cáo cuối công việc)
**"đã kiểm bằng giả lập"** (mock, luồng giả, HTTP giả) khác **"đã kiểm bằng dữ liệu thật"**. Chỉ được ghi mức sau khi thật sự chạy với khóa SSI.

## Giao diện và nền động

Từ thư mục dự án, chạy `streamlit run hct/app/main.py`. Giao diện có ba
chương ở sidebar, hero Bull & Bear và tab con. Nền tùy chọn là
`assets/bg/bg.gif` (mặc định, tốc độ gốc), sau đó `bg.webm` hoặc `bg.mp4`;
thiếu cả ba dùng gradient. Công tắc **Nền động** ở sidebar. Cấu hình đã bật phục vụ
tệp tĩnh; nếu Streamlit đang chạy từ trước, Ctrl+C rồi chạy lại lệnh trên.
Hướng dẫn thay GIF/WebM/MP4 và giới hạn: [README_assets.md](README_assets.md).

Chương 1 có **Tổng quan**, **Danh sách mã**, **Chất lượng dữ liệu**.
Mã chưa đủ dữ liệu chỉ xuất hiện trong mục mở rộng phía trên Danh sách mã
khi có; không có tab riêng. Mục **ⓘ Chú giải chỉ số** ở thanh bên mở trang
giải thích đầy đủ, rồi quay lại giữ nguyên ngày và mã. Bảng ít dòng tự giãn;
bảng chất lượng và Chú giải hiển thị đủ dòng bằng cuộn trang thông thường.
Chú giải chia thành bốn tab: **Chỉ số và trạng thái hàng chờ**, **Cách điểm S
được tính**, **Các thuật ngữ kiểm chứng**, **Giờ giao dịch và múi giờ**.

Thanh phát lại dùng chung ngay dưới hero ở cả ba chương: **Phát/Dừng**
(phím **Ctrl+Space**), lùi/tiến mốc, chọn giờ và tốc độ. Tự dừng ở 14:45;
bấm **Phát lại từ đầu** để xem lại. Mốc kết thúc này chỉ dùng điểm gần nhất
đã lưu, không thêm mốc kiểm chứng. Chương 3 làm mờ thanh vì kết quả cố định.
Trong **Trực tiếp**, nút **Tạm dừng cập nhật** giữ nguyên dữ liệu trên màn
hình trong bộ nhớ; collector vẫn thu. Bấm **Tiếp tục** để đọc bản mới.

## Chế độ trực tiếp

Chỉ người có khóa SSI v3 mới dùng được thu thập trực tiếp. Tự cấu hình
`SSI_API_KEY` và `SSI_API_SECRET` trong `.env` tại thư mục dự án; không gửi
khóa cho Codex. Có hai cách bật collector (chỉ chọn một cách):

1. Chạy tay trong terminal: `python -m hct collect --db data/raw_v3.db`.
2. Mở Streamlit, chọn **Trực tiếp** ở công tắc góc trên bên phải hero, bấm
   **Bật** trên thanh điều khiển ngay dưới hero. Nút **Tắt** dừng collector
   do giao diện quản lý; trạng thái tự cập
   nhật cùng nhịp 30 giây. Tiến trình chạy riêng, không chặn Streamlit.

Nhóm thu thập chỉ hiện trong Trực tiếp, không nằm ở sidebar. Khi nút bị mờ,
lý do hiện ngay cạnh: chưa cấu hình khóa, ngoài giờ hoặc có bộ thu khác đang
chạy. Ô ngày bị khóa vào hôm nay, có dấu ⓘ giải thích. Tạm dừng cập nhật chỉ
đóng băng dữ liệu đang xem; không thay cho nút Tắt thu thập.

Nút chỉ hoạt động 09:00 đến trước 15:00 (UTC+7), khi có `.env` đủ cấu hình
và không có collector khác chạy ngoài giao diện. Collector tự dừng từ
15:00. PID lưu tại `data/.collector.pid`; khóa liên tiến trình chặn bấm lặp
và nhiều phiên giao diện. Nếu không kiểm tra được tiến trình thì nút bị
khóa, không khởi chạy thêm. Không xóa PID khi collector còn chạy.

Streamlit không đọc `.env`, không nhận khóa qua tham số hay log. Một tiến
trình con của lệnh collector kiểm cấu hình và chỉ trả mã thành công/thất
bại; tiến trình collector chính tự nạp `.env`. Đầu ra con bị bỏ, giao diện
chỉ hiện trạng thái/thông báo cố định đã làm sạch. Dừng gửi tín hiệu ghi
nốt hàng đợi; nếu bị treo mới terminate, chờ rồi kill khi cần.

**Collector chỉ ghi raw**, không tự chấm điểm. Để cập nhật `hct.db`, vẫn
chạy bộ xử lý SQLite ở terminal riêng với mô hình cùng nguồn đã có:
`python -m hct live --raw data/raw_v3.db --db data/hct.db --every 30`.
Việc đóng tab trình duyệt không tự dừng collector; dùng nút dừng trước
khi đóng ứng dụng. Thu thập bằng nút đã kiểm với SDK giả, chưa chạy API thật.
