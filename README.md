# Gói tài liệu cho Codex — "Sức mạnh hàng chờ trần/sàn" (HOSE)

Gói này đủ để một lập trình viên mới xây sản phẩm mà không phải đoán quyết định nghiệp vụ. Phát triển bằng **dữ liệu mô phỏng trước**; phần dữ liệu thật chờ khóa SSI.

## Chạy giai đoạn 0–5 với mô phỏng v3

Code hiện đọc QuoteMessage, master_snapshot và daily_ohlc từ SQLite; chưa có kết nối SSI và không cần đọc `.env`. Dùng đường dẫn mô phỏng riêng, tránh ghi đè `data/raw_v3.db` đang thu thật:

```powershell
python -m hct demo --raw data/demo_mock_v3.db --db data/hct_mock_v3.db --out out/
$env:HCT_DB = "data/hct_mock_v3.db"
streamlit run hct/app/main.py
pytest -q -p no:cacheprovider
```

Trên Linux: `HCT_DB=data/hct_mock_v3.db streamlit run hct/app/main.py`. Giao diện mở DB chỉ đọc. Khi `clean` gặp schema dẫn xuất v2, các bảng dẫn xuất cũ được dựng lại theo schema v3; raw luôn mở chỉ đọc. Nhãn dự phòng REST vẫn tắt (DEC-1). Bộ sinh mock chỉ ghi đè tệp do nó đánh dấu là mock hoặc mock cũ đã xác định; không ghi đè raw chưa rõ nguồn.

## Nội dung
| Tệp | Dùng để |
|---|---|
| `AGENTS.md` | **Bắt đầu từ đây.** Quy tắc, cấu trúc, lệnh, 8 giai đoạn có điều kiện hoàn thành |
| `docs/01_SRS.md` | Quyết định đã chốt D1–D12, yêu cầu FR/NFR, tiêu chí nghiệm thu AC-1…AC-9 |
| `docs/02_DATA_SPEC.md` | Sự thật về SSI (có nhãn đã/chưa xác minh), sự kiện chuẩn, quy tắc làm sạch, SQL, lưới thời gian, danh sách "chưa biết" U1–U10 |
| `docs/03_FINANCE_SPEC.md` | Công thức R, T, D, S, mức, cảnh báo, nhãn, chia dữ liệu, kiểm chứng, số liệu vàng cho mock |
| `docs/04_UI_SPEC.md` | 3 tab Streamlit, truy vấn, trạng thái lỗi |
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
  observation_slots: ["10:00","11:00","13:30","14:00"]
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
collector: {board: HOSE, stop_at: "15:00", silence_limit_seconds: 90, batch_size: 500, flush_every_seconds: 2.0, rest_min_interval_seconds: 0.3, ohlc_days_back: 45, master_retry_times: ["08:50", "09:05", "09:20"], master_min_rows: 1000}
label: {min_recv_time: "14:45", fallback_rest: false}   # fallback_rest: DEC-1, chưa được người dùng duyệt
```

## Còn thiếu / chưa biết (không chặn việc viết mã)
- Khóa SSI v3 **chỉ nằm trên máy người dùng** (`.env`); Codex không có và không cần. Mọi lần kiểm bằng dữ liệu thật do người dùng chạy.
- Các mục [U1–U12] trong `docs/02_DATA_SPEC.md` mục 8, chỉ biết được sau khi xem dữ liệu thật (dùng `tools/inspect_v3.py`).
- **DEC-1** (nhãn dự phòng bằng `daily_ohlc.close`) chờ người dùng quyết.
- Mọi kết quả từ mock phải gắn nhãn "mô phỏng"; không đưa vào báo cáo như dữ liệu thật.

## Hai mức xác minh (dùng trong báo cáo cuối công việc)
**"đã kiểm bằng giả lập"** (mock, luồng giả, HTTP giả) khác **"đã kiểm bằng dữ liệu thật"**. Chỉ được ghi mức sau khi thật sự chạy với khóa SSI.
