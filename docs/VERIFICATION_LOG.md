# Nhật ký xác minh dữ liệu thật

## Hero và nút hành trình — 25/11/2026

- Sửa chuyển chương từ fragment bằng pending + chạy lại toàn app; giữ
  `st.button` và mã/ngày. La bàn dùng nền/mask mềm, không còn cạnh cắt vuông;
  mọi lớp trang trí `pointer-events:none`, nút tương tác thật ở trên.
  Khi có lựa chọn native trong bảng, ưu tiên lựa chọn đó thay vì mã cuối
  trong dropdown chi tiết; đã kiểm trường hợp đổi mã riêng rồi quay lại.
- Hero ảnh cover/gradient với KPI lấy đúng số đếm đã dùng ở thị trường,
  đồng bộ mốc/bộ lọc qua placeholder. Pill thật/mock một nền, chấm trạng thái,
  cùng hàng/ngày/Làm mới 48 px, không còn nền alert lồng bên trong.
- Đã mở 16 ảnh headless trước/sau ở 1440/1920 px; kiểm bấm thật các nút,
  đổi mốc và giữ mã/ngày. Chi tiết: [UI_HERO_JOURNEY_QA.md](UI_HERO_JOURNEY_QA.md).
  Ảnh: `out/ui_check/hero_journey/`. Không Computer Use, không sửa dữ liệu,
  công thức, ngưỡng, golden hay kết quả kiểm chứng; không chạm mục [U]/TODO mới.
- Kiểm thử cuối: **254 passed in 616.40s (10:16)**, gồm AppTest, golden và
  reproducibility. Log UTF-8: `out/ui_check/pytest_hero_journey_release.txt`.

## Trình bày kiểm chứng Chương 3 — 25/11/2026

- Bỏ cột Ghi chú lặp trong bảng AUC/Brier; thay bằng một cảnh báo vàng phía
  trên, lấy số cụm thực tế và ngưỡng `validation.bootstrap.min_clusters` hiện
  có (18/20 ở tập kiểm tra chính). Không đổi ngưỡng, số liệu hoặc CI.
- Bảng chính dùng HTML từ cùng Styler để có badge vàng “tham khảo” cạnh CI S
  và tooltip thực trên dấu `—`. Bảng native vẫn có trong mục “Sắp xếp / xem
  bảng tương tác”; CSV tiếp tục dùng dữ liệu đầy đủ, gồm metadata gốc.
- Hiện kết luận chính dựa trên AUC/CI đã lưu và CI hiệu AUC chứa 0 của cả ba
  baseline. Không áp câu AUC 0,93 lên mock hay bộ dữ liệu không khớp.
- Đọc CSV paired bootstrap bổ sung đã có trong `out/official_real_*/`;
  đối chiếu nguồn, model_id, train/test, N và AUC từng phương án với mô hình
  của DB. CSV khác bộ hoặc mơ hồ bị bỏ qua; không chạy bootstrap/evaluate/fit.
  Giữ nhãn “bổ sung, thêm sau khi đã thấy kết quả” và lời giải thích khoảng
  chứa 0. Đường tham chiếu AUC=0,5 giữ nguyên trên biểu đồ.
- Đã kiểm headless một badge và ba tooltip, ảnh
  `out/ui_check/validation_table_20261125.png`. Không dùng Computer Use,
  không đọc khóa, không sửa DB/golden/công thức. Không có TODO hoặc mục [U] mới.
- `python -m pytest -q -p no:cacheprovider`: **248 passed in 617.69s (10:17)**,
  gồm AppTest, golden và reproducibility. Log UTF-8:
  `out/ui_check/pytest_validation_presentation.txt`.

## DB/giao diện thống nhất 5 phiên — 24/11/2026

- Thay thiết kế hai bộ dữ liệu ở mục trước: bỏ hoàn toàn widget và module “Bộ dữ liệu”. Giao diện chỉ đọc một DB đã cấu hình (`data/hct.db` mặc định), một ô ngày có nhãn train/test, mặc định ngày cuối. Override archive `official_real_*/hct_official.db` từ hướng dẫn cũ được đưa về DB thống nhất. Phát lại và Trực tiếp dùng cùng DB; Trực tiếp chuyển sang hôm nay, không biến phiên lịch sử thành dữ liệu live khi hôm nay trống.
- Nguyên nhân đã kiểm tra: DB theo dõi cũ chỉ có 23/11 và không có observations/eval_results đã tính, trong khi DB kiểm chứng có đủ bảng và 5 phiên. Ngoài ra, AppTest dữ liệu thật bị chặn ở `latest_event`: truy vấn MAX chỉ lọc theo ngày không tận dụng được chỉ mục `(symbol,trading_date,event_ts)`, trì hoãn dựng Chương 2–3. Đổi sang MAX theo từng mã trong universe rồi lấy MAX chung, tận dụng chỉ mục hiện hữu; có test đối chiếu bằng đúng với truy vấn tham chiếu, kể cả giới hạn phút live. Không đổi dữ liệu/công thức và không cần sửa schema.
- Thêm `hct batch --raw ... --db ... --frozen-model ...`: snapshot raw/master đúng các ngày train/test và OHLC đến ngày cuối bằng mode=ro/query_only/transaction đọc; giữ marker nguồn. Clean → grid → score bằng toàn bộ tham số mô hình đã fit, không fit ECDF/calibrator hoặc evaluate lại. So sánh chính xác từng scores/observations với DB đóng băng trước khi xuất; chênh lệch là dừng. Model/ID/params_json và eval_results chính thức được lưu cùng observations trong DB thống nhất. Chương 3 luôn dùng evaluation chính, độc lập ngày đang xem và snapshot live.
- Xuất DB có backup cũ và transaction WAL thay các bảng dẫn xuất; xóa checkpoint live cũ để không tiếp tục mốc của DB một phiên đã bị thay. Không ghi raw hoặc DB kiểm chứng đối chiếu. Lượt dựng thực đầu tiên được ngắt trước xuất để sửa lỗi ATTACH URI Windows phát hiện bằng test fake; lượt sau chạy lại snapshot → clean → grid → frozen score → xuất. Không xem/chọn AUC mới và không thay tham số.
- Snapshot hiện có thêm OHLC 23/11 so với snapshot kiểm chứng cũ (13.401 so với 13.033 hàng). Phần đối chiếu REST của chất lượng dữ liệu có thể được bổ sung cho 23/11; kết quả kiểm chứng chính thức được giữ nguyên và mọi điểm/quan sát phải bằng đúng bản cũ.
- AppTest mới cho từng ngày 17/18/19/20/23 trên bản mock đổi lịch: chọn ngày, tương tác chọn mã ở Chương 2, điều hướng sang Chương 3, bảng bốn phương án giữ nguyên và không có widget hai nguồn; hash DB không đổi. Kiểm tra thêm bằng AppTest trên DB kiểm chứng thật: cả 5 ngày đều có 227 dòng chi tiết và 4 dòng so sánh, không exception/error. Không dùng Computer Use, trình duyệt hoặc chụp màn hình.
- Hướng dẫn lệnh tạo DB/mở UI tại `docs/UNIFIED_DB.md`. Không thay golden, công thức, trọng số, mốc, ngưỡng hoặc kết quả chính thức; không đọc khóa/gọi API và không mở rộng sang Giai đoạn 7.
- Toàn bộ `python -m pytest -q -p no:cacheprovider`: **237 passed in 577.62s**, gồm AppTest từng ngày, đối chiếu truy vấn tin cuối, batch frozen không fit, backup/thay DB, golden/repro và SDK collector giả.
- Lượt thật hoàn tất tại `data/hct_batch_j7tithqe/manifest.json`: tổng 1.718,409 giây (~28 phút 38 giây), snapshot 140,860; clean 1.067,588; grid 241,298; frozen score/verify 233,854; xuất 34,798. `data/hct.db` có 461.718 dòng lưới, 6.084 scores, 310 observations (20/30/100/83/77 theo ngày), 131 eval_results và 1 model `real-199ec9ba543fc411`. Đối chiếu trực tiếp toàn bộ scores/observations/eval_results/models với DB chính thức: bằng đúng, không dung sai. Model và kết quả 150 train/160 test (115 dương) không thay đổi.
- Sau xuất, chạy lại AppTest trên chính DB thống nhất qua entry point ứng dụng (bao gồm xử lý override archive cũ): đủ 5 ngày, mỗi ngày Chương 2 có 227 dòng và Chương 3 có 4 phương án; không exception/error và bảng kiểm chứng không đổi. Chất lượng REST 23/11 đã có đối chiếu với OHLC mới, tỷ lệ 0,9809782608695652; đây là bổ sung chẩn đoán dữ liệu, không thay nhãn stream hoặc kết quả chính. Backup DB cũ: `data/hct_batch_j7tithqe/previous_hct.db`.

## Giao diện chọn bộ dữ liệu — 24/11/2026

- Thêm mục “Bộ dữ liệu” ở sidebar: chuyển giữa DB đang theo dõi và các bộ kiểm chứng đã hoàn tất. Khi không đặt `HCT_DB`, ưu tiên bộ kiểm chứng đã lưu mới nhất để xem đủ các phiên; vẫn tôn trọng DB được cấu hình rõ bằng biến môi trường. Nếu biến môi trường trỏ vào archive, vẫn có lựa chọn quay lại DB theo dõi trong cấu hình.
- Chỉ phát hiện thư mục `data/official_real_*/` có manifest `complete` và DB dẫn xuất tồn tại; không nhập/sao chép/tính lại dữ liệu. Bộ kiểm chứng dùng chế độ phát lại, giữ danh sách ngày đã lưu; đổi bộ dữ liệu dừng phát và đặt lại ngày/mã/mốc để tránh trạng thái cũ không hợp lệ.
- AppTest mới kiểm mặc định không cần biến môi trường, xử lý override đã trỏ vào archive, chuyển DB một phiên sang năm phiên, chọn ngày và chuyển lại; hash các DB không thay đổi. Không đổi công thức, golden hoặc kết quả kiểm chứng. Đây là sửa UI, không bắt đầu Giai đoạn 7.
- Toàn bộ `python -m pytest -q`: **232 passed in 447.32s**, gồm AppTest mới/cũ, collector SDK giả, golden và reproducibility trên mock.

## Giai đoạn 6 — collector thị trường SSI v3, 24/11/2026

**Đã kiểm bằng giả lập, chưa kiểm bằng dữ liệu thật.** Không chạy collector với SDK thật, không gọi API và không đọc khóa/.env thật. Không sửa bất kỳ `collect_v3.py` nào đang dùng; không chạy lại kiểm chứng chính thức hoặc phân tích bổ sung.

- Thêm `hct/collector.py`, SDK boundary lazy ở `hct/sources/ssi.py` và lệnh `python -m hct collect --db <raw-db>`. Chỉ lệnh collect mới nạp `.env`/biến môi trường `SSI_API_KEY`, `SSI_API_SECRET` theo đặc tả v3 hiện hành. Không cần/nạp thông tin tài khoản hoặc khóa ký; không import/gọi chức năng đặt lệnh. SDK chỉ được import `Config, Auth, Data, Stream` và `Board`. `requirements.txt` bổ sung `ssi-sdk`; demo/live xử lý SQLite/UI không tự import SDK hoặc nạp khóa.
- Raw-first: callback đưa mọi tin được SDK giao vào FIFO trước khi kiểm đồng hồ/nội dung; giữ tin trùng và mọi trường, không lọc mã/CW tại lúc thu. Ngoại lệ `ForeignRoomMessage` được bỏ theo đặc tả/reference; tin kênh khác vẫn giữ. Chuỗi có sẵn được lưu nguyên văn kể cả JSON hỏng; đối tượng SDK được tuần tự hóa đủ trường thành JSON UTF-8 cùng `_type`, Decimal giữ bằng chuỗi. Không tuyên bố có thể khôi phục tin server không giao trong khoảng mất kết nối.
- SQLite WAL, một luồng ghi theo lô (500 mục hoặc 2 giây), flush FIFO lúc đóng; lỗi writer/callback/worker không bị nuốt âm thầm. Từ chối DB mock hoặc DB dẫn xuất trước khi sửa. Không thay schema tài chính, công thức, golden, trọng số/ngưỡng/mốc quan sát. So sánh cấu hình YAML xác nhận chỉ phần collector thay đổi.
- Nối lại lùi lũy tiến 2–60 giây, đăng ký lại HOSE/session flags; khi token hết hạn thử `refresh()` rồi mới `authenticate()` nếu refresh thất bại. Im lặng **>90 giây** trong 09:00–11:30 hoặc 13:00–14:45 thì dựng lại stream; nghỉ trưa không kích hoạt watchdog. `--ignore-hours` chỉ mở watchdog ngoài giờ, vẫn dừng 15:00 giờ Việt Nam. Backoff kiểm tra giờ dừng mỗi giây; request SDK đang chạy được chờ kết thúc (timeout cấu hình SDK 10 giây), không khởi tạo request REST mới sau giờ dừng.
- Metadata chạy trên luồng/Auth/Data riêng, không chặn stream. Master của đúng ngày được thử lại mỗi 300 giây đến khi đạt ≥1000 dòng; master rỗng/cũ/lỗi có nhật ký. Ghi cảnh báo thiếu master khi hết phiên; `clean` bổ sung cảnh báo rõ cho ngày thiếu master, giữ nguyên quy tắc loại `missing_reference_prices`.
- OHLC 45 ngày cho cổ phiếu `Stock` board HOSE, không CW/ETF; cách các lần gọi REST ít nhất 0,3 giây. Mỗi mã thành công không tải lại khi chỉ mã khác lỗi; ghi dấu `ohlc_done` sau khi dữ liệu đã commit, đọc dấu này khi khởi động lại cùng ngày để không tải lại cả lượt đã hoàn tất. Nếu tiến trình bị tắt đột ngột trước dấu hoàn tất, lần khởi động sau có thể nạp lại lượt chưa hoàn tất bằng upsert (không khẳng định exactly-once xuyên crash).
- Tin đầu có `trading_time` lệch giờ máy >30 giây: cảnh báo đồng bộ giờ Windows và tiếp tục thu. Log bộ thu chỉ chứa sự kiện cố định/số đếm, không in payload, cấu hình, token hoặc chi tiết exception SDK. Đã test bằng bí mật giả sinh lúc chạy rằng lỗi chứa bí mật không xuất hiện ở console, log hoặc DB; quét mã/AST/đường dẫn Git chặn khóa dạng 32 hex, chức năng đặt lệnh và `.env`/data/DB được theo dõi.
- Kiểm thử fake SDK: nhận tin/10 mức/trường lạ/Unicode/JSON lỗi/Decimal/enum; tin trùng trước và sau mất kết nối; exception wait và backoff; refresh thành công/thất bại; im lặng 90 rồi 91 giây/nghỉ trưa; dừng 15:00 kể cả khi backoff/ignore-hours hoặc khởi động sau giờ; master rỗng/cũ/lỗi rồi có, OHLC rate limit/retry/marker theo ngày; luồng metadata và stream đồng thời; lỗi writer/worker; CLI và boundary môi trường giả. Socket thật bị chặn trong test collector.
- Mục [U] liên quan: U4 (dung lượng raw), U5 (token/rate limit/số kết nối), U6 (giờ có master), U11 (lệch đồng hồ). Chỉ triển khai cơ chế theo spec; giả lập không xác minh thêm các giá trị thực tế. Không có TODO(decision) mới.
- Toàn bộ `python -m pytest -q`: **229 passed in 472.71s**, gồm T-COL/T-REST bằng SDK giả, T-SEC, golden/repro/evaluate mock và AppTest. Rà soát 10 tệp staged không có literal khóa 32 hex, đường dẫn bí mật/dữ liệu/DB hoặc `collect_v3.py` trong commit. Tất cả tệp mới/sửa được ghi UTF-8.
- **Dừng trước Giai đoạn 7 theo yêu cầu.** Chưa sửa README/README_RUN hoặc `.env.example`; bước kế tiếp là hướng dẫn cài/chạy, rà soát bí mật và thử lại từ đầu bằng mock, sau khi báo người dùng.

## Phân tích bổ sung — bootstrap ghép cặp hiệu AUC

**bổ sung, thêm sau khi đã thấy kết quả**. Phân tích này được yêu cầu sau lần kiểm chứng chính thức; không thay kết quả chính và không dùng để chọn tham số.

- Chỉ đọc `data/official_real_20261117_23_01/hct_official.db` bằng `mode=ro`, `query_only=ON`. Dùng 160 quan sát kiểm tra ngày 20/23 và model `real-199ec9ba543fc411` đã huấn luyện trên 17/18/19. S lấy từ observations; baseline suy luận bằng calibrator đã lưu, không fit lại. Kiểm tra AUC tái hiện khớp chính xác AUC chính trước khi xuất CSV. Không đọc raw/API/khóa, không sửa model, DB hay kết quả chính.
- Lấy mẫu có hoàn lại 18 cụm `(ngày, mã)`, mỗi lần lấy 18 cụm và giữ đủ mọi quan sát trong từng cụm, kể cả cụm được chọn lặp. Dùng **cùng một bộ chỉ số** cho S và cả ba baseline trong mỗi lần lấy mẫu. B=1000, seed=42; CI percentile [2,5%; 97,5%] của `AUC(S) − AUC(baseline)`. Mẫu một lớp có AUC không xác định sẽ bỏ, không lấy bù; thực tế cả 1000 lần đều hợp lệ. Không hiệu chỉnh đa so sánh; CI là từng cặp riêng lẻ.

| Baseline | Hiệu AUC | CI 95% ghép cặp |
|---|---:|---|
| raw_Q | 0,025024155 | [-0,049838178; 0,160675450] |
| imbalance3 | 0,052753623 | [-0,040137226; 0,194828325] |
| logit_RTD | 0,000579710 | [-0,029127456; 0,038098061] |

Cả ba khoảng đều chứa 0: **chưa kết luận S tốt hơn baseline**. Chỉ 18 cụm (<20), hai phiên kiểm tra và tác động chung giữa mã cùng phiên khiến CI thiếu tin cậy; đây là kết quả bổ sung, không phải xác nhận ưu thế.

- CSV UTF-8: `out/official_real_20261117_23_01/supplement_paired_auc.csv`, mỗi dòng có nhãn bổ sung, model, nguồn, split, B/seed, số mẫu hợp lệ/không xác định, N và số cụm.
- Tái tạo: `python -m hct.analytics.supplement --db data/official_real_20261117_23_01/hct_official.db --out out/official_real_20261117_23_01/supplement_paired_auc.csv`.
- Lần thực thi đầu tính và ghi CSV thành công nhưng console Windows cp1252 không in được tiếng Việt. Chỉ sửa console UTF-8 rồi tái tạo cùng phép tính/cùng seed; kết quả không đổi, không huấn luyện hay chạy lại pipeline chính.
- Test mới đối chiếu với định nghĩa AUC theo từng cặp (có điểm hòa), cụm kích thước khác nhau/cùng mã khác ngày, CI=0 khi dự đoán giống nhau, mẫu một lớp không lấy bù, tính tái lập và độ dài đầu vào. Chưa làm Giai đoạn 6; không có TODO(decision) hoặc mục [U] mới.
- Toàn bộ `python -m pytest -q`: **203 passed in 423.56s**, gồm golden/repro/evaluate trên mock và AppTest. Kết quả evaluation chính trong DB bằng đúng JSON đã xuất trước đó; cấu hình, công thức, golden và báo cáo chính thức không đổi.

## Kiểm chứng chính thức 17–23/11/2026 — chốt trước khi chạy

- Người dùng yêu cầu train 17/18/19 và test 20/23 với đúng cấu hình hiện tại. Chỉ đọc `data/raw_v3.db`; tạo snapshot riêng gồm đúng 5 ngày và lịch sử OHLC đến 23/11. Không ghi đè DB live, không đọc khóa/gọi API, chưa làm Giai đoạn 6.
- Lỗi phát hiện bằng đọc code trước khi xem kết quả chính thức: `evaluate` và `export` còn gắn cứng nhãn/conclusion/CSV/PNG là mô phỏng. Sửa tối thiểu sang nguồn đã lưu trong model và từ chối nguồn raw/model không khớp. Không đổi phép tính AUC/Brier, bootstrap, công thức, split, mốc, ngưỡng, trọng số hoặc golden. Khi số liệu thiếu, biểu đồ không vẽ một cột 0 như thể đã đo được.
- Các bảng bổ sung chỉ xuất lại metric đã tính (theo nhóm, số quan sát, cảnh báo, độ nhạy). CI bootstrap giữ đúng đặc tả: AUC(S), cụm ngày × mã, B/seed/CI/min_clusters từ cấu hình; không bổ sung một cách ước lượng mới sau khi xem số liệu.
- Manifest lưu config/hash mã nguồn, snapshot, phiên, thời gian các bước và mọi lỗi/lần chạy. Nếu có lỗi thuật toán thực sự thì ghi rõ và chạy lại toàn bộ từ nhập, không lấy lần có số đẹp. Độ nhạy chỉ gồm các biến thể có sẵn trong cấu hình, không dùng để thay mô hình chính.

### Kết quả lần chính thức 01

- Hoàn thành duy nhất một lần đầy đủ nhập → clean → grid → score → evaluate → export tại `out/official_real_20261117_23_01/`. Không lỗi runtime, không chạy lại/chọn kết quả. Tổng 1.903,970 giây (~31 phút 44 giây): nhập 126,698; clean 936,059; grid 248,852; score 255,510; evaluate 322,214; export 1,973. Hash snapshot trước/sau khớp; config và mã nguồn giữ nguyên suốt lần chạy. Các sửa metadata/xuất báo cáo ở trên được làm trước khi thấy kết quả chính thức.
- 7.329.978 tin: chấp nhận 2.517.642; trùng 931.677; ngoài phạm vi 2.224.771; bỏ qua kênh khác 1.655.888. Cảnh báo lệch đồng hồ 17–18/11 và band_unexpected 20/11 được giữ nguyên; trục thời gian vẫn là event_ts. OHLC REST mới nhất trong snapshot là 20/11, chưa có OHLC 23/11; không gọi API bổ sung và không dùng REST thay nhãn stream (DEC-1).
- Train 150 quan sát, test 160 (115 dương): ngày 17 trần/sàn 15/5; 18: 13/17; 19: 6/94; 20: 3/80; 23: 0/77. Test chỉ có 18 cụm ngày × mã (trần 1, sàn 17); các nhóm theo mốc đều 12–15 quan sát, ghi **chưa kết luận**; phía trần 3 quan sát cũng chưa kết luận.
- AUC / Brier: S 0,929661836 / 0,106416687; raw_Q 0,904637681 / 0,118377985; imbalance3 0,876908213 / 0,159103279; logit_RTD 0,929082126 / 0,105582599. Bootstrap AUC(S) 95% [0,860810291; 0,981267984], B=1000, seed=42; dưới 20 cụm nên thiếu tin cậy. S cao hơn AUC các baseline trên mẫu này nhưng **không thắng logit_RTD về Brier**, chưa đủ căn cứ kết luận vượt trội.
- ΔS: ngưỡng p10 train -16,569200780; 150 cảnh báo đủ cửa sổ, tỷ lệ đứt hàng chờ trong 15 phút 14%, nền không cảnh báo 6,4271%, thời gian dẫn trung bình 9,8095 phút trong các cảnh báo có đứt chuỗi. Các cảnh báo/phút có thể trùng mã và chồng cửa sổ; đây không phải 150 sự kiện độc lập.
- Độ nhạy định trước: AUC S từ 0,882705314 đến 0,951304348. Có bộ trọng số S kém raw_Q; thứ hạng không ổn định. w=3/5/10 cho N=163/160/153, AUC S=0,927549523/0,929661836/0,930641593; số quan sát khác nhau do điều kiện cửa sổ, không coi là cùng mẫu cố định. Không thay cấu hình chính.
- Xuất 9 CSV, 5 PNG, summary/manifest và REPORT UTF-8. Báo cáo tổng hợp được lưu tại `docs/OFFICIAL_REAL_20261117_23.txt`; dữ liệu dòng/DB ở data/out không commit. Toàn bộ pytest: **200 passed in 482.89s**, gồm golden/repro/evaluate mock và AppTest. Không thêm TODO(decision), không giải quyết thêm mục [U], chưa làm Giai đoạn 6.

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
## Rà soát giao diện toàn bộ — 25/11/2026

- Chỉ thay trình bày Streamlit/theme, định dạng bảng và biểu đồ từ số đã lưu.
  Đồng nhất banner 48 px, font Việt Be Vietnam Pro (Google Fonts + bản cục bộ
  SIL OFL), thẻ/expander và lưới desktop. Sửa phần chất lượng bị cắt dòng cuối.
- Dùng một hàm bảng chung cho cả ba chương: màu Phía/Mức/cảnh báo, dòng chọn,
  dấu `—`, số làm tròn khi hiển thị, CSV giữ số đầy đủ. Giữ chọn dòng/sắp xếp,
  thêm chọn ô mở đúng mã. Native canvas không có badge HTML/tooltip từng ô;
  dùng ô nền màu và trợ giúp tiêu đề cột, không thêm component/thư viện app.
- Biểu đồ thêm vùng q33/q67 đã lưu, hover từng mã, S/cảnh báo và Q/D chung thời
  gian, AUC/Brier và độ nhạy. Sửa vị trí nhãn nhóm dưới 20 quan sát. Chỉ vẽ CI
  đã tồn tại (AUC S); không tính thêm CI baseline/Brier hoặc chạy lại evaluate.
- Python Playwright + Edge headless, không Computer Use: 24 ảnh trước và 24
  ảnh sau cho ngày 17/23, ba chương, 1440/1920 px, 100%/67% (viewport/DPR tương
  đương). Mở ảnh và chỉnh tiếp; ảnh ở `out/ui_check/`, hướng dẫn/giới hạn ở
  [UI_VISUAL_QA.md](UI_VISUAL_QA.md).
- Đối chiếu chỉ đọc DB: `models` (1), `scores` (6084), `observations` (310),
  `eval_results` (131) khớp từng giá trị với DB kiểm chứng chính thức. Không
  sửa raw, golden, schema, công thức, mốc hoặc ngưỡng; không đọc khóa/gọi API.
- Kiểm tra headless đã mở đúng mã DCL, hiện hover Mã/S/Q, nhãn nhóm nhỏ và
  tải đúng CSV đầy đủ số (AUC S khớp 0.9296618357487922).
- Không có `TODO(decision)` mới; không chạm mục [U]; chưa làm Giai đoạn 7.
- Kiểm thử cuối: `python -m pytest -q -p no:cacheprovider` — **244 passed in
  645.65s (10:45)**, gồm AppTest/golden/reproducibility và SDK giả. Log ở
  `out/ui_check/pytest_final.txt` (UTF-8).

### 27/11/2026 — Bố cục bốn tab, vừa một màn hình

- Chuyển sang Thị trường / Một mã / Kiểm chứng / Dữ liệu & giải thích,
  có tab con theo yêu cầu; bỏ điều hướng lặp và khối hành trình. Chỉ giữ
  một miễn trừ cố định. Tooltip và từ điển dùng chung một nguồn tiếng Việt.
- Giữ live/replay, tốc độ, ngày train/test, bộ lọc, chọn hàng mở mã và CSV
  đầy đủ số. Các bảng dài cuộn bên trong khung, không thu nhỏ chữ để nhét.
- Playwright headless kiểm 22 ảnh ở 1440×900 và 1920×1080: không cuộn
  trang, không cắt nội dung; header khoảng 118 px, cả khi live trống.
  Ảnh và số đo: `out/ui_check/tabs/after/`; chi tiết tại
  [UI_TABS_QA.md](UI_TABS_QA.md). Không dùng Computer Use.
- AppTest kiểm mọi tab/tab con cho năm ngày; kiểm không hiện None/nan,
  mỗi biểu đồ có hướng dẫn đọc và miễn trừ không lặp.
- Đối chiếu chỉ đọc: models 1, scores 6084, observations 310,
  eval_results 131 dòng đều giống DB chính thức. Không thay DB, công thức,
  mốc, ngưỡng, golden hoặc kết quả. Không chạy evaluate dữ liệu thật.
- `python -m pytest -q -p no:cacheprovider`: **248 passed in 589.61s**.
  Log: `out/ui_check/pytest_tabs_final.txt`. Không có TODO(decision) mới,
  không chạm mục [U]. Bước kế tiếp: người dùng mở giao diện để sử dụng.

### 27/11/2026 — Khôi phục phong cách ba chương và nền chuyển động

- Khôi phục sidebar tím đậm ba chương, hero Bull & Bear 240–280 px, nguồn/
  ngày/Làm mới cùng hàng; bỏ bốn tab chính ngang. Giữ 11 tab con, chú giải
  và chất lượng ở tab cuối Chương 1. Một nút hành trình thật ở cuối khung,
  chuyển vòng ba chương, giữ ngày/mã; một chân trang miễn trừ duy nhất.
- Dùng GIF người dùng cung cấp tại `assets/bg/bg.gif` (sao chép nguyên byte),
  hỗ trợ thêm WebM/MP4, phục vụ tĩnh, gradient dự phòng, công tắc bật/tắt,
  giảm chuyển động và nền không chặn chuột. Hướng dẫn: README_assets.md.
- Headless kiểm GIF giữ nguyên DOM khi đổi tab/mốc, nền không gây rerun,
  chuyển chương giữ mã/ngày, chọn hàng mở đúng mã; WebM tổng hợp phát muted
  và lặp qua static serving. Không dùng Computer Use hoặc API thật.
- Ảnh các chương/tab con ngày 17 và 23/11, 1440×900 và 1920×1080, nền bật/
  tắt lưu tại `out/ui_check/chapters/release/`. Báo cáo chi tiết và khác biệt
  so với mockup: [UI_NARRATIVE_QA.md](UI_NARRATIVE_QA.md).
- Đối chiếu chỉ đọc với DB chính thức: models (1), scores (6084),
  observations (310), eval_results (131) khớp từng giá trị. Không đổi DB,
  công thức, mốc, ngưỡng, golden, huấn luyện hoặc kết quả kiểm chứng.
- `python -m pytest -q -p no:cacheprovider`: **254 passed in 807.47s**.
  Log: `out/ui_check/pytest_narrative_final.txt` (UTF-8). Không có
  TODO(decision) mới, không chạm mục [U]. Bước tiếp theo: người dùng dừng
  Streamlit cũ rồi chạy `streamlit run hct/app/main.py` để nạp cấu hình tĩnh.
- Hoàn tất ảnh ngày 28/11: 88/88 màn hình không cuộn trang/tràn ngang/cắt
  nội dung, nguồn/ngày/Làm mới thẳng hàng. Đã xem bộ ảnh; gallery ở thư mục
  release nêu trên, ảnh tổng hợp ở `out/ui_check/chapters/release_review/`.

### 28/11/2026 — Giữ trọn chi tiết GIF nền

- Theo phản hồi người dùng, thay object-fit cover bằng contain: không cắt
  núi, dải sáng hoặc ký hiệu chứng khoán, không kéo méo; phần dư là gradient.
  Giảm lớp phủ kem từ khoảng 75% xuống 15%, giữ nền đọc chữ của bảng/thẻ.
- Không đổi asset gốc, dữ liệu, DB, công thức hoặc kết quả kiểm chứng.
- 15 test nền/giao diện xanh (69,53 giây). Headless kiểm và chụp Tổng quan,
  Chưa chấm điểm ở 1440×900 và 1920×1080; GIF tải đúng 358×356, contain ở cả
  4 màn hình. Ảnh/số đo ở `out/ui_check/background_contain/`.
- Không có TODO(decision) mới hoặc mục [U] thay đổi. Bước tiếp theo: khởi
  động lại Streamlit để nạp CSS mới.

### 28/11/2026 — Dùng bản GIF ngang mới do người dùng cập nhật

- Phát hiện `hct/app/assets/bg.gif` đã đổi thành bản ngang 551×309,
  9 khung, 250 ms/khung, lặp vô hạn. Sao chép nguyên byte sang đường dẫn
  ứng dụng đọc `assets/bg/bg.gif`; không chuyển mã/nén/cắt hay sửa chuyển động.
- Bản vuông cũ được giữ tại `assets/bg/archive/bg-square-original.gif`.
  Giữ contain, lớp phủ nhẹ và các tương tác; không đổi dữ liệu hoặc logic.
- 6 test nền/điều hướng xanh (72,18 giây). Headless ở 1440×900 và 1920×1080
  xác nhận naturalWidth/Height 551×309, contain; nội dung HTTP của GIF khớp
  nguyên byte file người dùng. Ảnh ở `out/ui_check/background_landscape/`.
- Không có TODO(decision) mới, không chạm [U]. Bước tiếp theo: bấm Làm mới
  trong ứng dụng để nạp URL asset mới.

### 28/11/2026 — Nền biến mất khi giảm chuyển động

- Kiểm tra chỉ đọc cổng 8501: GIF ngang 551×309 được trả HTTP 200, image/gif,
  tải được. Khi giả lập prefers-reduced-motion: reduce, CSS cũ đặt display
  none cho GIF và tái hiện màn hình chỉ còn gradient như ảnh người dùng.
  Chưa đọc được tùy chọn hệ điều hành của trình duyệt người dùng; đây là
  nguyên nhân đã tái hiện được, không khẳng định thay người dùng cài đặt đó.
- Sửa bằng picture/source: bình thường giữ nguyên GIF; giảm chuyển động
  chọn PNG trích không mất dữ liệu từ khung đầu, giữ cảnh núi/chứng khoán.
  Sidebar báo rõ ảnh tĩnh do giảm chuyển động. Video và fade vẫn tuân theo
  giảm chuyển động. Không sửa GIF gốc, DB, dữ liệu hoặc công thức.
- 9 test nền/UI xanh (68,20 giây); kiểm ảnh poster khớp pixel khung đầu.
  Headless kiểm cả hai chế độ ở 1440×900, 1920×1080: ảnh hiện đầy đủ,
  contain, đúng URL GIF/PNG. Ảnh: `out/ui_check/background_reduced_motion/`.
- Không TODO(decision) mới, không chạm [U]. Bước tiếp theo: khởi động lại
  Streamlit; để nền chạy, trình duyệt phải không yêu cầu giảm chuyển động.

### 28/11/2026 — Hòa nền phủ khung, tăng tương phản dữ liệu, GIF khoảng 2×

- Giữ toàn bộ hình chính theo tỷ lệ; lấp phần dư bằng khung đầu phóng mờ,
  hòa mềm mép để không lộ mảng ảnh chữ nhật. Chỉ có một GIF chạy; lớp nối
  nền là ảnh tĩnh. Thêm overlay kem 42–44%, nền bảng/biểu đồ gần đặc và
  thanh tab kem để hình minh họa không cạnh tranh với dữ liệu.
- Tạo bản GIF dẫn xuất trong static bằng sửa trường delay của các GCE;
  không nén lại hoặc sửa dữ liệu ảnh, palette hay file nguồn. Test so từng
  khung giải mã khớp pixel, giữ kích thước/9 khung/loop. Một vòng 2250 ms
  thành 1130 ms (độ phân giải thời gian GIF là 10 ms, tốc độ xấp xỉ 2×).
- Giữ giảm chuyển động: dùng poster tĩnh và giải thích ngắn ở sidebar.
  Không đổi dữ liệu, DB, công thức, ngưỡng, mốc hoặc kiểm chứng chính thức.
- 16 test nền/giao diện/định dạng xanh trong 55,32 giây. Headless chụp và
  xem 44 ảnh, đủ 11 tab con ở 1440×900 và 1920×1080, nền bật/tắt; không
  tràn trang, cắt nội dung, lệch hàng header hay exception. Ảnh và JSON:
  `out/ui_check/chapters/glass_2x/`.
- Không TODO(decision) mới, không chạm [U]. Bước tiếp theo: khởi động lại
  Streamlit để nạp CSS/helper mới; muốn thấy chuyển động phải tắt yêu cầu
  giảm chuyển động của máy/trình duyệt.

### 28/11/2026 — Tăng thêm khoảng 5 lần tốc độ nền

- Theo yêu cầu mới, bản hiển thị chuyển từ khoảng 2× lên khoảng 10× file
  gốc: một vòng 1130 ms thành 230 ms (xấp xỉ 5 lần; GIF có bước thời gian
  10 ms). Giữ nguyên file nguồn, các khung, màu, lớp phủ và bố cục.
- Chỉ sửa trường delay, dùng URL static mới hậu tố -10x để tránh cache bản
  cũ; không timer Python, không đổi dữ liệu hoặc công thức.
- 7 test nền/điều hướng xanh (63,34 giây), gồm đối chiếu từng khung giữ
  nguyên pixel, số khung, vòng lặp và tổng thời gian còn khoảng 1/10 gốc.
- Không TODO(decision) mới, không chạm [U]. Bước tiếp theo: nạp lại ứng dụng;
  chế độ giảm chuyển động vẫn dùng ảnh tĩnh theo yêu cầu khả năng truy cập.

### 28/11/2026 — Trở lại tốc độ gốc, phóng nền nhẹ

- Theo yêu cầu mới, bỏ toàn bộ helper tăng tốc; phục vụ GIF nguyên byte ở
  tốc độ gốc. Không đổi frame, palette, thời gian hoặc file nguồn.
- CSS phóng 8% quanh tâm, giữ tỷ lệ; mép ngoài có thể xén nhẹ. Giữ nối mép
  mờ, overlay kem và nền bảng/biểu đồ để bảo đảm dễ đọc.
- 7 test nền/điều hướng xanh (61,38 giây), gồm kiểm file được phục vụ khớp
  byte file gốc. Headless 1440×900 và 1920×1080 xác nhận URL GIF gốc, HTTP
  trả đúng byte, transform scale 1.08. Ảnh: `out/ui_check/original_speed_zoom/`.
- Không đổi DB, dữ liệu hoặc công thức; không TODO(decision) mới, không
  chạm [U]. Bước tiếp theo: khởi động lại Streamlit để nạp thay đổi.

## 28/11/2026 — Thiết kế biên tập tài chính, Merriweather

- Tham khảo TradingView, FireAnt, CoinMarketCap, CoinGecko và Stock Analysis;
  phân tích và nguồn tại `UI_RESEARCH_MERRIWEATHER.md`.
- Thống nhất font Merriweather cục bộ có giấy phép OFL, nền giấy kem, sidebar
  tím than, màu Trần/Sàn và bề mặt dữ liệu; giữ câu chuyện ba chương và toàn
  bộ tab con/tương tác. Bỏ hiệu ứng mờ hai mép GIF, giữ tốc độ file gốc.
- Pytest đủ bộ: 255 passed (576,61 giây). Nhóm trình bày chạy lại sau chỉnh
  nhãn trục Q: 6 passed (3,48 giây). Headless 88 trạng thái desktop không
  tràn/cuộn trang; font tải đúng. Ảnh: `out/ui_check/chapters/merriweather/`.
- Đối chiếu chỉ đọc DB chính thức: models 1, scores 6084, observations 310,
  eval_results 131 dòng giống nhau từng giá trị. Không sửa DB, công thức,
  ngưỡng, golden; không fit/evaluate thật, không đọc khóa hay gọi API.
- Không có TODO(decision) hoặc [U] mới. Bước tiếp theo: người dùng mở lại
  Streamlit để xem thiết kế và phản hồi về cách đọc số liệu.

## 28/11/2026 — Mở đủ bảng, nền rõ hơn và tab giãn đều

- Bảng dùng chiều cao theo số dòng, không giới hạn trong khung nhỏ; bảng
  chú giải HTML cũng mở đủ nội dung. Trang dài được cuộn bình thường.
- Tab con chia đều chiều ngang, chữ đậm, nền lavender; tab đang chọn tím
  đậm chữ trắng. Giữ Merriweather và điều hướng/tương tác hiện có.
- Lớp GIF tăng opacity từ 42% lên 75%, lớp phủ kem giảm từ 64% còn 36%;
  bảng/biểu đồ giữ nền đặc và caption có nền riêng để bảo đảm dễ đọc.
- Pytest đủ bộ: **255 passed, 584,74 giây**. Headless 22 màn (11 tab con,
  1440×900 và 1920×1080), không lỗi ứng dụng; đã mở ảnh rà soát. Ảnh và
  số đo tại `out/ui_check/expanded_tables/`.
- Không đổi dữ liệu/công thức/kết quả kiểm chứng; không có TODO(decision)
  hoặc [U] mới. Bước tiếp theo: tải lại Streamlit để xem bố cục đã mở rộng.

## 28/11/2026 — Điều khiển collector tùy chọn trong Trực tiếp

- Thêm Bật/Tắt thu thập và trạng thái ở sidebar Trực tiếp. Collector chạy
  bằng `python -m hct collect` trong tiến trình riêng; không tự bật khi
  đổi chế độ, không tự chạy xử lý live hoặc evaluate.
- UI không mở dotenv, không nhận khóa qua tham số/đầu ra/log. Tiến trình
  con của chính lệnh collector kiểm cấu hình chỉ trả exit code. Stdout,
  stderr và stdin của collector đều chuyển DEVNULL. Các trạng thái lỗi
  truyền qua tệp chỉ dùng từ vựng cố định, không chứa exception hay khóa.
- PID, khóa OS và tín hiệu dừng nằm trong `data/` đã gitignore. Chống bật
  lặp/nhiều phiên; kiểm tra collector chạy tay, xác minh đúng tiến trình
  trước khi dừng. Khóa nút kèm lý do khi thiếu cấu hình, ngoài giờ hoặc
  không kiểm tra được tiến trình. Ngừng từ 15:00 vẫn theo collector cũ.
- Dừng sạch qua tín hiệu để đóng stream và flush FIFO, chờ ở luồng nền;
  terminate rồi kill chỉ nếu không thoát. Đã sửa tranh chấp khóa giữa
  heartbeat và luồng dọn PID để không báo lỗi giả khi dừng.
- Kiểm bằng SDK giả và tiến trình giả, gồm một subprocess thật chạy
  Collector với SDK giả và DB tạm, xác nhận flush/dừng/xóa PID. Không đọc
  khóa thật, không gọi API thật hoặc chạy collector lên DB thật.
- Không đổi dữ liệu, công thức, mốc, ngưỡng, model hoặc kết quả kiểm chứng.
  Không có TODO(decision) hoặc [U] mới. Bước tiếp theo: người có khóa tự
  dùng nút trong phiên giao dịch; vẫn cần lệnh `hct live` riêng để chấm điểm.
- Toàn bộ pytest: **272 passed trong 503,16 giây**. Nhóm điều khiển collector
  và an ninh chạy lại sau rà soát cuối: **22 passed**. Đã kiểm bằng giả lập,
  chưa kiểm collector bằng dữ liệu thật/API thật.

## 28/11/2026 — Khôi phục bấm chọn Trực tiếp

- Tái hiện bằng chuột Playwright: header Streamlit trong suốt cao 52,5 px
  chặn click ở ô chọn chế độ. CSS cũ chỉ đặt height, bị chiều cao tối thiểu
  của Streamlit ghi đè. Sửa height/min-height ưu tiên và pointer-events để
  header không chặn widget; giữ nút thu gọn sidebar có thể nhận chuột.
- Cho các dòng trạng thái live đủ chiều cao, không ép chữ chồng nhau.
- Thêm `python -X utf8 tools/ui_live_click_check.py`: app QA có DB rỗng tạm
  và collector vô hiệu hóa; click thật không force cả hai chiều ở 1440×900
  và 1920×1080, xác nhận nút collector chỉ hiện ở Trực tiếp và dòng trạng
  thái không chồng. Ảnh/JSON: `out/ui_check/live_click/`.
- Không đọc `.env`, dùng khóa hoặc gọi collector/API thật. Không đổi dữ
  liệu, công thức hay kết quả kiểm chứng. Không có TODO(decision)/[U] mới.
- Pytest đầy đủ: **272 passed trong 525,66 giây**; kiểm tra headless hai
  kích thước đều qua. Bước tiếp theo: tải lại giao diện bằng Ctrl+F5.

## 28/11/2026 — UX cho người mới, giữ hành trình ba chương

- Đổi sang Be Vietnam Pro cục bộ, hero Bull & Bear 250 px, hàng điều khiển
  thống nhất, footer theo luồng; tab con pill và hành trình cuối khung.
- Thêm tóm tắt dữ liệu mỗi tab, chú thích tại chỗ cho bảng/biểu đồ, nhãn
  đời thường và tooltip dùng chung. Mặc định mã có điểm, không vẽ đường
  trống; đổi ngày khởi tạo so sánh hợp lệ. S 0–100, Q/D từ 0, giờ UTC+7.
- Giữ toàn bộ dữ liệu, công thức/ngưỡng/mốc/golden. Hash nội dung bốn bảng
  chính của DB thật khớp trước/sau; không fit/evaluate thật, không đọc khóa.
- Pytest đủ bộ: **273 passed (598,80 giây)**; UI sau rà soát 41 passed,
  định dạng/biểu đồ 12 passed; hồi quy so sánh/hành trình 2 passed.
- Headless: 88 ảnh trước và 88 ảnh sau, 17/23 ở 1440×900 và 1920×1080,
  bật/tắt nền; không tràn/cắt hoặc cần cuộn trang để đọc, sai số tối đa 1 px.
  Chọn dòng và hành trình đúng mã/ngày, chế độ Trực tiếp nhận click thật.
- Video QA giữ DOM, không kích Python rerun; reduced-motion không tải clip.
  Chưa có video người dùng trong assets/bg, nên app mặc định dùng gradient;
  giữ nguyên GIF. Không thêm thư viện. README_assets đặt ngay assets/bg/.
- Audit đầy đủ và giới hạn native/CI: `out/ui_check/UX_AUDIT.md`;
  ảnh tại `out/ui_check/chapters/ux_before/` và `ux_after/`.
- Không TODO(decision)/[U] mới. Bước tiếp theo: người dùng khởi động lại
  Streamlit và tự thay bg.webm/bg.mp4 nếu muốn nền chuyển động.

## 28/11/2026 — Dùng lại GIF theo yêu cầu mới nhất

- Nền mặc định ưu tiên `assets/bg/bg.gif`, rồi WebM/MP4. Giữ nguyên byte,
  frame và tốc độ gốc; bản này trùng file `hct/app/assets/bg.gif` đã cung cấp.
- Giữ công tắc Nền động, lớp phủ và bố cục. Tắt dùng gradient; giảm chuyển
  động dùng ảnh đầu GIF. Không đổi dữ liệu, công thức hoặc kết quả kiểm chứng.
- 7 test nền/hành trình/AppTest bật-tắt xanh (65,18 giây); headless click
  Phát lại/Trực tiếp qua ở 1440×900 và 1920×1080, không gọi collector thật.
- Không TODO(decision)/[U] mới. Bước tiếp theo: tải lại giao diện để xem GIF.

## 28/11/2026 — Tách Chú giải và sửa khung bảng

- Chương 1 còn Tổng quan / Danh sách mã / Chất lượng dữ liệu. Mã thiếu điểm
  chỉ hiện một dòng mở rộng khi có; lý do bằng lời đời thường.
- Chú giải là trang riêng ở sidebar, nội dung chung với tooltip: 10 chỉ số,
  5 thuật ngữ, ví dụ có nhãn minh họa, ba bước chấm điểm, giờ/mốc và ngưỡng
  q33/q67/dS_p10 đã lưu. Quay lại giữ ngày/mã; không tính lại ngưỡng.
- Bảng <= 12 dòng tự giãn, bảng chất lượng/Chú giải luôn đủ dòng; bảng dài
  khác có chỉ dẫn cuộn. CSV tách hàng, chú thích cùng cỡ/chiều cao, lưới 16 px.
  Bỏ wrapper chương ẩn tạo gap và ghim hành trình xuống đáy. Hero căn hàng,
  giờ cập nhật nền kem; biểu đồ kiểm chứng không phóng quá cao ở màn rộng.
- Sửa lỗi hiển thị bảng chất lượng rỗng (KeyError), không đụng pipeline.
- `pytest -q -p no:cacheprovider`: **283 passed**, 1029,68 giây.
  Sau lượt chỉnh cuối, chạy lại Chú giải/hành trình/kiểm chứng: **20 passed**,
  177,25 giây. AppTest mọi chương/tab con và Chú giải trên cả năm ngày mock,
  giữ ngày/mã, đủ dòng, không None/nan; kiểm chứng/golden/reproducibility xanh.
- Headless Edge bằng Playwright: 88 trạng thái, ngày 17/23, 1440×900 và
  1920×1080, bật/tắt GIF; không lỗi ứng dụng/tràn ngang/lệch điều khiển hero.
  Kiểm tọa độ 44 trang/tab: không CSV đè chú thích, chú thích 12,5 px/cao 84 px.
  Ảnh trước/sau và các đoạn cuộn: `out/ui_check/chapters/layout_before/`,
  `layout_after/index.html`; chi tiết `out/ui_check/UX_AUDIT.md`.
- Chú giải/Chất lượng và một số biểu đồ dài cuộn trang tự nhiên để không cắt
  nội dung; không ép vừa một màn hình bằng cách thu chữ. Giữ bảng native,
  chọn dòng/sắp xếp/CSV, Phát lại/Trực tiếp và GIF gốc.
- Không đổi DB, dữ liệu, công thức, mô hình, golden hoặc kiểm chứng chính thức;
  không đọc khóa, không chạy collector/API hay evaluate dữ liệu thật.
  Không TODO(decision)/[U] mới. Bước tiếp theo: người dùng mở lại Streamlit.

## 28/11/2026 — Thanh phát lại dùng chung dưới hero

- Một thanh kính mờ 72 px ở Chương 1/2/3: Phát/Dừng một nút thật, shortcut
  Ctrl+Space, lùi/tiến một mốc, chọn giờ, tốc độ 1x/10x/60x và trạng thái.
  Bỏ khung Thời điểm trong bộ lọc và tốc độ lặp ở sidebar; giữ ngày/mã/mốc
  khi điều hướng. Chương 2 đánh dấu mốc trên chuỗi cả phiên, CSV không đổi.
- Cuối 14:45 tự dừng, có Phát lại từ đầu. Đây chỉ là con trỏ kết thúc UI:
  dùng điểm đã lưu gần nhất, ghi rõ giờ của điểm; giữ nguyên 12 mốc quan sát,
  không chấm thêm hoặc sửa quan sát/nhãn/kiểm chứng.
- Chương 3 làm mờ/vô hiệu thanh, ghi rõ kiểm chứng dùng cả 5 phiên và không
  phụ thuộc mốc. Kết quả chính thức giữ nguyên khi thay mốc ở chương khác.
- Trực tiếp có Tạm dừng/Tiếp tục cập nhật. Bản chụp dữ liệu và metadata ở
  bộ nhớ phiên; nhịp tự làm mới UI dừng khi đóng băng, tiếp tục đọc dữ liệu
  mới khi mở lại. Collector/bộ xử lý vẫn hoạt động độc lập, không bị dừng.
- `pytest -q -p no:cacheprovider`: **290 passed**, 720,46 giây (12 phút).
  Sau lượt cuối, chạy riêng kiểm tra tạm dừng khi trống (8,80 giây) và
  điều khiển/giữ tốc độ khi đổi chế độ (15,03 giây), đều xanh.
  AppTest thanh chung cả 5 phiên, bước/timer/cuối phiên, đóng băng khi DB mock
  thay đổi rồi tiếp tục; kiểm chứng/DB không bị UI sửa. Golden/repro xanh.
- Playwright Edge headless: **28 trạng thái** ở 1440×900 và 1920×1080;
  mọi tab con, đang phát/cuối phiên, Trực tiếp/tạm dừng. Click thật và phím
  tắt qua; thanh 72 px, đúng lề/rộng bằng hero, trước tab, không tràn/exception.
  Ảnh: `out/ui_check/transport/index.html`; audit: `out/ui_check/UX_AUDIT.md`.
  QA collector vô hiệu, không đọc khóa/.env hoặc chạy API thật; DB chỉ đọc.
- Không đổi dữ liệu, DB, công thức, mô hình, ngưỡng, mốc kiểm chứng hoặc kết quả
  chính thức. Không TODO(decision)/[U] mới. Bước tiếp theo: mở lại Streamlit.

## 28/11/2026 — Chú giải chia bốn tab con

- Chú giải giữ trang riêng và điều hướng ngày/mã; chia đúng bốn tab: Chỉ số
  và trạng thái hàng chờ / Cách điểm S được tính / Các thuật ngữ kiểm chứng /
  Giờ giao dịch và múi giờ. Thanh tab trải đều, trạng thái đang chọn nổi bật.
- Ba bước tính điểm thành ba thẻ cao đều; ngưỡng đã lưu ở hàng riêng. Giờ sàn
  và lưới 12 mốc thành hai thẻ song song. Bảng giữ đủ dòng và chữ dễ đọc,
  không thêm cuộn nội bộ; không thay giải thích/công thức/ngưỡng/dữ liệu.
  Sửa lời dẫn ví dụ mức để trỏ sang tab tính S thay vì nói “phần bên dưới”.
- 19 test Chú giải/hành trình/trình bày xanh (119,19 giây), gồm AppTest cả bốn
  tab trên năm ngày, đủ dòng, không None/nan, quay lại giữ ngày/mã.
  Lần đầu fixture SQLite tạm ở C bị malformed; pipeline mock trên thư mục
  mới chạy được, chạy lại test với basetemp sạch trong workspace đã xanh.
  Không sửa pipeline hoặc dữ liệu thật để xử lý lỗi fixture.
- Headless 1440×900 và 1920×1080: 16 trạng thái bốn tab với công tắc nền bật/tắt,
  không exception, không tràn ngang, hero căn hàng. Ảnh và đoạn cuộn tại
  `out/ui_check/chapters/glossary_tabs/index.html`. Bảng chỉ số dài cuộn trang
  tự nhiên; các tab ngắn không bị kéo giãn để tạo khoảng trống.
- Không TODO(decision)/[U] mới. Bước tiếp theo: mở lại trang Chú giải.

## 28/11/2026 — Chuyển nhóm thu thập lên thanh điều khiển

- Bỏ khối collector ở sidebar; chỉ dựng nhóm ở thanh Trực tiếp. Một hàng gồm
  trạng thái cập nhật, Tạm dừng/Tiếp tục, Thu thập chạy/dừng/lỗi, Bật/Tắt và
  lý do bị khóa. Nút cao bằng huy hiệu (44 px), nhãn không cắt, không cùng sáng.
- Phát lại/Trực tiếp là segmented control góc trên phải hero, tách hàng ngày/
  nguồn/Làm mới. Tin gần nhất chỉ hiện ở hero trong Phát lại; giờ cập nhật
  Trực tiếp chỉ một nơi ở thanh. Ngày Trực tiếp có help và dấu ⓘ giải thích.
- Thông báo chưa có dữ liệu gợi ý Bật nếu bộ thu dừng và được phép khởi chạy;
  các trường hợp khác gợi ý Phát lại. Lý do/ lỗi chỉ dùng câu cố định đã làm sạch.
- Giữ nguyên collector_control.py, collector.py, collector_runtime.py, adapter
  SSI: không đổi PID, khóa tiến trình, kiểm cấu hình bằng child, giờ, subprocess,
  dừng sạch hoặc cơ chế tự dừng. Không đọc/in/ghi khóa; không gọi API thật.
  Trạng thái collector vẫn cập nhật mỗi 30 giây khi đóng băng dữ liệu trên màn hình.
- Toàn bộ pytest: **297 passed**, 939,87 giây (15 phút 39 giây), gồm test an ninh,
  SDK/tiến trình giả, PID/bấm lặp/chết bất ngờ/không cấu hình/ngoài giờ, mock
  golden/repro và AppTest. Kiểm lại riêng 10 test UI/collector sau lượt chỉnh
  cuối: **10 passed**, 32,77 giây. Không sửa công thức/dữ liệu/kiểm chứng.
- Headless Edge 1440×900 và 1920×1080: **14 trạng thái** (Phát lại, dừng, chạy,
  ngoài giờ, thiếu khóa, bộ thu ngoài, lỗi). Click Bật/Tắt dùng đối tượng giả;
  không có khóa/API thật. Không tràn ngang/exception, huy hiệu/nút thẳng hàng,
  cùng chiều cao; mode tách hàng, sidebar không thu thập, cập nhật chỉ một nơi.
  Gallery: `out/ui_check/collector_toolbar/index.html`; audit: `out/ui_check/UX_AUDIT.md`.
- Không TODO(decision)/[U] mới. Bước tiếp theo: người dùng mở lại Streamlit.


## 29/11/2026 - Stage 7: submission packaging

- [Stage 7 report](STAGE_7_PACKAGING.md): launchers, compact read-only-source DB, safe mock demo, secret audit, allowlisted ZIP and standalone AppTest/pytest.
- No formulas, thresholds, golden or official real-data results changed. No credential file opened; no real API called.
- Exact validation logs and file manifest: `out/submission/`.
