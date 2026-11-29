# LimitLock — Sức bền của hàng chờ

**Mục lục:** [Giới thiệu](#limitlock-là-gì) · [Chạy nhanh](#chạy-nhanh) · [Giao diện](#xem-gì-trong-giao-diện) · [Dữ liệu](#dữ-liệu) · [Chạy lại](#chạy-lại-kiểm-chứng-tùy-chọn) · [Trực tiếp](#chế-độ-trực-tiếp-và-collector-tùy-chọn) · [Đối chiếu đề](#đối-chiếu-yêu-cầu-đề) · [Thư mục](#cấu-trúc-thư-mục) · [Kiểm thử](#kiểm-thử) · [Lỗi](#lỗi-thường-gặp)

## LimitLock là gì?

LimitLock giúp xem những mã đang có hàng chờ ở giá trần hoặc sàn trên HOSE. Điểm S tóm tắt độ dày, biến động và thời gian tồn tại của hàng chờ. Ba chương dẫn người xem từ toàn thị trường đến từng mã rồi kiểm tra khả năng dự báo của điểm số.

**Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.**

## Chạy nhanh

**Bước 1.** Cài **Python 3.12–3.13**, khuyên dùng **3.13** (phiên bản đã kiểm thử), từ [python.org](https://www.python.org/downloads/). Trên Windows, chọn **Add Python to PATH**. Giải nén toàn bộ gói trước khi chạy.

**Bước 2.** Trên Windows, bấm đúp **run.bat**, hoặc mở terminal tại thư mục gói và chạy:

```bat
run.bat
```

Trên macOS/Linux:

```sh
chmod +x run.sh && ./run.sh
```

Lần đầu cần Internet để cài thư viện và tạo môi trường riêng `.venv`. Lần sau bỏ qua nếu đã cài xong và requirements không đổi. Trình duyệt sẽ tự mở; nếu chưa mở, vào **http://localhost:8501**. Giữ cửa sổ lệnh chạy; nhấn **Ctrl+C** để tắt.

**Không cần khóa SSI, không cần raw_v3.db.** Bộ chạy dùng `data/hct_demo.db` nếu có, nếu không dùng `data/hct.db`. Bản gọn giữ nguyên điểm số, kiểm chứng, lưới và mọi mốc cập nhật mà giao diện cần. Bản đầy đủ trên 200 MB không kèm gói nộp. Nền động mặc định là `assets/bg/bg.gif`; xem [hướng dẫn thay nền](assets/bg/README_assets.md).

## Xem gì trong giao diện?

- **Chương 1 · Bức tranh thị trường:** tổng quan, danh sách mã và chất lượng dữ liệu.
- **Chương 2 · Câu chuyện một mã:** diễn biến, so sánh mã và các lần cảnh báo.
- **Chương 3 · Kiểm chứng mô hình:** kết quả cố định của 5 phiên, so sánh cặp, độ nhạy và giới hạn.
- **Chú giải chỉ số:** giải thích bằng lời đời thường, ví dụ và giờ giao dịch.

**Nên bấm thử:** chọn ngày **23/11/2026 · test**, bấm **Phát**, vào **Danh sách mã** rồi bấm một dòng để mở mã đó; sau cùng mở **Chương 3**. Không cần bật thu thập để xem các phiên đã lưu.

## Dữ liệu

Nguồn thật là **SSI FastConnect v3**, gồm WebSocket và REST. Có 5 phiên **17, 18, 19, 20, 23/11/2026**: ngày **17–19 là train** (huấn luyện), ngày **20 và 23 là test** (kiểm tra ngoài mẫu). Chia theo thời gian, không dùng tương lai để huấn luyện.

`data/raw_v3.db` khoảng **3,2 GB**, **không kèm gói nộp**. Giao diện dùng dữ liệu đã xử lý `hct.db` hoặc bản gọn `hct_demo.db`. Bản gọn chỉ phục vụ xem và giữ mô hình đã lưu; không thay thế dữ liệu thô để làm sạch lại. Kết quả chính thức giữ nguyên ở `out/official_real_20261117_23_01/` (CSV, PNG, báo cáo). Chưa đủ căn cứ nói S hơn các phương án đơn giản; số cụm kiểm tra ít nên khoảng tin cậy chỉ tham khảo.

## Chạy lại kiểm chứng (tùy chọn)

Sau khi chạy nhanh, mở terminal tại thư mục gói. Windows dùng `.venv\Scripts\python`; macOS/Linux thay bằng `.venv/bin/python`.

**Mô phỏng, không cần khóa và không cần raw_v3.db:**

```bat
.venv\Scripts\python -m hct demo
```

Lệnh sinh mock → làm sạch → lưới → điểm → kiểm chứng → xuất vào `out/mock/results/`. DB mock ở riêng `out/mock/`, không ghi đè DB thật. Có đối chiếu `fixtures/golden_mock.json`, xuất `golden_check.json`: **420 quan sát train, 231 test, 169 nhãn dương; AUC S ≈ 0,7721**. Khi đã kích hoạt môi trường, lệnh tương đương là `python -m hct demo`. Có thể mất vài phút; đợi `golden: PASS` và lệnh kết thúc.

**Nếu có dữ liệu thô thật**, dựng lại 5 phiên bằng mô hình chính thức đã fit ngày 17–19, không fit lại hoặc chỉnh tham số:

```bat
.venv\Scripts\python -m hct batch --raw data/raw_v3.db --db data/hct_rebuilt.db --frozen-model data/hct_demo.db
.venv\Scripts\python -m hct export --db data/hct_rebuilt.db --out out/rebuilt_real
```

Nếu chỉ có bản đầy đủ, thay `--frozen-model` bằng `data/hct.db`. Batch mở nguồn thô chỉ đọc, giữ kết quả kiểm chứng đã lưu, không chọn kết quả đẹp. Xem [nhật ký kiểm chứng](docs/VERIFICATION_LOG.md).

## Chế độ Trực tiếp và collector (tùy chọn)

Chỉ người có tài khoản và khóa SSI phù hợp mới dùng được nút thu thập. **Không có khóa thì dùng Phát lại; vẫn xem được toàn bộ bài nộp.**

Tự copy `.env.example` thành `.env`, điền **khóa của chính bạn** trên máy mình. Không gửi hoặc đưa `.env` vào gói nộp. Giao diện không đọc khóa; chỉ tiến trình collector tự đọc cấu hình này.

**Cách 1:** chọn Trực tiếp, bấm **Bật** ở thanh điều khiển; bấm **Tắt** để dừng. Nút mờ khi thiếu cấu hình, ngoài 09:00–15:00 UTC+7 hoặc có collector ngoài giao diện đang chạy.

**Cách 2:** chạy collector ở terminal riêng:

```bat
.venv\Scripts\python -m hct collect --db data/raw_v3.db
```

Muốn cập nhật điểm đang thu, cần mô hình **cùng nguồn, huấn luyện từ ngày trước**, rồi mở terminal khác:

```bat
.venv\Scripts\python -m hct live --raw data/raw_v3.db --db data/hct.db --every 30
```

`live` không tự fit. Nếu dùng bản gọn để khởi đầu, tự sao chép `hct_demo.db` sang một `hct.db` riêng, rồi đặt `HCT_DB=data/hct.db` khi chạy Streamlit; đừng ghi vào DB trong gói gốc. Collector chỉ đọc thị trường, không đặt lệnh; tự dừng 15:00. **Đã kiểm bằng SDK giả, chưa kiểm collector trong repo bằng API thật.**

## Đối chiếu yêu cầu đề

| Yêu cầu | Nằm ở đâu |
|---|---|
| API lõi SSI v3, ba endpoint REST | `hct/sources/ssi.py`: securities theo HOSE, master data, OHLC ngày |
| WebSocket có lưu trữ | `hct/collector.py`: ghi nguyên văn `raw_messages` trước khi xử lý |
| 5 phiên | Ô ngày, DB giao diện, kết quả chính thức trong `out/` |
| UTC+7 | `hct/timeutil.py`, trang Chú giải chỉ số |
| Chất lượng dữ liệu | Chương 1 → Chất lượng dữ liệu; `hct/data/` |
| Tái lập | `python -m hct demo`, golden, `tests/test_repro.py` |
| Không đặt lệnh | Chỉ dùng SSI Auth, Data, Stream; `tests/test_security.py` |
| Không khóa trong mã | `.env.example` để trống, `tools/audit_secrets.py` |
| Chia theo thời gian, không nhìn trước | `hct/analytics/split.py`, `tests/test_nolook.py`, báo cáo train/test |
| Miễn trừ | Chân trang giao diện, đầu README |

## Cấu trúc thư mục

- `hct/`: xử lý, collector, giao diện; vẫn chạy bằng `python -m hct`.
- `data/`: DB giao diện đã xử lý; không có DB thô trong gói.
- `config.yaml`, `.streamlit/`: cấu hình nghiệp vụ hiện tại và giao diện.
- `fixtures/`: dữ liệu mẫu và golden cố định.
- `tests/`: kiểm thử, SDK giả, AppTest.
- `tools/`: sinh mock, quét bí mật, tạo DB gọn và đóng gói.
- `docs/`: đặc tả và nhật ký kiểm chứng.
- `assets/`, `hct/app/assets/`: nền, logo, phông và hình giao diện.
- `out/official_real_20261117_23_01/`: bảng, hình, báo cáo chính thức.

## Kiểm thử

```bat
.venv\Scripts\python -m pytest -q
```

Bộ kiểm thử có **303 test**; kết quả chạy được ghi ở nhật ký Giai đoạn 7 và báo cáo đóng gói. Khi giải nén không có Git, chỉ test kiểm tra tệp Git đang theo dõi được bỏ qua; các test bảo mật mã, SDK giả, mock, golden và AppTest vẫn chạy. Không cần khóa thật. Kiểm tra giao diện nhanh, không mở trình duyệt: `run.bat --check` hoặc `./run.sh --check`.

Tạo gói tên mình (cần DB gọn và thư mục kết quả chính thức):

```bat
.venv\Scripts\python tools/make_submission.py --name MSSV_HoTen
```

Script lấy các tệp cho phép, quét trước khi nén, giải nén vào thư mục sạch rồi chạy AppTest và toàn bộ pytest. Danh sách tệp, dung lượng, audit và log kiểm tra nằm ở `out/submission/`. Việc giải nén kiểm tra dùng môi trường Python đã cài thư viện; tải thư viện lần đầu vẫn cần Internet trên máy người nhận. Nếu quét FAIL hoặc kiểm tra độc lập lỗi thì gói chưa sẵn sàng. Audit chỉ báo vị trí, không in giá trị; tệp `.env` được phát hiện theo tên mà không mở. Đây là kiểm tra theo mẫu, không bảo đảm phát hiện mọi loại khóa. Xem [ghi chú đóng gói](docs/STAGE_7_PACKAGING.md).

## Lỗi thường gặp

- **Thiếu/sai Python:** cài Python 3.12–3.13, bật PATH, mở lại terminal rồi chạy lại.
- **Cổng 8501 bận:** tắt cửa sổ LimitLock cũ bằng Ctrl+C; hoặc chạy `.venv\Scripts\python -m streamlit run hct/app/main.py --server.port 8502`, mở localhost:8502 (đặt `HCT_DB=data/hct_demo.db` nếu dùng bản gọn).
- **Không thấy dữ liệu:** giải nén đầy đủ `data/`, chạy từ thư mục gói, chọn Phát lại/ngày đã lưu; không cần DB thô.
- **Nút Bật mờ:** cần khóa của chính bạn và đúng giờ giao dịch; để xem bài nộp, chọn Phát lại.
