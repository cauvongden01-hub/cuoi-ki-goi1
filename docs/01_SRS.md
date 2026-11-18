# 01 — Yêu cầu hệ thống (SRS) và nghiệm thu

## 1. Mục tiêu và phạm vi
Sản phẩm **"Sức mạnh hàng chờ trần/sàn"** (HOSE): thu dữ liệu sổ lệnh thời gian thực từ API thị trường, tính chỉ số S (0–100) cho các mã đang kẹt trần/sàn, hiển thị trên website Streamlit và **kiểm chứng ngoài mẫu** so với các phương án đơn giản. Đồ án cá nhân môn Gói phần mềm ứng dụng cho tài chính 1 (UEL). Ý nghĩa và công thức: `03_FINANCE_SPEC.md`. Dữ liệu: `02_DATA_SPEC.md`. Giao diện: `04_UI_SPEC.md`. Cách làm việc theo giai đoạn: `../AGENTS.md`.

**Ngoài phạm vi:** đặt lệnh (tuyệt đối không), HNX/UPCoM, phái sinh, dự báo giá, khuyến nghị, đăng nhập người dùng, triển khai lên cloud, mô hình phức tạp (chỉ ECDF, phân vị, hồi quy logistic).

## 2. Quyết định đã chốt (không được tự đổi; muốn đổi phải hỏi người dùng)
| ID | Quyết định |
|---|---|
| D1 | Chỉ **HOSE**, chỉ cổ phiếu |
| D2 | **5 phiên** tự thu; 3 phiên đầu huấn luyện, 2 phiên cuối kiểm tra |
| D3 | Nguồn dữ liệu: **SSI FastConnect v3** (`ssi-sdk`, đã quan sát thật 17/11); thiết kế vẫn độc lập nguồn: `MockSource` (cùng định dạng tin thật) và `SsiSource`. NEO không làm |
| D4 | Tham số: `w=5` phút, lưới 1 phút, `V̄` = 20 phiên trước (tối thiểu 10), 12 mốc quan sát mỗi 15 phút (09:45–11:15, 13:15–14:15), cảnh báo ΔS ≤ p10, chân trời cảnh báo 15 phút, mất dữ liệu = im lặng > 90 giây |
| D5 | Ba trọng số bằng nhau (1/3) |
| D6 | Python ≥ 3.11, SQLite, Streamlit; thư viện: numpy, pandas, scikit-learn, pyyaml, plotly, tzdata, ssi-sdk, pytest |
| D7 | Tên mã nguồn tiếng Anh; tài liệu, giao diện, thông báo cho người dùng cuối tiếng Việt |
| D8 | **Một** ứng dụng Streamlit với 3 tab |
| D9 | Hai tệp SQLite: `data/raw.db` (bộ thu) và `data/hct.db` (dẫn xuất); giao diện chỉ đọc |
| D10 | Thời gian lưu giờ Việt Nam (UTC+7), dạng chuỗi `YYYY-MM-DD HH:MM:SS.mmm` |
| D11 | Dữ liệu thật **không** đưa vào kho mã/nộp bài trừ khi người dùng cho phép (điều khoản nguồn); `data/` nằm trong `.gitignore`. Chỉ nộp dữ liệu mock |
| D12 | Khóa API chỉ nằm trong `.env`; không in ra, không ghi log, không nằm trong mã/báo cáo/video |
| D13 | **Trục thời gian = giờ sàn (`trading_time` → `event_ts`), không dùng `recv_ts`**: đồng hồ máy thu thật đã lệch ~571 s (xem `02` mục 1, 5) |

## 3. Yêu cầu chức năng
| ID | Yêu cầu | Module | Kiểm bằng |
|---|---|---|---|
| FR-01 | Thu nguyên văn tin `QuoteMessage` của board HOSE (`subscribe_board`) vào `raw_messages`; không mất tin khi nối lại; nhật ký sự kiện | `collector` | T-COL |
| FR-02 | Tự nối lại lùi lũy tiến, xin token mới, phát hiện im lặng >90 s, tự dừng sau 15:00 | `collector` | T-COL |
| FR-03 | Chụp `master_snapshot` (trần/sàn/tham chiếu, thử lại đến khi có dữ liệu) và `daily_ohlc` (khối lượng lịch sử) qua `ssi-sdk` | `collector` | T-COL (SDK giả) |
| FR-10 | Làm sạch `raw_messages` → `book_events`/`rejected_messages` theo bảng `02` mục 3, idempotent | `data` | T-CLEAN |
| FR-11 | Ghi chỉ số chất lượng `data_quality` mỗi ngày | `data` | T-CLEAN |
| FR-20 | Dựng lưới 1 phút, LOCF, cờ `gap`, trạng thái `CEIL/FLOOR/CONTESTED/NONE` | `finance` | T-GRID, T-FIN |
| FR-21 | Tính D, T, R theo `03` mục 2 | `finance` | T-FIN |
| FR-22 | Tính F, S, mức, ΔS, cảnh báo theo `03` mục 3 | `finance` | T-FIN |
| FR-30 | Chia theo thời gian, không nhìn trước; lưu `models` | `analytics` | T-SPLIT, T-NOLOOK |
| FR-31 | Quan sát, nhãn, bốn phương án so sánh, AUC, Brier | `analytics` | T-EVAL |
| FR-32 | Bootstrap theo cụm, quy tắc "chưa kết luận", AUC theo mốc | `analytics` | T-EVAL |
| FR-33 | Đánh giá cảnh báo; độ nhạy trọng số và `w` | `analytics` | T-EVAL |
| FR-40 | Giao diện 3 tab theo `04_UI_SPEC.md`, hiển thị đủ trạng thái lỗi/trống | `app` | T-UI |
| FR-50 | CLI `python -m hct <lệnh>` (xem `AGENTS.md` mục 4) chạy được hoàn toàn bằng mock | `cli` | T-E2E |
| FR-51 | Xuất bảng/hình cho báo cáo ra `out/` (CSV + PNG) | `analytics` | T-E2E |

## 4. Yêu cầu phi chức năng
- **NFR-SEC:** không có khóa trong mã/log/tệp được commit; không có lời gọi tới bất kỳ endpoint đặt lệnh nào (`ssi_sdk.Trading`, `trading_ws`, `place_*`, `subscribe_orders`, `subscribe_positions`, `private_key`, `newOrder`, `cancelOrder`); `.env`, `data/`, `*.db` bị `.gitignore`. Kiểm tự động T-SEC.
- **NFR-REPRO:** cùng `raw.db` + cùng `config.yaml` + cùng seed ⇒ cùng kết quả từng chữ số; cấu hình đầy đủ được lưu vào `models.config_json`.
- **NFR-TIME:** mọi mốc giờ UTC+7; chạy được trên Windows không cài tzdata.
- **NFR-PERF:** làm sạch + dựng lưới + chấm điểm cho dữ liệu mock 5 phiên (~70.000 tin) dưới 3 phút trên máy thường.
- **NFR-OBS:** mọi quyết định loại dữ liệu có lý do được đếm; giao diện hiển thị trạng thái dữ liệu.

## 5. Nghiệm thu (người dùng/Codex đều dùng được)
| ID | Tiêu chí | Cách chạy |
|---|---|---|
| AC-1 | Toàn bộ fixtures: `finance_cases.json` (C1–C9, B1–B8, ECDF, S, bands, AUC, Brier, imbalance3) khớp | `pytest tests/test_finance.py` |
| AC-2 | `raw_sample.jsonl`: từng dòng ra đúng kết quả như `expected_clean.json` | `pytest tests/test_clean.py` |
| AC-3 | Lưới theo `event_ts`: tin 10:00:00 thấy ở mốc 10:00, 10:00:01 không thấy; nghỉ trưa không đứt D; mốc im lặng >90 s → `gap`, **ngoại trừ 90 giây đầu mỗi phiên (mốc 13:00 sau nghỉ trưa không bị `gap`)**; chuỗi qua `gap` → `NOT_SCORED_GAP`; thay đổi `recv_ts` của mọi tin một hằng số không đổi kết quả | `pytest tests/test_grid.py` |
| AC-4 | Không nhìn trước: đổi/xóa mọi tin sau mốc quan sát không làm đổi `S` tại mốc đó; `V̄` chỉ dùng ngày < ngày xét | `pytest tests/test_nolook.py` |
| AC-5 | Số liệu vàng mock (`03` mục 7) trong dung sai | `pytest tests/test_golden.py` |
| AC-6 | `python -m hct demo` (mock end-to-end) chạy xong, tạo `data/hct.db` và `out/`, rồi `streamlit run hct/app/main.py` hiển thị 3 tab không lỗi | `pytest tests/test_ui.py` (Streamlit `AppTest`) + chạy tay |
| AC-7 | Chạy lại `demo` hai lần cho `hct.db` có cùng nội dung bảng `scores`, `observations`, `eval_results` | `pytest tests/test_repro.py` |
| AC-8 | Quét bảo mật qua | `pytest tests/test_security.py` |
| AC-9 | Chạy được trên Windows không có tzdata (mô phỏng bằng cách vô hiệu `zoneinfo`) | `pytest tests/test_timeutil.py` |

Điều kiện "xong" cả dự án (phần mock): AC-1…AC-9 xanh; `README` của Codex ghi lệnh chạy; danh sách [U] còn mở ghi trong `docs/VERIFICATION_LOG.md`. Điều kiện "xong" phần thật (cần khóa): thu ≥ 5 phiên thật, `VERIFICATION_LOG.md` điền xong, chạy `evaluate` trên dữ liệu thật, giao diện đọc `hct.db` thật.
