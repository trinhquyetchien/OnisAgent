# Text and voice assistant architecture

## Plan and current scope

This branch incrementally improves the existing Kev + FastAPI + local Ollama
flow. Kev remains the first classifier; transaction and task writes remain
deterministic backend operations. The Flutter app continues to use device/browser
STT and TTS. Redis session state is active; PostgreSQL chat-history persistence
is a future adapter.

Implementation order:

1. Normalize STT text and use the same normalization in Kev training and API
   inference.
2. Route confident finance/task intents to validated deterministic handlers;
   send uncertain utterances to read-only general chat.
3. Use compact Ollama prompts, JSON mode for entity drafts, strict validation,
   short context, and explicit clarification-safe fallbacks.
4. Add PostgreSQL chat persistence separately; retain JSON domain storage as
   the current source of truth until domain repositories are migrated.

## End-to-end flow

```mermaid
flowchart TD
    A[Text input or device STT transcript] --> B[Normalize fillers, money slang, relative dates]
    B --> C[Kev intent classifier]
    C --> D{Intent and confidence}
    D -->|Confident finance intent| E[Finance slots and validation]
    D -->|Confident task intent| F[Task slots and validation]
    D -->|Uncertain or general| G[GENERAL_CHAT, read-only]
    E -->|Missing required slot| H[Store pending slots, ask one question]
    F -->|Missing required slot| H
    E -->|Validated explicit action| I[Backend repository is source of truth]
    F -->|Validated explicit action| I
    H --> J[Save user/assistant messages]
    I --> J
    G --> K[Ollama response grounded in bounded backend data]
    K --> J
    J --> L[Text reply or device TTS]
```

Text and voice transcripts enter the same `/api/v1/chat` endpoint. Voice mode
changes narration only; it does not bypass Kev or alter action permissions.
`response_mode=voice` asks for a short spoken answer, and Flutter speaks the
reply locally. Audio is not uploaded by the current client.

### Intent-first branches

Map Kev's fine-grained labels into these top-level branches:

| Branch | Examples | Permitted behavior |
| --- | --- | --- |
| `FINANCE_ACTION` | expense/income create, balance or transaction query | Extract/validate slots; query or write via backend only |
| `TASK_ACTION` | task create, complete, query, reschedule | Extract/validate slots; read/write the task repository only |
| `GENERAL_CHAT` | greetings, unrelated chat, low-confidence classification | Read-only response; never create a transaction or task |

Use the intent classifier before any Qwen call. If confidence is below the
configured threshold, do not execute the classifier's guessed finance/task
action. Ask a clarification or treat it as read-only general chat. Sensitive
operations still require the existing HITL confirmation.

## Vietnamese STT normalization

`src/utils/vietnamese_normalizer.py` removes transcript fillers before Kev
inference while preserving money-slang tokens already represented by the
checkpoint. Slot parsing then canonicalizes common monetary shorthand to VND.
Examples:

| Transcript | Canonical amount |
| --- | ---: |
| `45k` | `45000` |
| `2tr5`, `hai củ rưỡi` | `2500000` |
| `3 củ 5` | `3500000` |
| `năm mươi cành` | `50000` |
| `5 lít`, `2 xị` | `500000`, `200000` |

Leading fillers such as `ờ`, `à`, and `ừm` are removed without rewriting the
displayed user message. Relative date phrases are kept intact for Kev
compatibility, then task slot parsing resolves `hôm nay`, `mai`, `mốt`, and
`tuần sau` relative to the backend's local date; an explicit numeric time such
as `17h` becomes an ISO datetime. For production, configure the backend
timezone to the user's timezone and pass that date explicitly.

## Session state

Redis stores ephemeral context and pending slot filling only; it is not a
second source of transaction or task truth. The active session manager uses a
user-scoped thread key and a configurable 30-minute TTL
(`REDIS_SESSION_TTL_SECONDS`):

```text
chat_context:{user_id}:{thread_id}
  Redis list of JSON messages: {"role":"user|assistant","content":"..."}
  Keep only the latest 6 messages. EXPIRE 1800.

slot_filling_state:{user_id}:{thread_id}
  JSON: {
    "session_id":"...",
    "user_id":"...",
    "current_intent":"finance.add_expense",
    "accumulated_slots":{"amount":50000},
    "waiting_for_slot":"category",
    "last_updated":"ISO-8601"
  }
  EXPIRE 1800; delete after completion, cancellation, or intent switch.
```

Treat clarification replies as slot values for the pending intent only when
Kev or explicit context confirms that the user is answering the question.
Never use old messages to infer an amount, deadline, balance, or completed
action. Validate merged slots again before every write.

The backend verifies Redis connectivity during startup and fails startup
explicitly when Redis is unavailable. Use Docker Compose's health-checked Redis
service or configure `REDIS_URL` for a host-managed Redis deployment.

## PostgreSQL chat history schema

Chat history is for UI rendering/audit, not an authority for business state.
`audio_url` should be an access-controlled object-storage URL/key; never store
audio bytes in this table. It remains `NULL` for the current client-side STT.

```sql
CREATE TABLE chat_messages (
    message_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    thread_id UUID NOT NULL,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    input_type TEXT NOT NULL DEFAULT 'text'
        CHECK (input_type IN ('text', 'voice')),
    audio_url TEXT,
    intent TEXT,
    action_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_chat_messages_thread_created
    ON chat_messages (user_id, thread_id, created_at, message_id);
```

For an assistant action card, `action_metadata` stores identifiers and the
renderable action type, for example
`{"entity_type":"transaction","entity_id":"...","action":"created"}`. Do not
copy full account data into this field. Keep writes transactional with the
business action so the UI cannot show a success card for an uncommitted action.

## Qwen prompts and JSON mode

The short prompts live in `src/agents/prompts.py`. Finance and task extraction
use separate schemas and Vietnamese examples. `OllamaClient.extract_entities`
calls `/api/chat` with `format: "json"`, `temperature: 0.1`, `num_ctx: 2048`,
and `keep_alive: "5m"`. It rejects invalid JSON, unsupported actions, invalid
amounts, and missing required slots. A rejected draft is returned as
`needs_clarification=true`; it is never executed.

Use `RESPONSE_GENERATOR_PROMPT` only for natural-language answers. Provide
backend query results as compact context; do not ask Qwen to calculate totals.
`OllamaClient` accepts at most the last six user/assistant messages and bounds
context payload size. In voice mode it requests two short, plain-language
sentences. No full chat transcript is sent.

For a finance or task action, the safe sequence is:

1. Kev chooses the branch and intent.
2. Deterministic parsing is attempted; a JSON extractor may propose missing
   entities but cannot change the intent or execute an action.
3. Validate types, ranges, required slots, ownership, and HITL requirements.
4. Ask a focused question if validation is incomplete.
5. Commit through the backend repository; create the UI action card from the
   committed entity ID.

## KEV quality and fine-tuning

The existing Kev TF-IDF pipeline now shares text normalization with API
inference. Fine-tune only if held-out Vietnamese voice transcripts show a
measurable routing gap. Add labeled ASR variants for slang, missing accents,
fillers, finance/task contrasts, and confusing utterances; split by intent and
speaker/source to avoid leakage. Compare per-class precision/recall and
confusion matrices against the current checkpoint before promoting a model.
