# AGENTS.md — Hướng dẫn cho Codex

Bạn xây sản phẩm **"Sức mạnh hàng chờ trần/sàn"** (HOSE) theo bốn đặc tả trong `docs/`. Người dùng là sinh viên làm đồ án, dùng bạn để viết mã. Họ **đã có khóa SSI v3 và đang thu dữ liệu thật** (bộ thu `reference/collect_v3.py` đã chạy thật), nhưng khóa chỉ nằm trên máy họ: bạn phát triển bằng **dữ liệu mô phỏng cùng định dạng thật**, và không bao giờ nhìn/dùng khóa.

## 1. Thứ tự đọc
`README.md` → `docs/01_SRS.md` (quyết định D1–D12, yêu cầu, nghiệm thu) → `docs/03_FINANCE_SPEC.md` (công thức) → `docs/02_DATA_SPEC.md` (dữ liệu, SQL, quy tắc làm sạch) → `docs/04_UI_SPEC.md`. Chạy thử `tools/` và `fixtures/` trước khi viết mã.

## 2. Quy tắc làm việc
1. **Không đoán quyết định nghiệp vụ.** Mọi tham số có sẵn trong `01_SRS` (D1–D12) và `03`. Gặp chỗ thiếu: dùng mặc định gần nhất trong tài liệu, ghi `TODO(decision): …` trong mã **và** liệt kê trong báo cáo cuối công việc; không tự thêm tính năng.
2. **Không bịa SSI.** Chỉ dùng hàm/trường đã nêu trong `02` mục 1 (nhãn [V-run]/[V-src]). Điều chưa biết [U] xử lý đúng như bảng `02` mục 8 (một nơi sửa duy nhất) và ghi vào `docs/VERIFICATION_LOG.md`.
3. **Không bao giờ đặt lệnh.** Từ `ssi_sdk` chỉ import `Config, Auth, Data, Stream` và `enums.Board`. Không dùng `Trading`, `trading_ws`, `place_*`, `subscribe_orders/positions`, `private_key`.
4. **Bí mật:** khóa chỉ đọc từ `.env`/biến môi trường `SSI_CONSUMER_ID`, `SSI_CONSUMER_SECRET`; không in, không ghi log, không đưa vào test hoặc fixture. `.env`, `data/`, `*.db` không được commit.
5. **Trục thời gian là `event_ts` (giờ sàn), không bao giờ là `recv_ts`** (D13). Công thức: làm đúng `03`. **Không chỉnh công thức/ngưỡng để kết quả đẹp hơn.** Trên mock `S` kém `raw_Q` là kết quả đúng (xem `03` mục 7).
6. **Không import `tools/oracle.py` hay `tools/reference_pipeline.py` vào `hct/`.** Chúng chỉ để đối chiếu. Được tham khảo logic, nhưng phải tự cài và có test.
7. **Làm sạch không sửa `raw_messages`.** Mọi bước dẫn xuất xóa-dựng-lại được (idempotent).
8. Mỗi giai đoạn dưới đây chỉ coi là xong khi **test của nó xanh**. Commit sau mỗi giai đoạn.
9. Chạy được trên Windows và Linux; đường dẫn dùng `pathlib`; không giả định tzdata (`02` mục 5).

## 3. Cấu trúc đích
```
hct/
  config.py  timeutil.py  db.py
  sources/   base.py  mock.py  ssi.py
  collector.py            # từ reference/collect_v3.py
  data/      clean.py  quality.py
  finance/   book.py  grid.py  features.py  scoring.py
  analytics/ split.py  models.py  evaluate.py  alerts.py  sensitivity.py  export.py
  app/       main.py  strings_vi.py  queries.py
  cli.py  __main__.py
tests/   (tên tệp theo 01_SRS mục 5)
config.yaml  .env.example  requirements.txt  .gitignore
```
`config.yaml` có mặc định ở `01_SRS` D4 và `03` (xem khối cấu hình ở `README.md`).

## 4. Lệnh CLI (FR-50)
```
python -m hct mock   --db data/raw.db        # sinh dữ liệu mô phỏng (gọi lại logic của tools/gen_mock.py, viết lại trong hct/sources/mock.py)
python -m hct clean  --raw data/raw.db --out data/hct.db
python -m hct grid   --db data/hct.db
python -m hct score  --db data/hct.db        # D,T,R,F,S, chia train/test, lưu models
python -m hct evaluate --db data/hct.db      # observations, eval_results
python -m hct export --db data/hct.db --out out/
python -m hct demo                           # mock → clean → grid → score → evaluate → export
python -m hct collect                        # cần khóa (người dùng tự chạy); chỉ giờ giao dịch (có --ignore-hours để thử)
streamlit run hct/app/main.py
```
`MockSource` ghi cùng định dạng `raw_messages` như dữ liệu thật để toàn bộ đường ống phía sau dùng chung.

## 5. Các giai đoạn và điều kiện hoàn thành

| GĐ | Việc | Xong khi |
|---|---|---|
| **0** | Bộ khung: `config.py` (đọc `config.yaml`), `timeutil.py` (UTC+7, dự phòng không tzdata), `db.py` (tạo lược đồ `02` mục 4), `.env` loader, `requirements.txt` | AC-9 xanh; tạo được `hct.db` rỗng |
| **1** | `finance/book.py`, `features.py`, `scoring.py` (hàm thuần: `book_state`, D/T/R, ECDF, S, mức, AUC, Brier, imbalance3) | AC-1 xanh (toàn bộ `finance_cases.json`) |
| **2** | `data/clean.py`, `quality.py` | AC-2 xanh; đếm lý do loại khớp `golden_mock.json.stats` sau khi có mock |
| **3** | `sources/mock.py` (sinh mock đúng như `tools/gen_mock.py`, **cùng seed ⇒ cùng tin**), `finance/grid.py` | AC-3 xanh; mock sinh ra đúng 69932 tin chấp nhận |
| **4** | `analytics/*`: chia, ECDF/ngưỡng, quan sát, nhãn, bốn phương án, bootstrap, cảnh báo, độ nhạy, xuất bảng | AC-4, AC-5, AC-7 xanh |
| **5** | `app/*` theo `04_UI_SPEC.md` | AC-6 xanh (AppTest), chạy tay xem 3 tab |
| **6** | `sources/ssi.py` và `collector.py` từ `reference/collect_v3.py` + `snapshot_master.py` theo `02` mục 7 (6 việc), kiểm thử bằng `ssi_sdk` giả | AC-8 xanh; SDK giả: ngắt/im lặng/token hết hạn/master rỗng rồi có, không mất tin |
| **7** | `docs/VERIFICATION_LOG.md` (mẫu bảng U1–U13 để người dùng điền), `README_RUN.md` hướng dẫn chạy từng bước bằng tiếng Việt đơn giản | người dùng làm theo từ máy sạch được |

Giai đoạn 6 **chỉ kiểm được bằng SDK giả** (bạn không có khóa). Ghi rõ trong báo cáo: "đã kiểm bằng giả lập, chưa kiểm bằng dữ liệu thật"; người dùng tự chạy thật.

## 6. Kiểm thử bắt buộc (tối thiểu)
`T-FIN` (fixtures), `T-CLEAN`, `T-GRID`, `T-NOLOOK`, `T-SPLIT`, `T-EVAL`, `T-GOLDEN`, `T-REPRO`, `T-UI`, `T-COL` (luồng giả: ngắt kết nối, hết token, im lặng), `T-REST` (HTTP giả: phân trang, trường chuỗi/viết hoa khác nhau, dữ liệu rỗng), `T-SEC` (quét: không có khóa dạng 32 ký tự hex trong repo, không có từ khóa giao dịch, `.gitignore` chặn `.env`/`data/`/`*.db`), `T-TIME`. Lệnh: `pytest -q`.

## 7. Khi người dùng có khóa thật (hướng dẫn cho người dùng, không tự làm thay)
1. Người dùng đã/đang thu bằng `collect_v3.py` vào `data/raw_v3.db` và chạy `python tools/inspect_v3.py --db data/raw_v3.db --day <ngày>`, rồi dán báo cáo cho bạn.
2. Bạn **chỉ sửa `sources/ssi.py`, `finance/book.py` và `config.yaml`** theo bảng U1–U13, thêm fixture mới tương ứng, cập nhật `VERIFICATION_LOG.md`. Không đổi công thức; không tự bật `label.fallback_rest` (DEC-1).
3. Với ≥ 5 phiên: `clean → grid → score → evaluate`; kiểm tra `data_quality` (bao nhiêu mốc `gap`, bao nhiêu mã thiếu lịch sử) trước khi tin vào kết quả.

## 8. Báo cáo cuối mỗi giai đoạn (ngắn)
Đã làm gì; test nào xanh; mục `TODO(decision)` nào còn; mục [U] nào chạm tới; một bước kế tiếp. Không viết lại ý tưởng hay lý thuyết.
