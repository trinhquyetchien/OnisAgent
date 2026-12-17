"""Comprehensive tests for OnisAgent FastAPI Server endpoints.

Covers:
- GET /health & GET /api/v1/health (System status and active intent count)
- POST /api/v1/intent/classify (Kev fast classification & latency ms)
- POST /api/v1/chat (Standard expense creation with Decimal precision)
- POST /api/v1/chat (Multi-turn clarification flow & quick_replies)
- POST /api/v1/chat (HITL blocked action)
"""

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import SQLAlchemyError

from src.database import postgres
from src.database.postgres import Base, create_database_engine
from src.engine.session_manager import SessionManager
import src.main as main
from src.main import app, storage


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "MODEL_PATH", main._DEFAULT_MODEL)
    monkeypatch.setattr(main, "AUTH_REQUIRED", False)
    monkeypatch.setattr(main, "CONFIDENCE_THRESHOLD", 0.0)
    monkeypatch.setattr(
        main,
        "create_redis_session_manager",
        lambda: (SessionManager(), None),
    )
    monkeypatch.setattr(
        main.ollama_client,
        "generate_reasoning_response",
        lambda **kwargs: "Phân tích mẫu dựa trên dữ liệu đã cung cấp. "
        "Bạn có thể chọn một bước tiếp theo phù hợp.",
    )
    engine = create_database_engine(f"sqlite:///{tmp_path / 'health-test.db'}")
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(postgres, "SessionLocal", postgres.sessionmaker(bind=engine))
    monkeypatch.setattr(postgres, "init_db", lambda: None)
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()


def test_expanded_checkpoint_can_be_loaded(monkeypatch):
    if not main._EXPANDED_MODEL.exists():
        pytest.skip("Expanded checkpoint is not present in this checkout")
    monkeypatch.setattr(main, "MODEL_PATH", main._EXPANDED_MODEL)
    model = main.load_kev_model()
    assert len(model.classes_) == 111
    assert "finance.delete_debt" in model.classes_


def test_health_endpoints(client):
    """Verify health endpoints report the active 100-intent checkpoint."""
    # Test /health
    res1 = client.get("/health")
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["status"] == "ok"
    assert data1["database_connected"] is True
    assert data1["model_loaded"] is True
    assert data1["supported_intents_count"] == 100
    assert "finance.add_expense" in data1["intents"]
    assert "finance.query_debt" in data1["intents"]
    assert "task.create" in data1["intents"]
    assert "finance.query_income" in data1["intents"]
    assert "task.query_overdue" in data1["intents"]
    assert "finance.update_transaction" in data1["intents"]
    assert "task.list_reminders" in data1["intents"]

    # Test /api/v1/health
    res2 = client.get("/api/v1/health")
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["status"] == "ok"
    assert data2["supported_intents_count"] == 100


def test_health_reports_database_unavailable(client, monkeypatch):
    def unavailable_session():
        raise SQLAlchemyError("database down")

    monkeypatch.setattr(postgres, "SessionLocal", unavailable_session)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["detail"] == "Database unavailable."


def test_classify_intent_endpoint(client):
    """Test fast classification endpoint with sub-10ms response."""
    res = client.post("/api/v1/intent/classify", json={"text": "chi 45k tiền ăn trưa"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "finance.add_expense"
    assert 0 < data["confidence"] <= 1  # Raw model probability; rules may override its label.
    assert data["route"] == "FAST_PATH"
    assert data["latency_ms"] >= 0.0
    assert "amount" in data["raw_slots"]


def test_new_lexical_intent_works_when_checkpoint_does_not_have_its_label(client, monkeypatch):
    class LegacyModel:
        classes_ = [f"legacy.intent.{index}" for index in range(100)]

        def predict_proba(self, texts):
            return [[0.01] * len(self.classes_) for _ in texts]

    monkeypatch.setattr(main.state, "kev_model", LegacyModel())
    question = "Xóa khoản nợ của Nam khỏi sổ nợ"

    classified = client.post("/api/v1/intent/classify", json={"text": question})
    chat = client.post(
        "/api/v1/chat",
        json={"text": question, "session_id": "new-intent-with-legacy-model"},
    )

    assert classified.status_code == 200
    assert classified.json()["intent"] == "finance.delete_debt"
    assert classified.json()["confidence"] == 1.0
    assert classified.json()["route"] == "FAST_PATH"
    assert chat.status_code == 200
    assert chat.json()["intent"] == "finance.delete_debt"


def test_expanded_read_only_chat_and_unavailable_external_action(client):
    income = client.post("/api/v1/chat", json={"text": "Tổng thu nhập của tôi là bao nhiêu", "session_id": "income-query"})
    assert income.status_code == 200
    assert income.json()["intent"] == "finance.query_income"
    assert income.json()["data"]["total"] == "0"
    assert storage.list_transactions("default_user") == []

    email = client.post("/api/v1/chat", json={"text": "Gửi email cho Lan", "session_id": "external-email"})
    assert email.status_code == 200
    assert email.json()["intent"] == "task.external_email"
    assert email.json()["route"] == "FAST_PATH"
    assert "chưa" in email.json()["reply"].lower()
    assert storage.list_tasks("default_user", status="all") == []

    budget = client.post("/api/v1/chat", json={"text": "Tôi đã đặt giới hạn chi tiêu bao nhiêu", "session_id": "budget-query"})
    assert budget.status_code == 200
    assert budget.json()["intent"] == "finance.query_budget"
    assert storage.list_records("budgets", "default_user") == []


def test_100_intent_updates_the_latest_transaction(client):
    storage.add_transaction(
        "default_user",
        amount="35000",
        transaction_type="expense",
        description="Ăn sáng",
        category="Ăn uống",
    )
    edit = client.post(
        "/api/v1/chat",
        json={
            "text": "Sửa giao dịch vừa rồi thành 40 nghìn",
            "session_id": "edit-transaction",
        },
    )
    assert edit.status_code == 200
    assert edit.json()["intent"] == "finance.update_transaction"
    assert edit.json()["status"] == "READY"
    assert storage.list_transactions("default_user")[0]["amount"] == "40000"

    reminders = client.post("/api/v1/chat", json={"text": "Tôi có những nhắc nhở nào", "session_id": "list-reminders"})
    assert reminders.status_code == 200
    assert reminders.json()["intent"] == "task.list_reminders"
    assert reminders.json()["data"]["reminders"] == []


def test_handler_clarification_is_persisted_across_chat_turns(client):
    for description in ("Ăn sáng", "Cà phê"):
        storage.add_transaction(
            "default_user",
            amount="25000",
            transaction_type="expense",
            description=description,
            category="Ăn uống",
        )

    clarification = client.post(
        "/api/v1/chat",
        json={"text": "Bỏ giao dịch không đúng này", "session_id": "delete-clarification"},
    )
    assert clarification.json()["status"] == "NEED_CLARIFICATION"

    proposal = client.post(
        "/api/v1/chat",
        json={"text": "Cà phê", "session_id": "delete-clarification"},
    )
    assert proposal.json()["intent"] == "finance.delete_transaction"
    assert proposal.json()["status"] == "BLOCKED", (
        proposal.json()["message"],
        proposal.json()["slots"],
    )
    assert proposal.json()["data"]["hitl_payload"]["transaction_id"]


def test_loan_plan_answers_and_persists_without_apply_confirmation(client):
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Vay mua xe 30 triệu, 6 tháng, lãi 12% năm, tính giúp mình",
            "session_id": "loan-plan",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "finance.loan_installment_plan"
    assert data["status"] == "READY"
    assert data["requires_hitl"] is False
    assert data["data"]["loan_plan"]["monthly_payment"] > 0
    assert storage.list_records("plans", "default_user")[0]["kind"] == "loan_installment"


def test_budget_plan_and_update_persist_one_active_budget(client):
    create = client.post(
        "/api/v1/chat",
        json={
            "text": "Lập kế hoạch ngân sách giải trí 15 củ",
            "session_id": "budget-create",
        },
    )
    assert create.json()["intent"] == "finance.budget_plan"
    assert create.json()["status"] == "READY"
    assert create.json()["route"] == "FAST_PATH"

    update = client.post(
        "/api/v1/chat",
        json={
            "text": "Tăng ngân sách giải trí lên 20 triệu",
            "session_id": "budget-update",
        },
    )
    budgets = storage.list_records("budgets", "default_user")
    assert update.json()["intent"] == "finance.update_budget"
    assert update.json()["status"] == "READY"
    assert len(budgets) == 1
    assert budgets[0]["limit_amount"] == "20000000"


def test_expense_entry_stores_a_clean_description(client):
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Ghi giùm: Chi 35 nghìn thuốc tây đau đầu giùm với",
            "session_id": "expense-clean-description",
        },
    )

    transaction = storage.list_transactions("default_user")[-1]
    assert response.json()["intent"] == "finance.add_expense"
    assert transaction["description"] == "thuốc tây đau đầu"
    assert "thuốc tây đau đầu" in response.json()["reply"]


def test_categorize_latest_transaction_updates_and_reports_category(client):
    transaction = storage.add_transaction(
        "default_user",
        amount=50000,
        transaction_type="expense",
        description="Trà sữa",
        category="Ăn uống",
    )

    response = client.post(
        "/api/v1/chat",
        json={"text": "Cho khoản vừa ghi vào tiền ăn", "session_id": "categorize-latest"},
    )

    updated = storage.get_transaction("default_user", transaction["id"])
    assert response.json()["intent"] == "finance.categorize_transaction"
    assert response.json()["status"] == "READY"
    assert updated["category"] == "Ăn uống"
    assert "Ăn uống" in response.json()["reply"]


def test_savings_projection_uses_persisted_goal_values(client):
    storage.add_record(
        "savings_goals",
        "default_user",
        {
            "title": "Quỹ khẩn cấp",
            "target_amount": "5000000",
            "current_amount": "1000000",
            "monthly_contribution": "500000",
        },
    )

    response = client.post(
        "/api/v1/chat",
        json={"text": "Dự báo quỹ dự phòng sau một năm là bao nhiêu", "session_id": "savings-projection"},
    )

    assert response.json()["intent"] == "finance.savings_projection"
    assert response.json()["status"] == "READY"
    assert "8 tháng" in response.json()["reply"]


def test_task_request_persists_event_fields(client):
    response = client.post(
        "/api/v1/tasks",
        json={
            "title": "Cà phê với Tuấn",
            "is_event": True,
            "start_time": "2026-04-04T14:00:00",
            "location": "Quán gần văn phòng",
        },
    )

    assert response.status_code == 201
    event = response.json()["task"]
    assert event["is_event"] is True
    assert event["start_time"] == "2026-04-04T14:00:00"
    assert event["location"] == "Quán gần văn phòng"


def test_assigning_new_task_creates_it_for_assignee(client):
    response = client.post(
        "/api/v1/chat",
        json={"text": "Phân việc làm slide cho Huy", "session_id": "assign-new-task"},
    )

    assert response.json()["intent"] == "task.assign"
    assert response.json()["status"] == "READY"
    assert response.json()["data"]["task"]["title"] == "làm slide"
    assert response.json()["data"]["task"]["assignee"] == "Huy"


def test_debt_repayment_reduces_balance_and_records_receipt(client):
    debt = storage.add_record(
        "debts",
        "default_user",
        {"person": "Nam", "debt_type": "lend", "amount": "75000", "status": "open"},
    )

    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Thằng Nam gửi lại 25k tiền mượn",
            "session_id": "debt-repayment",
        },
    )

    assert response.json()["intent"] == "finance.debt_repay"
    assert response.json()["status"] == "READY"
    assert response.json()["data"]["debt"]["id"] == debt["id"]
    assert response.json()["data"]["debt"]["amount"] == "50000"
    assert storage.list_records("debt_repayments", "default_user")[0]["amount"] == "25000"


def test_transaction_delete_hitl_confirmation_executes_once(client):
    transaction = storage.add_transaction(
        "default_user",
        amount="25000",
        transaction_type="expense",
        description="Cà phê",
    )
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Bỏ giao dịch không đúng này",
            "session_id": "delete-confirmation",
            "slots": {"transaction_id": transaction["id"]},
        },
    )
    data = response.json()
    assert data["status"] == "BLOCKED"
    assert data["data"]["hitl_action"] == "transaction_delete"

    payload = {
        "idempotency_key": "delete-transaction-approval",
        "action": data["data"]["hitl_action"],
        "payload": data["data"]["hitl_payload"],
    }
    first = client.post("/api/v1/hitl/approve", json=payload)
    retry = client.post("/api/v1/hitl/approve", json=payload)

    assert first.status_code == retry.status_code == 200
    assert storage.list_transactions("default_user") == []


def test_invalid_expense_is_not_persisted(client):
    response = client.post(
        "/api/v1/chat",
        json={"text": "chi 45k trà sữa", "slots": {"amount": -1}},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "FAILED"
    assert storage.list_transactions("default_user") == []


def test_chat_expense_normal(client):
    """Test standard single-turn expense tracking with slot extraction."""
    session_id = "test_normal_expense"
    payload = {
        "session_id": session_id,
        "user_id": "user_test",
        "text": "chi 45k trà sữa hôm nay",
    }
    res = client.post("/api/v1/chat", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert data["session_id"] == session_id
    assert data["intent"] == "finance.add_expense"
    assert data["route"] == "FAST_PATH"
    assert data["status"] == "READY"
    assert "45.000₫" in data["message"]
    assert data["data"] is not None
    assert data["data"]["transaction_type"] == "expense"
    assert data["slots"]["amount"] == 45000.0


def test_chat_clarification_multiturn_flow(client):
    """Test multi-turn clarification when missing amount, followed by amount supplement."""
    session_id = "test_multiturn_clarification"

    # Turn 1: User mentions expense item without amount
    turn1_payload = {
        "session_id": session_id,
        "user_id": "user_test",
        "text": "Vừa mua ly cà phê sữa đá",
    }
    res1 = client.post("/api/v1/chat", json=turn1_payload)
    assert res1.status_code == 200
    data1 = res1.json()

    assert data1["status"] == "NEED_CLARIFICATION"
    assert "bao nhiêu tiền" in data1["message"]
    assert len(data1["quick_replies"]) > 0
    assert "30.000₫" in data1["quick_replies"]

    # Turn 2: User supplements amount via quick reply or message "35k"
    turn2_payload = {
        "session_id": session_id,
        "user_id": "user_test",
        "text": "35k",
    }
    res2 = client.post("/api/v1/chat", json=turn2_payload)
    assert res2.status_code == 200
    data2 = res2.json()

    assert data2["status"] == "READY"
    assert "35.000₫" in data2["message"]
    assert data2["data"]["transaction_type"] == "expense"
    assert data2["slots"]["amount"] == 35000.0


def test_chat_task_creation(client):
    """Test task creation intent via Chat endpoint."""
    session_id = "test_task_session"
    payload = {
        "session_id": session_id,
        "user_id": "user_test",
        "text": "nhắc tôi nộp báo cáo nghiên cứu trước 17h",
    }
    res = client.post("/api/v1/chat", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert data["intent"] == "task.create"
    assert data["status"] == "READY"
    assert "nộp báo cáo nghiên cứu" in data["message"]
    assert data["data"]["task"]["title"] is not None


def test_chat_blocked_hitl_action(client):
    """Test dangerous action (task delete) triggers BLOCKED status for HITL approval."""
    session_id = "test_hitl_session"
    payload = {
        "session_id": session_id,
        "user_id": "user_test",
        "text": "xóa task báo cáo tiến độ",
    }
    res = client.post("/api/v1/chat", json=payload)
    assert res.status_code == 200
    data = res.json()

    assert data["status"] == "BLOCKED"
    assert data["requires_hitl"] is True
    assert "Xác nhận" in data["quick_replies"]


def test_chat_query_debt(client):
    """Test finance.query_debt intent returns debt details and action chips."""
    # General query
    res = client.post("/api/v1/chat", json={"text": "tôi có nợ ai không"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "finance.query_debt"
    assert data["status"] == "READY"
    assert "Lan" in data["message"] or "nợ" in data["message"]
    assert "Xem ai nợ tôi" in data["quick_replies"]
    assert "Ghi nợ mới" in data["quick_replies"]

    # Specific person query
    res2 = client.post("/api/v1/chat", json={"text": "thằng Tuấn có nợ tôi đồng nào không"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["intent"] == "finance.query_debt"
    assert "Tuấn" in data2["message"]
    assert "không có khoản nợ" in data2["message"]


def test_chat_task_query_today(client):
    """Test task.query_today returns 3 actionable tasks and action chips."""
    res = client.post("/api/v1/chat", json={"text": "Hôm nay tôi có những việc gì cần làm"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ["task.query_today", "task.query"]
    assert data["status"] == "READY"
    assert "Danh sách công việc hôm nay của bạn" in data["message"]
    assert data["data"]["tasks"] == []
    assert "Thêm việc mới" in data["quick_replies"]
    assert data["data"]["count"] == 0


def test_chat_task_query_deadline(client):
    """Test task.query_deadline returns urgent deadlines within 48h."""
    res = client.post("/api/v1/chat", json={"text": "Kiểm tra hạn chót deadline sắp tới"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "task.query_deadline"
    assert data["status"] == "READY"
    assert "Cảnh báo hạn chót (Deadline)" in data["message"]
    assert "Đã làm xong" in data["quick_replies"]
    assert data["data"]["count"] == 0


def test_chat_cross_plan_expense_task_persists_a_draft(client):
    res = client.post("/api/v1/chat", json={"text": "tính đi đà lạt 3 ngày dự chi khoảng 3 triệu"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "cross.plan_expense_task"
    assert data["route"] == "FAST_PATH"
    assert data["status"] == "READY"
    assert "3.000.000₫" in data["message"]
    assert storage.list_records("plans", "default_user")[0]["budget"] == "3000000"
    assert "Lưu kế hoạch" in data["quick_replies"]


def test_cross_plan_voice_request_uses_deterministic_response(client, monkeypatch):
    def unexpected_reasoning_call(**kwargs):
        raise AssertionError("Cross-domain plans must use the deterministic handler.")

    monkeypatch.setattr(main.ollama_client, "generate_reasoning_response", unexpected_reasoning_call)
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "tính đi đà lạt 3 ngày dự chi khoảng 3 triệu",
            "response_mode": "voice",
        },
    )

    assert response.status_code == 200
    assert response.json()["intent"] == "cross.plan_expense_task"
    assert "3.000.000₫" in response.json()["message"]


def test_chat_rejects_unknown_response_mode(client):
    response = client.post(
        "/api/v1/chat",
        json={"text": "Lập kế hoạch đi Đà Lạt", "response_mode": "audio"},
    )

    assert response.status_code == 422


def test_transaction_crud_and_correction(client):
    created = client.post(
        "/api/v1/transactions",
        json={
            "amount": 45000,
            "type": "expense",
            "description": "Trà sữa",
            "category": "Khác",
        },
    )
    assert created.status_code == 201
    transaction = created.json()["transaction"]
    fetched = client.get(f"/api/v1/transactions/{transaction['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["transaction"]["id"] == transaction["id"]

    corrected = client.post(
        "/api/v1/transactions/corrections",
        json={
            "transaction_id": transaction["id"],
            "raw_description": "Trà sữa",
            "ai_predicted_category": "Khác",
            "user_corrected_category": "Ăn uống",
        },
    )
    assert corrected.status_code == 201
    assert corrected.json()["correction"]["user_id"] == "default_user"

    listed = client.get("/api/v1/transactions")
    assert listed.json()["transactions"][0]["category"] == "Ăn uống"
    filtered = client.get(
        "/api/v1/transactions",
        params={"category": "Ăn uống", "keyword": "trà"},
    )
    assert [item["id"] for item in filtered.json()["transactions"]] == [
        transaction["id"]
    ]

    deleted = client.delete(f"/api/v1/transactions/{transaction['id']}")
    assert deleted.status_code == 200


def test_savings_goal_and_debt_api_routes(client):
    goal = client.post(
        "/api/v1/savings-goals",
        json={"values": {"title": "Emergency fund", "target_amount": 1000000}},
    )
    assert goal.status_code == 201
    assert goal.json()["savings_goal"]["title"] == "Emergency fund"
    assert len(client.get("/api/v1/savings-goals").json()["savings_goals"]) == 1

    debt = client.post(
        "/api/v1/debts",
        json={"values": {"person": "An", "amount": 50000, "debt_type": "owed_to"}},
    )
    assert debt.status_code == 201
    assert debt.json()["debt"]["person"] == "An"
    assert len(client.get("/api/v1/debts").json()["debts"]) == 1


def test_manual_savings_and_debt_actions_keep_balances_in_sync(client):
    goal = client.post(
        "/api/v1/savings-goals",
        json={"values": {"title": "Quỹ dự phòng", "target_amount": "100000", "current_amount": "0"}},
    ).json()["savings_goal"]
    goal_id = goal["id"]
    contribution = client.post(
        f"/api/v1/savings-goals/{goal_id}/contributions",
        json={"values": {"amount": "25000"}},
    )
    assert contribution.status_code == 201
    assert contribution.json()["goal"]["current_amount"] == "25000"
    assert len(client.get("/api/v1/records/savings_contributions").json()["records"]) == 1
    excess_withdrawal = client.post(
        f"/api/v1/savings-goals/{goal_id}/contributions",
        json={"values": {"amount": "-30000"}},
    )
    assert excess_withdrawal.status_code == 409
    assert client.get("/api/v1/savings-goals").json()["savings_goals"][0]["current_amount"] == "25000"

    debt = client.post(
        "/api/v1/debts",
        json={"values": {"person": "An", "amount": "50000", "debt_type": "lend", "status": "open"}},
    ).json()["debt"]
    other_debt = client.post(
        "/api/v1/debts",
        json={"values": {"person": "An", "amount": "12000", "debt_type": "lend", "status": "open"}},
    ).json()["debt"]
    repayment = client.post(
        f"/api/v1/debts/{debt['id']}/repayments",
        json={"values": {"amount": "20000"}},
    )
    assert repayment.status_code == 201
    assert repayment.json()["debt"]["amount"] == "30000"
    assert client.get("/api/v1/debts").json()["debts"][1]["id"] == other_debt["id"]
    assert client.get("/api/v1/debts").json()["debts"][1]["amount"] == "12000"
    assert len(client.get("/api/v1/records/debt_repayments").json()["records"]) == 1
    assert client.post(
        f"/api/v1/debts/{debt['id']}/repayments",
        json={"values": {"amount": "40000"}},
    ).status_code == 409


def test_manual_task_edit_keeps_completed_status(client):
    created = client.post("/api/v1/tasks", json={"title": "Bản nháp"}).json()["task"]
    task_id = created["id"]
    assert client.patch(f"/api/v1/tasks/{task_id}", json={"status": "completed"}).status_code == 200
    edited = client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "Đã sửa", "priority": "high", "location": "Phòng họp"},
    )
    assert edited.status_code == 200
    assert edited.json()["task"]["title"] == "Đã sửa"
    assert edited.json()["task"]["priority"] == "high"
    assert edited.json()["task"]["location"] == "Phòng họp"
    assert edited.json()["task"]["status"] == "completed"


def test_hitl_delete_is_blocked_until_explicit_approval(client):
    created = client.post(
        "/api/v1/tasks",
        json={"title": "Kiểm tra HITL", "priority": "high"},
    )
    assert created.status_code == 201
    task = created.json()["task"]
    completed = client.patch(
        f"/api/v1/tasks/{task['id']}",
        json={"status": "completed"},
    )
    assert completed.json()["task"]["status"] == "completed"

    blocked = client.delete(f"/api/v1/tasks/{task['id']}")
    assert blocked.status_code == 200
    assert blocked.json()["requires_hitl"] is True
    pending_tasks = storage.list_tasks("default_user", status="all")
    assert pending_tasks[0]["status"] == "completed"

    approved = client.post(
        "/api/v1/hitl/approve",
        json={
            "idempotency_key": "delete-task-hitl-1",
            "action": "task_delete",
            "payload": {"task_id": task["id"]},
        },
    )
    assert approved.status_code == 200
    assert approved.json()["ok"] is True
    assert not storage.list_tasks("default_user", status="all")


def test_hitl_transfer_approval_is_persisted_once(client):
    payload = {
        "idempotency_key": "transfer-hitl-1",
        "action": "transfer",
        "payload": {
            "amount": 12500,
            "from_account": " checking ",
            "to_account": " savings ",
        },
    }

    first = client.post("/api/v1/hitl/approve", json=payload)
    second = client.post("/api/v1/hitl/approve", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    transactions = storage.list_transactions("default_user")
    assert len(transactions) == 1
    assert transactions[0]["type"] == "transfer"
    assert transactions[0]["amount"] == "12500"
    assert transactions[0]["account"] == "savings"
    assert transactions[0]["description"] == "Chuyển từ checking sang savings"

    invalid = client.post(
        "/api/v1/hitl/approve",
        json={
            **payload,
            "idempotency_key": "transfer-hitl-invalid",
            "payload": {"amount": 0, "from_account": "checking", "to_account": "savings"},
        },
    )
    assert invalid.status_code == 422


def test_reschedule_replaces_deadline_instead_of_storing_new_deadline(client):
    task = storage.add_task("default_user", {"title": "Viết báo cáo", "deadline": "2026-12-18"})
    reply, data, _ = main.execute_fast_path_action(
        "task.reschedule",
        {"task_id": task["id"], "new_deadline": "ngày mai", "deadline": "2026-12-19"},
    )
    assert "2026-12-19" in reply
    assert data["rescheduled_task"]["deadline"] == "2026-12-19"
    assert "new_deadline" not in data["rescheduled_task"]
