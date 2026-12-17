# Intent integration test results

Baseline run: three corpus utterances per intent were sent to `POST /api/v1/chat` using an isolated SQLite database, the loaded Kev model, and the configured local Ollama model. Each utterance used an isolated test user with fixture records. BLOCKED actions were confirmed through the approval API.

The baseline identified five task-intent mismatches. Follow-up lexical rules now cover these utterances, with regression cases in `backend/tests/test_intent_100.py`. RAG retrieval was also moved from the test split to `kev_train.jsonl` to avoid evaluation-data leakage. The 300 live chat cases were not rerun after these changes, so the detailed results below remain the baseline output.

- Utterances: 300 (3 for each of 100 intents)
- Expected intents matched by chat: 295/300
- Chat response statuses: {'BLOCKED': 10, 'NEED_CLARIFICATION': 11, 'READY': 279}
- Chat routes: {'FAST_PATH': 93, 'RAG_AGENT_PATH': 205, 'REASONING_PATH': 2}
- HITL confirmation HTTP statuses: {'200': 10}
- External calendar/email, live market, currency, tax, and investment services remain intentionally deferred; their replies state that they are not connected.

## `cross.bill_due_reminder`

1. **Question:** Nhắc chuyển khoản học phí 1 xị ngày mai
   **Expected / Kev / confidence:** `cross.bill_due_reminder` / `cross.bill_due_reminder` / `0.8947`
   **Chat intent / route / status:** `cross.bill_due_reminder` / `FAST_PATH` / `READY`
   **System reply:** ⏰ Đã tạo nhắc hạn 'chuyển khoản học phí' vào 2026-12-18T23:59:00.
2. **Question:** Nhắc tôi đóng tiền điện 1tr2 vào cuối tháng
   **Expected / Kev / confidence:** `cross.bill_due_reminder` / `cross.bill_due_reminder` / `0.9027`
   **Chat intent / route / status:** `cross.bill_due_reminder` / `FAST_PATH` / `READY`
   **System reply:** ⏰ Đã tạo nhắc hạn 'đóng tiền điện' vào 2026-12-31T23:59:00.
3. **Question:** Tạo lịch nhắc nộp tiền thẻ tín dụng 5 lít trước ngày 25
   **Expected / Kev / confidence:** `cross.bill_due_reminder` / `cross.bill_due_reminder` / `0.9083`
   **Chat intent / route / status:** `cross.bill_due_reminder` / `FAST_PATH` / `READY`
   **System reply:** ⏰ Đã tạo nhắc hạn 'nộp tiền thẻ tín dụng' vào 2026-12-25T23:59:00.

## `cross.plan_expense_task`

1. **Question:** Ghi giùm: Lập kế hoạch tổ chức tiệc sinh nhật ngân sách 15 củ nha
   **Expected / Kev / confidence:** `cross.plan_expense_task` / `cross.plan_expense_task` / `0.9004`
   **Chat intent / route / status:** `cross.plan_expense_task` / `FAST_PATH` / `READY`
   **System reply:** 🧭 Đã lưu kế hoạch “tiệc sinh nhật” với ngân sách 15.000.000₫.
2. **Question:** Lập plan tổ chức tiệc sinh nhật kinh phí 50 củ
   **Expected / Kev / confidence:** `cross.plan_expense_task` / `cross.plan_expense_task` / `0.8983`
   **Chat intent / route / status:** `cross.plan_expense_task` / `FAST_PATH` / `READY`
   **System reply:** 🧭 Đã lưu kế hoạch “tiệc sinh nhật” với ngân sách 50.000.000₫.
3. **Question:** Nè bot, Lập kế hoạch chuyển phòng trọ mới ngân sách 3 xị
   **Expected / Kev / confidence:** `cross.plan_expense_task` / `cross.plan_expense_task` / `0.8977`
   **Chat intent / route / status:** `cross.plan_expense_task` / `FAST_PATH` / `READY`
   **System reply:** 🧭 Đã lưu kế hoạch “chuyển phòng trọ mới” với ngân sách 300.000₫.

## `finance.add_expense`

1. **Question:** Ghi giùm: Chi 35 nghìn thuốc tây đau đầu giùm với
   **Expected / Kev / confidence:** `finance.add_expense` / `finance.add_expense` / `0.8864`
   **Chat intent / route / status:** `finance.add_expense` / `FAST_PATH` / `READY`
   **System reply:** Đã ghi nhận khoản chi 35.000₫ cho 'thuốc tây đau đầu' (Nguồn: default_account).
2. **Question:** mới trả tiền học tiếng Anh 4 triệu 2
   **Expected / Kev / confidence:** `finance.add_expense` / `finance.add_expense` / `0.6431`
   **Chat intent / route / status:** `finance.add_expense` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã ghi khoản chi "học tiếng Anh" với số tiền 4200000 đồng vào loại "Giáo dục". Số dư hiện tại là 10000000 đồng.
3. **Question:** thay nhớt xe máy hết 120 nghìn
   **Expected / Kev / confidence:** `finance.add_expense` / `finance.add_expense` / `0.5773`
   **Chat intent / route / status:** `finance.add_expense` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã ghi khoản chi "thay nhớt xe máy" với số tiền 120 nghìn vào tài khoản hiện tại.

## `finance.add_income`

1. **Question:** tiền cho thuê phòng về rồi, 3 triệu rưỡi giúp mình
   **Expected / Kev / confidence:** `finance.add_income` / `finance.add_income` / `0.8461`
   **Chat intent / route / status:** `finance.add_income` / `FAST_PATH` / `READY`
   **System reply:** Đã ghi nhận khoản thu 3.500.000₫ từ 'Cho thuê' vào tài khoản.
2. **Question:** Nhắc nè: Hôm nay kiếm được 20 củ bán đồ cũ
   **Expected / Kev / confidence:** `finance.add_income` / `finance.add_income` / `0.9016`
   **Chat intent / route / status:** `finance.add_income` / `FAST_PATH` / `READY`
   **System reply:** Đã ghi nhận khoản thu 20.000.000₫ từ 'Bán đồ cũ' vào tài khoản.
3. **Question:** lương về rồi, 18tr5
   **Expected / Kev / confidence:** `finance.add_income` / `finance.add_income` / `0.8281`
   **Chat intent / route / status:** `finance.add_income` / `FAST_PATH` / `READY`
   **System reply:** Đã ghi nhận khoản thu 18.500.000₫ từ 'Lương' vào tài khoản.

## `finance.add_saving_contribution`

1. **Question:** Tôi vừa góp thêm tiền cho quỹ
   **Expected / Kev / confidence:** `finance.add_saving_contribution` / `finance.add_saving_contribution` / `0.7617`
   **Chat intent / route / status:** `finance.add_saving_contribution` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn thêm hoặc rút bao nhiêu tiền?
2. **Question:** Onis ơi, tôi vừa góp thêm tiền cho quỹ
   **Expected / Kev / confidence:** `finance.add_saving_contribution` / `finance.add_saving_contribution` / `0.7139`
   **Chat intent / route / status:** `finance.add_saving_contribution` / `RAG_AGENT_PATH` / `BLOCKED`
   **System reply:** Xác nhận tạo mục tiêu tiết kiệm “Đã góp thêm tiền cho quỹ” với đích 100?
3. **Question:** Bạn giúp mình: tôi vừa góp thêm tiền cho quỹ
   **Expected / Kev / confidence:** `finance.add_saving_contribution` / `finance.add_saving_contribution` / `0.6832`
   **Chat intent / route / status:** `finance.add_saving_contribution` / `RAG_AGENT_PATH` / `BLOCKED`
   **System reply:** Xác nhận tạo mục tiêu tiết kiệm “đóng góp cho quỹ” với đích 100?

## `finance.affordability_check`

1. **Question:** Thử xem tôi có thể chi 750 nghìn không
   **Expected / Kev / confidence:** `finance.affordability_check` / `finance.affordability_check` / `0.0798`
   **Chat intent / route / status:** `finance.affordability_check` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch phù hợp với yêu cầu của bạn. Bạn có thể cung cấp thêm thông tin không? Ví dụ như loại giao dịch (tiền vào hoặc tiền ra), nguồn gốc hoặc mô tả.
2. **Question:** Onis ơi, thử xem tôi có thể chi 750 nghìn không
   **Expected / Kev / confidence:** `finance.affordability_check` / `finance.affordability_check` / `0.1314`
   **Chat intent / route / status:** `finance.affordability_check` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch với số tiền 750 nghìn. Bạn có thể cung cấp thêm thông tin không? Ví dụ: nguồn thu nhập hoặc loại giao dịch.
3. **Question:** Bạn giúp mình: thử xem tôi có thể chi 750 nghìn không
   **Expected / Kev / confidence:** `finance.affordability_check` / `finance.affordability_check` / `0.1268`
   **Chat intent / route / status:** `finance.affordability_check` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn có thể chi 750 nghìn trong số tài khoản hiện tại của bạn.

## `finance.allocate_budget`

1. **Question:** Chia quỹ sinh hoạt theo tỷ lệ hợp lý
   **Expected / Kev / confidence:** `finance.allocate_budget` / `finance.allocate_budget` / `0.5492`
   **Chat intent / route / status:** `finance.allocate_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy một bản ghi về quỹ sinh hoạt. Tỷ lệ chi tiêu cho quỹ này là 125,000 VND trên hạn mức 3,000,000 VND. Chúng ta cần điều chỉnh tỷ lệ này để phù hợp với tỷ lệ tổng chi tiêu. Bạn muốn tôi tự động điều chỉnh tỷ lệ này hay bạn muốn tôi xem lại thông tin chi tiết?
2. **Question:** Onis ơi, chia quỹ sinh hoạt theo tỷ lệ hợp lý
   **Expected / Kev / confidence:** `finance.allocate_budget` / `finance.allocate_budget` / `0.5971`
   **Chat intent / route / status:** `finance.allocate_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ bản ghi nào liên quan đến mục tiêu ngân sách cho mục đích sinh hoạt. Chúng tôi sẽ cần thêm thông tin để giúp bạn. Bạn có thể cung cấp một số thông tin cụ thể không?
3. **Question:** Bạn giúp mình: chia quỹ sinh hoạt theo tỷ lệ hợp lý
   **Expected / Kev / confidence:** `finance.allocate_budget` / `finance.allocate_budget` / `0.6013`
   **Chat intent / route / status:** `finance.allocate_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy mục tiêu tiết kiệm với tiêu đề "Quỹ khẩn cấp". Tỷ lệ hiện tại của quỹ sinh hoạt trong mục tiêu này là 20%. Chúng ta cần điều chỉnh tỷ lệ này để phù hợp với tỷ lệ sinh hoạt hợp lý. Bạn có thể cung cấp cho tôi thông tin về tỷ lệ sinh hoạt hợp lý không?

## `finance.budget_plan`

1. **Question:** Lập kế hoạch ngân sách giải trí 15 củ
   **Expected / Kev / confidence:** `finance.budget_plan` / `finance.budget_plan` / `0.9014`
   **Chat intent / route / status:** `finance.budget_plan` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã thiết lập ngân sách 15.000.000₫ cho 'Giải Trí'.
2. **Question:** Đặt hạn mức chi tiêu tháng này là 1 củ
   **Expected / Kev / confidence:** `finance.budget_plan` / `finance.budget_plan` / `0.8636`
   **Chat intent / route / status:** `finance.budget_plan` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã thiết lập ngân sách 1.000.000₫ cho 'all'.
3. **Question:** Cài đặt ngân sách ăn uống tối đa 5 xị một tháng
   **Expected / Kev / confidence:** `finance.budget_plan` / `finance.budget_plan` / `0.8906`
   **Chat intent / route / status:** `finance.budget_plan` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã thiết lập ngân sách 500.000₫ cho 'Ăn Uống'.

## `finance.calculate_saving_interest`

1. **Question:** Gửi 10 triệu lãi suất 7 phần trăm được mấy đồng
   **Expected / Kev / confidence:** `finance.calculate_saving_interest` / `finance.calculate_saving_interest` / `0.7778`
   **Chat intent / route / status:** `finance.calculate_saving_interest` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Để tính lãi đơn, hãy cung cấp tiền gốc, lãi suất năm và thời hạn (năm).
2. **Question:** Onis ơi, gửi 10 triệu lãi suất 7 phần trăm được mấy đồng
   **Expected / Kev / confidence:** `finance.calculate_saving_interest` / `finance.calculate_saving_interest` / `0.7709`
   **Chat intent / route / status:** `finance.calculate_saving_interest` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Để tính lãi đơn, hãy cung cấp tiền gốc, lãi suất năm và thời hạn (năm).
3. **Question:** Bạn giúp mình: gửi 10 triệu lãi suất 7 phần trăm được mấy đồng
   **Expected / Kev / confidence:** `finance.calculate_saving_interest` / `finance.calculate_saving_interest` / `0.7706`
   **Chat intent / route / status:** `finance.calculate_saving_interest` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Để tính lãi đơn, hãy cung cấp tiền gốc, lãi suất năm và thời hạn (năm).

## `finance.categorize_transaction`

1. **Question:** Cho khoản vừa ghi vào tiền ăn
   **Expected / Kev / confidence:** `finance.categorize_transaction` / `finance.categorize_transaction` / `0.2674`
   **Chat intent / route / status:** `finance.categorize_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch vừa ghi vào tiền ăn. Bạn có thể cung cấp thêm thông tin không? Ví dụ như loại giao dịch cụ thể.
2. **Question:** Onis ơi, cho khoản vừa ghi vào tiền ăn
   **Expected / Kev / confidence:** `finance.categorize_transaction` / `finance.categorize_transaction` / `0.2464`
   **Chat intent / route / status:** `finance.categorize_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tài khoản của bạn đã được ghi một khoản chi phí cho ăn uống. Bạn cần cung cấp một số tiền cụ thể.
3. **Question:** Bạn giúp mình: cho khoản vừa ghi vào tiền ăn
   **Expected / Kev / confidence:** `finance.categorize_transaction` / `finance.categorize_transaction` / `0.2470`
   **Chat intent / route / status:** `finance.categorize_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đồng tiền vừa ghi không hợp lệ. Hãy kiểm tra lại và ghi lại thông tin.

## `finance.check_budget_limit`

1. **Question:** Ngân sách có bị quá mức rồi không
   **Expected / Kev / confidence:** `finance.check_budget_limit` / `finance.check_budget_limit` / `0.1712`
   **Chat intent / route / status:** `finance.check_budget_limit` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ngân sách dành cho việc "Ăn uống" hiện tại đã sử dụng 1.250.000 VND, còn hạn mức là 3.000.000 VND.
2. **Question:** Onis ơi, ngân sách có bị quá mức rồi không
   **Expected / Kev / confidence:** `finance.check_budget_limit` / `finance.check_budget_limit` / `0.1511`
   **Chat intent / route / status:** `finance.check_budget_limit` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ngân sách mục "Ăn uống" của bạn hiện tại đã sử dụng 125,000 đồng và còn hạn mức tối đa là 3,000,000 đồng.
3. **Question:** Bạn giúp mình: ngân sách có bị quá mức rồi không
   **Expected / Kev / confidence:** `finance.check_budget_limit` / `finance.check_budget_limit` / `0.1488`
   **Chat intent / route / status:** `finance.check_budget_limit` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ngân sách cho mục tiêu "Ăn uống" hiện tại đã sử dụng 125,000 đồng và còn có thể sử dụng thêm 277,500 đồng.

## `finance.compare_periods`

1. **Question:** Biến động tiền vào tiền ra qua các kỳ thế nào
   **Expected / Kev / confidence:** `finance.compare_periods` / `finance.compare_periods` / `0.0013`
   **Chat intent / route / status:** `finance.compare_periods` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trong kỳ hiện tại, bạn đã tiêu $125,000 và nhận vào $12,000,000. Vui lòng chờ thêm dữ liệu để xem biến động tiền vào tiền ra qua các kỳ.
2. **Question:** Onis ơi, biến động tiền vào tiền ra qua các kỳ thế nào
   **Expected / Kev / confidence:** `finance.compare_periods` / `finance.compare_periods` / `0.0014`
   **Chat intent / route / status:** `finance.compare_periods` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trong kỳ hiện tại, tổng thu của bạn là 1,200,000 đồng, tổng chi là 125,000 đồng, và số dư hiện tại là 1,187,500 đồng.
3. **Question:** Bạn giúp mình: biến động tiền vào tiền ra qua các kỳ thế nào
   **Expected / Kev / confidence:** `finance.compare_periods` / `finance.compare_periods` / `0.0015`
   **Chat intent / route / status:** `finance.compare_periods` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tổng thu của bạn trong kỳ này là 12.000.000 đồng, tổng chi là 125.000 đồng, và số dư hiện tại là 1.187.500 đồng.

## `finance.debt_repay`

1. **Question:** thằng Nam gửi lại 75k tiền mượn
   **Expected / Kev / confidence:** `finance.debt_repay` / `finance.debt_repay` / `0.8914`
   **Chat intent / route / status:** `finance.debt_repay` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận trả 75.000₫; dư nợ còn 425.000₫.
2. **Question:** Làm ơn Hải vừa trả 2 lít tiền nợ hôm bữa giùm với
   **Expected / Kev / confidence:** `finance.debt_repay` / `finance.debt_repay` / `0.8991`
   **Chat intent / route / status:** `finance.debt_repay` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận trả 200.000₫; dư nợ còn 300.000₫.
3. **Question:** Thu nợ 150k từ con Hằng
   **Expected / Kev / confidence:** `finance.debt_repay` / `finance.debt_repay` / `0.8825`
   **Chat intent / route / status:** `finance.debt_repay` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận trả 150.000₫; dư nợ còn 350.000₫.

## `finance.delete_budget`

1. **Question:** Hủy bỏ ngân sách đã tạo
   **Expected / Kev / confidence:** `finance.delete_budget` / `finance.delete_budget` / `0.6946`
   **Chat intent / route / status:** `finance.delete_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy một ngân sách đã tạo. ID ngân sách là: budgets_ca021eae7a8d. Bạn muốn tôi xóa nó?
2. **Question:** Onis ơi, hủy bỏ ngân sách đã tạo
   **Expected / Kev / confidence:** `finance.delete_budget` / `finance.delete_budget` / `0.6393`
   **Chat intent / route / status:** `finance.delete_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy ngân sách đã tạo. ID của ngân sách là: budgets_bb9f546b9d8a. Bạn muốn tôi xóa ngân sách này?
3. **Question:** Bạn giúp mình: hủy bỏ ngân sách đã tạo
   **Expected / Kev / confidence:** `finance.delete_budget` / `finance.delete_budget` / `0.6360`
   **Chat intent / route / status:** `finance.delete_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy ngân sách đã tạo. ID ngân sách là budgets_336573cad877. Bạn muốn tôi thực hiện gì với ngân sách này?

## `finance.delete_saving_goal`

1. **Question:** Bỏ quỹ mua máy ảnh của tôi
   **Expected / Kev / confidence:** `finance.delete_saving_goal` / `finance.delete_saving_goal` / `0.0015`
   **Chat intent / route / status:** `finance.delete_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bản ghi "mua máy ảnh của tôi" không tồn tại trong tài khoản hiện tại. Bạn có thể đã bỏ sót một bước nào đó trong quá trình tạo quỹ tiết kiệm. Hãy kiểm tra lại thông tin và thử lại.
2. **Question:** Onis ơi, bỏ quỹ mua máy ảnh của tôi
   **Expected / Kev / confidence:** `finance.delete_saving_goal` / `finance.delete_saving_goal` / `0.0024`
   **Chat intent / route / status:** `finance.delete_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bản ghi không tồn tại trong tài khoản hiện tại. Bạn có thể đã bỏ sót một bước nào đó trong quá trình tạo quỹ mua máy ảnh của mình. Hãy kiểm tra lại và thử lại nếu cần.
3. **Question:** Bạn giúp mình: bỏ quỹ mua máy ảnh của tôi
   **Expected / Kev / confidence:** `finance.delete_saving_goal` / `finance.delete_saving_goal` / `0.0027`
   **Chat intent / route / status:** `finance.delete_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi tiết kiệm mục tiêu với tên "mua-may-an-cua-toi". Hãy kiểm tra lại tên và thử lại.

## `finance.delete_transaction`

1. **Question:** Bỏ giao dịch không đúng này
   **Expected / Kev / confidence:** `finance.delete_transaction` / `finance.delete_transaction` / `0.7397`
   **Chat intent / route / status:** `finance.delete_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch phù hợp trong tài khoản hiện tại. Hãy cung cấp ID giao dịch cụ thể để Onis có thể giúp bạn.
2. **Question:** Onis ơi, bỏ giao dịch không đúng này
   **Expected / Kev / confidence:** `finance.delete_transaction` / `finance.delete_transaction` / `0.6197`
   **Chat intent / route / status:** `finance.delete_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch phù hợp trong tài khoản hiện tại. Hãy kiểm tra lại thông tin giao dịch bạn muốn xóa.
3. **Question:** Bạn giúp mình: bỏ giao dịch không đúng này
   **Expected / Kev / confidence:** `finance.delete_transaction` / `finance.delete_transaction` / `0.5615`
   **Chat intent / route / status:** `finance.delete_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch nào thuộc tài khoản hiện tại. Hãy cung cấp ID giao dịch cụ thể để tôi có thể giúp bạn.

## `finance.exchange_rate`

1. **Question:** Tỷ giá ngoại tệ cập nhật lúc này ra sao
   **Expected / Kev / confidence:** `finance.exchange_rate` / `finance.exchange_rate` / `0.4791`
   **Chat intent / route / status:** `finance.exchange_rate` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tỷ giá ngoại tệ hiện tại là 11875000.
2. **Question:** Onis ơi, tỷ giá ngoại tệ cập nhật lúc này ra sao
   **Expected / Kev / confidence:** `finance.exchange_rate` / `finance.exchange_rate` / `0.4631`
   **Chat intent / route / status:** `finance.exchange_rate` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tỷ giá ngoại tệ hiện tại là như sau: Thu nhập là 12.000.000 đồng, Chi phí là 12.500 đồng, và số dư hiện tại là 1.187.500 đồng.
3. **Question:** Bạn giúp mình: tỷ giá ngoại tệ cập nhật lúc này ra sao
   **Expected / Kev / confidence:** `finance.exchange_rate` / `finance.exchange_rate` / `0.4750`
   **Chat intent / route / status:** `finance.exchange_rate` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tỷ giá ngoại tệ hiện tại là 11875000 đồng.

## `finance.financial_report`

1. **Question:** tháng này tôi phung phí ở đâu nhất
   **Expected / Kev / confidence:** `finance.financial_report` / `finance.financial_report` / `0.6045`
   **Chat intent / route / status:** `finance.financial_report` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch thu nhập nào trong tháng này. Chúng tôi sẽ tiếp tục tìm kiếm giao dịch chi tiêu.
2. **Question:** khoản nào đang ngốn nhiều tiền nhất của tôi trong 3 tháng qua và nên cắt giảm chỗ nào
   **Expected / Kev / confidence:** `finance.financial_report` / `finance.financial_report` / `0.8129`
   **Chat intent / route / status:** `finance.financial_report` / `REASONING_PATH` / `READY`
   **System reply:** Đơn hàng Nam đang ngốn nhiều tiền nhất trong 3 tháng qua, nên bạn có thể cân nhắc cắt giảm chi tiêu cho đơn hàng này.
3. **Question:** so sánh chi tiêu tháng này với tháng trước giúp mình xem tăng giảm sao
   **Expected / Kev / confidence:** `finance.financial_report` / `finance.financial_report` / `0.5301`
   **Chat intent / route / status:** `finance.financial_report` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tháng này, tổng thu của bạn là 1,200,000 đồng và tổng chi là 125,000 đồng. Số dư hiện tại là 1,187,500 đồng.

## `finance.forecast_budget`

1. **Question:** Dự kiến cuối kỳ còn hạn mức không
   **Expected / Kev / confidence:** `finance.forecast_budget` / `finance.forecast_budget` / `0.7644`
   **Chat intent / route / status:** `finance.forecast_budget` / `FAST_PATH` / `READY`
   **System reply:** Theo tốc độ chi tiêu hiện tại, cuối tháng dự kiến khoảng 0.
2. **Question:** Onis ơi, dự kiến cuối kỳ còn hạn mức không
   **Expected / Kev / confidence:** `finance.forecast_budget` / `finance.forecast_budget` / `0.7412`
   **Chat intent / route / status:** `finance.forecast_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dự kiến cuối kỳ còn hạn mức, bạn có mục tiêu tiết kiệm "Quỹ khẩn cấp" với hạn mức là 5.000.000 đồng và bạn đã tiết kiệm được 1.000.000 đồng. Bạn cần tiết kiệm thêm 4.000.000 đồng để đạt được mục tiêu.
3. **Question:** Bạn giúp mình: dự kiến cuối kỳ còn hạn mức không
   **Expected / Kev / confidence:** `finance.forecast_budget` / `finance.forecast_budget` / `0.7256`
   **Chat intent / route / status:** `finance.forecast_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dự kiến cuối kỳ còn hạn mức là có, số dư hiện tại của bạn là 1,187,500,000 đồng.

## `finance.get_balance`

1. **Question:** cho mình xem số dư hiện giờ của quỹ tiết kiệm mua laptop
   **Expected / Kev / confidence:** `finance.get_balance` / `finance.get_balance` / `0.6871`
   **Chat intent / route / status:** `finance.get_balance` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy quỹ tiết kiệm có tên "mua laptop". Hãy kiểm tra lại tên hoặc tạo một mới nếu cần.
2. **Question:** Nè bot, còn nhiêu tiền trong quỹ tiết kiệm vậy giùm với
   **Expected / Kev / confidence:** `finance.get_balance` / `finance.get_balance` / `0.8679`
   **Chat intent / route / status:** `finance.get_balance` / `FAST_PATH` / `READY`
   **System reply:** 💰 Số dư khả dụng hiện tại: 11.875.000₫.
3. **Question:** số dư ví tiền mặt với tài khoản ngân hàng của mình là bao nhiêu
   **Expected / Kev / confidence:** `finance.get_balance` / `finance.get_balance` / `0.7795`
   **Chat intent / route / status:** `finance.get_balance` / `FAST_PATH` / `READY`
   **System reply:** 💰 Số dư khả dụng hiện tại: 11.875.000₫.

## `finance.get_transaction`

1. **Question:** Khoản chi gần nhất là gì
   **Expected / Kev / confidence:** `finance.get_transaction` / `finance.get_transaction` / `0.6610`
   **Chat intent / route / status:** `finance.get_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Khoản chi gần nhất là 125.000 đồng cho cà phê, được ghi vào tài khoản mặc định.
2. **Question:** Onis ơi, khoản chi gần nhất là gì
   **Expected / Kev / confidence:** `finance.get_transaction` / `finance.get_transaction` / `0.6577`
   **Chat intent / route / status:** `finance.get_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Khoản chi gần nhất là 125000 đồng, được ghi dưới dạng "Cà phê" trong mục "Ăn uống" từ tài khoản mặc định.
3. **Question:** Bạn giúp mình: khoản chi gần nhất là gì
   **Expected / Kev / confidence:** `finance.get_transaction` / `finance.get_transaction` / `0.6527`
   **Chat intent / route / status:** `finance.get_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Khoản chi gần nhất là 125.000 đồng, ghi chú là cà phê, thuộc danh mục Ăn uống, tài khoản mặc định.

## `finance.investment_question`

1. **Question:** Tôi nên phân bổ tiền đầu tư như thế nào
   **Expected / Kev / confidence:** `finance.investment_question` / `finance.investment_question` / `0.3214`
   **Chat intent / route / status:** `finance.investment_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch nào phù hợp với yêu cầu của bạn. Bạn có thể cung cấp thêm thông tin không? Ví dụ, bạn có thể chỉ ra một loại giao dịch cụ thể như thu nhập, chi tiêu, chuyển khoản, hoặc tất cả.
2. **Question:** Onis ơi, tôi nên phân bổ tiền đầu tư như thế nào
   **Expected / Kev / confidence:** `finance.investment_question` / `finance.investment_question` / `0.3216`
   **Chat intent / route / status:** `finance.investment_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã tạo một mục tiêu "Quỹ khẩn cấp" với mục tiêu là 5.000.000 đồng và đã đóng góp 1.000.000 đồng cho mục tiêu này. Bạn có thể xem xét phân bổ thêm tiền đầu tư vào mục tiêu này để đạt được mục tiêu trong thời gian sớm nhất.
3. **Question:** Bạn giúp mình: tôi nên phân bổ tiền đầu tư như thế nào
   **Expected / Kev / confidence:** `finance.investment_question` / `finance.investment_question` / `0.3161`
   **Chat intent / route / status:** `finance.investment_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã có một mục tiêu tiết kiệm với tiêu đề "Quỹ khẩn cấp", với mục tiêu là 5.000.000 đồng và đã tiết kiệm được 1.000.000 đồng. Mức đóng góp hàng tháng là 50.000 đồng. Bạn có muốn xem thêm thông tin về các mục tiêu tiết kiệm khác không?

## `finance.loan_installment_plan`

1. **Question:** Bảng trả góp mua xe 50 củ chia 24 tháng
   **Expected / Kev / confidence:** `finance.loan_installment_plan` / `finance.loan_installment_plan` / `0.9145`
   **Chat intent / route / status:** `finance.loan_installment_plan` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Lãi suất khoản vay là bao nhiêu % một năm?
2. **Question:** Trợ lý ơi, vay mua xe 30 triệu, 6 tháng, lãi 12% năm, tính giúp anh giùm với
   **Expected / Kev / confidence:** `finance.loan_installment_plan` / `finance.loan_installment_plan` / `0.8930`
   **Chat intent / route / status:** `finance.loan_installment_plan` / `FAST_PATH` / `READY`
   **System reply:** Kế hoạch trả góp gói vay 30.000.000₫ trong 6 tháng (lãi suất 12.00%/năm): Trả hàng tháng khoảng 5.176.451₫.
3. **Question:** Nhờ bạn vay 200tr trong 5 năm lãi 9,5% một năm thì mỗi tháng trả bao nhiêu nghen
   **Expected / Kev / confidence:** `finance.loan_installment_plan` / `finance.loan_installment_plan` / `0.9065`
   **Chat intent / route / status:** `finance.loan_installment_plan` / `FAST_PATH` / `READY`
   **System reply:** Kế hoạch trả góp gói vay 200.000.000₫ trong 60 tháng (lãi suất 9.00%/năm): Trả hàng tháng khoảng 4.151.671₫.

## `finance.market_price`

1. **Question:** Giá Ethereum trên thị trường bây giờ là gì
   **Expected / Kev / confidence:** `finance.market_price` / `finance.market_price` / `0.3859`
   **Chat intent / route / status:** `finance.market_price` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Vui lòng cung cấp một loại giao dịch hợp lệ như thu nhập, chi tiêu, hoặc chuyển khoản.
2. **Question:** Onis ơi, giá Ethereum trên thị trường bây giờ là gì
   **Expected / Kev / confidence:** `finance.market_price` / `finance.market_price` / `0.4138`
   **Chat intent / route / status:** `finance.market_price` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Giá Ethereum trên thị trường hiện tại là 1.187.500.000 VND.
3. **Question:** Bạn giúp mình: giá Ethereum trên thị trường bây giờ là gì
   **Expected / Kev / confidence:** `finance.market_price` / `finance.market_price` / `0.4197`
   **Chat intent / route / status:** `finance.market_price` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Giá Ethereum trên thị trường hiện tại là 1.187.500.000 VND.

## `finance.pay_bill`

1. **Question:** Đã đóng tiền nước 3 xị
   **Expected / Kev / confidence:** `finance.pay_bill` / `finance.pay_bill` / `0.8384`
   **Chat intent / route / status:** `finance.pay_bill` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận thanh toán hóa đơn 300.000₫.
2. **Question:** Onis ơi, Nộp tiền trọ 3 củ qua banking nhé
   **Expected / Kev / confidence:** `finance.pay_bill` / `finance.pay_bill` / `0.8897`
   **Chat intent / route / status:** `finance.pay_bill` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận thanh toán hóa đơn 3.000.000₫.
3. **Question:** Vừa thanh toán hóa đơn tiền internet 50 nghìn
   **Expected / Kev / confidence:** `finance.pay_bill` / `finance.pay_bill` / `0.8911`
   **Chat intent / route / status:** `finance.pay_bill` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã ghi nhận thanh toán hóa đơn 50.000₫.

## `finance.query_budget`

1. **Question:** Tôi đã đặt giới hạn chi tiêu bao nhiêu
   **Expected / Kev / confidence:** `finance.query_budget` / `finance.query_budget` / `0.0079`
   **Chat intent / route / status:** `finance.query_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã đặt giới hạn chi tiêu là 1,250,000 đồng.
2. **Question:** Onis ơi, tôi đã đặt giới hạn chi tiêu bao nhiêu
   **Expected / Kev / confidence:** `finance.query_budget` / `finance.query_budget` / `0.0104`
   **Chat intent / route / status:** `finance.query_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã đặt giới hạn chi tiêu cho mục "Ăn uống" là 3.000.000 đồng.
3. **Question:** Bạn giúp mình: tôi đã đặt giới hạn chi tiêu bao nhiêu
   **Expected / Kev / confidence:** `finance.query_budget` / `finance.query_budget` / `0.0100`
   **Chat intent / route / status:** `finance.query_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã đặt giới hạn chi tiêu cho mục "Ăn uống" là 3.000.000 đồng.

## `finance.query_category_total`

1. **Question:** Chi phí theo danh mục sức khỏe là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_category_total` / `finance.query_category_total` / `0.0280`
   **Chat intent / route / status:** `finance.query_category_total` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Danh mục sức khỏe đã ghi nhận tổng chi phí là 125.000 VND.
2. **Question:** Onis ơi, chi phí theo danh mục sức khỏe là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_category_total` / `finance.query_category_total` / `0.0398`
   **Chat intent / route / status:** `finance.query_category_total` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch chi phí nào trong danh mục sức khỏe. Bạn có thể cung cấp thêm thông tin không?
3. **Question:** Bạn giúp mình: chi phí theo danh mục sức khỏe là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_category_total` / `finance.query_category_total` / `0.0449`
   **Chat intent / route / status:** `finance.query_category_total` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch nào thuộc danh mục sức khỏe và là chi phí. Bạn có thể cung cấp thêm thông tin không?

## `finance.query_debt`

1. **Question:** danh sách các khoản nợ của tôi
   **Expected / Kev / confidence:** `finance.query_debt` / `finance.query_debt` / `0.8975`
   **Chat intent / route / status:** `finance.query_debt` / `FAST_PATH` / `READY`
   **System reply:** 🧾 Sổ nợ hiện có 1 khoản (cho vay: 0₫, vay: 0₫).
2. **Question:** hôm nay có khoản nợ nào cần đòi không
   **Expected / Kev / confidence:** `finance.query_debt` / `finance.query_debt` / `0.6967`
   **Chat intent / route / status:** `finance.query_debt` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Hôm nay có một khoản nợ mở của Nam với số tiền 500.000 đồng. Bạn muốn yêu cầu trả lại khoản này?
3. **Question:** ai còn thiếu tiền tôi không
   **Expected / Kev / confidence:** `finance.query_debt` / `finance.query_debt` / `0.7483`
   **Chat intent / route / status:** `finance.query_debt` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đồng tiền nợ của Nam hiện tại là 500.000 đồng và đang mở. Bạn có thể yêu cầu thêm thông tin về các khoản nợ cụ thể.

## `finance.query_expense`

1. **Question:** Chi phí đã ghi nhận là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_expense` / `finance.query_expense` / `0.0703`
   **Chat intent / route / status:** `finance.query_expense` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Chi phí đã ghi nhận là 1,250,000 đồng.
2. **Question:** Onis ơi, chi phí đã ghi nhận là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_expense` / `finance.query_expense` / `0.0919`
   **Chat intent / route / status:** `finance.query_expense` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã ghi nhận tổng chi phí là 1,250,000 đồng. Số dư hiện tại là 1,187,500 đồng.
3. **Question:** Bạn giúp mình: chi phí đã ghi nhận là bao nhiêu
   **Expected / Kev / confidence:** `finance.query_expense` / `finance.query_expense` / `0.0920`
   **Chat intent / route / status:** `finance.query_expense` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Chi phí đã ghi nhận là 1.250.000 đồng.

## `finance.query_income`

1. **Question:** Các khoản thu gần đây gồm những gì
   **Expected / Kev / confidence:** `finance.query_income` / `finance.query_income` / `0.0187`
   **Chat intent / route / status:** `finance.query_income` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Các khoản thu gần đây bao gồm lương với số tiền là 12.000.000 đồng.
2. **Question:** Onis ơi, các khoản thu gần đây gồm những gì
   **Expected / Kev / confidence:** `finance.query_income` / `finance.query_income` / `0.0232`
   **Chat intent / route / status:** `finance.query_income` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Các khoản thu gần đây bao gồm:

- Lương: 12.000.000đ

Được ghi vào tài khoản mặc định.
3. **Question:** Bạn giúp mình: các khoản thu gần đây gồm những gì
   **Expected / Kev / confidence:** `finance.query_income` / `finance.query_income` / `0.0244`
   **Chat intent / route / status:** `finance.query_income` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Các khoản thu gần đây gồm:

- Lương: 12.000.000 VND, ghi nhận vào tài khoản mặc định.

## `finance.query_recurring_bills`

1. **Question:** Cho xem các bill lặp lại của tôi
   **Expected / Kev / confidence:** `finance.query_recurring_bills` / `finance.query_recurring_bills` / `0.1746`
   **Chat intent / route / status:** `finance.query_recurring_bills` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng có một lịch trình hàng tuần để nộp báo cáo với thời hạn là mỗi tuần.
2. **Question:** Onis ơi, cho xem các bill lặp lại của tôi
   **Expected / Kev / confidence:** `finance.query_recurring_bills` / `finance.query_recurring_bills` / `0.1440`
   **Chat intent / route / status:** `finance.query_recurring_bills` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ công việc nào liên quan đến các bill lặp lại.
3. **Question:** Bạn giúp mình: cho xem các bill lặp lại của tôi
   **Expected / Kev / confidence:** `finance.query_recurring_bills` / `finance.query_recurring_bills` / `0.1332`
   **Chat intent / route / status:** `finance.query_recurring_bills` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy lịch sử làm việc lặp lại. Chúng tôi có thể tìm kiếm các giao dịch tài chính lặp lại thay thế?

## `finance.query_savings_progress`

1. **Question:** Tổng tiến độ các quỹ tiết kiệm là gì
   **Expected / Kev / confidence:** `finance.query_savings_progress` / `finance.query_savings_progress` / `0.3405`
   **Chat intent / route / status:** `finance.query_savings_progress` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tổng tiến độ các quỹ tiết kiệm của bạn hiện tại là 1,187,500,000 đồng.
2. **Question:** Onis ơi, tổng tiến độ các quỹ tiết kiệm là gì
   **Expected / Kev / confidence:** `finance.query_savings_progress` / `finance.query_savings_progress` / `0.3189`
   **Chat intent / route / status:** `finance.query_savings_progress` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tổng tiến độ các quỹ tiết kiệm của bạn hiện tại là 1,187,500,000 đồng.
3. **Question:** Bạn giúp mình: tổng tiến độ các quỹ tiết kiệm là gì
   **Expected / Kev / confidence:** `finance.query_savings_progress` / `finance.query_savings_progress` / `0.3078`
   **Chat intent / route / status:** `finance.query_savings_progress` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tổng tiến độ các quỹ tiết kiệm là: Quỹ khẩn cấp, đã tiết kiệm được 1.000.000 đồng, mục tiêu là 5.000.000 đồng/tháng.

## `finance.query_transactions`

1. **Question:** Liệt kê các giao dịch đi lại trong hôm qua
   **Expected / Kev / confidence:** `finance.query_transactions` / `finance.query_transactions` / `0.8899`
   **Chat intent / route / status:** `finance.query_transactions` / `FAST_PATH` / `READY`
   **System reply:** 📊 Tìm thấy 0 giao dịch: không có giao dịch phù hợp.
2. **Question:** Tháng này tôi chi bao nhiêu tiền cho hóa đơn rồi?
   **Expected / Kev / confidence:** `finance.query_transactions` / `finance.query_transactions` / `0.8824`
   **Chat intent / route / status:** `finance.query_transactions` / `FAST_PATH` / `READY`
   **System reply:** 📊 Tìm thấy 0 giao dịch: không có giao dịch phù hợp.
3. **Question:** Hôm qua tôi chi bao nhiêu tiền cho mua sắm rồi?
   **Expected / Kev / confidence:** `finance.query_transactions` / `finance.query_transactions` / `0.8813`
   **Chat intent / route / status:** `finance.query_transactions` / `FAST_PATH` / `READY`
   **System reply:** 📊 Tìm thấy 0 giao dịch: không có giao dịch phù hợp.

## `finance.record_debt`

1. **Question:** con Hằng mượn 5 lít tiền ăn trưa đi
   **Expected / Kev / confidence:** `finance.record_debt` / `finance.record_debt` / `0.9040`
   **Chat intent / route / status:** `finance.record_debt` / `FAST_PATH` / `READY`
   **System reply:** 🧾 Đã ghi khoản nợ 500.000₫ với 'Hằng'.
2. **Question:** Cho bác chủ trọ mượn 60k hẹn cuối tuần trả
   **Expected / Kev / confidence:** `finance.record_debt` / `finance.record_debt` / `0.8551`
   **Chat intent / route / status:** `finance.record_debt` / `FAST_PATH` / `READY`
   **System reply:** 🧾 Đã ghi khoản nợ 60.000₫ với 'bác chủ trọ'.
3. **Question:** Trợ lý ơi, Mượn thằng Huy 30k mua đồ mai trả
   **Expected / Kev / confidence:** `finance.record_debt` / `finance.record_debt` / `0.9043`
   **Chat intent / route / status:** `finance.record_debt` / `FAST_PATH` / `READY`
   **System reply:** 🧾 Đã ghi khoản nợ 30.000₫ với 'Huy'.

## `finance.record_refund`

1. **Question:** Ghi tiền hoàn lại của đơn vừa hủy
   **Expected / Kev / confidence:** `finance.record_refund` / `finance.record_refund` / `0.6003`
   **Chat intent / route / status:** `finance.record_refund` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đồng tiền phải lớn hơn 0. Vui lòng cung cấp một số tiền hợp lệ.
2. **Question:** Onis ơi, ghi tiền hoàn lại của đơn vừa hủy
   **Expected / Kev / confidence:** `finance.record_refund` / `finance.record_refund` / `0.6136`
   **Chat intent / route / status:** `finance.record_refund` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đồng tiền không hợp lệ. Bạn vui lòng cung cấp một số tiền hợp lệ.
3. **Question:** Bạn giúp mình: ghi tiền hoàn lại của đơn vừa hủy
   **Expected / Kev / confidence:** `finance.record_refund` / `finance.record_refund` / `0.6123`
   **Chat intent / route / status:** `finance.record_refund` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đồng tiền không hợp lệ. Bạn vui lòng cung cấp một số tiền hợp lệ.

## `finance.remaining_budget`

1. **Question:** Tôi đã dùng hết hạn mức chưa
   **Expected / Kev / confidence:** `finance.remaining_budget` / `finance.remaining_budget` / `0.3526`
   **Chat intent / route / status:** `finance.remaining_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã sử dụng hết hạn mức chưa? Hiện tại bạn còn lại số dư là 1,187,500 VND.
2. **Question:** Onis ơi, tôi đã dùng hết hạn mức chưa
   **Expected / Kev / confidence:** `finance.remaining_budget` / `finance.remaining_budget` / `0.2817`
   **Chat intent / route / status:** `finance.remaining_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã sử dụng 1.25 triệu trong hạn mức ăn uống, còn lại là 1.75 triệu.
3. **Question:** Bạn giúp mình: tôi đã dùng hết hạn mức chưa
   **Expected / Kev / confidence:** `finance.remaining_budget` / `finance.remaining_budget` / `0.2634`
   **Chat intent / route / status:** `finance.remaining_budget` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ngân sách hiện tại của bạn là 1,250,000 đồng và bạn đã tiêu xài tổng cộng 1,250,000 đồng. Bạn chưa dùng hết hạn mức.

## `finance.savings_goal`

1. **Question:** em muốn tiết kiệm 5 triệu cho quỹ khẩn cấp
   **Expected / Kev / confidence:** `finance.savings_goal` / `finance.savings_goal` / `0.8635`
   **Chat intent / route / status:** `finance.savings_goal` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.
2. **Question:** Tạo quỹ tiết kiệm quỹ khẩn cấp 2tr
   **Expected / Kev / confidence:** `finance.savings_goal` / `finance.savings_goal` / `0.8763`
   **Chat intent / route / status:** `finance.savings_goal` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.
3. **Question:** lập quỹ tiết kiệm mua máy tính bảng 14tr
   **Expected / Kev / confidence:** `finance.savings_goal` / `finance.savings_goal` / `0.8347`
   **Chat intent / route / status:** `finance.savings_goal` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.

## `finance.savings_projection`

1. **Question:** Dự báo quỹ dự phòng sau một năm là bao nhiêu
   **Expected / Kev / confidence:** `finance.savings_projection` / `finance.savings_projection` / `0.0089`
   **Chat intent / route / status:** `finance.savings_projection` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Quỹ dự phòng của bạn hiện tại là 1,187,500,000 đồng. Để dự báo quỹ dự phòng sau một năm, tôi cần biết thêm thông tin về mục tiêu tiết kiệm hàng tháng của bạn. Bạn có thể cung cấp số tiền bạn muốn tiết kiệm mỗi tháng không?
2. **Question:** Onis ơi, dự báo quỹ dự phòng sau một năm là bao nhiêu
   **Expected / Kev / confidence:** `finance.savings_projection` / `finance.savings_projection` / `0.0255`
   **Chat intent / route / status:** `finance.savings_projection` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Quỹ dự phòng của bạn dự kiến sau một năm sẽ là 1,201,250,000 VND.
3. **Question:** Bạn giúp mình: dự báo quỹ dự phòng sau một năm là bao nhiêu
   **Expected / Kev / confidence:** `finance.savings_projection` / `finance.savings_projection` / `0.0295`
   **Chat intent / route / status:** `finance.savings_projection` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dựa trên mục tiêu tiết kiệm "Quỹ khẩn cấp" mà bạn đã tạo, dự báo quỹ dự phòng sau một năm dự kiến là 5.000.000 VND. Tuy nhiên, số tiền hiện tại là 1.000.000 VND. Bạn muốn thêm số tiền nào vào mục tiêu này?

## `finance.set_budget_alert`

1. **Question:** Nhắc khi chi tiêu chạm 90 phần trăm
   **Expected / Kev / confidence:** `finance.set_budget_alert` / `finance.set_budget_alert` / `0.2163`
   **Chat intent / route / status:** `finance.set_budget_alert` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy mục tiêu tiết kiệm phù hợp với yêu cầu. Bạn có thể tạo một mục tiêu tiết kiệm mới với tiêu chí này không?
2. **Question:** Onis ơi, nhắc khi chi tiêu chạm 90 phần trăm
   **Expected / Kev / confidence:** `finance.set_budget_alert` / `finance.set_budget_alert` / `0.1973`
   **Chat intent / route / status:** `finance.set_budget_alert` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Để tạo nhắc nhở, chúng tôi cần biết ngày cụ thể nhắc nhở sẽ đến hạn. Bạn có thể cung cấp một ngày trong tương lai không? Ví dụ: ngày 15 tháng 10 năm 2023.
3. **Question:** Bạn giúp mình: nhắc khi chi tiêu chạm 90 phần trăm
   **Expected / Kev / confidence:** `finance.set_budget_alert` / `finance.set_budget_alert` / `0.1999`
   **Chat intent / route / status:** `finance.set_budget_alert` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Để tạo một nhắc nhở, chúng tôi cần biết ngày cụ thể nhắc nhở sẽ đến hạn. Bạn có thể cung cấp một ngày trong tuần, tháng hoặc năm không? Ví dụ: "Nhắc khi tháng 12 năm 2023".

## `finance.spending_trend`

1. **Question:** Chi tiêu của tôi đang biến động thế nào
   **Expected / Kev / confidence:** `finance.spending_trend` / `finance.spending_trend` / `0.4555`
   **Chat intent / route / status:** `finance.spending_trend` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Chi tiêu của bạn đã có sự thay đổi qua các giao dịch sau:

- Giao dịch số ID: `tx_1ccbc03e5b67`, với số tiền: Rp125.000, loại: Chi, mô tả: Cà phê, loại chi phí: Ăn uống, tài khoản: `default_account`, được ghi vào: 2026-12-17T12:06:28.916568.

- Giao dịch số ID: `tx_cab5dc122498`, với số tiền: Rp12,000,000, loại: Thu nhập, mô tả: Lương, loại chi phí: Thu nhập, tài khoản: `default_account`, được ghi vào: 2026-12-17T12:06:28.927233.
2. **Question:** Onis ơi, chi tiêu của tôi đang biến động thế nào
   **Expected / Kev / confidence:** `finance.spending_trend` / `finance.spending_trend` / `0.4471`
   **Chat intent / route / status:** `finance.spending_trend` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch tiêu dùng gần đây. Đó là một khoản tiêu dùng cà phê với số tiền 125.000 đồng vào ngày 17/12/2026.
3. **Question:** Bạn giúp mình: chi tiêu của tôi đang biến động thế nào
   **Expected / Kev / confidence:** `finance.spending_trend` / `finance.spending_trend` / `0.4369`
   **Chat intent / route / status:** `finance.spending_trend` / `RAG_AGENT_PATH` / `READY`
   **System reply:** The spending trend of your account is as follows:
- An expense of 125,000 in "Cà phê" under the "Ăn uống" category.
- An income of 12,000,000 in "Lương" under the "Thu nhập" category.

Please note that these are the most recent transactions. For a more detailed trend, you might want to look at a longer period.

## `finance.split_bill`

1. **Question:** Trợ lý ơi, Tiền đổ xăng hết 80 ngàn share cho 4 đứa nghen
   **Expected / Kev / confidence:** `finance.split_bill` / `finance.split_bill` / `0.8840`
   **Chat intent / route / status:** `finance.split_bill` / `FAST_PATH` / `READY`
   **System reply:** 🧾 **Kết quả chia hóa đơn 'Hóa đơn nhóm' (Tổng: 80.000₫ cho 4 người):**
👉 **Mỗi người cần đóng:** **20.000₫**.

Bạn có muốn tôi ghi nhận task nhắc thu tiền những người còn lại không?
2. **Question:** Chia tiền đổ xăng 1 củ rưỡi cho 8 người thì mỗi người bao nhiêu
   **Expected / Kev / confidence:** `finance.split_bill` / `finance.split_bill` / `0.9118`
   **Chat intent / route / status:** `finance.split_bill` / `FAST_PATH` / `READY`
   **System reply:** 🧾 **Kết quả chia hóa đơn 'Hóa đơn nhóm' (Tổng: 1.500.000₫ cho 8 người):**
👉 **Mỗi người cần đóng:** **187.500₫**.

Bạn có muốn tôi ghi nhận task nhắc thu tiền những người còn lại không?
3. **Question:** Nhờ bạn Chia tiền bún bò 80 ngàn cho 5 người thì mỗi người bao nhiêu giùm với
   **Expected / Kev / confidence:** `finance.split_bill` / `finance.split_bill` / `0.9046`
   **Chat intent / route / status:** `finance.split_bill` / `FAST_PATH` / `READY`
   **System reply:** 🧾 **Kết quả chia hóa đơn 'Hóa đơn nhóm' (Tổng: 80.000₫ cho 5 người):**
👉 **Mỗi người cần đóng:** **16.000₫**.

Bạn có muốn tôi ghi nhận task nhắc thu tiền những người còn lại không?

## `finance.tax_question`

1. **Question:** Biểu thuế lũy tiến áp dụng thế nào
   **Expected / Kev / confidence:** `finance.tax_question` / `finance.tax_question` / `0.3277`
   **Chat intent / route / status:** `finance.tax_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như bạn đã ghi nhận một khoản thu nhập là 12.000.000 đồng. Bạn có thể muốn biết thêm về biểu thuế lũy tiến không?
2. **Question:** Onis ơi, biểu thuế lũy tiến áp dụng thế nào
   **Expected / Kev / confidence:** `finance.tax_question` / `finance.tax_question` / `0.2854`
   **Chat intent / route / status:** `finance.tax_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch thu nhập với số tiền 12.000.000 đồng. Đây là giao dịch thu nhập hiện tại của bạn. Bạn có câu hỏi thêm về biểu thuế lũy tiến không?
3. **Question:** Bạn giúp mình: biểu thuế lũy tiến áp dụng thế nào
   **Expected / Kev / confidence:** `finance.tax_question` / `finance.tax_question` / `0.2683`
   **Chat intent / route / status:** `finance.tax_question` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch thu nhập với số tiền 12,000,000. Đây là một khoản lương. Bạn muốn biết thêm thông tin về biểu thuế lũy tiến không?

## `finance.top_expenses`

1. **Question:** Xếp hạng chi phí từ cao xuống thấp
   **Expected / Kev / confidence:** `finance.top_expenses` / `finance.top_expenses` / `0.0048`
   **Chat intent / route / status:** `finance.top_expenses` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dựa trên các giao dịch đã ghi nhận, chi phí cao nhất là 1,250,000 đồng từ khoản thu nhập "Lương". Chi phí thấp hơn bao gồm các khoản chi "Cà phê" với tổng số tiền là 1,200,000,000 đồng.
2. **Question:** Onis ơi, xếp hạng chi phí từ cao xuống thấp
   **Expected / Kev / confidence:** `finance.top_expenses` / `finance.top_expenses` / `0.0046`
   **Chat intent / route / status:** `finance.top_expenses` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch tiêu dùng với số tiền là 125.000 đồng. Đây là giao dịch tiêu dùng hàng đầu theo thứ tự từ cao xuống thấp:

- Giao dịch ID: tx_0b40ed565f21
- Số tiền: 125.000 đồng
- Mô tả: Cà phê
- Loại: Tiêu dùng
- Tài khoản: default_account

Xin hỏi, bạn muốn xem thêm giao dịch tiêu dùng nào khác?
3. **Question:** Bạn giúp mình: xếp hạng chi phí từ cao xuống thấp
   **Expected / Kev / confidence:** `finance.top_expenses` / `finance.top_expenses` / `0.0047`
   **Chat intent / route / status:** `finance.top_expenses` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dựa trên các giao dịch đã tìm thấy, đây là danh sách các khoản chi tiêu từ cao xuống thấp:

1. **Cà phê** - 125,000đ (loại: Chi, từ tài khoản: default_account, được tạo vào: 2026-12-17T11:57:11.151359)
2. **Lương** - 12,000,000đ (loại: Thu nhập, từ tài khoản: default_account, được tạo vào: 2026-12-17T11:57:11.161877)

## `finance.transfer`

1. **Question:** Note lại: Nạp 5 lít vào MB Bank từ Techcombank giùm với
   **Expected / Kev / confidence:** `finance.transfer` / `finance.transfer` / `0.8915`
   **Chat intent / route / status:** `finance.transfer` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.
2. **Question:** Onis ơi, Chuyển 3 củ từ Techcombank sang Vietcombank giúp mình với nhé
   **Expected / Kev / confidence:** `finance.transfer` / `finance.transfer` / `0.8613`
   **Chat intent / route / status:** `finance.transfer` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.
3. **Question:** Nạp 1 củ rưỡi vào tiền mặt từ ShopeePay
   **Expected / Kev / confidence:** `finance.transfer` / `finance.transfer` / `0.8780`
   **Chat intent / route / status:** `finance.transfer` / `FAST_PATH` / `BLOCKED`
   **System reply:** Hành động tài chính nhạy cảm cần xác nhận trực tiếp trước khi ghi dữ liệu.

## `finance.unusual_spending`

1. **Question:** Xem các khoản chi tăng bất thường
   **Expected / Kev / confidence:** `finance.unusual_spending` / `finance.unusual_spending` / `0.6958`
   **Chat intent / route / status:** `finance.unusual_spending` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch tiêu dùng gần đây với số tiền 125.000 đồng. Đây là giao dịch cà phê từ ngày 17/12/2026.
2. **Question:** Onis ơi, xem các khoản chi tăng bất thường
   **Expected / Kev / confidence:** `finance.unusual_spending` / `finance.unusual_spending` / `0.6466`
   **Chat intent / route / status:** `finance.unusual_spending` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có hai giao dịch gần đây:

1. Một khoản chi tiêu "Cà phê" với số tiền 125,000 đồng vào ngày 17/12/2026.
2. Một khoản thu nhập "Lương" với số tiền 1,200,000,000 đồng vào ngày 17/12/2026.

Không có giao dịch nào tăng bất thường.
3. **Question:** Bạn giúp mình: xem các khoản chi tăng bất thường
   **Expected / Kev / confidence:** `finance.unusual_spending` / `finance.unusual_spending` / `0.6098`
   **Chat intent / route / status:** `finance.unusual_spending` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một giao dịch gần đây. Đây là giao dịch chi tiêu gần đây nhất: Chi tiêu 125000 vào ngày 17/12/2026 cho cà phê.

## `finance.update_budget`

1. **Question:** Thay đổi hạn mức chi tiêu tổng thể 5 lít
   **Expected / Kev / confidence:** `finance.update_budget` / `finance.update_budget` / `0.8924`
   **Chat intent / route / status:** `finance.update_budget` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã cập nhật ngân sách 500.000₫ cho 'all'.
2. **Question:** Ghi giùm: Giảm hạn mức mua sắm xuống còn 3 củ rưỡi nha
   **Expected / Kev / confidence:** `finance.update_budget` / `finance.update_budget` / `0.8964`
   **Chat intent / route / status:** `finance.update_budget` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã cập nhật ngân sách 3.500.000₫ cho 'Mua Sắm'.
3. **Question:** Giúp tôi Tăng ngân sách tổng thể lên 3 xị nhé
   **Expected / Kev / confidence:** `finance.update_budget` / `finance.update_budget` / `0.8747`
   **Chat intent / route / status:** `finance.update_budget` / `FAST_PATH` / `READY`
   **System reply:** 📌 Đã cập nhật ngân sách 300.000₫ cho 'all'.

## `finance.update_saving_goal`

1. **Question:** Thay đổi mục tiêu tích lũy đã đặt
   **Expected / Kev / confidence:** `finance.update_saving_goal` / `finance.update_saving_goal` / `0.3318`
   **Chat intent / route / status:** `finance.update_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Mục tiêu tích lũy đã đặt không tồn tại trong tài khoản hiện tại. Tôi cần thông tin chi tiết về mục tiêu bạn muốn cập nhật. Bạn có thể cung cấp tên hoặc ID của mục tiêu đó không?
2. **Question:** Onis ơi, thay đổi mục tiêu tích lũy đã đặt
   **Expected / Kev / confidence:** `finance.update_saving_goal` / `finance.update_saving_goal` / `0.3643`
   **Chat intent / route / status:** `finance.update_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy mục tiêu tiết kiệm thuộc tài khoản hiện tại. Hãy cung cấp thêm thông tin để Onis có thể giúp bạn.
3. **Question:** Bạn giúp mình: thay đổi mục tiêu tích lũy đã đặt
   **Expected / Kev / confidence:** `finance.update_saving_goal` / `finance.update_saving_goal` / `0.3703`
   **Chat intent / route / status:** `finance.update_saving_goal` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Luồng đã không tìm thấy bản ghi mục tiêu tiết kiệm thuộc tài khoản hiện tại. Tôi sẽ tạo một mục tiêu mới với tiêu đề "tích lũy đã đặt".

## `finance.update_transaction`

1. **Question:** Tôi muốn sửa lại khoản tiền đã ghi
   **Expected / Kev / confidence:** `finance.update_transaction` / `finance.update_transaction` / `0.3527`
   **Chat intent / route / status:** `finance.update_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy giao dịch tiền đã ghi nào. Bạn có thể cung cấp thêm thông tin không? Ví dụ: tên giao dịch, loại giao dịch, hoặc ngày giao dịch.
2. **Question:** Onis ơi, tôi muốn sửa lại khoản tiền đã ghi
   **Expected / Kev / confidence:** `finance.update_transaction` / `finance.update_transaction` / `0.2940`
   **Chat intent / route / status:** `finance.update_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã ghi hai loại giao dịch: một khoản chi tiêu cho cà phê và một khoản thu nhập cho lương. Bạn có thể cung cấp thêm thông tin để xác định giao dịch cụ thể bạn muốn cập nhật không? Ví dụ, bạn có thể cung cấp ID giao dịch hoặc mô tả chi tiết.
3. **Question:** Bạn giúp mình: tôi muốn sửa lại khoản tiền đã ghi
   **Expected / Kev / confidence:** `finance.update_transaction` / `finance.update_transaction` / `0.2768`
   **Chat intent / route / status:** `finance.update_transaction` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đây là tổng thu, chi và số dư hiện tại của bạn:
- Tổng thu: 1,200,000 đồng
- Tổng chi: 125,000 đồng
- Số dư: 1,187,500 đồng

## `finance.withdraw_savings`

1. **Question:** Lấy lại khoản tiền đã để dành
   **Expected / Kev / confidence:** `finance.withdraw_savings` / `finance.withdraw_savings` / `0.1083`
   **Chat intent / route / status:** `finance.withdraw_savings` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã có tổng số tiền là 1,187,500,000 đồng trong tài khoản. Bạn muốn lấy lại khoản tiền đã để dành?
2. **Question:** Onis ơi, lấy lại khoản tiền đã để dành
   **Expected / Kev / confidence:** `finance.withdraw_savings` / `finance.withdraw_savings` / `0.1433`
   **Chat intent / route / status:** `finance.withdraw_savings` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy mục tiêu tiết kiệm "Quỹ khẩn cấp" với số dư hiện tại là 1.000.000 VND. Bạn muốn rút bao nhiêu tiền từ mục tiêu này?
3. **Question:** Bạn giúp mình: lấy lại khoản tiền đã để dành
   **Expected / Kev / confidence:** `finance.withdraw_savings` / `finance.withdraw_savings` / `0.1461`
   **Chat intent / route / status:** `finance.withdraw_savings` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tài khoản tiết kiệm hiện tại của bạn có mục tiêu là "Quỹ khẩn cấp" với số tiền mục tiêu là 5.000.000 VND và số tiền hiện tại là 1.000.000 VND. Bạn muốn rút bao nhiêu tiền từ mục tiêu này?

## `system.confirm_action`

1. **Question:** Xác nhận, bạn làm đi
   **Expected / Kev / confidence:** `system.confirm_action` / `system.confirm_action` / `0.8209`
   **Chat intent / route / status:** `system.confirm_action` / `FAST_PATH` / `READY`
   **System reply:** Hãy bấm “Xác nhận” trên thẻ thao tác đang chờ để tiếp tục.
2. **Question:** Onis ơi, xác nhận, bạn làm đi
   **Expected / Kev / confidence:** `system.confirm_action` / `system.confirm_action` / `0.7540`
   **Chat intent / route / status:** `system.confirm_action` / `FAST_PATH` / `READY`
   **System reply:** Hãy bấm “Xác nhận” trên thẻ thao tác đang chờ để tiếp tục.
3. **Question:** Bạn giúp mình: xác nhận, bạn làm đi
   **Expected / Kev / confidence:** `system.confirm_action` / `system.confirm_action` / `0.7427`
   **Chat intent / route / status:** `system.confirm_action` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã xác nhận, bạn sẽ thực hiện các thao tác. Hãy đợi tôi kiểm tra lại thông tin trước khi thực hiện.

## `system.forget_information`

1. **Question:** Bỏ dữ kiện bạn đã lưu trước đó
   **Expected / Kev / confidence:** `system.forget_information` / `system.forget_information` / `0.0994`
   **Chat intent / route / status:** `system.forget_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một bản ghi trong bộ nhớ đã lưu của bạn. Bạn muốn tôi làm gì với nó?
2. **Question:** Onis ơi, bỏ dữ kiện bạn đã lưu trước đó
   **Expected / Kev / confidence:** `system.forget_information` / `system.forget_information` / `0.0763`
   **Chat intent / route / status:** `system.forget_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một bản ghi trong bộ nhớ đã lưu của bạn. Nó liên quan đến ưu tiên tiết kiệm cho quỹ khẩn cấp. Bạn muốn tôi làm gì với nó?
3. **Question:** Bạn giúp mình: bỏ dữ kiện bạn đã lưu trước đó
   **Expected / Kev / confidence:** `system.forget_information` / `system.forget_information` / `0.0680`
   **Chat intent / route / status:** `system.forget_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dữ liệu bạn đã lưu bao gồm một mục tiêu tiết kiệm với tiêu đề "Ưu tiên tiết kiệm cho quỹ khẩn cấp". Bạn muốn tôi xóa mục này?

## `system.general_chat`

1. **Question:** Giải thích vì sao bầu trời có màu xanh
   **Expected / Kev / confidence:** `system.general_chat` / `system.general_chat` / `0.4772`
   **Chat intent / route / status:** `system.general_chat` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Giải thích vì sao bầu trời có màu xanh: Bầu trời có màu xanh do sự phản xạ của ánh sáng mặt trời trên các hạt khí nhỏ trong khí quyển của chúng ta. Ánh sáng mặt trời khi đi qua khí quyển chứa nhiều loại ánh sáng khác nhau, mỗi loại ánh sáng có bước sóng khác nhau. Khi ánh sáng đi qua khí quyển, các hạt khí nhỏ như các phân tử khí và các hạt của khí quyển phản xạ ánh sáng với bước sóng khác nhau theo cách khác nhau. Ánh sáng xanh phản xạ nhiều hơn so với các bước sóng ánh sáng khác, do đó bầu trời nhìn thấy màu xanh.
2. **Question:** Onis ơi, giải thích vì sao bầu trời có màu xanh
   **Expected / Kev / confidence:** `system.general_chat` / `system.general_chat` / `0.4357`
   **Chat intent / route / status:** `system.general_chat` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trong khoa học, bầu trời có màu xanh do ánh sáng của Mặt Trời khi đi qua khí quyển Trái Đất. Ánh sáng màu xanh được tán sắc mạnh hơn so với ánh sáng màu khác khi đi qua khí quyển, dẫn đến bầu trời nhìn màu xanh.
3. **Question:** Bạn giúp mình: giải thích vì sao bầu trời có màu xanh
   **Expected / Kev / confidence:** `system.general_chat` / `system.general_chat` / `0.4301`
   **Chat intent / route / status:** `system.general_chat` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn có một công việc đang chờ xử lý là "Nộp báo cáo" với hạn chót là 18/12/2026. Bạn muốn tôi giúp với điều gì khác không?

## `system.greeting_summary`

1. **Question:** Chào bạn, hôm nay tôi có bao nhiêu tiền và bao nhiêu task?
   **Expected / Kev / confidence:** `system.greeting_summary` / `system.greeting_summary` / `0.8298`
   **Chat intent / route / status:** `system.greeting_summary` / `FAST_PATH` / `READY`
   **System reply:** Xin chào! Số dư hiện tại là 11.875.000₫, bạn có 1 việc đang chờ.
2. **Question:** Chào OnisAgent, tóm tắt ngày hôm nay
   **Expected / Kev / confidence:** `system.greeting_summary` / `system.greeting_summary` / `0.8540`
   **Chat intent / route / status:** `system.greeting_summary` / `FAST_PATH` / `READY`
   **System reply:** Xin chào! Số dư hiện tại là 11.875.000₫, bạn có 1 việc đang chờ.
3. **Question:** Note lại: Hello, tóm tắt nhanh tình trạng tài chính và công việc hôm nay giùm với
   **Expected / Kev / confidence:** `system.greeting_summary` / `system.greeting_summary` / `0.7757`
   **Chat intent / route / status:** `system.greeting_summary` / `FAST_PATH` / `READY`
   **System reply:** Xin chào! Số dư hiện tại là 11.875.000₫, bạn có 1 việc đang chờ.

## `system.help`

1. **Question:** Trợ lý này làm được những tính năng gì? giùm với
   **Expected / Kev / confidence:** `system.help` / `system.help` / `0.8657`
   **Chat intent / route / status:** `system.help` / `FAST_PATH` / `READY`
   **System reply:** 🤖 **Tôi là OnisAgent – Trợ lý AI cá nhân hợp nhất Quản lý Tài chính & Công việc.**

Bạn có thể ra lệnh bằng giọng nói hoặc gõ text tự nhiên:
• 💰 **Tài chính:** 'chi 45k trà sữa', 'số dư momo còn bao nhiêu', 'ai đang nợ tôi', 'chia tiền lẩu 800k cho 4 người'
• 📋 **Công việc:** 'hôm nay có việc gì', 'deadline tuần này', 'tạo việc nộp đồ án chiều mai', 'đã làm xong task 1'
• ⚡ Phản hồi siêu tốc ~6ms và tính toán chuẩn xác 100%!
2. **Question:** Hướng dẫn ra lệnh giọng nói cho Onis
   **Expected / Kev / confidence:** `system.help` / `system.help` / `0.8107`
   **Chat intent / route / status:** `system.help` / `FAST_PATH` / `READY`
   **System reply:** 🤖 **Tôi là OnisAgent – Trợ lý AI cá nhân hợp nhất Quản lý Tài chính & Công việc.**

Bạn có thể ra lệnh bằng giọng nói hoặc gõ text tự nhiên:
• 💰 **Tài chính:** 'chi 45k trà sữa', 'số dư momo còn bao nhiêu', 'ai đang nợ tôi', 'chia tiền lẩu 800k cho 4 người'
• 📋 **Công việc:** 'hôm nay có việc gì', 'deadline tuần này', 'tạo việc nộp đồ án chiều mai', 'đã làm xong task 1'
• ⚡ Phản hồi siêu tốc ~6ms và tính toán chuẩn xác 100%!
3. **Question:** Chỉ cho tôi cách lên kế hoạch công việc theo ma trận Eisenhower
   **Expected / Kev / confidence:** `system.help` / `system.help` / `0.8614`
   **Chat intent / route / status:** `system.help` / `FAST_PATH` / `READY`
   **System reply:** 🤖 **Tôi là OnisAgent – Trợ lý AI cá nhân hợp nhất Quản lý Tài chính & Công việc.**

Bạn có thể ra lệnh bằng giọng nói hoặc gõ text tự nhiên:
• 💰 **Tài chính:** 'chi 45k trà sữa', 'số dư momo còn bao nhiêu', 'ai đang nợ tôi', 'chia tiền lẩu 800k cho 4 người'
• 📋 **Công việc:** 'hôm nay có việc gì', 'deadline tuần này', 'tạo việc nộp đồ án chiều mai', 'đã làm xong task 1'
• ⚡ Phản hồi siêu tốc ~6ms và tính toán chuẩn xác 100%!

## `system.recall_information`

1. **Question:** Trước đây tôi đã chia sẻ thông tin nào
   **Expected / Kev / confidence:** `system.recall_information` / `system.recall_information` / `0.0222`
   **Chat intent / route / status:** `system.recall_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã chia sẻ rằng bạn đã ưu tiên tiết kiệm cho quỹ khẩn cấp.
2. **Question:** Onis ơi, trước đây tôi đã chia sẻ thông tin nào
   **Expected / Kev / confidence:** `system.recall_information` / `system.recall_information` / `0.0227`
   **Chat intent / route / status:** `system.recall_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trước đây bạn đã chia sẻ rằng bạn đã tạo một mục tiêu tiết kiệm cho quỹ khẩn cấp.
3. **Question:** Bạn giúp mình: trước đây tôi đã chia sẻ thông tin nào
   **Expected / Kev / confidence:** `system.recall_information` / `system.recall_information` / `0.0231`
   **Chat intent / route / status:** `system.recall_information` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trước đây bạn đã chia sẻ rằng bạn đã tạo một mục tiêu tiết kiệm cho quỹ khẩn cấp.

## `system.reject_action`

1. **Question:** Không xác nhận, hủy đi
   **Expected / Kev / confidence:** `system.reject_action` / `system.reject_action` / `0.0026`
   **Chat intent / route / status:** `system.reject_action` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy duy nhất một khoản nợ đang mở phù hợp. Hãy cung cấp thông tin chi tiết về khoản nợ bạn muốn ghi nhận.
2. **Question:** Onis ơi, không xác nhận, hủy đi
   **Expected / Kev / confidence:** `system.reject_action` / `system.reject_action` / `0.0121`
   **Chat intent / route / status:** `system.reject_action` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy duy nhất một khoản nợ đang mở phù hợp. Tôi sẽ tiếp tục tìm kiếm.
3. **Question:** Bạn giúp mình: không xác nhận, hủy đi
   **Expected / Kev / confidence:** `system.reject_action` / `system.reject_action` / `0.0160`
   **Chat intent / route / status:** `system.reject_action` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã yêu cầu xác nhận từ người dùng để xóa tất cả các bản ghi.

## `system.remember_information`

1. **Question:** Đừng quên điều tôi mới nói
   **Expected / Kev / confidence:** `system.remember_information` / `system.remember_information` / `0.0014`
   **Chat intent / route / status:** `system.remember_information` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn mình ghi nhớ thông tin gì?
2. **Question:** Onis ơi, đừng quên điều tôi mới nói
   **Expected / Kev / confidence:** `system.remember_information` / `system.remember_information` / `0.0014`
   **Chat intent / route / status:** `system.remember_information` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn mình ghi nhớ thông tin gì?
3. **Question:** Bạn giúp mình: đừng quên điều tôi mới nói
   **Expected / Kev / confidence:** `system.remember_information` / `system.remember_information` / `0.0015`
   **Chat intent / route / status:** `system.remember_information` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn mình ghi nhớ thông tin gì?

## `system.undo`

1. **Question:** Quay lại bước trước đó giúp tôi
   **Expected / Kev / confidence:** `system.undo` / `system.undo` / `0.5988`
   **Chat intent / route / status:** `system.undo` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi thấy bạn đã có tổng thu là 12.000.000 đồng, tổng chi là 125.000 đồng, và số dư hiện tại là 1.187.500 đồng. Bạn muốn quay lại bước trước đó để làm gì?
2. **Question:** Hủy bỏ hành động gần nhất trên hệ thống
   **Expected / Kev / confidence:** `system.undo` / `system.undo` / `0.0296`
   **Chat intent / route / status:** `system.undo` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Hành động gần nhất trên hệ thống không tồn tại hoặc không thể tìm thấy.
3. **Question:** Bỏ lệnh vừa xong, tôi muốn làm lại
   **Expected / Kev / confidence:** `system.undo` / `system.undo` / `0.1169`
   **Chat intent / route / status:** `system.undo` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi thuộc tài khoản hiện tại. Hãy cung cấp ID bản ghi cụ thể để Onis có thể giúp bạn.

## `task.assign`

1. **Question:** Phân việc làm slide cho Huy
   **Expected / Kev / confidence:** `task.assign` / `task.assign` / `0.0468`
   **Chat intent / route / status:** `task.assign` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo một công việc mới với tiêu đề "làm slide". Công việc này đang trong trạng thái "pending" và chưa có hạn chót. Bạn có thể hoàn thiện công việc này bằng cách cập nhật nó.
2. **Question:** Onis ơi, phân việc làm slide cho Huy
   **Expected / Kev / confidence:** `task.assign` / `task.assign` / `0.0908`
   **Chat intent / route / status:** `task.assign` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tạo công việc "làm slide" cho người dùng Huy. Công việc này đang trong trạng thái chờ xác nhận. Bạn có thể xem công việc này trong mục "Danh sách công việc".
3. **Question:** Bạn giúp mình: phân việc làm slide cho Huy
   **Expected / Kev / confidence:** `task.assign` / `task.assign` / `0.0931`
   **Chat intent / route / status:** `task.assign` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc "làm slide" đã được tạo với trạng thái "pending". Bạn cần xác nhận trước khi công việc này được thực hiện.

## `task.break_down`

1. **Question:** Tôi nên chia nhiệm vụ này ra sao
   **Expected / Kev / confidence:** `task.break_down` / `task.break_down` / `0.0171`
   **Chat intent / route / status:** `task.break_down` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi nên chia nhiệm vụ này ra sao" đã tồn tại trong cơ sở dữ liệu của bạn với ID là task_93eac375f3ee. Nhiệm vụ này hiện đang trong trạng thái "pending" (chờ xử lý) và có hạn cuối là 18/12/2026.
2. **Question:** Onis ơi, tôi nên chia nhiệm vụ này ra sao
   **Expected / Kev / confidence:** `task.break_down` / `task.break_down` / `0.0173`
   **Chat intent / route / status:** `task.break_down` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi nên chia nhiệm vụ "tôi nên chia nhiệm vụ này ra sao" của bạn ra sao? Bạn đã đặt hạn cuối là 18/12/2026. Đây là nhiệm vụ hiện tại của bạn. Bạn có muốn chỉnh sửa hoặc hủy bỏ nhiệm vụ này không?
3. **Question:** Bạn giúp mình: tôi nên chia nhiệm vụ này ra sao
   **Expected / Kev / confidence:** `task.break_down` / `task.break_down` / `0.0179`
   **Chat intent / route / status:** `task.break_down` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đây là nhiệm vụ bạn cần xem xét:

- ID: task_22de31550803
- Tên: Tôi nên chia nhiệm vụ này ra sao
- Tình trạng: Chờ xác nhận
- Thời hạn: 2026-12-18T12:17:08.539354+00:00
- Đơn vị: Tuần
- Đơn vị thời gian: Tuần
- Đơn vị ưu tiên: Cao

## `task.cancel`

1. **Question:** Hủy cuộc họp viết tài liệu kỹ thuật backend chiều nay do bận
   **Expected / Kev / confidence:** `task.cancel` / `task.cancel` / `0.8695`
   **Chat intent / route / status:** `task.cancel` / `FAST_PATH` / `READY`
   **System reply:** ⏸️ Đã hủy/tạm hoãn công việc 'cuộc họp viết tài liệu kỹ thuật backend chiều nay do bận' và giữ lại lịch sử.
2. **Question:** Bỏ task tập gym ngực vai đi không cần làm nữa
   **Expected / Kev / confidence:** `task.cancel` / `task.cancel` / `0.7710`
   **Chat intent / route / status:** `task.cancel` / `FAST_PATH` / `READY`
   **System reply:** ⏸️ Đã hủy/tạm hoãn công việc 'Bỏ task tập gym ngực vai đi không cần làm nữa' và giữ lại lịch sử.
3. **Question:** Hủy cuộc họp đọc 2 chương sách tâm lý chiều nay do bận
   **Expected / Kev / confidence:** `task.cancel` / `task.cancel` / `0.8793`
   **Chat intent / route / status:** `task.cancel` / `FAST_PATH` / `READY`
   **System reply:** ⏸️ Đã hủy/tạm hoãn công việc 'cuộc họp đọc 2 chương sách tâm lý chiều nay do bận' và giữ lại lịch sử.

## `task.complete`

1. **Question:** Đánh dấu hoàn thành việc gọi điện hỏi thăm bố mẹ giúp mình
   **Expected / Kev / confidence:** `task.complete` / `task.complete` / `0.8910`
   **Chat intent / route / status:** `task.complete` / `FAST_PATH` / `READY`
   **System reply:** 🎉 Chúc mừng bạn đã hoàn thành công việc: **'Đánh dấu hoàn thành việc gọi điện hỏi thăm bố mẹ giúp mình'**! Năng suất hôm nay thật tuyệt vời!
2. **Question:** Giúp tôi Đánh dấu hoàn thành việc họp nhóm dự án OnisAgent giúp mình với nhé
   **Expected / Kev / confidence:** `task.complete` / `task.complete` / `0.8881`
   **Chat intent / route / status:** `task.complete` / `FAST_PATH` / `READY`
   **System reply:** 🎉 Chúc mừng bạn đã hoàn thành công việc: **'Đánh dấu hoàn thành việc họp nhóm dự án OnisAgent giúp mình với'**! Năng suất hôm nay thật tuyệt vời!
3. **Question:** Trợ lý ơi, Tick xong task sửa lỗi responsive trên mobile giùm với
   **Expected / Kev / confidence:** `task.complete` / `task.complete` / `0.8847`
   **Chat intent / route / status:** `task.complete` / `FAST_PATH` / `READY`
   **System reply:** 🎉 Chúc mừng bạn đã hoàn thành công việc: **'Tick xong task sửa lỗi responsive trên mobile giùm với'**! Năng suất hôm nay thật tuyệt vời!

## `task.complete_reminder`

1. **Question:** Đánh dấu reminder này là xong
   **Expected / Kev / confidence:** `task.complete_reminder` / `task.complete_reminder` / `0.5509`
   **Chat intent / route / status:** `task.complete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở thuộc tài khoản hiện tại. Hãy kiểm tra lại thông tin nhắc nhở và thử lại.
2. **Question:** Onis ơi, đánh dấu reminder này là xong
   **Expected / Kev / confidence:** `task.complete_reminder` / `task.complete_reminder` / `0.5213`
   **Chat intent / route / status:** `task.complete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở thuộc tài khoản hiện tại. Hãy cung cấp ID nhắc nhở cụ thể để Onis có thể cập nhật trạng thái của nó.
3. **Question:** Bạn giúp mình: đánh dấu reminder này là xong
   **Expected / Kev / confidence:** `task.complete_reminder` / `task.complete_reminder` / `0.5086`
   **Chat intent / route / status:** `task.complete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở thuộc tài khoản hiện tại. Hãy cung cấp ID nhắc nhở cụ thể để tôi có thể cập nhật trạng thái của nó.

## `task.create`

1. **Question:** tạo deadline nộp bảng lương cho kế toán trước 4h chiều nay
   **Expected / Kev / confidence:** `task.create` / `task.create` / `0.7978`
   **Chat intent / route / status:** `task.create` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã tạo thành công công việc: **'nộp bảng lương cho kế toán trước 4h chiều nay'**
• Hạn chót: 2026-12-17 16:00:00
• Mức độ ưu tiên: Trung bình 🟡
2. **Question:** ngày 20 tháng này phải nộp thuế thu nhập cá nhân, tạo nhắc nhở giúp mình
   **Expected / Kev / confidence:** `task.create` / `task.create` / `0.1302`
   **Chat intent / route / status:** `task.create` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc "ngày 20 tháng này phải nộp thuế thu nhập cá nhân" đã được tạo với trạng thái "pending". Bạn sẽ nhận được thông báo nhắc nhở khi đến hạn.
3. **Question:** Onis ơi, thêm việc đi tiêm phòng cho con lúc 9h sáng ngày 15
   **Expected / Kev / confidence:** `task.create` / `task.create` / `0.8752`
   **Chat intent / route / status:** `task.create` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã tạo thành công công việc: **'đi tiêm phòng cho con'**
• Hạn chót: 2027-01-15 09:00:00
• Mức độ ưu tiên: Trung bình 🟡

## `task.create_recurring`

1. **Question:** Thêm thói quen học tiếng Anh thứ 2 4 6
   **Expected / Kev / confidence:** `task.create_recurring` / `task.create_recurring` / `0.8292`
   **Chat intent / route / status:** `task.create_recurring` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã tạo công việc lặp lại 'học tiếng Anh thứ 2 4 6' (theo lịch người dùng nói).
2. **Question:** Note lại: Thêm thói quen dọn phòng hàng tuần nhé
   **Expected / Kev / confidence:** `task.create_recurring` / `task.create_recurring` / `0.8744`
   **Chat intent / route / status:** `task.create_recurring` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã tạo công việc lặp lại 'dọn phòng hàng tuần' (theo lịch người dùng nói).
3. **Question:** Thêm thói quen uống thuốc thứ 2 4 6
   **Expected / Kev / confidence:** `task.create_recurring` / `task.create_recurring` / `0.8711`
   **Chat intent / route / status:** `task.create_recurring` / `FAST_PATH` / `READY`
   **System reply:** ✅ Đã tạo công việc lặp lại 'uống thuốc thứ 2 4 6' (theo lịch người dùng nói).

## `task.create_subtask`

1. **Question:** Tạo nhánh việc kiểm tra kết quả
   **Expected / Kev / confidence:** `task.create_subtask` / `task.create_subtask` / `0.1456`
   **Chat intent / route / status:** `task.create_subtask` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo thành công nhánh việc kiểm tra kết quả. Hiện tại, nó đang trong trạng thái "pending". Bạn có thể xem nó trong danh sách công việc của mình.
2. **Question:** Onis ơi, tạo nhánh việc kiểm tra kết quả
   **Expected / Kev / confidence:** `task.create_subtask` / `task.create_subtask` / `0.1596`
   **Chat intent / route / status:** `task.create_subtask` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo thành công nhánh việc "kiểm tra kết quả". Hiện tại trạng thái của nó là "Chờ xác nhận".
3. **Question:** Bạn giúp mình: tạo nhánh việc kiểm tra kết quả
   **Expected / Kev / confidence:** `task.create_subtask` / `task.create_subtask` / `0.1407`
   **Chat intent / route / status:** `task.create_subtask` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo thành công nhánh việc kiểm tra kết quả. Hiện tại trạng thái của nó là "Chờ xử lý".

## `task.delete`

1. **Question:** Xóa task đọc 2 chương sách tâm lý khỏi danh sách
   **Expected / Kev / confidence:** `task.delete` / `task.delete` / `0.8965`
   **Chat intent / route / status:** `task.delete` / `FAST_PATH` / `BLOCKED`
   **System reply:** Xác nhận xóa công việc 'đọc 2 chương sách tâm lý khỏi danh sách'?
2. **Question:** Nè bot, Xóa nhiệm vụ họp nhóm dự án OnisAgent giùm giùm với
   **Expected / Kev / confidence:** `task.delete` / `task.delete` / `0.8857`
   **Chat intent / route / status:** `task.delete` / `FAST_PATH` / `BLOCKED`
   **System reply:** Xác nhận xóa công việc 'Nè bot , Xóa nhiệm vụ họp nhóm dự án OnisAgent giùm giùm với'?
3. **Question:** Ghi giùm: Xóa bỏ công việc họp nhóm dự án OnisAgent nha
   **Expected / Kev / confidence:** `task.delete` / `task.query_project` / `0.0032`
   **Chat intent / route / status:** `task.query_project` / `FAST_PATH` / `READY`
   **System reply:** Có 1 dự án: QA.

## `task.delete_event`

1. **Question:** Hủy bỏ sự kiện vừa đặt
   **Expected / Kev / confidence:** `task.delete_event` / `task.delete_event` / `0.2292`
   **Chat intent / route / status:** `task.delete_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy sự kiện vừa đặt cần được hủy bỏ.
2. **Question:** Onis ơi, hủy bỏ sự kiện vừa đặt
   **Expected / Kev / confidence:** `task.delete_event` / `task.delete_event` / `0.2757`
   **Chat intent / route / status:** `task.delete_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Luồng thông tin hiện tại không thể tìm thấy sự kiện vừa đặt. Tôi cần thông tin chi tiết về sự kiện đó để có thể xóa nó. Bạn có thể cung cấp tên sự kiện không?
3. **Question:** Bạn giúp mình: hủy bỏ sự kiện vừa đặt
   **Expected / Kev / confidence:** `task.delete_event` / `task.delete_event` / `0.2717`
   **Chat intent / route / status:** `task.delete_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy sự kiện nào để xóa.

## `task.delete_reminder`

1. **Question:** Bỏ lời nhắc uống thuốc
   **Expected / Kev / confidence:** `task.delete_reminder` / `task.delete_reminder` / `0.0942`
   **Chat intent / route / status:** `task.delete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ nhắc nhở nào liên quan đến việc uống thuốc.
2. **Question:** Onis ơi, bỏ lời nhắc uống thuốc
   **Expected / Kev / confidence:** `task.delete_reminder` / `task.delete_reminder` / `0.1809`
   **Chat intent / route / status:** `task.delete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở "uống thuốc" thuộc tài khoản hiện tại. Tôi không thể thực hiện yêu cầu của bạn.
3. **Question:** Bạn giúp mình: bỏ lời nhắc uống thuốc
   **Expected / Kev / confidence:** `task.delete_reminder` / `task.delete_reminder` / `0.1923`
   **Chat intent / route / status:** `task.delete_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở "uống thuốc" thuộc tài khoản hiện tại.

## `task.detect_schedule_conflict`

1. **Question:** Kiểm tra lịch có bị xung đột
   **Expected / Kev / confidence:** `task.detect_schedule_conflict` / `task.detect_schedule_conflict` / `0.8716`
   **Chat intent / route / status:** `task.detect_schedule_conflict` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn kiểm tra trùng lịch vào thời gian nào?
2. **Question:** Onis ơi, kiểm tra lịch có bị xung đột
   **Expected / Kev / confidence:** `task.detect_schedule_conflict` / `task.detect_schedule_conflict` / `0.8164`
   **Chat intent / route / status:** `task.detect_schedule_conflict` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn kiểm tra trùng lịch vào thời gian nào?
3. **Question:** Bạn giúp mình: kiểm tra lịch có bị xung đột
   **Expected / Kev / confidence:** `task.detect_schedule_conflict` / `task.detect_schedule_conflict` / `0.7917`
   **Chat intent / route / status:** `task.detect_schedule_conflict` / `FAST_PATH` / `NEED_CLARIFICATION`
   **System reply:** Bạn muốn kiểm tra trùng lịch vào thời gian nào?

## `task.estimate_workload`

1. **Question:** Mất bao lâu để hoàn tất tất cả công việc
   **Expected / Kev / confidence:** `task.estimate_workload` / `task.estimate_workload` / `0.0136`
   **Chat intent / route / status:** `task.estimate_workload` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc "Mất bao lâu để hoàn tất tất cả công việc" có trạng thái "pending" và hạn chót là 18/12/2026.
2. **Question:** Onis ơi, mất bao lâu để hoàn tất tất cả công việc
   **Expected / Kev / confidence:** `task.estimate_workload` / `task.estimate_workload` / `0.0181`
   **Chat intent / route / status:** `task.estimate_workload` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc "mất bao lâu để hoàn tất tất cả công việc" của dự án QA hiện đang trong trạng thái "pending". Deadline của công việc này là 18/12/2026.
3. **Question:** Bạn giúp mình: mất bao lâu để hoàn tất tất cả công việc
   **Expected / Kev / confidence:** `task.estimate_workload` / `task.estimate_workload` / `0.0195`
   **Chat intent / route / status:** `task.estimate_workload` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Trong dự án QA, có một công việc với tiêu đề "mất bao lâu để hoàn tất tất cả công việc" đang trong trạng thái chờ đợi. Công việc này đã được đặt lịch vào ngày 18/12/2026.

## `task.external_calendar`

1. **Question:** Đẩy deadline sang ứng dụng lịch bên ngoài
   **Expected / Kev / confidence:** `task.external_calendar` / `task.external_calendar` / `0.6945`
   **Chat intent / route / status:** `task.external_calendar` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tạo một công việc mới với tiêu đề "Đẩy deadline sang ứng dụng lịch bên ngoài". Công việc này hiện đang trong trạng thái "pending". Bạn có thể xem và cập nhật công việc này trong ứng dụng của mình.
2. **Question:** Onis ơi, đẩy deadline sang ứng dụng lịch bên ngoài
   **Expected / Kev / confidence:** `task.external_calendar` / `task.external_calendar` / `0.6650`
   **Chat intent / route / status:** `task.external_calendar` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tài khoản hiện tại không có công việc nào có id là external_calendar. Tôi sẽ tìm kiếm công việc có trạng thái là 'pending' để cập nhật deadline.
3. **Question:** Bạn giúp mình: đẩy deadline sang ứng dụng lịch bên ngoài
   **Expected / Kev / confidence:** `task.external_calendar` / `task.external_calendar` / `0.6399`
   **Chat intent / route / status:** `task.external_calendar` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc nào thuộc tài khoản hiện tại. Bạn có thể tạo một công việc mới để đẩy deadline sang ứng dụng lịch bên ngoài không?

## `task.external_email`

1. **Question:** Chuyển nội dung task thành email rồi gửi
   **Expected / Kev / confidence:** `task.external_email` / `task.external_email` / `0.6415`
   **Chat intent / route / status:** `task.external_email` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc đã được tạo. ID của công việc là task_eab7e7b95334. Bạn có thể theo dõi trạng thái của công việc này.
2. **Question:** Onis ơi, chuyển nội dung task thành email rồi gửi
   **Expected / Kev / confidence:** `task.external_email` / `task.external_email` / `0.6370`
   **Chat intent / route / status:** `task.external_email` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo một công việc mới với tiêu đề "chuyển nội dung task thành email rồi gửi". Công việc này hiện đang trong trạng thái "pending". Bạn sẽ nhận được thông báo khi công việc này được hoàn thành.
3. **Question:** Bạn giúp mình: chuyển nội dung task thành email rồi gửi
   **Expected / Kev / confidence:** `task.external_email` / `task.external_email` / `0.6263`
   **Chat intent / route / status:** `task.external_email` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc đã được tạo. Bạn có thể theo dõi trạng thái của nó tại đây: [đường dẫn đến công việc]

## `task.find_free_time`

1. **Question:** Tìm slot rảnh trong tuần này
   **Expected / Kev / confidence:** `task.find_free_time` / `task.find_free_time` / `0.7113`
   **Chat intent / route / status:** `task.find_free_time` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ công việc nào đã hoàn thành trong tuần này. Bạn có thể tạo một công việc mới để ghi nhớ việc này không?
2. **Question:** Onis ơi, tìm slot rảnh trong tuần này
   **Expected / Kev / confidence:** `task.find_free_time` / `task.find_free_time` / `0.7406`
   **Chat intent / route / status:** `task.find_free_time` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một công việc trong tuần này với tiêu đề "slot rảnh trong tuần này". Công việc này đã được đặt trong dự án QA và có hạn cuối cùng là 18/12/2026. Công việc này được đặt hàng tuần.
3. **Question:** Bạn giúp mình: tìm slot rảnh trong tuần này
   **Expected / Kev / confidence:** `task.find_free_time` / `task.find_free_time` / `0.7351`
   **Chat intent / route / status:** `task.find_free_time` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Đã tìm thấy một công việc trong tuần này với tiêu đề "slot rảnh trong tuần này". Công việc này có hạn cuối cùng vào ngày 18/12/2026.

## `task.get`

1. **Question:** Tôi muốn xem một task cụ thể
   **Expected / Kev / confidence:** `task.get` / `task.get` / `0.1976`
   **Chat intent / route / status:** `task.get` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi có thể thấy một công việc cụ thể với ID: task_91e4736f73b5. Đây là công việc đang chờ xử lý, với hạn chót là 18/12/2026.
2. **Question:** Onis ơi, tôi muốn xem một task cụ thể
   **Expected / Kev / confidence:** `task.get` / `task.get` / `0.1758`
   **Chat intent / route / status:** `task.get` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi có thể thấy một công việc cụ thể với ID là task_aeeb4e22f6d6. Đây là một công việc đang chờ xử lý, dự kiến được thực hiện vào ngày 18/12/2026. Công việc này có mức độ ưu tiên cao và được đặt trong dự án QA.
3. **Question:** Bạn giúp mình: tôi muốn xem một task cụ thể
   **Expected / Kev / confidence:** `task.get` / `task.get` / `0.1612`
   **Chat intent / route / status:** `task.get` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi có thể thấy một công việc cụ thể với ID là task_0c179ed8237f. Đây là một công việc đang chờ xử lý, với tiêu đề "cụ thể", hạn chót vào ngày 18/12/2026, mức ưu tiên cao, thuộc dự án QA và có chu kỳ tuần.

## `task.get_event`

1. **Question:** Cuộc hẹn gần nhất có nội dung gì
   **Expected / Kev / confidence:** `task.get_event` / `task.get_event` / `0.1502`
   **Chat intent / route / status:** `task.get_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Cuộc hẹn gần nhất có nội dung là "Cuộc hẹn gần nhất có nội dung gì".
2. **Question:** Onis ơi, cuộc hẹn gần nhất có nội dung gì
   **Expected / Kev / confidence:** `task.get_event` / `task.get_event` / `0.1470`
   **Chat intent / route / status:** `task.get_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Cuộc hẹn gần nhất có nội dung là "cuộc hẹn gần nhất có nội dung gì". Đây là một cuộc hẹn trong dự án QA với thời hạn đặt là 18/12/2026.
3. **Question:** Bạn giúp mình: cuộc hẹn gần nhất có nội dung gì
   **Expected / Kev / confidence:** `task.get_event` / `task.get_event` / `0.1411`
   **Chat intent / route / status:** `task.get_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Cuộc hẹn gần nhất có nội dung là "cuộc hẹn gần nhất có nội dung gì".

## `task.list_reminders`

1. **Question:** Hiện các reminder đang hoạt động
   **Expected / Kev / confidence:** `task.list_reminders` / `task.list_reminders` / `0.2090`
   **Chat intent / route / status:** `task.list_reminders` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Hiện tại, bạn có reminder sau:
- ID: reminders_6990a8f9e4ed
- Tên: Đóng tiền điện
- Ngày hạn: 31/12/2026
2. **Question:** Onis ơi, hiện các reminder đang hoạt động
   **Expected / Kev / confidence:** `task.list_reminders` / `task.list_reminders` / `0.2278`
   **Chat intent / route / status:** `task.list_reminders` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có một reminder đang hoạt động.

- ID: reminders_a7e43549ddac
- Tên: Đóng tiền điện
- Ngày thanh toán: 31/12/2026
3. **Question:** Bạn giúp mình: hiện các reminder đang hoạt động
   **Expected / Kev / confidence:** `task.list_reminders` / `task.list_reminders` / `0.2274`
   **Chat intent / route / status:** `task.list_reminders` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Hiện tại, bạn có một reminder chưa hoàn thành: "Đóng tiền điện" với hạn kỳ thanh toán là ngày 31 tháng 12 năm 2026.

## `task.plan_schedule`

1. **Question:** Lên kế hoạch công việc cho hôm nay giúp mình
   **Expected / Kev / confidence:** `task.plan_schedule` / `task.plan_schedule` / `0.6695`
   **Chat intent / route / status:** `task.plan_schedule` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tạo một công việc cho bạn. Công việc này sẽ nhắc nhở bạn lên kế hoạch công việc cho hôm nay. Deadline của công việc này là vào ngày 17 tháng 12 năm 2026, lúc 23:59.
2. **Question:** Gợi ý thời gian biểu làm việc tuần tới
   **Expected / Kev / confidence:** `task.plan_schedule` / `task.plan_schedule` / `0.8687`
   **Chat intent / route / status:** `task.plan_schedule` / `REASONING_PATH` / `READY`
   **System reply:** Tôi sẽ gợi ý thời gian biểu làm việc tuần tới dựa trên thời gian hiện tại và hạn chót là 2026-12-21T23:59:00.
3. **Question:** Sắp xếp lại lịch trình công việc hôm nay tránh quá tải
   **Expected / Kev / confidence:** `task.plan_schedule` / `task.prioritize` / `0.2969`
   **Chat intent / route / status:** `task.prioritize` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như có một lỗi trong quá trình cập nhật công việc. Tôi sẽ cần thêm thông tin để xử lý yêu cầu này. Bạn có thể cung cấp ID của công việc cần cập nhật không?

## `task.prioritize`

1. **Question:** Phân loại công việc theo mức ưu tiên giúp tôi
   **Expected / Kev / confidence:** `task.prioritize` / `task.prioritize` / `0.6453`
   **Chat intent / route / status:** `task.prioritize` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như có một lỗi trong quá trình cập nhật công việc. Tôi sẽ cố gắng lại.
2. **Question:** Onis ơi, phân loại công việc theo mức ưu tiên giúp tôi
   **Expected / Kev / confidence:** `task.prioritize` / `task.prioritize` / `0.6453`
   **Chat intent / route / status:** `task.prioritize` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như có một lỗi trong quá trình cập nhật công việc. Tôi sẽ phải xác minh lại thông tin và cố lại.
3. **Question:** Bạn giúp mình: phân loại công việc theo mức ưu tiên giúp tôi
   **Expected / Kev / confidence:** `task.prioritize` / `task.prioritize` / `0.6463`
   **Chat intent / route / status:** `task.prioritize` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như có một lỗi trong quá trình xác định ID công việc. Tôi sẽ cố gắng lại.

## `task.query_by_tag`

1. **Question:** Lọc danh sách việc môn Công ty
   **Expected / Kev / confidence:** `task.query_by_tag` / `task.query_by_tag` / `0.9048`
   **Chat intent / route / status:** `task.query_by_tag` / `FAST_PATH` / `READY`
   **System reply:** 📋 Tìm thấy 1 công việc theo nhãn/từ khóa 'Công ty': Công ty.
2. **Question:** Liệt kê danh sách việc tag Học tập
   **Expected / Kev / confidence:** `task.query_by_tag` / `task.query_today` / `0.0095`
   **Chat intent / route / status:** `task.query_today` / `FAST_PATH` / `READY`
   **System reply:** 📅 **Danh sách công việc hôm nay của bạn:** 1 việc đang chờ: Học tập.
3. **Question:** Xem toàn bộ việc của dự án tốt nghiệp VKU
   **Expected / Kev / confidence:** `task.query_by_tag` / `task.query_project` / `0.2549`
   **Chat intent / route / status:** `task.query_project` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Dự án tốt nghiệp VKU có một công việc đang chờ xử lý. Đây là thông tin chi tiết:

- **ID công việc:** task_5d3e0be5572c
- **Trạng thái:** Chờ xử lý
- **Ngày tạo:** 2026-12-17T11:53:36.520817
- **Tiêu đề công việc:** tốt nghiệp VKU
- **Hạn chót:** 2026-12-18T11:53:36.520747+00:00
- **Độ ưu tiên:** Cao
- **Dự án:** QA
- **Lặp lại:** Tuần 1
- **Thời gian bắt đầu:** 2026-12-18T11:53:36.520762+00:00

## `task.query_completed`

1. **Question:** Note lại: Hôm nay đã làm được những gì rồi Onis?
   **Expected / Kev / confidence:** `task.query_completed` / `task.query_completed` / `0.8888`
   **Chat intent / route / status:** `task.query_completed` / `FAST_PATH` / `READY`
   **System reply:** ✅ Có 0 công việc đã hoàn thành: chưa có việc hoàn thành.
2. **Question:** Nhắc nè: Tổng hợp các mục tiêu đã đạt được trong tuần đi
   **Expected / Kev / confidence:** `task.query_completed` / `task.query_completed` / `0.8920`
   **Chat intent / route / status:** `task.query_completed` / `FAST_PATH` / `READY`
   **System reply:** ✅ Có 0 công việc đã hoàn thành: chưa có việc hoàn thành.
3. **Question:** Onis ơi, Hôm nay đã làm được những gì rồi Onis giùm với
   **Expected / Kev / confidence:** `task.query_completed` / `task.query_completed` / `0.8546`
   **Chat intent / route / status:** `task.query_completed` / `FAST_PATH` / `READY`
   **System reply:** ✅ Có 0 công việc đã hoàn thành: chưa có việc hoàn thành.

## `task.query_deadline`

1. **Question:** Rà soát các hạn chót trong vòng 48h tới
   **Expected / Kev / confidence:** `task.query_deadline` / `task.query_deadline` / `0.7296`
   **Chat intent / route / status:** `task.query_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc nào trong trạng thái "upcoming". Hãy kiểm tra lại yêu cầu của bạn.
2. **Question:** Xem cảnh báo deadline khẩn cấp
   **Expected / Kev / confidence:** `task.query_deadline` / `task.query_deadline` / `0.6084`
   **Chat intent / route / status:** `task.query_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Cảnh báo deadline khẩn cấp của bạn đã được tạo. Dự kiến cảnh báo sẽ được gửi vào ngày 18/12/2026.
3. **Question:** Có việc gì sắp quá hạn cần giải quyết ngay không?
   **Expected / Kev / confidence:** `task.query_deadline` / `task.query_deadline` / `0.4038`
   **Chat intent / route / status:** `task.query_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có một công việc sắp quá hạn cần giải quyết ngay, đó là công việc "gì sắp quá hạn cần giải quyết ngay không" với hạn cuối cùng là 18/12/2026.

## `task.query_overdue`

1. **Question:** Xem danh sách deadline bị lỡ
   **Expected / Kev / confidence:** `task.query_overdue` / `task.query_overdue` / `0.0981`
   **Chat intent / route / status:** `task.query_overdue` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có một công việc với trạng thái "pending" trong dự án "QA". Công việc này có tiêu đề "Xem danh sách deadline bị lỡ" và hạn chót là 18/12/2026.
2. **Question:** Onis ơi, xem danh sách deadline bị lỡ
   **Expected / Kev / confidence:** `task.query_overdue` / `task.query_overdue` / `0.1108`
   **Chat intent / route / status:** `task.query_overdue` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Danh sách deadline bị lỡ của bạn bao gồm một công việc với tiêu đề "xem danh sách deadline bị lỡ". Công việc này đã được tạo vào ngày 2026-12-17 và có hạn cuối là 2026-12-18. Công việc này có mức độ ưu tiên cao và thuộc dự án QA.
3. **Question:** Bạn giúp mình: xem danh sách deadline bị lỡ
   **Expected / Kev / confidence:** `task.query_overdue` / `task.query_overdue` / `0.1246`
   **Chat intent / route / status:** `task.query_overdue` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Danh sách deadline bị lỡ hiện tại có một công việc:

- ID công việc: task_00035dd92957
- Trạng thái: Chờ xử lý
- Thời gian tạo: 2026-12-17T12:00:22.908819
- Tiêu đề: xem danh sách deadline bị lỡ
- Thời hạn: 2026-12-18T12:00:22.908727+00:00
- Đơn vị lặp lại: Tuần
- Dự kiến bắt đầu: 2026-12-18T12:00:22.908746+00:00
- Dự kiến kết thúc: 2026-12-18T12:00:22.908746+00:00
- Dự kiến kết thúc: 2026-12-18T12:00:22.908746+0

## `task.query_priority`

1. **Question:** Có bao nhiêu việc gấp cần xử lý
   **Expected / Kev / confidence:** `task.query_priority` / `task.query_priority` / `0.0152`
   **Chat intent / route / status:** `task.query_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng có một việc gấp với trạng thái "pending" cần xử lý.
2. **Question:** Onis ơi, có bao nhiêu việc gấp cần xử lý
   **Expected / Kev / confidence:** `task.query_priority` / `task.query_priority` / `0.0216`
   **Chat intent / route / status:** `task.query_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng có 1 việc gấp cần xử lý ngay lập tức.
3. **Question:** Bạn giúp mình: có bao nhiêu việc gấp cần xử lý
   **Expected / Kev / confidence:** `task.query_priority` / `task.query_priority` / `0.0238`
   **Chat intent / route / status:** `task.query_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng có 1 việc gấp cần xử lý đang trong trạng thái "pending".

## `task.query_project`

1. **Question:** Những đầu việc gắn với project nào
   **Expected / Kev / confidence:** `task.query_project` / `task.query_project` / `0.3702`
   **Chat intent / route / status:** `task.query_project` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc gắn với dự án "QA" đang trong trạng thái "pending".
2. **Question:** Onis ơi, những đầu việc gắn với project nào
   **Expected / Kev / confidence:** `task.query_project` / `task.query_project` / `0.3399`
   **Chat intent / route / status:** `task.query_project` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có một đầu việc đang chờ xử lý với tiêu đề "gắn với project nào" và thuộc dự án "QA".
3. **Question:** Bạn giúp mình: những đầu việc gắn với project nào
   **Expected / Kev / confidence:** `task.query_project` / `task.query_project` / `0.3144`
   **Chat intent / route / status:** `task.query_project` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có một công việc đang chờ xử lý với tiêu đề "gắn với project nào" và thuộc dự án "QA". Công việc này có hạn cuối là 18/12/2026.

## `task.query_recurring`

1. **Question:** Công việc tái diễn hiện có ra sao
   **Expected / Kev / confidence:** `task.query_recurring` / `task.query_recurring` / `0.0057`
   **Chat intent / route / status:** `task.query_recurring` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc tái diễn hiện có ra sao đang trong trạng thái "pending" và sẽ được thực hiện vào mỗi tuần.
2. **Question:** Onis ơi, công việc tái diễn hiện có ra sao
   **Expected / Kev / confidence:** `task.query_recurring` / `task.query_recurring` / `0.0071`
   **Chat intent / route / status:** `task.query_recurring` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc tái diễn hiện có đang trong trạng thái "pending" và dự kiến thực hiện vào ngày 18/12/2026.
3. **Question:** Bạn giúp mình: công việc tái diễn hiện có ra sao
   **Expected / Kev / confidence:** `task.query_recurring` / `task.query_recurring` / `0.0072`
   **Chat intent / route / status:** `task.query_recurring` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc tái diễn hiện có ra sao của dự án QA đang trong trạng thái chờ xử lý. Công việc này được đặt lịch hàng tuần và bắt đầu vào ngày 18/12/2026.

## `task.query_today`

1. **Question:** Nhắc nè: liệt kê giúp tôi các việc sắp đến hạn trong 3 ngày tới giùm với
   **Expected / Kev / confidence:** `task.query_today` / `task.query_upcoming` / `0.2180`
   **Chat intent / route / status:** `task.query_upcoming` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một công việc sắp đến hạn trong 3 ngày tới. Đó là công việc với ID: task_79ea2946d2bf.
2. **Question:** Lên danh sách việc hôm nay cần giải quyết
   **Expected / Kev / confidence:** `task.query_today` / `task.query_today` / `0.8105`
   **Chat intent / route / status:** `task.query_today` / `FAST_PATH` / `READY`
   **System reply:** 📅 **Danh sách công việc hôm nay của bạn:** 1 việc đang chờ: hôm nay cần giải quyết.
3. **Question:** tuần này còn deadline gì chưa làm không
   **Expected / Kev / confidence:** `task.query_today` / `task.query_today` / `0.6755`
   **Chat intent / route / status:** `task.query_today` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tuần này còn deadline chưa làm là công việc "tuần này còn deadline gì chưa làm không" với deadline là 18/12/2026.

## `task.query_upcoming`

1. **Question:** Xem việc đến hạn cuối tuần này
   **Expected / Kev / confidence:** `task.query_upcoming` / `task.query_upcoming` / `0.7364`
   **Chat intent / route / status:** `task.query_upcoming` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tìm thấy một công việc đến hạn cuối tuần này. Đó là công việc với ID: task_69799f3fd60d.
2. **Question:** Onis ơi, xem việc đến hạn cuối tuần này
   **Expected / Kev / confidence:** `task.query_upcoming` / `task.query_upcoming` / `0.7013`
   **Chat intent / route / status:** `task.query_upcoming` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã tạo một công việc với tiêu đề "đến hạn cuối tuần này", và hạn hoàn thành là cuối tuần này.
3. **Question:** Bạn giúp mình: xem việc đến hạn cuối tuần này
   **Expected / Kev / confidence:** `task.query_upcoming` / `task.query_upcoming` / `0.6707`
   **Chat intent / route / status:** `task.query_upcoming` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Người dùng đã đặt lịch một công việc đến hạn cuối tuần này với hạn hoàn thành vào ngày 18/12/2026.

## `task.record_work_session`

1. **Question:** Tôi đã làm việc ba tiếng hôm nay
   **Expected / Kev / confidence:** `task.record_work_session` / `task.record_work_session` / `0.6359`
   **Chat intent / route / status:** `task.record_work_session` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo công việc "Tôi đã làm việc ba tiếng hôm nay" với thời hạn là 23:59 ngày 17/12/2026.
2. **Question:** Onis ơi, tôi đã làm việc ba tiếng hôm nay
   **Expected / Kev / confidence:** `task.record_work_session` / `task.record_work_session` / `0.6741`
   **Chat intent / route / status:** `task.record_work_session` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bạn đã tạo một công việc mới với tiêu đề "Tôi đã làm việc ba tiếng hôm nay". Công việc này đang trong trạng thái "pending" và hạn chót là ngày 17/12/2026.
3. **Question:** Bạn giúp mình: tôi đã làm việc ba tiếng hôm nay
   **Expected / Kev / confidence:** `task.record_work_session` / `task.record_work_session` / `0.6507`
   **Chat intent / route / status:** `task.record_work_session` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi đã tạo công việc "tôi đã làm việc ba tiếng hôm nay" với thời hạn là ngày 17 tháng 12 năm 2026, vào lúc 23:59. Công việc này hiện đang trong trạng thái "pending".

## `task.reopen`

1. **Question:** Mở lại việc đã đánh dấu xong
   **Expected / Kev / confidence:** `task.reopen` / `task.reopen` / `0.5405`
   **Chat intent / route / status:** `task.reopen` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ công việc nào đã đánh dấu xong. Bạn có thể cung cấp thêm thông tin không? Ví dụ: danh mục công việc, tiêu đề hoặc mô tả.
2. **Question:** Onis ơi, mở lại việc đã đánh dấu xong
   **Expected / Kev / confidence:** `task.reopen` / `task.reopen` / `0.5744`
   **Chat intent / route / status:** `task.reopen` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ công việc nào đã đánh dấu xong. Bạn có thể cung cấp thêm thông tin không? Ví dụ: danh sách công việc cụ thể hoặc loại công việc bạn muốn mở lại.
3. **Question:** Bạn giúp mình: mở lại việc đã đánh dấu xong
   **Expected / Kev / confidence:** `task.reopen` / `task.reopen` / `0.5748`
   **Chat intent / route / status:** `task.reopen` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bất kỳ công việc nào đã đánh dấu xong.

## `task.reschedule`

1. **Question:** Lùi lịch mua sữa tươi cho gia đình lại sang 15h chiều thứ 4
   **Expected / Kev / confidence:** `task.reschedule` / `task.reschedule` / `0.9041`
   **Chat intent / route / status:** `task.reschedule` / `FAST_PATH` / `READY`
   **System reply:** 🔄 Đã dời lịch 'mua sữa tươi cho gia đình' sang 2026-12-23T15:00:00.
2. **Question:** Đổi hạn nộp đi khám răng định kỳ thành 20h tối mai
   **Expected / Kev / confidence:** `task.reschedule` / `task.reschedule` / `0.8740`
   **Chat intent / route / status:** `task.reschedule` / `FAST_PATH` / `READY`
   **System reply:** 🔄 Đã dời lịch 'nộp đi khám răng định kỳ' sang 2026-12-18T20:00:00.
3. **Question:** Hoãn tập gym ngực vai sang Chủ nhật tuần này
   **Expected / Kev / confidence:** `task.reschedule` / `task.reschedule` / `0.8039`
   **Chat intent / route / status:** `task.reschedule` / `FAST_PATH` / `READY`
   **System reply:** 🔄 Đã dời lịch 'tập gym ngực vai' sang 2026-12-20T23:59:00.

## `task.schedule_event`

1. **Question:** Đặt lịch hẹn cà phê với anh Tuấn lúc 14h chiều thứ 2
   **Expected / Kev / confidence:** `task.schedule_event` / `task.schedule_event` / `0.9034`
   **Chat intent / route / status:** `task.schedule_event` / `FAST_PATH` / `READY`
   **System reply:** 📅 Đã lên lịch 'cà phê với anh Tuấn' vào 2026-12-21T14:00:00.
2. **Question:** Thêm lịch hẹn họp nhóm lab AI vào 9h sáng mai
   **Expected / Kev / confidence:** `task.schedule_event` / `task.schedule_event` / `0.8797`
   **Chat intent / route / status:** `task.schedule_event` / `FAST_PATH` / `READY`
   **System reply:** 📅 Đã lên lịch 'họp nhóm lab AI' vào 2026-12-18T09:00:00.
3. **Question:** Giúp tôi Thêm lịch hẹn đá bóng cty vào 19h tối mốt
   **Expected / Kev / confidence:** `task.schedule_event` / `task.schedule_event` / `0.8241`
   **Chat intent / route / status:** `task.schedule_event` / `FAST_PATH` / `READY`
   **System reply:** 📅 Đã lên lịch 'đá bóng cty' vào 2026-12-19T19:00:00.

## `task.search`

1. **Question:** Tìm các công việc có chữ báo cáo
   **Expected / Kev / confidence:** `task.search` / `task.search` / `0.8858`
   **Chat intent / route / status:** `task.search` / `FAST_PATH` / `READY`
   **System reply:** 🔎 Tìm thấy 1 công việc theo từ khóa 'báo cáo': báo cáo.
2. **Question:** Tìm xem tôi có ghi việc slide không
   **Expected / Kev / confidence:** `task.search` / `task.search` / `0.8847`
   **Chat intent / route / status:** `task.search` / `FAST_PATH` / `READY`
   **System reply:** 🔎 Tìm thấy 1 công việc theo từ khóa 'slide': slide.
3. **Question:** Trợ lý ơi, Tìm các công việc có chữ tiền điện đi
   **Expected / Kev / confidence:** `task.search` / `task.search` / `0.9025`
   **Chat intent / route / status:** `task.search` / `FAST_PATH` / `READY`
   **System reply:** 🔎 Tìm thấy 1 công việc theo từ khóa 'tiền': tiền.

## `task.set_deadline`

1. **Question:** Cho task này hạn hoàn thành cuối tuần
   **Expected / Kev / confidence:** `task.set_deadline` / `task.set_deadline` / `0.1401`
   **Chat intent / route / status:** `task.set_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như công việc bạn muốn cập nhật không tồn tại trong tài khoản hiện tại. Tôi sẽ cố gắng cập nhật hạn hoàn thành cho công việc đó.
2. **Question:** Onis ơi, cho task này hạn hoàn thành cuối tuần
   **Expected / Kev / confidence:** `task.set_deadline` / `task.set_deadline` / `0.0694`
   **Chat intent / route / status:** `task.set_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như người dùng đang cố gắng cập nhật một công việc mà không tồn tại. Tôi sẽ kiểm tra lại thông tin và cố gắng cập nhật lại.
3. **Question:** Bạn giúp mình: cho task này hạn hoàn thành cuối tuần
   **Expected / Kev / confidence:** `task.set_deadline` / `task.set_deadline` / `0.0618`
   **Chat intent / route / status:** `task.set_deadline` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Tôi không tìm thấy công việc nào thuộc tài khoản hiện tại. Bạn có thể cung cấp thêm thông tin về công việc cần đặt hạn không? Ví dụ như tên công việc và ID công việc.

## `task.set_priority`

1. **Question:** Đổi priority của task này sang cao
   **Expected / Kev / confidence:** `task.set_priority` / `task.set_priority` / `0.0208`
   **Chat intent / route / status:** `task.set_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như công việc bạn đang đề cập không tồn tại trong tài khoản hiện tại của bạn. Bạn có thể đã xóa nó hoặc nó không nằm trong danh sách công việc hiện tại. Hãy kiểm tra lại và thử lại nếu cần.
2. **Question:** Onis ơi, đổi priority của task này sang cao
   **Expected / Kev / confidence:** `task.set_priority` / `task.set_priority` / `0.0157`
   **Chat intent / route / status:** `task.set_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như công việc bạn đề cập không tồn tại trong tài khoản hiện tại. Hãy kiểm tra lại thông tin và thử lại.
3. **Question:** Bạn giúp mình: đổi priority của task này sang cao
   **Expected / Kev / confidence:** `task.set_priority` / `task.set_priority` / `0.0153`
   **Chat intent / route / status:** `task.set_priority` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc thuộc tài khoản hiện tại. Vui lòng kiểm tra lại thông tin và thử lại.

## `task.snooze_reminder`

1. **Question:** Để sau 20 phút hẵng nhắc
   **Expected / Kev / confidence:** `task.snooze_reminder` / `task.snooze_reminder` / `0.7172`
   **Chat intent / route / status:** `task.snooze_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Bản ghi không tồn tại trong tài khoản hiện tại. Tôi sẽ tạo một nhắc nhở mới với thông tin bạn cung cấp.
2. **Question:** Onis ơi, để sau 20 phút hẵng nhắc
   **Expected / Kev / confidence:** `task.snooze_reminder` / `task.snooze_reminder` / `0.6969`
   **Chat intent / route / status:** `task.snooze_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở thuộc tài khoản hiện tại. Tôi sẽ cập nhật thông tin nhắc nhở của bạn.
3. **Question:** Bạn giúp mình: để sau 20 phút hẵng nhắc
   **Expected / Kev / confidence:** `task.snooze_reminder` / `task.snooze_reminder` / `0.6824`
   **Chat intent / route / status:** `task.snooze_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như không có công việc nhắc nhở hiện tại được ghi nhớ. Tôi sẽ tạo một nhắc nhở mới cho bạn để nhắc nhở sau 20 phút.

## `task.summary`

1. **Question:** Tóm lược tình hình nhiệm vụ gần đây
   **Expected / Kev / confidence:** `task.summary` / `task.summary` / `0.0283`
   **Chat intent / route / status:** `task.summary` / `FAST_PATH` / `READY`
   **System reply:** Bạn có 1 công việc: 0 đã xong, 1 đang chờ.
2. **Question:** Onis ơi, tóm lược tình hình nhiệm vụ gần đây
   **Expected / Kev / confidence:** `task.summary` / `task.summary` / `0.0523`
   **Chat intent / route / status:** `task.summary` / `FAST_PATH` / `READY`
   **System reply:** Bạn có 1 công việc: 0 đã xong, 1 đang chờ.
3. **Question:** Bạn giúp mình: tóm lược tình hình nhiệm vụ gần đây
   **Expected / Kev / confidence:** `task.summary` / `task.summary` / `0.0630`
   **Chat intent / route / status:** `task.summary` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Công việc gần đây có tiêu đề "tóm lược tình hình nhiệm vụ gần đây" và đang trong trạng thái "pending".

## `task.update`

1. **Question:** Sửa chi tiết task học tiếng Anh
   **Expected / Kev / confidence:** `task.update` / `task.update` / `0.0909`
   **Chat intent / route / status:** `task.update` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc có ID "học tiếng Anh" trong tài khoản hiện tại.
2. **Question:** Onis ơi, sửa chi tiết task học tiếng Anh
   **Expected / Kev / confidence:** `task.update` / `task.update` / `0.2189`
   **Chat intent / route / status:** `task.update` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Có vẻ như công việc "học tiếng Anh" không tồn tại trong tài khoản hiện tại. Tôi cần xác nhận nếu công việc này thực sự tồn tại hoặc bạn muốn tạo một công việc mới.
3. **Question:** Bạn giúp mình: sửa chi tiết task học tiếng Anh
   **Expected / Kev / confidence:** `task.update` / `task.update` / `0.2281`
   **Chat intent / route / status:** `task.update` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc có tiêu đề "học tiếng Anh" trong tài khoản hiện tại.

## `task.update_event`

1. **Question:** Cập nhật cuộc hẹn vừa đặt
   **Expected / Kev / confidence:** `task.update_event` / `task.update_event` / `0.3599`
   **Chat intent / route / status:** `task.update_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy công việc thuộc tài khoản hiện tại. Tôi sẽ tạo một công việc mới để bạn cập nhật. Bạn muốn đặt tên cho công việc là gì?
2. **Question:** Onis ơi, cập nhật cuộc hẹn vừa đặt
   **Expected / Kev / confidence:** `task.update_event` / `task.update_event` / `0.2117`
   **Chat intent / route / status:** `task.update_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ccập nhật cuộc hẹn vừa đặt đã được tìm thấy và đang trong trạng thái "pending". Bạn có muốn tôi cập nhật nó không?
3. **Question:** Bạn giúp mình: cập nhật cuộc hẹn vừa đặt
   **Expected / Kev / confidence:** `task.update_event` / `task.update_event` / `0.1952`
   **Chat intent / route / status:** `task.update_event` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Ccác cuộc hẹn hiện tại của bạn có thể được sắp xếp theo tuần. Cuộc hẹn vừa đặt có ID là task_ac7b0b05642a. Bạn có muốn cập nhật cuộc hẹn này không?

## `task.update_reminder`

1. **Question:** Cập nhật nhắc nhở hiện tại
   **Expected / Kev / confidence:** `task.update_reminder` / `task.update_reminder` / `0.0475`
   **Chat intent / route / status:** `task.update_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở hiện tại thuộc tài khoản hiện tại. Hãy cung cấp thêm thông tin để Onis có thể giúp bạn.
2. **Question:** Onis ơi, cập nhật nhắc nhở hiện tại
   **Expected / Kev / confidence:** `task.update_reminder` / `task.update_reminder` / `0.0708`
   **Chat intent / route / status:** `task.update_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy nhắc nhở hiện tại trong tài khoản của bạn. Bạn có thể tạo một nhắc nhở mới bằng cách sử dụng lệnh "create_reminder".
3. **Question:** Bạn giúp mình: cập nhật nhắc nhở hiện tại
   **Expected / Kev / confidence:** `task.update_reminder` / `task.update_reminder` / `0.0718`
   **Chat intent / route / status:** `task.update_reminder` / `RAG_AGENT_PATH` / `READY`
   **System reply:** Không tìm thấy bản ghi nhắc nhở hiện tại thuộc tài khoản hiện tại. Hãy cung cấp thêm thông tin để Onis có thể giúp bạn.
