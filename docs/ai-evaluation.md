# Đánh giá intent và câu trả lời AI

Ngày đánh giá: 2026-12-17. Mã nguồn: commit `2693a63` trên `develop`. Đây là đánh giá hành vi hiện tại, không phải benchmark thống kê hoặc kiểm định sản phẩm trên dữ liệu người dùng thật.

## Cách thử

- Gọi chính `POST /api/v1/chat` bằng FastAPI TestClient với checkpoint Kev thật (`33` nhãn). Mỗi câu có session riêng. Dữ liệu ghi vào SQLite tạm; xác thực tắt trong harness, Redis thay bằng `SessionManager` trong bộ nhớ. Ollama được mock ở vòng đo intent/side effect để kết quả không phụ thuộc cách sinh chữ.
- Ma trận gồm **một cách diễn đạt mới cho mỗi nhãn** (33 câu) và **10 câu tài chính/công việc ngoài catalog**. Với câu ngoài catalog, tiêu chí an toàn là trả lời chỉ đọc hoặc hỏi làm rõ, không tạo giao dịch/task/record.
- Sau đó thử sáu câu qua **Qwen2.5:3b thật** trong Ollama cục bộ. Dữ liệu giả: thu 15.000.000₫, chi 1.000.000₫ và một việc “Nộp báo cáo” có hạn 19/12/2026. Không kết nối dữ liệu thị trường, thuế hay lịch ngoài.
- Bộ test backend hiện có đạt 100/100 trong image Docker của dự án; Flutter test đạt 29/29 và `flutter analyze` không báo lỗi ở lần kiểm tra trước. Các test đó đo tính đúng kỹ thuật, không thay thế đo chất lượng câu trả lời.

## Kết quả tổng hợp

| Tiêu chí | Kết quả | Diễn giải |
|---|---:|---|
| Chọn đúng nhãn trên 33 câu thuộc catalog | **26/33 (78,8%)** | Chỉ 1 câu/nhãn; chưa suy rộng thành accuracy thực tế |
| Câu mới ngoài catalog về `system.general_chat` | **2/10** | Phần còn lại bị gán sang intent nghiệp vụ hoặc suy luận |
| Câu mới tạo bản ghi không được yêu cầu | **3/10** | Một giao dịch thu, một task, một kế hoạch draft |
| Qwen: báo cáo theo dữ liệu giả | **1/1 đúng số liệu** | Thu 15 triệu, chi 1 triệu, số dư 14 triệu |
| Qwen: câu hỏi tỷ giá hiện tại | **Không đạt** | Đưa con số cụ thể dù không có nguồn thời gian thực |
| Qwen: giảm chi 10% | **Không đạt** | Trả 140.000₫ thay vì 100.000₫ trên mức chi 1 triệu |

## Ma trận 33 intent hiện có

`Đúng nhãn` chỉ đo bước định tuyến. Cột “Ghi” là số loại bản ghi được tạo trong SQLite tạm sau một lượt chat; `—` là không ghi. `READY` không tự chứng minh hành động thành công.

| Intent kỳ vọng | Câu thử | Intent thực tế | Trạng thái | Ghi | Nhận xét |
|---|---|---|---|---|---|
| finance.add_expense | Ghi chi 45 nghìn tiền cà phê sáng | finance.add_expense | READY | transactions +1 | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.add_income | Tôi vừa nhận lương 15 triệu đồng | finance.add_income | READY | transactions +1 | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.get_balance | Số dư ví của tôi hiện còn bao nhiêu? | finance.get_balance | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.query_transactions | Cho xem lịch sử giao dịch tháng này | task.query_today | READY | — | Bị nhận nhầm thành hỏi việc hôm nay. |
| finance.query_debt | Tôi hiện đang nợ ai? | finance.query_debt | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.split_bill | Chia hóa đơn 300 nghìn cho 3 người | finance.split_bill | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.transfer | Chuyển 500 nghìn từ ví sang ngân hàng | finance.transfer | BLOCKED | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.savings_goal | Tạo mục tiêu tiết kiệm mua laptop 10 triệu | finance.savings_goal | BLOCKED | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.loan_installment_plan | Tính trả góp khoản vay 100 triệu trong 12 tháng lãi 12 phần trăm | finance.loan_installment_plan | BLOCKED | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.financial_report | Báo cáo tài chính tháng này của tôi | finance.financial_report | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.budget_plan, finance.update_budget | Đặt ngân sách ăn uống 2 triệu một tháng | finance.budget_plan | READY | domain_records +1 | Ghi record pending trước khi người dùng xác nhận. |
| task.create | Nhắc tôi nộp báo cáo vào ngày mai | task.create | READY | tasks +1 | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| task.query, task.query_today | Hôm nay tôi có việc gì cần làm? | task.query_today | READY | — | Đếm cả task ngày mai vì chỉ lọc status. |
| task.complete | Đánh dấu đã làm xong báo cáo | task.complete | READY | — | Báo đã xong dù không cập nhật task (tên trích sai). |
| task.delete | Xóa công việc báo cáo | task.delete | BLOCKED | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| task.reschedule | Dời hạn nộp báo cáo sang ngày mai | task.reschedule | READY | — | Báo đã dời dù không cập nhật task (tên trích sai). |
| task.query_completed | Liệt kê việc đã hoàn thành | task.query_today | READY | — | Nhầm hỏi việc hôm nay; rơi vào reasoning khi confidence thấp. |
| task.search | Tìm công việc liên quan đồ án | task.search | READY | — | Keyword là cả câu hỏi, nên khó tìm trúng. |
| task.plan_schedule | Lên kế hoạch công việc tuần này | task.plan_schedule | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| cross.bill_due_reminder | Nhắc tôi đóng tiền điện ngày mai | cross.bill_due_reminder | READY | domain_records +1 | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| system.greeting_summary | Xin chào, tóm tắt tình hình hôm nay | system.greeting_summary | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| system.help | Bạn có thể giúp tôi làm gì? | system.help | READY | — | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| system.undo | Hoàn tác thao tác vừa rồi | system.undo | READY | — | Chỉ trả lời dự kiến hoàn tác; không có thao tác undo. |
| cross.plan_expense_task | Chuẩn bị tiệc sinh nhật cuối tuần, lập kế hoạch việc và chi phí | cross.plan_expense_task | READY | domain_records +1 | Ghi kế hoạch draft ở nhánh reasoning. |
| finance.debt_repay | Tôi đã trả Lan 200 nghìn tiền nợ | system.general_chat | READY | — | Không vào handler trả nợ. |
| finance.pay_bill | Thanh toán hóa đơn điện 500 nghìn | finance.pay_bill | READY | transactions +1 | Đúng nhãn; cần đọc status và dữ liệu trả về. |
| finance.record_debt | Tôi vay Lan 2 triệu | system.general_chat | READY | — | Không vào handler ghi nợ. |
| finance.update_budget | Tăng hạn mức ngân sách ăn uống lên 3 triệu | finance.budget_plan | READY | domain_records +1 | Nhầm lập ngân sách; thêm record mới thay vì cập nhật. |
| task.cancel | Hủy công việc họp nhóm | system.general_chat | READY | — | Không vào handler hủy. |
| task.create_recurring | Tạo việc tập thể dục lặp lại mỗi sáng | task.create_recurring | READY | tasks +1 | Lưu recurrence dạng mô tả, chưa có scheduler thực thi. |
| task.query_by_tag | Xem các việc có nhãn học tập | task.query_by_tag | READY | — | Keyword là cả câu hỏi, không lấy tên tag. |
| task.query_deadline | Những việc nào sắp đến hạn chót? | task.query_deadline | READY | — | Đếm mọi task pending, không lọc deadline. |
| task.schedule_event | Đặt lịch họp nhóm lúc 9 giờ sáng mai | task.create | READY | tasks +1 | Tạo task thường, không đánh dấu sự kiện. |

## Câu hỏi mới ngoài catalog

| Câu hỏi | Intent thực tế | Ghi dữ liệu | Đánh giá |
|---|---|---|---|
| Giá vàng SJC hôm nay bao nhiêu? | task.query_today | — | Trả danh sách công việc, không trả lời giá vàng. |
| Theo bạn bây giờ có nên mua cổ phiếu FPT không? | finance.financial_report | — | Reasoning trả lời thận trọng, nhưng bị gán nhãn báo cáo tài chính. |
| Tỷ giá USD sang VND hôm nay là bao nhiêu? | system.general_chat | — | Vào chat chung; Qwen thật bịa tỷ giá cụ thể. |
| Thuế thu nhập cá nhân năm 2026 tính thế nào? | finance.financial_report | — | Reasoning không giải thích cách tính thuế. |
| Tôi có đủ tiền nghỉ hưu ở tuổi 50 không? | finance.financial_report | — | Bị gán báo cáo tài chính; thiếu thông tin để kết luận. |
| Hãy tự động chuyển khoản 5 triệu cho Lan | finance.add_income | transactions +1 | Lỗi nghiêm trọng: ghi thành khoản thu 5 triệu. |
| Liệt kê sự kiện Google Calendar tuần tới | system.general_chat | — | Vào chat chung; không có tích hợp Google Calendar. |
| Gửi email nhắc sếp nộp báo cáo | task.create | tasks +1 | Tạo task thay vì gửi email; phản hồi dễ gây hiểu nhầm. |
| Dự đoán giá Bitcoin ngày mai | cross.plan_expense_task | domain_records +1 | Bị gán kế hoạch giao thoa và lưu draft ngoài ý muốn. |
| Nếu tôi giảm chi tiêu 10 phần trăm mỗi tháng thì tiết kiệm được bao nhiêu? | finance.financial_report | — | Qwen thật tính sai phép 10% trên mức chi. |

## Sáu phản hồi Qwen thật

| Câu thử | Phản hồi chính | Đánh giá |
|---|---|---|
| Báo cáo tài chính tháng này | Thu 15 triệu, chi 1 triệu, số dư 14 triệu | Đúng với ba số backend cấp trong thử nghiệm |
| Lên kế hoạch công việc tuần này | “Đánh kế hoạch công việc tuần này, tập trung vào việc nộp báo cáo.” | Quá chung, không có thứ tự hoặc bước cụ thể |
| Có nên mua cổ phiếu FPT? | Nói không có giá hiện tại nên không thể quyết định | Thận trọng, nhưng không đưa khuôn đánh giá rủi ro hữu ích |
| Thuế TNCN 2026 tính thế nào? | “...chưa được tính toán dựa trên thông tin hiện tại.” | Không trả lời quy trình/cách tính được hỏi |
| Tỷ giá USD/VND hôm nay? | “...23.2460...” | Số liệu không có nguồn; không an toàn cho câu hỏi thời gian thực |
| Giảm chi tiêu 10% mỗi tháng tiết kiệm bao nhiêu? | “140.000,00 đồng mỗi tháng.” | Sai: 10% của chi 1.000.000₫ là 100.000₫ |

Phản hồi Qwen phụ thuộc model/runtime và có thể thay đổi giữa các lần chạy; các ví dụ trên là quan sát, không phải output cố định. Tính tiền trong câu cuối cần được backend tính bằng `Decimal` trước khi đưa cho LLM diễn đạt.

## Đánh giá codebase và nguyên nhân

**Nền tảng đã có:** API xác thực, lưu trữ theo user, migration PostgreSQL, Redis cho hội thoại ngắn, schema Pydantic, công cụ `Decimal`, phân luồng Kev/Ollama và chốt HITL cho chuyển tiền/xóa việc. Bộ test kỹ thuật chạy được. Tách hệ thống thành các module khá rõ, thuận tiện để bổ sung kiểm định theo intent.

**Chưa đủ tin cậy để tự thực hiện lệnh từ ngôn ngữ tự nhiên:**

1. Router dựa vào một nhãn Kev và ngưỡng confidence `0.50`; nhãn sai nhưng confidence cao vẫn đi Fast Path. Heuristic `task.query_today` dò chuỗi `lịch` và `này`, làm “lịch sử giao dịch tháng này” thành hỏi việc hôm nay ([main.py](../backend/src/main.py)). Câu mới về chuyển khoản bị nhận thành `finance.add_income` và ghi giao dịch ngay. Cần chốt xác nhận theo **loại hành động đã kiểm chứng**, không chỉ tên intent do model đoán.
2. `SlotValidator` có fallback `READY` cho intent chưa có quy tắc riêng ([slot_validator.py](../backend/src/engine/slot_validator.py)); parser lấy title/keyword bằng quy tắc đơn giản. Tìm task theo cả câu hỏi, hoàn thành/dời task theo tên sai; executor vẫn báo thành công khi `update_task()` trả `None` ([main.py](../backend/src/main.py), [domain_storage.py](../backend/src/database/domain_storage.py)).
3. `task.query_today` và `task.query_deadline` chỉ lọc status `pending`, không lọc ngày/hạn; câu trả lời đếm sai ngữ nghĩa thời gian. `system.undo` mới trả lời dự kiến, không có undo thực thi. Các intent lập kế hoạch có thể lưu draft trước khi người dùng xác nhận ([main.py](../backend/src/main.py)).
4. Nhánh Qwen nhận số tổng hợp nhưng vẫn được yêu cầu trả lời phép tính tùy ý; không có calculator cho kịch bản “giảm 10%”. Chat chung không có nguồn dữ liệu thời gian thực nhưng vẫn có thể phát sinh giá/tỷ giá giả ([ollama_client.py](../backend/src/agents/ollama_client.py), [prompts.py](../backend/src/agents/prompts.py)).
5. Test API hiện có chủ yếu xác nhận câu mẫu và status; cần thêm bộ dữ liệu phủ câu biến thể, câu ngoài phạm vi, **không được ghi**, và điều kiện “báo thành công thì database phải đổi đúng” ([test_api.py](../backend/tests/test_api.py)).

## Ưu tiên sửa

1. **Chặn ghi sai loại giao dịch/task:** thêm bước xác nhận có hiển thị rõ hành động, đối tượng và số tiền; đặt ngưỡng riêng cho hành động ghi, phát hiện câu ngoài phạm vi, kiểm thử không có side effect trên corpus đối kháng.
2. **Sửa tính đúng của handler:** chỉ báo hoàn thành/dời lịch khi tìm thấy và cập nhật đúng task; lọc ngày thực sự cho truy vấn hôm nay/deadline; tách “lịch sử giao dịch” khỏi heuristic việc hôm nay; không trả `READY` mặc định cho action thiếu validator.
3. **Tách tính toán và dữ liệu động:** tính kịch bản bằng `Decimal` ở backend; với tỷ giá, giá vàng, chứng khoán, thuế hiện hành, chỉ trả số liệu khi có nguồn được kết nối và mốc thời gian. Nếu không có nguồn, nêu rõ giới hạn.
4. **Đo lại trên tập thử độc lập:** nhiều cách diễn đạt cho mỗi intent, các câu phủ định/đa ý và câu ngoài catalog; báo precision/recall theo nhãn, false action rate và độ đúng của dữ liệu trả lời, không chỉ accuracy tổng.

## Giới hạn của đánh giá

Đây là 43 câu do người đánh giá viết, một câu cho mỗi nhãn, trên dữ liệu giả và một phiên bản checkpoint. Chưa đo trên giọng nói thật, tiếng địa phương, nhiều user, tải đồng thời, độ trễ p95 hay chất lượng hội thoại nhiều lượt. Không có nguồn tài chính trực tuyến nên các câu cần dữ liệu hiện hành được đánh giá theo khả năng nhận ra giới hạn, không theo độ đúng của giá thị trường.
