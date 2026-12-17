# PostgreSQL Constraints and Indexes

This inventory reflects `src/models/auth_models.py` and
`alembic/versions/0001_authentication.py`.

## Primary keys and foreign keys

- The five authentication tables have UUID primary keys. The four application tables use `VARCHAR(64)` primary keys.
- `auth_identities.user_id`, `auth_sessions.user_id`,
  `email_verification_tokens.user_id`, and `password_reset_tokens.user_id` are
  non-null foreign keys to `users.id` with `ON DELETE CASCADE`.

## Unique constraints and indexes

| Table | Rule | Definition |
|---|---|---|
| `users` | Unique email | Unique index `ix_users_email` |
| `auth_identities` | Provider identity unique | Constraint `uq_auth_identity_provider_subject` on `(provider, provider_subject)` |
| `auth_identities` | User/provider lookup | Index `ix_auth_identity_user_provider` on `(user_id, provider)` |
| `auth_sessions` | Refresh hash unique | Unique constraint on `refresh_token_hash` |
| `email_verification_tokens` | Verification hash unique | Unique constraint on `token_hash` |
| `password_reset_tokens` | Reset hash unique | Unique constraint on `token_hash` |

## Nullability and defaults

- Foreign-key columns, primary keys, and unique token/hash columns are non-null.
- `avatar_url`, `password_hash`, `revoked_at`, and token `used_at` are nullable.
- UUID and boolean defaults on `users` and UUID defaults on other models are
  SQLAlchemy client-side defaults, not PostgreSQL server defaults.
- Timestamp creation defaults use PostgreSQL `now()`. `users.updated_at` also has
  a SQLAlchemy `onupdate=now()` expression; there is no database trigger.
- No check constraints are currently defined.

For column-by-column details, see [`schema.md`](schema.md).

## Application tables (`0002_domain_storage`)

| Table | Index / constraint |
|---|---|
| `transactions` | `ix_transactions_user_id`; `ix_transactions_user_created` on `(user_id, created_at)` |
| `tasks` | `ix_tasks_user_id`; `ix_tasks_user_status` on `(user_id, status)` |
| `domain_records` | `ix_domain_records_user_collection` on `(user_id, collection)` |
| `hitl_approvals` | Unique `uq_hitl_user_key` on `(user_id, idempotency_key)` |

All application `user_id` columns are non-null but have no foreign key.
`amount` is `NUMERIC(20,4)` and non-null. Application timestamps use
`now()` server defaults for creation/approval; `updated_at` is nullable.
