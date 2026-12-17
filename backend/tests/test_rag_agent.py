import numpy as np
import pytest
import httpx
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.agents.database_tools import execute_database_tool
from src.agents.ollama_client import ollama_client
from src.agents.rag_retriever import get_intent_retriever
from src.database import postgres
from src.database.postgres import Base, create_database_engine
from src.engine.session_manager import SessionManager
from src.engine.intent_100 import execute_intent_100
import src.main as main
from src.main import storage


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "AUTH_REQUIRED", False)
    monkeypatch.setattr(main, "create_redis_session_manager", lambda: (SessionManager(), None))
    engine = create_database_engine(f"sqlite:///{tmp_path / 'rag-test.db'}")
    Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(postgres, "SessionLocal", sessionmaker(bind=engine))
    with TestClient(main.app) as test_client:
        yield test_client
    engine.dispose()


def test_intent_retriever_returns_related_labeled_examples():
    matches = get_intent_retriever().retrieve("ghi sổ chi cà phê muối", limit=5)

    assert matches
    assert any(item.get("intent") == "finance.add_expense" for item in matches)


def test_database_tools_are_scoped_to_the_supplied_user(client):
    storage.add_transaction(
        "rag-owner",
        amount=50000,
        transaction_type="expense",
        description="Cà phê",
        category="Ăn uống",
    )

    owner_result = execute_database_tool(
        "search_transactions",
        {"keyword": "Cà phê"},
        "rag-owner",
        storage,
    )
    other_result = execute_database_tool(
        "search_transactions",
        {"keyword": "Cà phê"},
        "rag-other",
        storage,
    )

    assert len(owner_result["transactions"]) == 1
    assert other_result["transactions"] == []
    assert "user_id" not in owner_result["transactions"][0]


def test_delete_tool_only_creates_confirmation_proposal(client):
    transaction = storage.add_transaction(
        "rag-owner",
        amount=50000,
        transaction_type="expense",
        description="Cà phê",
        category="Ăn uống",
    )

    result = execute_database_tool(
        "request_delete",
        {"kind": "transaction", "record_id": transaction["id"]},
        "rag-owner",
        storage,
    )

    assert result["confirmation"]["action"] == "transaction_delete"
    assert storage.get_transaction("rag-owner", transaction["id"]) is not None


@pytest.mark.parametrize(
    ("intent", "collection", "data_key"),
    [
        ("finance.query_debt_repayments", "debt_repayments", "debt_repayments"),
        ("finance.query_savings_contributions", "savings_contributions", "contributions"),
        ("finance.query_budget_alert", "budget_alerts", "alerts"),
        ("cross.query_plan", "plans", "plans"),
        ("task.query_work_session", "work_sessions", "work_sessions"),
    ],
)
def test_added_query_intents_read_their_domain_collection(client, intent, collection, data_key):
    user_id = f"query-{collection}"
    record = storage.add_record(collection, user_id, {"title": "QA record", "amount": "125"})

    reply, data, _ = execute_intent_100(intent, {}, user_id, storage)

    assert "1" in reply
    assert data["count"] == 1
    assert data[data_key][0]["id"] == record["id"]


@pytest.mark.parametrize(
    ("intent", "collection", "action", "id_slot"),
    [
        ("finance.delete_debt", "debts", "debt_delete", "debt_id"),
        ("finance.delete_savings_contribution", "savings_contributions", "savings_contribution_delete", "contribution_id"),
        ("finance.delete_budget_alert", "budget_alerts", "budget_alert_delete", "alert_id"),
        ("cross.delete_plan", "plans", "plan_delete", "plan_id"),
        ("task.delete_work_session", "work_sessions", "work_session_delete", "work_session_id"),
    ],
)
def test_added_delete_intents_require_hitl_before_removing_records(
    client, intent, collection, action, id_slot
):
    user_id = f"delete-{collection}"
    values = {"title": "QA record", "amount": "125"}
    if collection == "savings_contributions":
        goal = storage.add_record("savings_goals", user_id, {
            "title": "QA goal", "current_amount": "125",
        })
        values["goal_id"] = goal["id"]
    record = storage.add_record(collection, user_id, values)

    reply, data, _ = execute_intent_100(intent, {id_slot: record["id"]}, user_id, storage)

    assert "Xác nhận" in reply
    assert data["requires_confirmation"] is True
    assert data["hitl_action"] == action
    response = client.post(
        "/api/v1/hitl/approve",
        json={
            "user_id": user_id,
            "action": action,
            "payload": data["hitl_payload"],
            "idempotency_key": f"delete-{collection}-approval",
        },
    )

    assert response.status_code == 200
    assert storage.get_record(collection, user_id, record["id"]) is None
    if collection == "savings_contributions":
        assert storage.get_record("savings_goals", user_id, goal["id"])["current_amount"] == "0"


def test_deleting_debt_repayment_restores_debt_balance(client):
    user_id = "delete-debt-repayment"
    debt = storage.add_record(
        "debts",
        user_id,
        {
            "person": "Nam",
            "debt_type": "lend",
            "amount": "70",
            "remaining_amount": "70",
            "original_amount": "100",
            "status": "partial",
        },
    )
    repayment = storage.add_record(
        "debt_repayments",
        user_id,
        {"debt_id": debt["id"], "person": "Nam", "debt_type": "lend", "amount": "30"},
    )

    _, proposal, _ = execute_intent_100(
        "finance.delete_debt_repayment",
        {"repayment_id": repayment["id"]},
        user_id,
        storage,
    )
    response = client.post(
        "/api/v1/hitl/approve",
        json={
            "user_id": user_id,
            "action": proposal["hitl_action"],
            "payload": proposal["hitl_payload"],
            "idempotency_key": "delete-debt-repayment-approval",
        },
    )

    assert response.status_code == 200
    assert storage.get_record("debt_repayments", user_id, repayment["id"]) is None
    restored_debt = storage.get_record("debts", user_id, debt["id"])
    assert restored_debt["amount"] == "100"
    assert restored_debt["remaining_amount"] == "100"
    assert restored_debt["status"] == "open"


def test_ollama_tool_loop_executes_allowlisted_calls(monkeypatch):
    responses = [
        {
            "message": {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "function": {
                            "name": "search_tasks",
                            "arguments": {"keyword": "báo cáo"},
                        }
                    }
                ],
            }
        },
        {"message": {"role": "assistant", "content": "Có một việc nộp báo cáo."}},
    ]
    requests = []

    class FakeResponse:
        def __init__(self, value):
            self.value = value

        def raise_for_status(self):
            return None

        def json(self):
            return self.value

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def post(self, url, json):
            requests.append(json)
            return FakeResponse(responses.pop(0))

    monkeypatch.setattr(httpx, "Client", FakeClient)
    calls = []

    result = ollama_client.generate_agent_response(
        prompt="Liệt kê việc báo cáo",
        system_prompt="Dùng dữ liệu DB.",
        context={"retrieved_examples": [{"content": "task.search"}]},
        tools=[],
        tool_executor=lambda name, arguments: calls.append((name, arguments)) or {"tasks": []},
    )

    assert result["reply"] == "Có một việc nộp báo cáo."
    assert calls == [("search_tasks", {"keyword": "báo cáo"})]
    assert requests[1]["messages"][-1]["role"] == "tool"
    assert requests[0]["options"]["num_predict"] == 256


def test_ollama_retries_once_when_rag_reply_is_empty(monkeypatch):
    responses = [
        {"message": {"role": "assistant", "content": ""}, "done_reason": "stop"},
        {"message": {"role": "assistant", "content": "Bạn muốn hỏi thêm điều gì?"}},
    ]
    requests = []

    class FakeResponse:
        def __init__(self, value):
            self.value = value

        def raise_for_status(self):
            return None

        def json(self):
            return self.value

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def post(self, url, json):
            requests.append(json)
            return FakeResponse(responses.pop(0))

    monkeypatch.setattr(httpx, "Client", FakeClient)
    result = ollama_client.generate_agent_response(
        prompt="Câu hỏi chưa rõ",
        system_prompt="Trả lời ngắn.",
        context={},
        tools=[],
        tool_executor=lambda name, arguments: {},
    )

    assert result["reply"] == "Bạn muốn hỏi thêm điều gì?"
    assert len(requests) == 2
    assert "Phản hồi trước chưa có nội dung" in requests[1]["messages"][-1]["content"]


def test_low_confidence_chat_uses_rag_agent_and_database_tools(client, monkeypatch):
    class LowConfidenceModel:
        classes_ = np.array(["finance.add_expense", "system.general_chat"])

        def predict_proba(self, texts):
            return np.array([[0.60, 0.40]])

    monkeypatch.setattr(main, "get_kev_model", lambda: LowConfidenceModel())
    observed = {}

    def fake_agent_response(**kwargs):
        observed["context"] = kwargs["context"]
        created = kwargs["tool_executor"](
            "create_transaction",
            {
                "amount": 9900,
                "type": "expense",
                "description": "Cà phê",
                "category": "Ăn uống",
            },
        )
        return {
            "reply": "Đã ghi khoản chi cà phê 9.900 đồng.",
            "tool_results": [{"tool": "create_transaction", "result": created}],
        }

    monkeypatch.setattr(main.ollama_client, "generate_agent_response", fake_agent_response)
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Ghi khoản chi cà phê 9.900 đồng",
            "session_id": "rag-low-confidence",
            "user_id": "rag-low-confidence-user",
        },
    )

    body = response.json()
    transactions = storage.list_transactions("rag-low-confidence-user")
    assert body["route"] == "RAG_AGENT_PATH"
    assert body["confidence"] == 0.6
    assert body["status"] == "READY"
    assert observed["context"]["retrieved_examples"]
    assert transactions[0]["description"] == "Cà phê"


def test_rag_agent_writes_require_hitl_when_sensitive(client, monkeypatch):
    class LowConfidenceModel:
        classes_ = np.array(["finance.transfer", "system.general_chat"])

        def predict_proba(self, texts):
            return np.array([[0.55, 0.45]])

    monkeypatch.setattr(main, "get_kev_model", lambda: LowConfidenceModel())
    monkeypatch.setattr(
        main.ollama_client,
        "generate_agent_response",
        lambda **kwargs: {
            "reply": "Đang chờ bạn xác nhận chuyển khoản.",
            "tool_results": [],
            "confirmation": {
                "action": "transfer",
                "payload": {
                    "amount": "50000",
                    "from_account": "Ví chính",
                    "to_account": "Tiết kiệm",
                },
                "message": "Xác nhận chuyển 50.000 đồng?",
            },
        },
    )

    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Chuyển tiền giúp tôi",
            "session_id": "rag-transfer-confirm",
            "user_id": "rag-transfer-user",
        },
    )

    body = response.json()
    assert body["status"] == "BLOCKED"
    assert body["requires_hitl"] is True
    assert body["data"]["hitl_action"] == "transfer"
    assert body["data"]["hitl_payload"]["amount"] == "50000"


def test_classifier_marks_sub_75_percent_confidence_for_rag(client, monkeypatch):
    class LowConfidenceModel:
        classes_ = np.array(["finance.add_expense", "system.general_chat"])

        def predict_proba(self, texts):
            return np.array([[0.60, 0.40]])

    monkeypatch.setattr(main, "get_kev_model", lambda: LowConfidenceModel())
    response = client.post(
        "/api/v1/intent/classify",
        json={"text": "Một câu lạ chưa có trong dữ liệu huấn luyện"},
    )

    assert response.json()["confidence"] == 0.6
    assert response.json()["route"] == "RAG_AGENT_PATH"


def test_high_confidence_chat_keeps_fast_path(client, monkeypatch):
    class HighConfidenceModel:
        classes_ = np.array(["finance.add_expense", "system.general_chat"])

        def predict_proba(self, texts):
            return np.array([[0.91, 0.09]])

    monkeypatch.setattr(main, "get_kev_model", lambda: HighConfidenceModel())
    monkeypatch.setattr(
        main.ollama_client,
        "generate_agent_response",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("RAG path should not run")),
    )
    response = client.post(
        "/api/v1/chat",
        json={
            "text": "Chi 45k tiền cà phê",
            "session_id": "rag-high-confidence",
            "user_id": "rag-high-confidence-user",
        },
    )

    assert response.json()["route"] == "FAST_PATH"
    assert response.json()["status"] == "READY"
