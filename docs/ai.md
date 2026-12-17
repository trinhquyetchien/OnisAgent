# Kev, RAG và đánh giá AI

## Cấu hình chạy

API ưu tiên `backend/models/checkpoints/kev/kev_intent_model_query_delete_111_aug3.joblib` (111 nhãn); nếu không có tệp, API dùng `kev_intent_model.joblib` (100 nhãn). `KEV_MODEL_PATH` chọn checkpoint cụ thể. Dockerfile đưa bản 111 nhãn vào image. [Danh mục intent](backend/intent-catalog-current.md) phải khớp với checkpoint được phát hành. Nếu thiếu checkpoint, `/api/v1/intent/classify` và `/api/v1/chat` trả 503.

Kev phân loại trước, sau đó quy tắc trong `backend/src/models/kev/intent_rules_100.py` có thể điều chỉnh nhãn. Parser và validator làm rõ slot; handler xác định truy vấn/ghi dữ liệu hoặc tính toán bằng `Decimal`. Câu có confidence thấp có thể vào RAG với ví dụ ở **train** và bảng intent hiện tại; nhánh suy luận dùng Ollama cục bộ (`OLLAMA_MODEL=qwen2.5:3b`). Tên intent không bảo đảm hành động thành công: client cần kiểm tra `status`, `requires_hitl` và kết quả API. Dữ liệu giá, tỷ giá, thuế, email và lịch bên ngoài chưa được kết nối.

## Dữ liệu và tái lập

- `backend/data/splits/`: mốc 33 nhãn; `backend/data/expanded/`: mốc 59; `backend/data/intent_100/`: bộ 111 nhãn hiện tại. Các biến thể của một câu gốc được giữ trong cùng split để tránh trùng chính xác giữa train, validation và test. Câu tổng hợp chỉ thuộc train; chất lượng nhãn của chúng chưa được kiểm duyệt toàn bộ.
- `backend/scripts/data_prep/build_intent_100.py` tái tạo split. Bản `aug3` dùng `train_kev_expanded.py` với `KEV_DATASET=intent_100`, `KEV_NEW_REPEAT=3`, `KEV_USE_SYNTHETIC=1`; `train_kev_gpu.py` tạo một ứng viên GPU riêng, không phải checkpoint đang ưu tiên. Chạy từ `backend/` với dependency trong `requirements.txt`:

  ```bash
  PYTHONPATH=. python scripts/data_prep/build_intent_100.py
  KEV_DATASET=intent_100 KEV_RUN=review_111_aug3 KEV_NEW_REPEAT=3 KEV_USE_SYNTHETIC=1 PYTHONPATH=. python scripts/training/train_kev_expanded.py
  ```

  Tên run `review_111_aug3` tạo file ứng viên mới để so số đo, không ghi đè checkpoint đang chạy.
- `backend/models/reports/` lưu số đo máy đọc được. `backend/scripts/intent_qa.py` thử ba câu mỗi intent qua chat trong database cô lập và ghi báo cáo chi tiết vào `backend/models/reports/intent_qa_latest.md`.

## Số đo đã ghi nhận

| Mốc | Tập đo | Accuracy | Macro F1 | Ghi chú |
|---|---|---:|---:|---|
| 59 nhãn | Test | 82,12% | 70,28% | 26 nhãn mới: 42,31% accuracy |
| 100 nhãn, mô hình riêng | Test | 72,91% | 59,52% | 67 nhãn mở rộng: 48,51% accuracy |
| 100 nhãn, mô hình + quy tắc | Test | 83,09% | 73,67% | 457/550 câu; kết quả phát triển, không phải mô hình riêng |
| 111 nhãn `aug3`, mô hình riêng | Validation | 70,88% | 57,04% | 33 nhãn cũ: 95,39%; nhãn mới: 48,72% |
| 111 nhãn `aug3`, mô hình riêng | Test | 73,40% | 60,81% | 33 nhãn cũ: 96,10%; nhãn mới: 52,88% |
| 111 nhãn `aug3`, mô hình riêng | Benchmark cũ bên ngoài | 77,30% | 53,33% | Không đo nhãn mới trên tập này |

Số đo 111 nhãn nằm ở `backend/models/reports/kev_expanded_metrics_query_delete_111_aug3.json`; các mốc cũ có JSON riêng cùng thư mục. [Báo cáo QA baseline 100 nhãn](../backend/models/reports/history/intent_qa_baseline_100.md) ghi 295/300 câu đúng nhãn trước khi sửa năm quy tắc; ghi chú phiên làm việc sau đó báo 300/300 nhưng không còn báo cáo chi tiết tương ứng để kiểm chứng độc lập. Cả hai **không** phải QA của checkpoint 111 nhãn.

Các tập test đã được xem trong quá trình phát triển quy tắc và có nhiều biến thể từ cùng một câu gốc. Chúng chưa đo chất lượng slot, tính đúng của hành động, dữ liệu thực tế hoặc độ an toàn với câu ngoài tập huấn luyện. Đánh giá ban đầu trên 33 nhãn từng tìm thấy nhận nhầm lệnh chuyển tiền thành khoản thu và câu hỏi giá thời gian thực thiếu nguồn. Các kết quả lịch sử không nên dùng làm cam kết cho bản 111 nhãn. Cần tập câu tiếng Việt thật, gắn nhãn độc lập và kiểm tra tác dụng phụ của từng intent trước khi mở rộng tự động hóa.
