# 03 — Đặc tả logic tài chính và kiểm chứng

Đây là tài liệu duy nhất định nghĩa công thức. Mọi quy tắc dưới đây đã được người dùng **xác nhận** (F1–F11). Code tham chiếu độc lập: `tools/oracle.py` (hàm thuần) và `tools/reference_pipeline.py` (chạy từ đầu đến cuối). Codex phải tự cài trong `hct/finance` và `hct/analytics` rồi **đối chiếu**, không import hai tệp đó vào sản phẩm.

## 1. Ý nghĩa sản phẩm (để hiểu, không để mở rộng)

Khi một mã kẹt trần (hoặc sàn), bảng giá chỉ cho thấy khối lượng chờ Q, mà không cho biết hàng chờ ấy "chắc" cỡ nào. Chỉ số **S (0–100)** ghép ba dấu hiệu: hàng chờ dày so với thanh khoản của mã (R), đang dày lên hay mỏng đi (T), đã giữ được bao lâu (D). S **không** dự báo giá và **không** là khuyến nghị; nó là chỉ số mô tả, được kiểm chứng ngoài mẫu xem có tốt hơn các phương án đơn giản không. Kết quả "không tốt hơn" vẫn là kết quả hợp lệ phải báo cáo trung thực.

## 2. Trạng thái và thành phần (F1–F5)

**Trạng thái sổ lệnh** (hàm `book_state`; so sánh **số nguyên**, bên rỗng = `0`/rỗng/thiếu/NULL):

| Trạng thái | Điều kiện | `Q` |
|---|---|---|
| `CEIL` | `bid1_p == ceiling` và `bid1_v > 0` và bên bán rỗng (`ask1_p` hoặc `ask1_v` rỗng) | `bid1_v` |
| `FLOOR` | `ask1_p == floor` và `ask1_v > 0` và bên mua rỗng | `ask1_v` |
| `CONTESTED` | `bid1_p == ceiling` còn lệnh bán ở `ceiling` (hoặc đối xứng ở sàn) | — (không chấm điểm) |
| `NONE` | còn lại, kể cả `bid1_v == 0` | — |

Fixture: `finance_cases.json → book_cases` (B1–B8).

**Chuỗi mốc** là dãy mốc hợp lệ mục 5 của `02_DATA_SPEC` (mỗi phần tử một phút, bỏ nghỉ trưa). Với mốc chỉ số `i`, phía `side` ∈ {CEIL, FLOOR}:

- **D** (F5): `D = i − j` với `j` là mốc đầu của chuỗi liên tục các mốc cùng `side` kết thúc ở `i` (mốc đầu có D=0). Một mốc `NONE`/`CONTESTED` làm **đứt** chuỗi. Nghỉ trưa không cộng, không đứt. Mốc `gap` bị bỏ qua (xem trên).
- **T** (F3): `T = ln(Q_i / Q_{i−w})`, `w = 5`. Chỉ tính khi `D ≥ w` (nghĩa là mốc `i−w` cũng ở trạng thái cùng phía). Chưa đủ ⇒ `NOT_SCORED_YOUNG`.
- **R** (F4): `R = Q_i / V̄`, `V̄` = trung bình `total_match_vol` (chỉ khớp lệnh thường) của **tối đa 20 phiên liền trước, không gồm ngày đang xét**, lấy từ `daily_prices`. Dưới 10 phiên lịch sử ⇒ `NOT_SCORED_NO_HISTORY`, ghi nhật ký, đếm vào `data_quality.symbols_no_history`. (Có thể hạ `vbar_min_days` trong cấu hình, kết quả phải ghi chú.)
- Mốc `gap` (mục 5 `02`; 90 giây đầu mỗi phiên không bao giờ là `gap`). Mọi phép so sánh ở mốc `gap`, chuỗi có `has_gap`, hoặc `CONTESTED` ⇒ `NOT_SCORED_*` và **không** vào huấn luyện/kiểm chứng.

Trạng thái ưu tiên khi nhiều lý do: `GAP` > `CONTESTED` > `YOUNG` > `NO_HISTORY`.

Fixture: `finance_cases.json → cases` (C1–C9). Ví dụ C2: Q tăng 1000→…→4000 trong 10 mốc, `T = ln(4000/2000) = 0,693147`, `R = 4000/2000 = 2,0`, `D = 10`.

## 3. Điểm số, mức, cảnh báo (F6, F7)

- **ECDF trung bình hạng, chặn biên:** `F(x) = (#{train < x'} + 0,5·#{train = x'}) / n`, với `x' = clamp(x, min(train), max(train))`. **Fit riêng cho CEIL và FLOOR**, riêng từng thành phần R, T, D, trên **mọi mốc chấm được (`OK`) của các ngày huấn luyện**. Cần ≥ 20 mẫu mỗi phía, nếu không phía đó "chưa có mô hình" (UI báo rõ). Fixture: `ecdf` (ví dụ train=[1,2,2,3]: x=2→0,5; x=0→0,125; x=5→0,875; x=2,5→0,75).
- **S** `= 100 × (wR·F_R + wT·F_T + wD·F_D)`, mặc định ba trọng số bằng `1/3` (cố ý, để không quá khớp). Ví dụ: F=(0,5; 0,125; 0,875) ⇒ S = 50,0.
- **Mức** theo phân vị `33` và `67` của S trên mốc huấn luyện (`numpy.percentile`, nội suy tuyến tính): `S ≥ q67` Vững, `q33 ≤ S < q67` Trung bình, `S < q33` Mỏng. Ở **sàn**, S cao nghĩa là mã khả năng vẫn kẹt sàn; giao diện dùng màu khác và câu chữ khác (xem `04_UI_SPEC`). Fixture `bands`: dãy 10…100 cho q33=39,7; q67=70,3.
- **ΔS** `= S_i − S_{i−w}` (cùng chuỗi). **Cảnh báo "sắp vỡ"** khi `ΔS ≤ p10`, với `p10` là phân vị 10 của mọi ΔS trên mốc huấn luyện. Không đủ dữ liệu để tính ΔS (mốc `i−w` chưa chấm được) ⇒ không cảnh báo.
- Mọi ngưỡng/ECDF/p10/hệ số logistic **chỉ fit trên các ngày huấn luyện**, lưu vào `models` với `model_id`; ngày kiểm tra chỉ dùng để chấm điểm.

## 4. Nhãn, quan sát, chia dữ liệu (F8, F9)

- **Mốc quan sát:** `09:45, 10:00, 10:15, 10:30, 10:45, 11:00, 11:15, 13:15, 13:30, 13:45, 14:00, 14:15` (12 mốc, cách nhau 15 phút; quyết định 18/11 vì dữ liệu thật chỉ có 1–2 mã kẹt trần/sàn mỗi mốc, 4 mốc là quá ít). Quan sát = mã đang `OK` ở mốc đó.
- **Nhãn `y`:** `1` nếu trạng thái cuối phiên (LOCF tại 14:45:30 theo giờ sàn, mục 5 `02_DATA_SPEC`) vẫn là cùng phía (`CEIL`/`FLOOR`), ngược lại `0` (kể cả `CONTESTED`). Nhãn lấy từ **streaming**; `daily_ohlc.close` chỉ để đối chiếu và báo cáo tỷ lệ khớp (dự phòng REST mặc định tắt, xem `02` mục 5, DEC-1). `label_missing` ⇒ loại.
- **Chia theo thời gian:** sắp các ngày tăng dần; `n_train_days = 3` ngày đầu huấn luyện, `n_test_days = 2` ngày cuối kiểm tra (tổng 5 phiên). Nếu có ít ngày hơn (mock thử nhỏ) thì `train = ⌈60%⌉`, phần còn lại kiểm tra; ít hơn 2 ngày ⇒ báo lỗi rõ. Không xáo trộn. Mọi đặc trưng của ngày `d` chỉ dùng thông tin ≤ thời điểm quan sát ngày `d` và `V̄` từ ngày < `d` ⇒ **không nhìn trước**. Có một test cố tình đổi tin sau mốc quan sát và khẳng định điểm tại mốc đó không đổi.

## 5. Phương án so sánh và thang đo (F10, F11)

Mỗi phương án cho một điểm số/xác suất trên các quan sát kiểm tra; mọi phương án chỉ fit trên **quan sát huấn luyện**:

| Tên | Đặc trưng | Cách thành xác suất |
|---|---|---|
| `S` | S | Platt: hồi quy logistic 1 biến |
| `raw_Q` | `ln Q` | Platt |
| `logit_RTD` | R, T, D | hồi quy logistic (tương đương `sklearn.LogisticRegression(C=1.0)`, chuẩn hóa z-score fit trên train, có hệ số chặn không phạt) |
| `imbalance3` | `vol1 / (vol1+vol2+vol3)` của phía đang xếp hàng (mua ở trần, bán ở sàn); tổng = 0 ⇒ 0 | Platt |

- **AUC**: hạng, chia đều khi bằng nhau. Chỉ có một lớp ⇒ giá trị `NULL`, ghi `khong_tinh_duoc`. **AUC của S** là AUC của chính S (không phải của xác suất Platt, vì đơn điệu nên bằng nhau).
- **Brier** trên xác suất của từng phương án.
- **Nhóm báo cáo:** tất cả; chỉ CEIL; chỉ FLOOR; từng mốc quan sát (AUC theo mốc, vì 14:00 sát ATC dễ đoán hơn). Nhóm có **< 20 quan sát** ⇒ `chua_ket_luan` (không in số như một kết luận).
- **Khoảng tin cậy:** bootstrap theo **cụm (mã, ngày)**, `B = 1000`, `numpy.random.default_rng(42)`, phân vị 2,5 và 97,5 của AUC. Có `< 20` cụm ⇒ gắn cảnh báo "khoảng tin cậy thiếu tin cậy". Luôn nêu: chỉ 2 phiên kiểm tra, các mã cùng phiên chịu tác động chung của thị trường nên khoảng này vẫn có thể quá hẹp.
- **Đánh giá cảnh báo** (trên mốc kiểm tra, chỉ các mốc `i` có `i + 15` vẫn nằm trong phiên): "vỡ" = trong 15 phút tiếp theo có một mốc không còn là trạng thái cùng phía (gồm `CONTESTED`). Báo: số cảnh báo, **độ chính xác** `P(vỡ | cảnh báo)`, **tỷ lệ nền** `P(vỡ | không cảnh báo)`, **số phút báo trước trung bình** (khoảng cách đến mốc vỡ đầu tiên). Dưới 20 cảnh báo ⇒ `chua_ket_luan`.
- **Độ nhạy:** AUC của S khi đổi (a) trọng số (1/3,1/3,1/3), (0,5;0,25;0,25), (0,25;0,5;0,25), (0,25;0,25;0,5); (b) `w ∈ {3, 5, 10}`. Báo khoảng min–max; kết luận chỉ vững nếu không đảo thứ tự so với `raw_Q`.

## 6. Quy tắc báo cáo trung thực (bắt buộc ở giao diện và xuất bảng)

1. Nếu AUC của S ≤ AUC của `raw_Q` hoặc `imbalance3` thì **nói thẳng** như vậy. Không chọn lại tham số sau khi thấy kết quả kiểm tra.
2. Không nhóm nào có kết luận khi `< 20` quan sát.
3. Dữ liệu mock **không bao giờ** được trình bày như dữ liệu thật; mọi bảng từ mock có nhãn "DỮ LIỆU MÔ PHỎNG".
4. Mô tả là quan hệ thống kê, không phải nhân quả, không khuyến nghị mua bán. Câu miễn trừ cố định: *"Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh."*

## 7. Số liệu vàng cho dữ liệu mock (`fixtures/golden_mock.json`)

Sinh bằng `python tools/gen_mock.py --db data/mock_raw_v3.db` rồi `python tools/reference_pipeline.py --db data/mock_raw_v3.db --out out.json`. Sản phẩm của Codex phải khớp:

| Đại lượng | Giá trị vàng | Dung sai |
|---|---|---|
| Số tin: `accepted`, `rejected:duplicate`, `rejected:bad_json`, `skipped:other_channel`, `rejected:not_in_scope` | 69932, 723, 5, 5, 152 | **khớp chính xác** |
| Ngày huấn luyện/kiểm tra | 2026-11-02..04 / 2026-11-05..06 | khớp |
| `q33`, `q67`, `dS_p10` | 40,4330; 59,0486; −18,5525 | 1e-4 |
| Số quan sát huấn luyện / kiểm tra / dương trong kiểm tra | 420 / 231 / 169 | khớp chính xác |
| AUC `S` (kiểm tra) | 0,7721 | 1e-4 |
| AUC `raw_Q`, `imbalance3`, `logit_RTD` | 0,7792; 0,7772; 0,7472 | 0,02 |
| Brier `S`, `raw_Q`, `imbalance3`, `logit_RTD` | 0,1611; 0,1646; 0,1761; 0,1674 | 0,01 |
| Cảnh báo: số, độ chính xác, tỷ lệ nền, báo trước trung bình | 328; 0,0793; 0,0873; 8,31 phút | số cảnh báo khớp, còn lại 0,01 (0,3 phút) |
| Số cụm bootstrap | 52 | khớp chính xác |

Lưu ý quan trọng khi đọc bảng này: trên mock, **`S` kém `raw_Q` và `imbalance3` một chút** (0,772 so với 0,779 và 0,777), khoảng tin cậy của AUC(S) là [0,67; 0,86] (rộng). Đây là kết quả trung thực của quy tắc đã chốt, không phải lỗi; **không được chỉnh công thức để S thắng**. Mock chỉ để kiểm tra đường ống, không để khẳng định S tốt.
Các số này thay đổi nếu sửa bất kỳ quy tắc nào trong `02` hoặc `03`; khi đó phải chạy lại `reference_pipeline.py` và cập nhật golden **cùng một commit** kèm giải thích.
