# Luồng chat hiện tại của OnisAgent

> Sơ đồ này phản ánh code hiện tại. Lưu ý: Kev chỉ phân loại intent; nó chưa trích slot. Vì vậy cả nhánh Kev confidence cao và thấp hiện đều gọi Ollama để trích slot.

```mermaid
flowchart TD
    A[Người dùng gửi text hoặc transcript giọng nói] --> B[POST /api/v1/chat]
    B --> C[Lấy user, lịch sử hội thoại]
    C --> D[Kev: predict intent và confidence]
    D --> E{Confidence >= 75%?}
    E -- Có --> F[Giữ intent Kev<br/>route KEV_INTENT_PATH]
    E -- Không --> G[Ollama chọn intent từ catalog<br/>route LLM_INTENT_PATH]
    F --> H[Ollama trích slot]
    G --> H
    H --> I[Gộp slot client gửi nếu có]
    I --> J[SlotValidator kiểm tra slot bắt buộc]
    J --> K{Thiếu hoặc sai dữ liệu?}
    K -- Có --> L[Trả mẫu hỏi bổ sung / báo lỗi]
    K -- Không --> M{Intent cần suy luận?}
    M -- general_chat, plan_schedule,<br/>financial_report --> N[Ollama tạo câu trả lời]
    M -- Intent khác --> O[Handler nghiệp vụ thực thi]
    O --> P{Cần xác nhận?}
    P -- Có --> Q[Trả trạng thái chờ xác nhận]
    P -- Không --> R[Trả kết quả, data, quick replies]
    N --> S[Trả câu trả lời]
    L --> T[Hiển thị phản hồi trong app]
    Q --> T
    R --> T
    S --> T
```

## Kev confidence từ 75% trở lên

1. Kev chọn intent; backend dùng intent đó trực tiếp.
2. Ollama vẫn được gọi để trích slot như số tiền, người, danh mục, ngày.
3. `SlotValidator` kiểm tra trường bắt buộc. Thiếu thông tin thì backend hỏi lại.
4. Handler chạy chức năng. Phần lớn intent trả lời từ logic backend; các intent hội thoại/phân tích đặc biệt gọi Ollama viết câu.

Do đó hiện tại nhánh Kev cao **không phải chỉ lấy một mẫu trả lời rồi gắn slot**: câu trả lời được tạo sau khi handler chạy để phản ánh kết quả thật. Mẫu trả lời tĩnh chỉ dùng ở một số chỗ.

## Kev confidence dưới 75%

1. Kev vẫn đưa ra dự đoán ban đầu, nhưng Ollama chọn intent thay thế từ danh sách intent được phép.
2. Ollama trích slot.
3. Backend kiểm tra slot, gọi handler và trả kết quả theo cùng cơ chế bên trên.

## RAG nằm ở đâu?

RAG dùng TF-IDF để lấy các ví dụ intent gần câu hỏi và một phần catalog. Luồng chat chính ở `/api/v1/chat` không gọi retriever ở mọi lượt. RAG được gọi trong nhánh agent công cụ `_run_rag_agent`, nơi kết quả truy xuất được đưa vào ngữ cảnh cho Ollama. RAG không phải model trích slot độc lập và không tự thực thi thao tác.

## Ai tạo phản hồi?

- **Backend handler:** phản hồi kết quả thật từ dữ liệu/logic xử lý; đây là nhánh thông thường.
- **Mẫu trong `response_templates.py`:** một số phản hồi như tạo/hoàn thành task, chia hóa đơn, trợ giúp.
- **Ollama:** chọn intent khi Kev dưới ngưỡng; trích slot hiện tại ở cả hai nhánh; soạn câu trả lời cho một số intent suy luận; hoặc chạy vòng gọi công cụ ở nhánh RAG agent.
- **Kev:** chỉ dự đoán intent và confidence, không viết câu trả lời, không trích slot.

## Prompt được gửi tới Ollama

| Tác vụ | Prompt/vị trí |
|---|---|
| Chọn intent khi confidence Kev thấp | Prompt xây dựng trong `OllamaClient.select_intent()` tại `backend/src/agents/ollama_client.py`; có danh sách intent hợp lệ và mô tả phân biệt intent tài chính. |
| Trích slot sau khi intent đã chốt | Prompt xây dựng trong `OllamaClient.extract_intent_slots()` cùng file; chứa intent, câu người dùng, thời điểm hiện tại, lịch sử gần đây và các trường slot được phép. |
| Soạn phản hồi suy luận | `RESPONSE_GENERATOR_PROMPT` trong `backend/src/agents/prompts.py`, cộng prompt người dùng/context. |
| Chọn tool và trả lời trong agent RAG | `RAG_AGENT_PROMPT` trong `backend/src/agents/prompts.py`, cộng câu người dùng, lịch sử, slots rõ ràng, thời gian và ví dụ được truy xuất. |
| Lập kế hoạch ngân sách | Prompt riêng tạo trong handler `finance.budget_plan` tại `backend/src/main.py`, cộng context số dư và chi tiêu đã ghi. |
| Trích entity tài chính/công việc | `FINANCE_EXTRACTOR_PROMPT` và `TASK_EXTRACTOR_PROMPT` trong `backend/src/agents/prompts.py`; đây là phương thức trích entity riêng, không phải đường trích slot chính của `/api/v1/chat`. |

## Luồng mục tiêu đã thống nhất

Khi Kev đạt từ 75%, mục tiêu là dùng cơ chế trích slot của Kev, kiểm tra dữ liệu, chạy handler và tạo phản hồi từ mẫu/backend; không gọi Ollama chỉ để soạn câu. Model Kev hiện tại chưa có đầu ra slot nên cần huấn luyện/thêm extractor trước khi có thể bỏ Ollama ở bước trích slot. Khi confidence thấp, mới chuyển Ollama chọn intent và trích slot.
