# Gói tài liệu cho Codex — "Sức mạnh hàng chờ trần/sàn" (HOSE)

> **Phiên bản hiện tại chỉ dùng dữ liệu mô phỏng, giai đoạn 0–5.** Không có kết nối SSI. Mô tả SSI v2 và bộ thu trong tài liệu gốc đã lỗi thời; định dạng v3 chưa xác minh. Không chạy các tệp probe/bộ thu để dùng ứng dụng này.

Chạy sản phẩm (Python ≥ 3.11):

```powershell
python -m pip install -r requirements.txt
python -m hct demo --raw data/demo_raw.db
streamlit run hct/app/main.py
pytest -q
```

`demo` tạo `data/raw.db`, `data/hct.db`, CSV có nhãn mô phỏng và hình PNG trong `out/`. Các lệnh rời: `mock`, `clean`, `grid`, `score`, `evaluate`, `export`; xem `python -m hct --help`. Có thể đặt `--config config.yaml` trước tên lệnh. `demo` hỗ trợ `--raw`, `--db`, `--out` để dùng đường dẫn khác. Ứng dụng mở cơ sở dữ liệu dẫn xuất chỉ đọc; không cần khóa hay `.env`. Đặt biến môi trường `HCT_DB` nếu cần xem một cơ sở dữ liệu mô phỏng khác.

Lệnh ví dụ ở trên dùng riêng `data/demo_raw.db`, tránh đụng tới dữ liệu raw đang có. Nếu bỏ `--raw`, mặc định theo `config.yaml`. Bộ sinh mock từ chối ghi đè cơ sở dữ liệu chưa được xác định là mô phỏng. Các tệp dữ liệu và `out/` không được commit.

Gói này đủ để một lập trình viên mới xây sản phẩm mà không phải đoán quyết định nghiệp vụ. Phát triển bằng **dữ liệu mô phỏng trước**; phần dữ liệu thật chờ khóa SSI.

## Nội dung
| Tệp | Dùng để |
|---|---|
| `AGENTS.md` | **Bắt đầu từ đây.** Quy tắc, cấu trúc, lệnh, 8 giai đoạn có điều kiện hoàn thành |
| `docs/01_SRS.md` | Quyết định đã chốt D1–D12, yêu cầu FR/NFR, tiêu chí nghiệm thu AC-1…AC-9 |
| `docs/02_DATA_SPEC.md` | Sự thật về SSI (có nhãn đã/chưa xác minh), sự kiện chuẩn, quy tắc làm sạch, SQL, lưới thời gian, danh sách "chưa biết" U1–U10 |
| `docs/03_FINANCE_SPEC.md` | Công thức R, T, D, S, mức, cảnh báo, nhãn, chia dữ liệu, kiểm chứng, số liệu vàng cho mock |
| `docs/04_UI_SPEC.md` | 3 tab Streamlit, truy vấn, trạng thái lỗi |
| `fixtures/` | `finance_cases.json` (đáp án tính sẵn), `raw_sample.jsonl` + `expected_clean.json`, `golden_mock.json` |
| `tools/` | `oracle.py`, `reference_pipeline.py` (đối chiếu), `make_fixtures.py`, `gen_mock.py` (sinh dữ liệu mô phỏng) |
| `reference/collect_raw.py` | Bộ thu đã chạy thử bằng luồng giả (đã thêm dự phòng UTC+7) |
| `.env.example`, `.gitignore`, `requirements.txt` | Mẫu cấu hình |

## Kiểm tra gói này chạy được (30 giây)
```
pip install numpy
python tools/make_fixtures.py
python tools/gen_mock.py --db data/mock_raw.db
python tools/reference_pipeline.py --db data/mock_raw.db --out out.json
```
Kết quả phải khớp `fixtures/golden_mock.json` (số liệu vàng, `03` mục 7).

## Cấu hình mặc định (`config.yaml`)
```yaml
timezone: Asia/Ho_Chi_Minh        # dự phòng UTC+7 cố định
market: HOSE
price_scale: 1                    # [U] đơn vị giá streaming
paths: {raw_db: data/raw.db, hct_db: data/hct.db}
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
collector: {channel: "X:ALL", stop_at: "15:00", silence_limit_seconds: 90, batch_size: 500, flush_every_seconds: 2.0, rest_min_interval_seconds: 0.3}
```

## Còn thiếu để chạy dữ liệu thật (không chặn việc viết mã)
- **Khóa SSI FastConnect Data hợp lệ.** Cần tài khoản giao dịch SSI, đăng ký qua quầy/môi giới, chờ duyệt, tạo key trên iBoard. Hiện chưa có; key cũ báo "This connection is invalid".
- Các mục [U] trong `docs/02_DATA_SPEC.md` mục 8, chỉ biết được sau khi thu tin thật.
- Mọi kết quả từ mock phải gắn nhãn "mô phỏng"; không đưa vào báo cáo như dữ liệu thật.

## Hai mức xác minh (dùng trong báo cáo cuối công việc)
**"đã kiểm bằng giả lập"** (mock, luồng giả, HTTP giả) khác **"đã kiểm bằng dữ liệu thật"**. Chỉ được ghi mức sau khi thật sự chạy với khóa SSI.
