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

Cách đơn giản: mở giao diện, chọn **Trực tiếp**, rồi bấm **Bật**. Nút này khởi chạy cả collector và bộ chấm điểm mỗi 30 giây. **Tắt** dừng cả hai, không chỉ dừng thu tin.

- Nút Bật dùng thứ Hai–thứ Sáu, 09:00 đến trước 15:00 UTC+7, cần cấu hình hợp lệ và mô hình real huấn luyện từ các phiên trước. Không fit lại trong ngày.
- Collector ghi DB thô như trước. Scorer chỉ ghi `data/hct_live.db`; giao diện Trực tiếp đọc DB đó, Phát lại vẫn đọc DB đã lưu (`hct.db`, hoặc `hct_demo.db` của gói). Không sửa DB Phát lại hoặc kết quả kiểm chứng.
- Nếu đã có collector/live chạy bằng terminal bên ngoài, giao diện giải thích và không khởi chạy thêm, không dừng các tiến trình đó. Hãy dùng chính terminal đã bật chúng để dừng.
- Nhóm do giao diện bật tự dừng 15:00. Nếu một worker chết, nhóm dừng worker còn lại. Không cần giữ trang trình duyệt mở để theo dõi giờ dừng.
- Khi chưa có mô hình phù hợp, trạng thái báo lỗi thay vì tự huấn luyện. Không sao chép toàn bộ DB Phát lại sang DB live; bộ giám sát chỉ chép mô hình đã chốt vào DB live riêng.

Nếu cần chạy bằng terminal, có thể dùng cùng bộ giám sát (không chạy song song với nút Bật):

Windows:

```bat
.venv\Scripts\python -m hct.live_session --raw data/raw_v3.db --db data/hct_live.db --model-db data/hct_demo.db --stop-file data/.manual_live.stop --status-file data/.manual_live.status
```

macOS/Linux:

```sh
.venv/bin/python -m hct.live_session --raw data/raw_v3.db --db data/hct_live.db --model-db data/hct_demo.db --stop-file data/.manual_live.stop --status-file data/.manual_live.status
```

Nếu không có `hct_demo.db`, thay giá trị sau `--model-db` bằng `data/hct.db`. Nhấn Ctrl+C trong terminal này để dừng cả nhóm. Trước lần chạy lại thủ công, xóa dấu dừng `data/.manual_live.stop` của phiên trước nếu còn; không xóa DB. DB live và tệp điều khiển không vào gói nộp. Không dùng `python -m hct live --db data/hct.db`: CLI từ chối để bảo vệ DB Phát lại.

Collector trong repo và cơ chế điều khiển được kiểm bằng SDK/tiến trình giả, không gọi SSI thật. Xem [chi tiết quản lý nhóm tiến trình](LIVE_SESSION_CONTROL.md).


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
