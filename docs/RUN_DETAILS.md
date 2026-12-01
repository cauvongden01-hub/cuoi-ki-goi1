# Hướng dẫn chạy bổ sung

Đọc [README](../README.md) trước để chạy nhanh không cần khóa. Mọi lệnh dưới đây chạy tại thư mục gốc dự án, sau khi bộ chạy nhanh đã tạo môi trường `.venv`. Chỉ chọn khối lệnh phù hợp hệ điều hành.

## Môi trường và dữ liệu đi kèm

- Không cần cài Python trước. Bộ chạy tìm Python 3.12–3.13 phù hợp (64-bit), ưu tiên môi trường đã tạo; bỏ qua phiên bản sai hoặc lối tắt Microsoft Store. Đã kiểm thử trên Windows; script macOS/Linux chưa kiểm thực tế trên hai hệ điều hành đó.
- Nếu thiếu, bộ chạy dùng trình cài [uv của Astral](https://docs.astral.sh/uv/getting-started/installation/) để tải Python 3.13 riêng vào `.runtime/python/`. uv ở `.runtime/uv/`; không sửa PATH, cấu hình shell hoặc đăng ký Python toàn máy. Xem [cơ chế Python do uv quản lý](https://docs.astral.sh/uv/concepts/python-versions/).
- Bộ chạy tạo `.venv`, luôn chạy pip kiểm tra/cài `requirements.txt` trước khi mở Streamlit; thư viện đã đáp ứng sẽ không cài lại. Môi trường cũ hỏng hoặc sai phiên bản được đổi tên thành bản sao `.venv-old-*` trước khi tạo lại; không xóa bản cũ. `.runtime/` và `.venv` không vào Git hoặc gói nộp. Lần đầu cần Internet, quyền ghi thư mục; macOS/Linux cần curl hoặc wget để tải nếu chưa có Python.
- Bộ chạy ưu tiên `data/hct_demo.db`, nếu không có thì dùng `data/hct.db`. Bản đầy đủ 626.413.568 byte vượt 200 MB nên gói nộp dùng bản gọn 52.645.888 byte, giữ nguyên dữ liệu mà giao diện cần.
- Bản gọn không dùng để tái dựng lưới lịch sử. Giữ DB đầy đủ ngoài gói; dữ liệu thô `data/raw_v3.db` khoảng 3,2 GB không kèm gói.
- Nền mặc định là `assets/bg/bg.gif`; xem [cách thay nền](../assets/bg/README_assets.md).

## Chạy nhanh và kiểm tra không mở trình duyệt

Windows: bấm đúp `run.bat`, hoặc chạy trong Command Prompt:

```bat
run.bat
```

PowerShell, tại thư mục dự án:

```powershell
.\run.bat
```

macOS/Linux, không cần cấp quyền chạy:

```sh
bash run.sh
```

Kiểm tra giao diện bằng AppTest, không mở trình duyệt — Windows:

```bat
run.bat --check
```

macOS/Linux:

```sh
bash run.sh --check
```

## Chạy lại bằng dữ liệu mô phỏng

Windows:

```bat
.venv\Scripts\python -m hct demo
```

macOS/Linux:

```sh
.venv/bin/python -m hct demo
```

Khi đã kích hoạt môi trường, lệnh tương đương là:

```sh
python -m hct demo
```

Lệnh sinh mock, làm sạch, dựng lưới, chấm điểm, kiểm chứng rồi xuất bảng/hình vào `out/mock/results/`. DB riêng nằm trong `out/mock/`, không ghi đè DB thật; không cần khóa hoặc raw_v3.db. Đợi thông báo golden PASS và lệnh kết thúc. Đối chiếu `fixtures/golden_mock.json`: 420 quan sát huấn luyện, 231 kiểm tra, 169 nhãn dương; AUC S khoảng 0,7721. Trên mock, S chưa tốt hơn raw_Q và imbalance3; không chỉnh tham số để thay kết quả.

## Dựng lại dữ liệu thật khi có DB thô

Phần này không cần để xem gói nộp. Cần có `data/raw_v3.db` và mô hình chính thức đã lưu, huấn luyện từ 17–19/11. Batch mở nguồn thô chỉ đọc, dùng mô hình cố định và giữ kết quả kiểm chứng đã lưu; không huấn luyện lại hay chọn lần chạy có số đẹp.

Windows:

```bat
.venv\Scripts\python -m hct batch --raw data/raw_v3.db --db data/hct_rebuilt.db --frozen-model data/hct_demo.db
.venv\Scripts\python -m hct export --db data/hct_rebuilt.db --out out/rebuilt_real
```

macOS/Linux:

```sh
.venv/bin/python -m hct batch --raw data/raw_v3.db --db data/hct_rebuilt.db --frozen-model data/hct_demo.db
.venv/bin/python -m hct export --db data/hct_rebuilt.db --out out/rebuilt_real
```

Nếu chỉ có bản đầy đủ, thay giá trị sau `--frozen-model` bằng `data/hct.db`. Báo cáo gốc ở `out/official_real_20261117_23_01/`; xem [nhật ký kiểm chứng](VERIFICATION_LOG.md).

## Trực tiếp: thu tin và cập nhật điểm

Đây là hướng dẫn để người dùng tự thực hiện với khóa SSI của mình. Copy `.env.example` thành `.env` rồi tự điền khóa trên máy; không gửi, in hoặc đưa `.env` vào gói nộp. Giao diện không đọc khóa; tiến trình collector tự đọc cấu hình.

Có hai cách thu: bấm **Bật/Tắt** trong chế độ Trực tiếp, hoặc chạy collector bằng terminal riêng. Nút Bật chỉ dùng từ thứ Hai đến thứ Sáu, 09:00 đến trước 15:00 UTC+7, khi cấu hình hợp lệ và không có collector ngoài giao diện. Collector đã kiểm bằng SDK giả, chưa kiểm phiên bản trong repo bằng API thật.

Để cập nhật điểm, cần DB làm việc riêng chứa mô hình cùng nguồn, huấn luyện từ ngày trước; live không tự fit. Nếu chỉ có bản gọn và chưa có `data/hct.db`, tự sao chép `data/hct_demo.db` thành `data/hct.db` trên bản làm việc. Giữ nguyên bản đầy đủ nếu đã có và giữ bản gói gốc để xem lại. Mở ba terminal tại thư mục dự án; mỗi khối bên dưới dùng một terminal.

**Windows — terminal 1, thu tin:**

```bat
.venv\Scripts\python -m hct collect --db data/raw_v3.db
```

**Windows — terminal 2, cập nhật điểm:**

```bat
.venv\Scripts\python -m hct live --raw data/raw_v3.db --db data/hct.db --every 30
```

**Windows PowerShell — terminal 3, xem đúng DB đang cập nhật:**

```powershell
$env:HCT_DB = 'data/hct.db'
.venv\Scripts\python -m streamlit run hct/app/main.py
```

Nếu dùng nút Bật thay cho terminal 1, hãy bật sau khi mở giao diện; không chạy thêm collector tay. Bộ chạy nhanh luôn ưu tiên DB demo, nên phần Trực tiếp này chạy Streamlit với DB làm việc được chỉ định rõ.

**macOS/Linux — ba terminal tương ứng:**

```sh
.venv/bin/python -m hct collect --db data/raw_v3.db
```

```sh
.venv/bin/python -m hct live --raw data/raw_v3.db --db data/hct.db --every 30
```

```sh
HCT_DB=data/hct.db .venv/bin/python -m streamlit run hct/app/main.py
```

Collector tự dừng lúc 15:00. Không có khóa thì chọn Phát lại; toàn bộ phiên đã lưu vẫn xem được.

## Khi cổng 8501 đang được sử dụng

Tắt ứng dụng cũ bằng Ctrl+C. Nếu cần giữ ứng dụng đó, mở bản khác ở cổng 8502, chỉ định DB gọn để tránh đọc nhầm nguồn.

Windows PowerShell:

```powershell
$env:HCT_DB = 'data/hct_demo.db'
.venv\Scripts\python -m streamlit run hct/app/main.py --server.port 8502
```

macOS/Linux:

```sh
HCT_DB=data/hct_demo.db .venv/bin/python -m streamlit run hct/app/main.py --server.port 8502
```

Mở http://localhost:8502. Nếu chỉ có DB đầy đủ, thay đường dẫn DB bằng `data/hct.db`.

## Kiểm thử và đóng gói

Riêng người tạo gói cần cài thư viện phát triển để sinh HTML từ README. Người chỉ xem bài không cần bước này; `run.bat` không cài thêm thư viện phát triển.

Windows:

```bat
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python tools/make_submission.py --name MSSV_HoTen
```

macOS/Linux:

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python tools/make_submission.py --name MSSV_HoTen
```

Các lệnh độc lập: chỉ cài thư viện phát triển và chạy script đóng gói khi muốn tạo gói. Cần DB giao diện và bộ kết quả chính thức. Script sinh lại `HUONG_DAN.html`, đưa tệp đó và `DOC_TOI_TRUOC.txt` vào gốc ZIP, quét trước khi nén, giải nén sạch, chạy AppTest và pytest; kết quả ở `out/submission/`. Khi không có Git, chỉ test tệp Git đang theo dõi được bỏ qua. Audit chỉ báo vị trí nghi vấn, không in giá trị và không mở `.env`; đây là kiểm tra theo mẫu, không bảo đảm tìm mọi loại khóa. Xem [ghi chú đóng gói](STAGE_7_PACKAGING.md).

Số test gần nhất được ghi trong [README](../README.md). Nếu thư mục tạm mặc định thiếu dung lượng, chuyển TEMP/TMP và thư mục tạm SQLite sang ổ còn chỗ trước khi chạy; không cần thay đổi mã hay dữ liệu.
