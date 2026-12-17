"""Unit tests for Ollama Local LLM Client (Reasoning Path)."""

from unittest.mock import MagicMock, patch
import pytest

from src.agents.ollama_client import OllamaClient


def test_ollama_client_init_defaults():
    client = OllamaClient()
    assert client.base_url.startswith("http")
    assert "qwen" in client.model.lower()
    assert client.timeout == 60.0


def test_ollama_client_uses_configured_timeout():
    settings = MagicMock(
        ollama_base_url="http://ollama:11434",
        ollama_model="qwen2.5:3b",
        ollama_timeout_seconds=90.0,
    )
    with patch("src.agents.ollama_client.load_settings", return_value=settings):
        client = OllamaClient()
    assert client.timeout == 90.0


def test_ollama_client_is_available_live_or_mock():
    client = OllamaClient()
    # Check live response or mock check
    res = client.is_available()
    assert isinstance(res, bool)


def test_intent_selection_retries_malformed_first_model_reply():
    client = OllamaClient()
    malformed = MagicMock()
    malformed.json.return_value = {"message": {"content": "not json"}}
    valid = MagicMock()
    valid.json.return_value = {
        "message": {"content": '{"intent":"finance.query_expense"}'},
    }

    with patch("httpx.Client.post", side_effect=[malformed, valid]) as post:
        intent = client.select_intent(
            "tôi đã chi gì", ["finance.query_expense", "finance.query_transactions"],
        )

    assert intent == "finance.query_expense"
    assert post.call_count == 2


def test_slot_extraction_retries_invalid_first_shape():
    client = OllamaClient()
    malformed = MagicMock()
    malformed.json.return_value = {"message": {"content": '{"slots":[]}'}}
    valid = MagicMock()
    valid.json.return_value = {"message": {"content": '{"slots":{"amount":35000}}'}}

    with patch("httpx.Client.post", side_effect=[malformed, valid]) as post:
        slots = client.extract_intent_slots("mới nợ 35k", "finance.record_debt")

    assert slots == {"amount": 35000}
    assert post.call_count == 2


def test_ollama_generate_reasoning_response_fallback_on_error():
    client = OllamaClient(base_url="http://127.0.0.1:99999", timeout=0.1)
    prompt = "Phân tích tài chính cá nhân giúp tôi"
    reply = client.generate_reasoning_response(prompt=prompt)
    assert len(reply) > 20
    assert "tài chính" in reply.lower()
    assert "18.450.000" not in reply


def test_ollama_generate_reasoning_response_with_mocked_success():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {"content": "Chào bạn, đây là phân tích chi tiêu tối ưu cho bạn."}
    }

    with patch("httpx.Client.post", return_value=mock_response):
        res = client.generate_reasoning_response(
            prompt="Phân tích chi tiêu",
            context={"balance": 18450000},
        )
        assert "tối ưu" in res


def test_ollama_voice_mode_requests_short_spoken_reply():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"message": {"content": "Đã xong."}}

    with patch("httpx.Client.post", return_value=mock_response) as post:
        client.generate_reasoning_response(
            prompt="Lập kế hoạch",
            voice_mode=True,
        )

    system_prompt = post.call_args.kwargs["json"]["messages"][0]["content"]
    assert "tối đa 2 câu ngắn" in system_prompt
    assert "không dùng markdown" in system_prompt


def test_json_entity_extraction_uses_json_mode_and_validates_finance_fields():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {
            "content": '{"action":"add","type":"expense","amount":45000,"category":"Ăn uống","note":"cà phê","date":null}'
        }
    }

    with patch("httpx.Client.post", return_value=mock_response) as post:
        result = client.extract_entities("chi 45k cà phê", domain="finance")

    payload = post.call_args.kwargs["json"]
    assert payload["format"] == "json"
    assert payload["options"] == {"temperature": 0.1, "num_ctx": 2048}
    assert payload["keep_alive"] == "5m"
    assert result["amount"] == 45000
    assert result["needs_clarification"] is False


def test_json_entity_extraction_returns_safe_fallback_for_malformed_output():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"message": {"content": "not json"}}

    with patch("httpx.Client.post", return_value=mock_response):
        result = client.extract_entities("chi 45k", domain="finance")

    assert result["action"] == "unknown"
    assert result["amount"] is None
    assert result["needs_clarification"] is True
    assert result["extraction_error"] == "invalid_or_unavailable_model_output"


def test_json_task_extraction_marks_missing_title_for_clarification():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "message": {
            "content": '{"action":"create","title":null,"deadline":"not-a-date","priority":"urgent"}'
        }
    }

    with patch("httpx.Client.post", return_value=mock_response):
        result = client.extract_entities("Tạo việc", domain="task")

    assert result["needs_clarification"] is True
    assert result["title"] is None
    assert result["deadline"] is None
    assert result["priority"] is None


def test_reasoning_context_limits_history_and_context_size():
    client = OllamaClient()
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"message": {"content": "Đã nhận."}}
    history = [
        {"role": "user", "content": f"message {index}"}
        for index in range(10)
    ]

    with patch("httpx.Client.post", return_value=mock_response) as post:
        client.generate_reasoning_response(
            prompt="Tóm tắt",
            context={"pending_tasks": [{"title": "x" * 1000} for _ in range(20)]},
            history=history,
        )

    payload = post.call_args.kwargs["json"]
    assert len(payload["messages"]) == 8
    assert payload["messages"][1]["content"] == "message 4"
    assert payload["options"]["num_ctx"] == 2048
    assert payload["keep_alive"] == "5m"
