"""Ollama Local LLM client for OnisAgent Reasoning Path (System 2).

Connects to local Ollama instance (default: qwen2.5:3b at http://127.0.0.1:11434).
Provides in-depth financial advisory, Eisenhower schedule planning,
and complex multi-step reasoning with zero external API cost.
"""

import json
import logging
from typing import Any
import httpx

from src.config import load_settings

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM_PROMPT = """Bạn là OnisAgent - Chuyên gia AI phân tích tài chính cá nhân & tối ưu hóa lịch trình công việc thông minh.
Nhiệm vụ của bạn:
1. Phân tích sâu, khách quan tình hình thu chi, dự toán tiết kiệm hoặc lập lịch công việc theo ma trận Eisenhower (Khẩn cấp vs Quan trọng).
2. Trả lời bằng tiếng Việt tự nhiên, gãy gọn, có cấu trúc bullet point rõ ràng, đưa ra lời khuyên thực tế và mang tính hành động cao.
3. Không bịa đặt số liệu tài chính nằm ngoài dữ liệu ngữ cảnh (Context) được cung cấp."""
VOICE_RESPONSE_INSTRUCTIONS = """Đây là phản hồi thoại: trả lời bằng tiếng Việt tự nhiên, không dùng markdown, tối đa 2 câu ngắn. Nêu kết quả trước; không đọc lại toàn bộ dữ liệu ngữ cảnh."""


class OllamaClient:
    """HTTP client wrapper for Ollama local inference."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float | None = None,
    ) -> None:
        try:
            settings = load_settings()
            self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
            self.model = model or settings.ollama_model
            self.timeout = (
                timeout
                if timeout is not None
                else settings.ollama_timeout_seconds
            )
        except Exception:
            self.base_url = (base_url or "http://127.0.0.1:11434").rstrip("/")
            self.model = model or "qwen2.5:3b"
            self.timeout = timeout if timeout is not None else 60.0

    def is_available(self) -> bool:
        """Check if local Ollama server is running and reachable."""
        try:
            with httpx.Client(timeout=2.0) as client:
                res = client.get(f"{self.base_url}/api/tags")
                return res.status_code == 200
        except Exception:
            return False

    def generate_reasoning_response(
        self,
        prompt: str,
        system_prompt: str | None = None,
        context: dict[str, Any] | None = None,
        voice_mode: bool = False,
    ) -> str:
        """Send prompt to local Ollama model with context.

        Args:
            prompt: User request or analysis goal.
            system_prompt: Optional custom system instructions.
            context: Contextual financial/task metrics to ground the LLM.

        Returns:
            Reasoned response string in Vietnamese.
        """
        sys_instructions = system_prompt or DEFAULT_SYSTEM_PROMPT
        if voice_mode:
            sys_instructions = f"{sys_instructions}\n\n{VOICE_RESPONSE_INSTRUCTIONS}"

        user_content = prompt
        if context:
            context_str = json.dumps(context, ensure_ascii=False, indent=2)
            user_content = (
                f"### DỮ LIỆU NGỮ CẢNH (CONTEXT DATA):\n{context_str}\n\n"
                f"### YÊU CẦU NGƯỜI DÙNG:\n{prompt}"
            )

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": sys_instructions},
                {"role": "user", "content": user_content},
            ],
            "stream": False,
            "options": {
                "temperature": 0.4,
                "top_p": 0.9,
            },
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                if response.status_code == 200:
                    data = response.json()
                    message = data.get("message", {}).get("content", "").strip()
                    if message:
                        return message
        except Exception as exc:
            logger.warning("Ollama call failed or timed out (%s). No synthetic response will be returned.", exc)

        return self._generate_unavailable_response(context)

    def _generate_unavailable_response(self, context: dict[str, Any] | None) -> str:
        """Report unavailable inference without inventing user data."""
        if context:
            return (
                "⚠️ Ollama hiện không khả dụng nên chưa thể tạo phân tích tài chính/công việc "
                "bằng LLM. Dữ liệu thật đã được giữ nguyên; hãy khởi động Ollama rồi thử lại."
            )
        return (
            "⚠️ Ollama hiện không khả dụng nên chưa thể tạo phản hồi phân tích tài chính. "
            "Hãy khởi động Ollama rồi thử lại."
        )


# Singleton instance
ollama_client = OllamaClient()
