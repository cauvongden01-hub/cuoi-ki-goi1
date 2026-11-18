"""Vietnamese dashboard copy, labels and formatting templates."""
TEXT = {
    "title": "Sức mạnh hàng chờ trần/sàn", "subtitle": "HOSE · Quan sát hàng chờ theo phút",
    "source": "DỮ LIỆU MÔ PHỎNG", "unknown_source": "Chưa xác định nguồn dữ liệu — chỉ hỗ trợ mô phỏng",
    "disclaimer": "Công cụ học thuật, không phải khuyến nghị đầu tư. Không đặt lệnh.",
    "missing": "Chưa có dữ liệu. Chạy `python -m hct demo` để tạo dữ liệu mô phỏng.",
    "empty": "Không có dữ liệu cho ngày này", "no_model": "Chưa có mô hình. Đang hiển thị Q và D; R/T/S để trống.",
    "no_evaluate": "Chưa chạy `evaluate`", "error": "Không thể đọc dữ liệu lúc này. Hãy kiểm tra cơ sở dữ liệu mô phỏng.",
    "date": "Ngày", "refresh": "Làm mới", "time": "Thời điểm", "side": "Phía", "band": "Mức",
    "all": "Tất cả", "symbol": "Mã", "ceil_count": "Mã kẹt trần", "floor_count": "Mã kẹt sàn",
    "thin_count": "Hàng chờ mỏng", "alert_count": "Đang cảnh báo", "not_scored": "Chưa chấm điểm",
    "quality": "Chất lượng dữ liệu", "guide": "Hướng dẫn đọc", "latest": "Tin mới nhất: {stamp}",
    "stale": "Dữ liệu có thể đã cũ", "no_limit": "Mã không kẹt trần/sàn trong ngày",
    "guide_body": "R: hàng chờ so với khối lượng bình quân phiên. T: log thay đổi hàng chờ. D: số phút giao dịch giữ liên tục. S: tổng hợp ba hạng ECDF. Điểm cao ở sàn nghĩa là kẹt sàn chắc, không phải tin tốt. Biểu tượng ⚠ đánh dấu cảnh báo; gap là mất dữ liệu, không nội suy.",
    "gap": "⚠ Mất dữ liệu", "alert": "⚠ Cảnh báo", "queue": "Q · Khối lượng chờ", "score": "S · Điểm tổng hợp",
    "time_axis": "Giờ Việt Nam (UTC+7)", "no_score_detail": "Chưa đủ dữ liệu để giải thích S tại thời điểm này.",
    "explain": "{symbol} đang {side} {d:.0f} phút, hàng chờ gấp {r:.2f} lần khối lượng bình quân phiên, {trend} {change:.1f}% trong {window} phút qua ⇒ S = {s:.1f} ({band}).",
    "growing": "dày lên", "shrinking": "mỏng đi", "steady": "thay đổi",
    "metrics": "AUC và Brier ngoài mẫu", "auc": "AUC", "brier": "Brier", "ci": "Khoảng tin cậy 95%",
    "events": "Số quan sát", "clusters": "Số cụm", "method": "Phương án", "scope": "Nhóm", "note": "Ghi chú",
    "by_scope": "AUC theo phía và mốc quan sát", "alerts": "Đánh giá cảnh báo", "sensitivity": "Độ nhạy",
    "limits": "Giới hạn", "limits_body": "Chỉ {n_test_days} phiên kiểm tra, chỉ HOSE; các mã cùng phiên chịu tác động chung của thị trường nên khoảng tin cậy có thể quá hẹp. Đây là quan hệ thống kê, không phải nhân quả; không khuyến nghị đầu tư.",
    "small": "Chưa kết luận (< 20 quan sát)", "one_class": "Không tính được (chỉ một lớp hoặc chưa có mô hình xác suất)",
    "weak_ci": "Khoảng tin cậy thiếu tin cậy (< 20 cụm)", "csv": "Tải CSV · {name}",
    "rest_unavailable": "Đối chiếu close từ daily_ohlc mô phỏng; nhãn chính lấy từ QuoteMessage. Không dùng nhãn REST dự phòng (DEC-1).",
    "sensitivity_range": "AUC(S) trong các cấu hình định trước: {low:.4f}–{high:.4f}.",
    "stable": "Thứ tự so với raw_Q không đảo trong các cấu hình đã kiểm.",
    "unstable": "Thứ tự so với raw_Q có thể đảo hoặc chưa đủ dữ liệu; chưa kết luận vững.",
}
TABS = ("Đang kẹt trần/sàn", "Chi tiết một mã", "Kiểm chứng")
SIDES = {"CEIL": "🟣 Trần", "FLOOR": "🟠 Sàn", "CONTESTED": "Tranh chấp", "NONE": "Không kẹt"}
BANDS = {"MANH": "◆ Vững", "TRUNG_BINH": "◐ Trung bình", "MONG": "◇ Mỏng"}
FLOOR_BANDS = {"MANH": "◆ Kẹt chắc", "TRUNG_BINH": "◐ Trung bình", "MONG": "◇ Dễ thoát sàn"}
STATUS = {"NOT_SCORED_GAP": "Mất dữ liệu quanh thời điểm này", "NOT_SCORED_YOUNG": "Mới kẹt chưa đủ w phút",
          "NOT_SCORED_NO_HISTORY": "Thiếu lịch sử khối lượng", "NOT_SCORED_CONTESTED": "Còn lệnh đối ứng ở giá trần/sàn",
          "NOT_SCORED_NO_MODEL": "Chưa có mô hình cho phía này", "OK": "Đủ điều kiện"}
COLUMNS = {"symbol": "Mã", "side": "Phía", "q": "Q", "r": "R", "t": "T", "d": "D (phút)",
           "s": "S", "band": "Mức", "delta_s": "ΔS", "alert": "Cảnh báo", "slot": "Thời điểm",
           "status": "Lý do", "gap": "Mất dữ liệu", "state": "Trạng thái", "metric": "Chỉ số", "value": "Giá trị",
           "trading_date": "Ngày", "name": "Cấu hình", "w_minutes": "Cửa sổ (phút)", "weights": "Trọng số R/T/D",
           "auc": "AUC(S)", "raw_Q_auc": "AUC(raw_Q)", "n_events": "Số quan sát", "note": "Ghi chú"}
QUALITY = {"raw_total": "Tổng tin nhận", "accepted": "Tin chấp nhận", "clock_skew": "Lệch đồng hồ > 120 giây",
           "clock_offset_median": "Trung vị lệch giờ máy thu so với sàn (giây)",
           "gap_slots": "Mốc mất dữ liệu", "symbols_seen": "Mã đã thấy", "symbols_no_history": "Mã thiếu lịch sử",
           "source_mock": "Nguồn mô phỏng", "band_unexpected": "Biên giá bất thường", "rest_close_agreement": "Tỷ lệ khớp nhãn REST",
           "warn:scope_fallback": "Dùng danh mục mã giả theo regex", "warn:fractional_price": "Giá có phần thập phân",
           "warn:invalid_exch_time": "Giờ nguồn sai định dạng", "skipped:other_channel": "Bỏ qua kênh khác"}
REASONS = {"bad_json": "JSON hỏng", "missing_symbol": "Thiếu mã", "not_in_scope": "Ngoài phạm vi",
           "missing_reference_prices": "Thiếu giá tham chiếu", "price_order": "Thứ tự giá không hợp lệ",
           "negative_volume": "Khối lượng âm", "stale_date": "Sai ngày giao dịch", "duplicate": "Tin trùng", "out_of_order": "Sai thứ tự"}
ALERT_COLUMNS = {"n_alert": "Số cảnh báo", "precision_break_15m": "Độ chính xác vỡ trong 15 phút",
                 "base_rate_non_alert": "Tỷ lệ nền", "mean_lead_min": "Báo trước trung bình (phút)"}
