# Kịch bản thoại demo OnisAgent

Tài liệu dùng để trình bày luồng trợ lý với giảng viên. Hãy đăng nhập tài khoản demo và dùng dữ liệu thử, vì các câu ghi nhận sẽ thay đổi sổ tài chính/task. Câu trả lời thực tế phụ thuộc dữ liệu trong tài khoản, ngày chạy và intent/slot model nhận diện.

## Mở đầu trình bày

**Người demo:** OnisAgent nhận câu nói tiếng Việt, Kev dự đoán chức năng cần dùng. Nếu confidence dưới 75%, hệ thống chuyển cho Ollama chọn intent. Backend kiểm tra thông tin, thực hiện chức năng trên dữ liệu tài khoản, rồi app hiển thị kết quả. Mỗi thao tác AI quan trọng cũng có màn hình để người dùng xem hoặc chỉnh sửa thủ công.

## Kịch bản 1 — Ghi một khoản chi

**Người dùng:** “Hôm nay tôi mới ăn sáng hết 50 nghìn, ghi lại giúp tôi.”

**Kết quả mong đợi:** Intent ghi khoản chi; slot gồm số tiền 50.000 đồng, nội dung ăn sáng, ngày hôm nay. Backend lưu giao dịch chi và phản hồi xác nhận.

**Tiếp lời:** “Tôi đã chi gì hôm nay?”

**Kết quả mong đợi:** App liệt kê giao dịch chi đã lưu trong dữ liệu phù hợp. Mở tab **Tài chính → Giao dịch** để đối chiếu bản ghi.

## Kịch bản 2 — Phân biệt ghi nợ và trả nợ

**Người dùng:** “Ghi sổ giúp tôi: tôi vay của An 500 nghìn.”

**Kết quả mong đợi:** Tạo khoản nợ với chiều `borrow` (người dùng nợ An). Đây là bản ghi trong sổ nợ, không phải khoản chi nên không tự trừ số dư.

**Người dùng:** “Tôi vừa trả An 100 nghìn tiền nợ, ghi nhận nhé.”

**Kết quả mong đợi:** Ghi nhận trả một phần khoản nợ nếu tìm được đúng khoản đang mở; dư nợ giảm. Nếu không xác định được chiều nợ hoặc có nhiều khoản phù hợp, app cần hỏi lại và chưa ghi trả.

**Trình bày trên giao diện:** Mở **Tài chính → Nợ** để kiểm tra dư nợ/lịch sử. Nói rõ: chỉ câu có ý trả tiền mới đi vào thao tác trả nợ; ghi nhận khoản vay không đồng nghĩa đã chi tiền trong sổ giao dịch.

## Kịch bản 3 — Thu nhập và số dư

**Người dùng:** “Tôi vừa nhận 12 triệu tiền lương, ghi khoản thu.”

**Kết quả mong đợi:** Lưu khoản thu 12.000.000 đồng.

**Người dùng:** “Số dư hiện tại của tôi là bao nhiêu?”

**Kết quả mong đợi:** Backend tính từ các giao dịch thu/chi đã lưu và trả số dư hiện có. Mở **Tài chính → Giao dịch** để cho thấy dữ liệu nguồn.

## Kịch bản 4 — Lịch sử giao dịch

**Người dùng:** “Liệt kê toàn bộ lịch sử giao dịch của tôi.”

**Kết quả mong đợi:** Intent truy vấn giao dịch; không thêm bộ lọc danh mục ngoài lời nói. App liệt kê các khoản thu/chi tìm được. Đối chiếu cùng tab **Tài chính → Giao dịch**.

**Giải thích:** “Toàn bộ lịch sử giao dịch” gồm giao dịch thu/chi; nếu chỉ muốn khoản đã tiêu, hỏi “Tôi đã chi những khoản nào?”.

## Kịch bản 5 — Task và deadline

**Người dùng:** “Tạo task nộp báo cáo môn học trước thứ Sáu, ưu tiên cao.”

**Kết quả mong đợi:** Tạo task với tiêu đề, hạn và mức ưu tiên được nhận diện. App xác nhận task đã tạo.

**Người dùng:** “Hôm nay tôi có task gì?”

**Kết quả mong đợi:** Trợ lý liệt kê các task đang chờ theo dữ liệu tài khoản. Mở phần **Công việc** để xem và chỉnh sửa trực tiếp.

## Kịch bản 6 — Lập kế hoạch chi tiêu

**Người dùng:** “Với số dư còn lại, lập kế hoạch chi tiêu tháng này giúp tôi.”

**Kết quả mong đợi:** Backend đưa số dư và lịch sử chi đã lưu vào ngữ cảnh. Nếu dữ liệu chưa có đủ nhóm chi/ngân sách, trợ lý hỏi khoản cố định, ưu tiên và số tiền muốn tiết kiệm; chưa tự lưu kế hoạch.

**Người dùng bổ sung:** “Tôi cần 4 triệu tiền nhà, 3 triệu ăn uống và muốn để dành 2 triệu.”

**Tiếp theo:** Trình bày đây là đề xuất để người dùng xem/sửa. Mở **Tài chính → Kế hoạch** để thao tác kế hoạch bằng giao diện. Khả năng tạo đề xuất phân bổ chi tiết phụ thuộc dữ liệu và phiên bản backend/model đang chạy.

## Kịch bản 7 — Hỏi thiếu thông tin để minh họa hỏi lại

**Người dùng:** “Ghi giúp tôi khoản nợ với An.”

**Kết quả mong đợi:** Câu này thiếu số tiền và chưa rõ ai nợ ai. Trợ lý cần hỏi thêm, ví dụ: “Bạn vay của An hay cho An vay, và số tiền bao nhiêu?” Chưa được tự ghi khoản nợ hoặc khoản chi.

**Người dùng:** “Tôi vay của An 300 nghìn.”

**Kết quả mong đợi:** Hoàn tất ghi khoản nợ theo chiều người dùng vay.

## Thứ tự demo gợi ý (5–7 phút)

1. Giới thiệu Kev, ngưỡng 75%, slot và backend handler.
2. Ghi chi 50 nghìn rồi hỏi “tôi đã chi gì?”.
3. Ghi khoản vay rồi trả một phần để minh họa khác biệt giữa ghi nợ và giao dịch chi.
4. Tạo task, hỏi task hôm nay và mở giao diện Công việc.
5. Hỏi kế hoạch chi tiêu, cho thấy app hỏi thêm khi dữ liệu chưa đủ và mở tab Kế hoạch.
6. Kết thúc bằng nhấn mạnh người dùng có thể kiểm tra/chỉnh dữ liệu trực tiếp trên UI.

## Lưu ý trước khi trình bày

- Chạy backend/app mới nhất và đăng nhập đúng tài khoản demo; điện thoại thật phải truy cập được IP laptop.
- Dùng tài khoản có số dư, giao dịch, task rõ ràng; số liệu phản hồi lấy từ dữ liệu đó nên không cố định như ví dụ.
- Các câu trên là mẫu diễn đạt. Confidence Kev và intent LLM có thể thay đổi theo model/checkpoint.
- Trong luồng hiện tại, Ollama vẫn trích slot cả khi Kev đạt ngưỡng; Kev chưa tự trích slot. Với câu mơ hồ, chủ động dùng câu rõ chiều như “tôi vay của An” hoặc “tôi cho An vay”.
- Nên dùng dữ liệu demo có thể xóa/khôi phục sau buổi trình bày; không demo ghi dữ liệu thật ngoài ý muốn.
