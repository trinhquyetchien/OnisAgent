# Huấn luyện Kev: mở rộng intent tài chính và công việc

## Phạm vi

Phiên bản này mở rộng bộ phân loại từ **33 lên 59 intent**: thêm 14 intent tài chính, 11 intent công việc và `system.general_chat`. Các intent mới là truy vấn chỉ đọc hoặc trả lời về giới hạn tính năng. Không intent mới nào ghi giao dịch, tạo việc, gửi email hay sửa lịch bên ngoài.

| Tài chính | Công việc | Hệ thống |
|---|---|---|
| `finance.query_income`, `finance.query_expense`, `finance.query_category_total`, `finance.query_budget`, `finance.query_savings_progress`, `finance.compare_periods`, `finance.top_expenses` | `task.query_overdue`, `task.query_upcoming`, `task.query_priority`, `task.query_recurring`, `task.query_project`, `task.summary` | `system.general_chat` |
| `finance.query_recurring_bills`, `finance.affordability_check`, `finance.savings_projection`, `finance.tax_question`, `finance.market_price`, `finance.exchange_rate`, `finance.investment_question` | `task.prioritize`, `task.estimate_workload`, `task.find_free_time`, `task.external_calendar`, `task.external_email` | |

Mã xử lý nằm tại `backend/src/engine/expanded_intents.py`. Các câu hỏi cần giá thị trường, tỷ giá, quy định thuế cập nhật, khuyến nghị đầu tư hoặc lịch/email ngoài ứng dụng được trả lời bằng giới hạn cụ thể vì hệ thống chưa có nguồn dữ liệu hay kết nối tương ứng. `system.general_chat` đi qua Ollama khi khả dụng. Các truy vấn thu/chi, công việc và bản ghi đã lưu dùng PostgreSQL. Bộ tách slot hiện chỉ hỗ trợ một phần câu hỏi như danh mục, dự án và khoảng thời gian; một số truy vấn sẽ hỏi thêm thông tin hoặc trả kết quả rộng hơn mong muốn.

## Dữ liệu và quy trình

`backend/scripts/data_prep/build_intent_expansion.py` sao chép ba split cũ vào `backend/data/expanded/` rồi thêm tám câu gốc viết tay cho mỗi nhãn mới. Sáu câu đầu vào train, câu thứ bảy vào validation và câu thứ tám vào test. Mỗi câu có bốn biến thể tiền tố; mọi biến thể cùng một câu gốc được giữ trong cùng split. Không có câu trùng chính xác giữa ba split. Dữ liệu cũ không bị sửa. `backend/scripts/data_prep/augment_intents_local.py` dùng Qwen2.5:3b cục bộ sinh thêm 421 câu **chỉ cho train**, dựa trên sáu câu train của mỗi nhãn; các câu này có trường `source` để phân biệt dữ liệu tổng hợp. Dữ liệu tổng hợp có thể chứa câu mơ hồ hoặc sai nhãn và chưa được duyệt thủ công toàn bộ.

| Tập | Tổng số câu | Câu intent mới viết tay | Ghi chú |
|---|---:|---:|---|
| Train gốc mở rộng | 2.860 | 624 | 2.236 câu cũ + 24 câu mỗi nhãn mới |
| Train tổng hợp | 421 | 421 | Chỉ dùng khi huấn luyện |
| Validation | 386 | 104 | Dùng chọn mô hình |
| Test | 386 | 104 | Một câu gốc chưa thấy cho mỗi intent mới, nhân bốn tiền tố |
| Benchmark cũ bên ngoài | 185 | 0 | Đo khả năng giữ các intent cũ |

Mô hình là TF-IDF từ/cụm từ và ký tự, sau đó LinearSVC hiệu chỉnh xác suất bằng 3-fold CV. Lệnh huấn luyện: `KEV_RUN=v5 KEV_USE_SYNTHETIC=1 python scripts/training/train_kev_expanded.py` (chạy trong môi trường backend có đủ thư viện). Checkpoint 59 intent hiện được lưu để đối chiếu tại `backend/models/checkpoints/kev/kev_intent_model_v59.joblib`; checkpoint chạy thật đã lên 100 intent. Số đo máy đọc được nằm trong `backend/models/reports/kev_expanded_metrics_v5.json`.

## Kết quả

| Tập | Accuracy | Macro F1 | Accuracy 33 intent cũ | Accuracy 26 intent mới |
|---|---:|---:|---:|---:|
| Validation, 386 câu | 88,60% | 81,13% | 96,10% | 68,27% |
| Test, 386 câu | **82,12%** (317/386) | 70,28% | 96,81% (273/282) | **42,31%** (44/104) |
| Benchmark cũ, 185 câu | 82,16% (152/185) | 68,89% | 82,16% | Không có mẫu |

Mục tiêu **trên 80% accuracy tổng thể** đạt được trên test. Mục tiêu này **chưa đạt cho nhóm intent mới**. Các cặp dễ nhầm gồm `finance.query_income`/`finance.query_expense`, `finance.query_budget`/`finance.budget_plan`, `task.query_overdue`/`task.query_deadline` và `finance.query_recurring_bills`/`task.query_recurring`. Cả bốn biến thể của cùng câu test có thể cùng sai, nên 104 mẫu intent mới thực chất chỉ đại diện cho 26 câu gốc độc lập. Kết quả tổng thể chịu ảnh hưởng lớn từ 282 mẫu intent cũ. Các lần thử trước đó đã xem điểm test trong quá trình chọn bản cuối, nên điểm 82,12% cũng nên được xem là **ước lượng phát triển**, chưa phải xác nhận độc lập trên tập test chưa từng xem.

Độ chính xác phân loại không đo độ đúng của slot, độ đầy đủ câu trả lời, chất lượng lời giải Ollama, dữ liệu thực tế hoặc an toàn của các intent ghi dữ liệu cũ. Các giới hạn này cần được đánh giá riêng trước khi coi 59 intent là hoàn thiện ở mức sản phẩm.

## Cách tái lập và bước tiếp theo

1. Chạy `python scripts/data_prep/build_intent_expansion.py` trong thư mục `backend/` để tái tạo ba split từ dữ liệu cũ và câu gốc. Tệp `llm_augmented_train.jsonl` đã được lưu để tái lập lần train mà không cần gọi Ollama.
2. Chạy `KEV_RUN=review KEV_USE_SYNTHETIC=1 python scripts/training/train_kev_expanded.py`. Script tạo checkpoint ứng viên và JSON số đo; nó không tự thay checkpoint đang chạy.
3. Chạy `python -m pytest tests -q` để kiểm tra handler và API. Bài test `test_expanded_intents.py` xác nhận dữ liệu split tách biệt và mọi intent mới trả lời mà không gọi phương thức ghi.

Để nâng chất lượng intent mới, cần thu thập nhiều câu thật với cách nói đa dạng, gắn nhãn độc lập, làm rõ ranh giới giữa các nhãn gần nhau, giữ một tập thử mới hoàn toàn chưa xem và đo thêm chất lượng câu trả lời đầu cuối. Không nên diễn giải 82,12% thành mức tin cậy cho từng intent tài chính hoặc công việc.
