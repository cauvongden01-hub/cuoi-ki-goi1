"""Single Vietnamese vocabulary shared by controls, columns and explanations."""
HELP = {
 'chapter':'Mở chương này; giữ ngày và mã bạn đang xem.',
 'glossary':'Mở phần chất lượng dữ liệu và giải thích các chỉ số ở Chương 1.',
 'motion':'Bật nền chuyển động nhẹ. Tắt để tạm dừng và giảm tải máy; không ảnh hưởng số liệu.',
 'journey':'Chuyển sang chương kế tiếp, giữ ngày và mã đã chọn. Chương 3 quay về Chương 1.',
 'q':'Số cổ phiếu đang xếp hàng chờ ở giá trần/sàn.',
 'r':'Hàng chờ so với khối lượng giao dịch bình thường của mã; càng lớn càng dày. Không phải xác suất.',
 't':'Hàng chờ đang tăng hay giảm so với ít phút giao dịch trước (mặc định 5 phút).',
 'd':'Số phút mã đã bị khóa ở trần/sàn. Không cộng thời gian nghỉ trưa.',
 's':'Điểm 0–100 tổng hợp R, T, D; càng cao hàng chờ càng mạnh. Điểm cao ở sàn không phải tin tốt.',
 'delta_s':'S thay đổi so với ít phút giao dịch trước (mặc định 5 phút); giảm mạnh là dấu hiệu hàng chờ yếu đi. Đây là điểm, không phải phần trăm.',
 'alert':'Cảnh báo khi điểm giảm đến ngưỡng đã học từ các phiên huấn luyện. Không gợi ý mua hay bán.',
 'band':'Mỏng / Vừa / Dày dựa trên hai mốc điểm đã học từ các phiên huấn luyện. Không đổi theo bộ lọc.',
 'symbol':'Mã cổ phiếu có trong ngày đang xem. Bấm một dòng để theo dõi mã ở Chương 2.',
 'side':'Trần là hàng chờ mua, Sàn là hàng chờ bán tại giá biên.',
 'moment':'Bảng và thẻ số cùng dùng điểm đã lưu ở mốc đang chọn. 14:45 là cuối phát lại, dùng điểm gần nhất đã lưu; không chấm thêm mốc.',
 'side_filter':'Chỉ xem các mã kẹt trần hoặc kẹt sàn, hoặc xem cả hai.',
 'band_filter':'Chỉ xem một mức hàng chờ; các mốc phân mức vẫn giữ nguyên.',
 'alerts_filter':'Chỉ giữ những mã đang có cảnh báo tại mốc đã chọn.',
 'search':'Nhập một phần hoặc toàn bộ mã; dùng cùng các bộ lọc bên cạnh.',
 'ceil_count':'Số mã kẹt trần đủ điều kiện trong bộ lọc và mốc hiện tại.',
 'floor_count':'Số mã kẹt sàn đủ điều kiện trong bộ lọc và mốc hiện tại.',
 'thin_count':'Số mã ở mức Mỏng trong bộ lọc và mốc hiện tại.',
 'alert_count':'Số mã đang cảnh báo trong bộ lọc và mốc hiện tại.',
 'mode':'Phát lại xem các phiên đã lưu. Trực tiếp xem hôm nay và đọc lại dữ liệu mỗi 30 giây.',
 'date':'Chọn phiên đã lưu; train là phiên huấn luyện, test là phiên kiểm tra. Trực tiếp khóa ngày vào hôm nay.',
 'refresh':'Đọc lại dữ liệu đã lưu. Không gọi API hoặc chạy lại mô hình.',
 'speed':'Tốc độ chuyển giữa các mốc khi bấm Phát: 1x, 10x hoặc 60x.',
 'play':'Phát lần lượt các mốc quan sát của phiên, giữ nguyên dữ liệu đã lưu.',
 'stop':'Dừng tại mốc đang xem; không thay đổi dữ liệu.',
 'csv':'Tải số gốc đầy đủ; việc làm tròn trên màn hình không làm tròn tệp CSV.',
 'compare':'Chọn tối đa ba mã để xem trên cùng thang điểm S.',
 'scope':'Chọn toàn bộ mẫu kiểm tra, một phía hoặc một mốc. Không huấn luyện hay tính lại kiểm chứng.',
 'weight':'Đổi tỷ lệ đóng góp để xem thử; không ghi DB và không đổi kiểm chứng chính thức.',
 'auc':'Khả năng xếp trường hợp còn hàng chờ cao hơn trường hợp đã rời biên. Mức 0,5 tương đương đoán bừa.',
 'brier':'Độ lệch của xác suất dự báo so với điều đã xảy ra; nhỏ hơn tốt hơn.',
 'ci':'Khoảng ước lượng còn nhiều bất định khi ít cụm mã × ngày. Chỉ có CI cho S; xem tab So sánh cặp để so hiệu AUC.',
 'ci_missing':'Chỉ tính khoảng tin cậy cho S; xem tab So sánh cặp.',
 'definition_label':'Tên chỉ số hoặc nội dung cần giải thích.',
 'definition_text':'Cùng nội dung với chú thích khi rê chuột vào các điều khiển.',
 'count':'Số trường hợp thực sự có trong nhóm đang xem.',
 'clusters':'Một cụm là một mã trong một ngày; nhiều mốc của cùng mã/ngày thuộc cùng cụm.',
 'reason':'Lý do chưa có điểm hoặc thiếu dữ liệu; dấu — nghĩa là chưa có giá trị để hiển thị.',
 'gap':'Mốc thiếu tin đủ gần; đường biểu đồ không được nối qua các mốc này.',
 'outcome':'Từ 15 phút giao dịch kế tiếp trong lưới đã lưu. Phút mất tin không chứng minh hàng chờ đã rời biên.',
 'source':'Nhãn ở đầu trang lấy từ thông tin nguồn trong hct.db. Giao diện chỉ đọc DB, không gọi API.',
 'time':'Mọi mốc là giờ sàn UTC+7; thời gian nghỉ trưa không làm tăng số phút giao dịch.',
 'scoring':'So R, T, D với dữ liệu huấn luyện rồi ghép thành S. S mô tả sức mạnh hàng chờ, không phải xác suất hoặc khuyến nghị.',
 'quality':'Số tin và lý do loại được lưu cho cả phiên, không chỉ các mã trong bộ lọc.',
 'generic':'Giá trị đã lưu cho nhóm đang xem; — nghĩa là chưa có hoặc chưa đủ dữ liệu.',
}

COLUMN_HELP = {'Mã':'symbol','Phía':'side','Q':'q','R':'r','T':'t','D (phút)':'d','S':'s','ΔS':'delta_s',
 'Mức':'band','Cảnh báo':'alert','Thời điểm':'moment','Ngày':'date','Lý do':'reason','Ghi chú':'reason',
 'AUC':'auc','Brier':'brier','Khoảng tin cậy 95%':'ci','Số quan sát':'count','Số cụm':'clusters',
 'Mất dữ liệu':'gap','Sau 15 phút':'outcome','Phút rời biên':'outcome','Chỉ số':'quality','Giá trị':'quality',
 'S chính thức':'s','S thử nghiệm':'weight','Hiệu AUC':'auc','So sánh':'auc'}

CHART_NOTES = {
 'distribution':('Mỗi cột đếm mã trong một khoảng S; tím là trần, cam là sàn.', 'Cột lệch phải cho thấy nhiều mã có hàng chờ dày hơn.'),
 'story':('Ba phần lần lượt là S, Q và D theo giờ; tam giác là cảnh báo, dấu × là mất tin.', 'Đọc cùng một mốc để biết điểm đổi cùng hàng chờ và thời gian kẹt ra sao.'),
 'compare':('Mỗi đường là một mã, cùng thang S; đoạn trống là không có điểm hợp lệ.', 'Đối chiếu diễn biến hàng chờ giữa các mã, không suy ra khuyến nghị.'),
 'auc':('AUC cao, Brier thấp tốt hơn; nét 0,5 là đoán bừa; thanh dọc là CI.', 'Điểm cao hơn chưa chứng minh hơn; xem chênh lệch ở So sánh cặp.'),
 'paired':('Chấm là hiệu AUC; thanh ngang là CI; đường 0 là không chênh lệch.', 'Khoảng chứa 0 nghĩa là chưa phân biệt được hai phương án.'),
 'sensitivity':('Mỗi điểm là cấu hình đã kiểm; tím là S, xanh là raw_Q.', 'Xem độ ổn định; thanh trượt không đổi kết quả chính thức này.'),
}


def column_help(label):
    if label=='Tỷ lệ hàng chờ vỡ trong 15 phút sau cảnh báo':
        return 'Trong các lần có cảnh báo, bao nhiêu phần trăm hàng chờ rời trần/sàn trong 15 phút tiếp theo.'
    return HELP[COLUMN_HELP.get(label,'generic')]


# One vocabulary for tooltips, the glossary and nearby reading notes.
LABELS={'Q':'Số cổ phiếu xếp hàng (Q)','R':'Độ dày so với bình thường (R)',
        'T':'Xu hướng 5 phút (T)','D (phút)':'Đã kẹt bao lâu (D)',
        'S':'Điểm sức mạnh (S)','ΔS':'Điểm thay đổi (ΔS)','Cảnh báo':'Dấu hiệu yếu đi'}
COMPACT_LABELS={'Q':'Xếp hàng (Q)','R':'So thường (R)','T':'5 phút (T)',
                'D (phút)':'Đã kẹt (D)','S':'Sức mạnh (S)','ΔS':'Thay đổi (ΔS)','Cảnh báo':'Dấu hiệu yếu đi'}
HELP.update({
 'collector_start':'Bật: chạy cả bộ thu dữ liệu từ sàn và bộ chấm điểm mỗi 30 giây; cần khóa cấu hình trên máy này',
 'collector_stop':'Tắt: dừng cả bộ thu và bộ chấm điểm do giao diện đã bật; không dừng tiến trình chạy ngoài giao diện',
 'live_date':'Chế độ Trực tiếp luôn xem hôm nay',
 'transport_play':'Phát hoặc dừng ở mốc đang xem. Phím tắt Ctrl+Space; ở cuối phiên, bấm để phát lại từ đầu.',
 'transport_back':'Lùi một mốc và dừng tại đó để xem kỹ.',
 'transport_next':'Tiến một mốc và dừng tại đó để xem kỹ.',
 'live_pause':'Giữ nguyên dữ liệu đang hiển thị để xem kỹ. Collector vẫn thu; bấm tiếp tục để đọc dữ liệu mới nhất.',
 'q':'Số cổ phiếu đang xếp hàng ở giá trần/sàn. Nhiều hơn là nhiều cổ phiếu muốn mua (trần) hoặc bán (sàn); không phải số người.',
 'r':'So với một ngày giao dịch bình thường của mã này thì hàng chờ dày hay mỏng. Càng lớn càng dày.',
 't':'Hàng chờ đang dày thêm hay mỏng đi so với 5 phút giao dịch trước.',
 'd':'Mã đã bị kẹt ở trần/sàn bao nhiêu phút. Không tính nghỉ trưa.',
 's':'Điểm 0–100 gộp R, T, D: càng cao, hàng chờ càng chắc. Điểm cao ở sàn không phải tin tốt.',
 'delta_s':'Điểm S thay đổi so với 5 phút giao dịch trước; giảm mạnh là hàng chờ yếu đi. Đây là điểm, không phải phần trăm.',
 'band':'Chia ba nhóm theo điểm đã học từ các phiên trước: Mỏng dưới q33, Vừa từ q33 đến dưới q67, Dày từ q67 trở lên. Không đổi theo bộ lọc.',
 'side':'Trần: đang có cổ phiếu chờ mua nhưng không có lệnh bán đối ứng tại giá trần. Sàn là chiều ngược lại tại giá sàn.',
 'symbol':'Chọn mã có hàng chờ trong ngày; mã đang kẹt được xếp trước. Bấm dòng ở Chương 1 để mở đúng mã.',
 'auc':'Nếu lấy một trường hợp còn kẹt và một trường hợp hết kẹt, AUC là tỷ lệ điểm xếp đúng thứ tự. 0,5 là đoán bừa.',
 'brier':'Sai số của xác suất dự báo so với điều đã xảy ra; càng nhỏ càng tốt. Điểm S không phải xác suất.',
 'ci':'Khoảng dao động hợp lý của kết quả; khoảng rộng nghĩa là chưa chắc. Chỉ có khoảng cho S, xem so sánh cặp để so các cách.',
 'ci_missing':'Chỉ tính khoảng tin cậy cho S; xem bảng so sánh cặp bên dưới ở tab So sánh cặp.',
 'reason':'Dấu — là chưa đủ dữ liệu. R cần lịch sử các phiên trước; T cần đủ 5 phút; không có S nếu chưa đủ các thành phần.',
 'small':'Quá ít quan sát để nói chắc; giữ nhãn chưa kết luận khi dưới 20 quan sát.',
 'method':'S ghép ba yếu tố. raw_Q chỉ dùng lượng chờ; imbalance3 so chênh mua/bán ở ba mức giá; logit_RTD là cách thống kê ghép R, T, D.',
})
TABLE_NOTES={
 'scores':('Mỗi dòng là một mã; tím là trần, cam là sàn; S cao hơn nghĩa là hàng chờ chắc hơn.', 'Bấm một dòng để xem mã ở Chương 2. Dấu — là chưa đủ dữ liệu, xem ⓘ ở tiêu đề cột.'),
 'missing':('Mỗi dòng ghi một mã và lý do chưa có điểm ở mốc đang xem.', 'Thiếu điểm không có nghĩa là hàng chờ yếu; có thể thiếu lịch sử hoặc thiếu tin.'),
 'alerts':('Mỗi dòng là một lần điểm giảm mạnh; cột sau 15 phút ghi điều đã quan sát được.', 'Đây là dấu hiệu để theo dõi, không bảo đảm mã sẽ hết kẹt.'),
 'metrics':('AUC cao và Brier thấp hơn là tốt hơn; ô xanh đánh dấu số tốt nhất, không khẳng định ai hơn.', 'Khoảng rộng nghĩa là còn chưa chắc; nhóm ít quan sát thì chưa kết luận.'),
 'paired':('So S với từng cách đơn giản; số dương nghiêng về S, số âm nghiêng về cách kia.', 'Khoảng chứa 0 nghĩa là chưa phân biệt được.'),
 'weights':('Điểm xem thử đổi theo R, T, D; điểm chính thức giữ nguyên.', 'Chỉ để khám phá, không ghi DB hay thay kiểm chứng.'),
 'quality':('Các số đếm tính cho cả phiên; tin bị loại được tách theo lý do.', 'Tin bị thiếu hoặc sai có thể làm một mã chưa có điểm.'),
 'definitions':('Ký hiệu trong ngoặc là tên rút gọn xuất hiện trong bảng và biểu đồ.', 'Các giải thích này cũng có ở dấu ⓘ ngay cạnh số liệu.'),
 'generic':('Mỗi dòng là số liệu đã lưu cho nhóm đang xem; dấu — là chưa có giá trị.', 'Không có số liệu không có nghĩa là giá trị bằng 0.'),
}
CHART_NOTES['auc']=('AUC cao, Brier thấp là tốt hơn; nét 0,5 là đoán bừa, thanh là khoảng dao động.', 'Cột cao hơn chưa đủ kết luận; xem chênh lệch ở So sánh cặp.')
CHART_NOTES['story']=('S/Q/D theo cùng giờ; vạch tím là mốc đang xem, tam giác là yếu đi, × là thiếu tin.', 'Điểm, lượng chờ và thời gian kẹt thay đổi cùng nhau thế nào; nhãn giờ ghi thưa để dễ đọc.')
CHART_NOTES['compare']=('Mỗi đường là một mã; vạch tím là mốc đang xem, đoạn trống là thiếu điểm.', 'Đối chiếu diễn biến hàng chờ giữa các mã, không suy ra khuyến nghị.')
COLUMN_HELP['Phương án']='method'

HELP.update({
 'glossary':'Mở trang Chú giải chỉ số; giữ ngày và mã đang xem.',
 'quality_intro':'Tin là các thông báo giá từ sàn. Một phần bị loại vì trùng, lỗi hoặc không thuộc phạm vi HOSE.',
 'ceil':'Có cổ phiếu chờ mua ở giá trần nhưng không có lệnh bán đối ứng tại giá đó. Không có nghĩa là toàn thị trường không ai bán.',
 'floor':'Có cổ phiếu chờ bán ở giá sàn nhưng không có lệnh mua đối ứng tại giá đó. Không có nghĩa là toàn thị trường không ai mua.',
 'train_test':'Train là các phiên dùng để học cách chấm điểm. Test là các phiên để kiểm tra sau đó; không dùng kết quả test để chỉnh cách chấm.',
 'score_step_1':'Đọc ba điều: lượng chờ so với bình thường (R), đang tăng hay giảm (T), và đã kẹt bao lâu (D).',
 'score_step_2':'So từng điều với các phiên train đã lưu để biết nó đang ở vị trí thấp hay cao trong những gì đã quan sát.',
 'score_step_3':'Ghép ba vị trí thành điểm 0–100 theo tỷ lệ đã lưu. Điểm không phải xác suất, cũng không phải lời khuyên mua bán.',
 'young_reason':'Mới kẹt chưa đủ {minutes} phút',
 'history_reason':'Chưa đủ lịch sử để so sánh',
})

# Shared glossary metadata: descriptions always come from HELP above.
# Examples are explicitly illustrative, not fabricated records or KPIs.
GLOSSARY_TERMS={
 'q':('Số cổ phiếu xếp hàng (Q)','132.200 cổ phiếu đang chờ bán ở giá sàn.'),
 'r':('Độ dày so với bình thường (R)','R = 2: lượng chờ bằng hai lần khối lượng bình quân một phiên.'),
 't':('Xu hướng 5 phút (T)','T = 0: lượng chờ bằng lượng chờ 5 phút giao dịch trước.'),
 'd':('Đã kẹt bao lâu (D)','D = 30: đã kẹt liên tục 30 phút giao dịch, không cộng nghỉ trưa.'),
 's':('Điểm sức mạnh (S)','S = 80 là 80 điểm trên thang 100, không phải xác suất 80%.'),
 'delta_s':('Điểm thay đổi (ΔS)','Từ 80 xuống 70 điểm: ΔS = −10 điểm, không phải giảm 10%.'),
 'band':('Mức · Mỏng / Vừa / Dày','Theo hai mốc q33 và q67 trong tab Cách điểm S được tính.'),
 'alert':('Dấu hiệu yếu đi','So ΔS với ngưỡng đã lưu, không tự đặt ngưỡng mới.'),
 'ceil':('Kẹt trần','10.000 cổ phiếu chờ mua ở giá trần, không có lệnh bán đối ứng ở giá đó.'),
 'floor':('Kẹt sàn','10.000 cổ phiếu chờ bán ở giá sàn, không có lệnh mua đối ứng ở giá đó.'),
 'auc':('AUC · xếp đúng thứ tự','AUC = 0,93: xếp đúng khoảng 93% cặp còn/hết kẹt; 0,5 là đoán bừa.'),
 'brier':('Brier · sai số xác suất','Brier = 0,10 nhỏ hơn 0,20; sai số nhỏ hơn là tốt hơn.'),
 'ci':('Khoảng tin cậy','[0,86 – 0,98] là một khoảng dao động; khoảng rộng nghĩa là chưa chắc.'),
 'small':('Chưa kết luận','Nhóm có 12 quan sát, dưới 20: chưa đủ để nói chắc.'),
 'train_test':('Train / test','Ví dụ ba phiên train và hai phiên test, kiểm tra sau khi đã học.'),
}
