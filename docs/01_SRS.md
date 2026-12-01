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
| D8 | **Một** ứng dụng Streamlit với 3 chương ở thanh bên và tab con; mỗi màn hình vừa 1440×900, bảng dài cuộn nội bộ (cập nhật bố cục 27/11/2026) |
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
| FR-40 | Giao diện 3 chương ở thanh bên, hero và tab con theo `04_UI_SPEC.md`, không cuộn dọc trang ở 1440×900; có chú thích chung, đủ trạng thái lỗi/trống | `app` | T-UI |
| FR-50 | CLI `python -m hct <lệnh>` (xem `AGENTS.md` mục 4) chạy được hoàn toàn bằng mock | `cli` | T-E2E |
| FR-51 | Xuất bảng/hình cho báo cáo ra `out/` (CSV + PNG) | `analytics` | T-E2E |
| FR-60 | Thời gian thực: đuôi SQLite chỉ đọc, checkpoint tăng dần, mô hình từ ngày trước cố định, UI Trực tiếp/Phát lại | `live`, `cli`, `app` | T-LIVE, T-UI |

### FR-60 — Thời gian thực (bổ sung 23/11/2026)

- Lệnh: `python -m hct live --raw data/raw_v3.db --db data/hct_live.db --every 30`. Đây là bộ xử lý dữ liệu đã được bộ thu ghi vào SQLite; không gọi API, không đọc khóa, không sửa `collect_v3.py`. Không dùng DB Phát lại làm đầu ra live.
- Raw mở `mode=ro`, `query_only=ON`; mỗi snapshot chỉ đọc payload có `id` lớn hơn watermark đã commit, theo thứ tự nhận, của ngày hôm nay theo UTC+7. Master/universe/lịch sử được đọc làm ngữ cảnh; không dùng `recv_ts` làm trục tính toán. SQLite locked/busy được thử lại có chờ; lỗi khác không bị nuốt.
- DB dẫn xuất lưu checkpoint, các thời điểm raw hợp lệ (kể cả tin trùng/kênh khác) và trạng thái cần để khôi phục bộ làm sạch. BookEvent, lý do loại, chỉ số chất lượng, lưới, điểm và checkpoint được commit nguyên tử. Khởi động lại không đếm hoặc chèn trùng. Một bộ live phục vụ một raw/DB; raw bị cắt ngắn/thay thế hoặc master/universe/lịch sử trước phiên đổi sẽ báo lỗi, không âm thầm bỏ tin.
- Cần sẵn model cùng nguồn với mọi ngày train **trước hôm nay**. Chốt snapshot model cho cả phiên: ECDF, trọng số, q33/q67, p10 và cấu hình đặc trưng giữ nguyên; không fit ECDF/phân vị/calibrator trong ngày. Không có model hợp lệ thì báo lỗi, không tự huấn luyện. Không chạy evaluate/AUC và không tạo nhãn cuối phiên trong live.
- Điểm và lưới hôm nay được cập nhật lại từ các sự kiện đã chấp nhận khi có dữ liệu đến muộn hoặc khi đồng hồ tiến; không tạo mốc tương lai. Các ngày trước và model đã lưu giữ nguyên. Dừng từ 15:00 Việt Nam, kể cả khi không có tin mới. Metadata giá/universe cần có trước khi tiêu thụ tin; DB bắt đầu từ các phiên trước, không trộn sẵn dữ liệu hôm nay chưa có checkpoint.
- UI có chế độ **Trực tiếp** tự đọc lại DB mỗi 30 giây, chỉ xem hôm nay và phút lưới gần nhất; dòng `● Trực tiếp, cập nhật lúc HH:MM:SS`. Không có dữ liệu thì báo trống; `event_ts` mới nhất cũ hơn 180 giây thì cảnh báo. Trạng thái cập nhật lấy từ checkpoint và cả raw trùng, không coi một sổ lệnh không đổi là mất kết nối.
- Bật từ UI chạy cả collector và scorer trong nhóm được giám sát; Tắt, worker chết hoặc đến 15:00 thì dừng cả nhóm. Mô hình phiên trước được chép nguyên từ DB Phát lại mở chỉ đọc sang DB live riêng; không fit/evaluate. Trực tiếp chỉ đọc DB live, Phát lại giữ DB cũ. Collector/live chạy ngoài UI không bị dừng hoặc nhận làm tiến trình của UI. Tệp `data/hct_live.db*` không vào gói nộp.
- **Phát lại** chọn phiên đã lưu và tốc độ `1x`, `10x`, `60x`. Tốc độ tính theo phút giao dịch: giữa hai mốc quan sát cách 15 phút là 900/90/15 giây thực, bỏ thời gian nghỉ trưa; có Phát/Dừng. 12 mốc quan sát khoa học vẫn nguyên; hiển thị phút gần nhất trong live không thêm mốc kiểm chứng. Cả hai chế độ giữ nhãn nguồn và câu miễn trừ, chỉ đọc DB trên UI.
- T-LIVE đưa mock vào từng lát, có duplicate/out-of-order/kênh khác/gap, khởi động lại và khóa DB. Cuối phiên đối chiếu các trường tài chính của `book_events`, `grid_states`, `scores` và chất lượng với xử lý batch, bằng so sánh chính xác không dung sai. Batch và live dùng cùng ECDF/ngưỡng huấn luyện quá khứ; `model_id` live phải giữ nguyên ID model đã chốt (không thay bằng ID lần fit batch mới). Không thay công thức, lịch, ngưỡng hoặc golden để làm khớp.

### Điều khiển collector tùy chọn từ UI (28/11/2026)

- Chỉ trong Trực tiếp: Bật/Tắt cả thu thập và chấm điểm, trạng thái Đang chạy/Đã dừng/Lỗi.
  UI chỉ điều khiển tiến trình; mọi truy vấn dữ liệu trên UI vẫn chỉ đọc.
- Chạy lệnh collector trong tiến trình riêng; không đọc dotenv trong UI,
  không truyền hoặc hiển thị khóa. Tiến trình con collector kiểm cấu hình
  chỉ trả exit code; đầu ra bị bỏ. Chỉ người có khóa mới dùng được.
- PID và khóa liên tiến trình trong `data/` chặn bật lặp/nhiều phiên UI;
  phát hiện collector chạy tay thì không bật hoặc dừng nó. Nếu không kiểm
  tra được tiến trình thì khóa các nút, không phỏng đoán là không có.
- Khóa nút Bật khi thiếu `.env`/cấu hình hoặc ngoài 09:00–15:00 UTC+7. Tắt nhóm
  của chính UI vẫn được phép ngoài giờ, không dừng tiến trình ngoài UI. Dừng
  sạch qua tín hiệu tệp, chờ ở luồng nền, terminate/kill chỉ khi cần; tự
  dừng cuối phiên và cập nhật trạng thái theo nhịp UI 30 giây.
- Kiểm bằng SDK/tiến trình giả, không dùng khóa hoặc API thật. Không thay
  đường ống live, mô hình, điểm số hoặc kết quả kiểm chứng đã lưu.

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
| AC-6 | `python -m hct demo` tạo `data/hct.db` và `out/`; 3 chương và mọi tab con chạy không lỗi trên 5 phiên, chuyển chương giữ ngày/mã, một footer, không có None/nan trong phần hiển thị; mỗi biểu đồ có Cách đọc/Ý nghĩa | AppTest + Playwright 1440×900, 1920×1080 |
| AC-7 | Chạy lại `demo` hai lần cho `hct.db` có cùng nội dung bảng `scores`, `observations`, `eval_results` | `pytest tests/test_repro.py` |
| AC-8 | Quét bảo mật qua | `pytest tests/test_security.py` |
| AC-9 | Chạy được trên Windows không có tzdata (mô phỏng bằng cách vô hiệu `zoneinfo`) | `pytest tests/test_timeutil.py` |
| AC-10 | FR-60: incremental/restart/locked, không fit trong ngày, live–batch khớp từng chữ số; AppTest trực tiếp trống/cũ/bình thường, tốc độ phát lại | `pytest tests/test_live.py tests/test_ui_live.py` |

Điều kiện "xong" cả dự án (phần mock): AC-1…AC-10 xanh; `README` của Codex ghi lệnh chạy; danh sách [U] còn mở ghi trong `docs/VERIFICATION_LOG.md`. Điều kiện "xong" phần thật (cần khóa): thu ≥ 5 phiên thật, `VERIFICATION_LOG.md` điền xong, chạy `evaluate` trên dữ liệu thật, giao diện đọc `hct.db` thật.
