# Database Schema

App data is stored in PostgreSQL through SQLAlchemy. Authentication tables are
created by Alembic revision `0001_authentication`; finance and task tables by
`0002_domain_storage`. See [database/schema.md](database/schema.md) for columns.

`transactions` stores amounts as `NUMERIC(20, 4)`. `tasks` stores task status and
title as columns. `domain_records` stores debts, budgets, savings goals, reminders,
plans, and correction history with a collection discriminator and JSON payload.
`hitl_approvals` has a unique `(user_id, idempotency_key)` constraint.

Redis stores short-lived chat context and pending slot clarification state. The
JSONL files in `backend/data` are training and evaluation data, not app records.
