# ADR 001: Image backed position ledger

Status: accepted for local MVP.

## Context

Pikkit exports can contain vertically stacked cards and partial settlement. A card represents a parent position; each selection is a distinct leg. Round robins can represent multiple component wagers, so a single nominal stake or displayed odds value cannot safely define exact return.

## Decision

Keep immutable import snapshots and audit events, with parent positions separate from legs. Store original extracted text alongside normalized values. Use explicit status enums including unknown. Treat image hash as import idempotency only; do not deduplicate positions by selections or stake. Position reconciliation should use source IDs when available and otherwise require collision review. Capture boosts as independent metadata. Return unsupported payout state when round robin combinations are unavailable.

The first implementation uses in-memory storage behind service boundaries. Production persistence should use PostgreSQL numeric columns, unique source/external IDs, append-only import snapshots, and ownership constraints.

## Consequences

Users must review extraction before commit. Images are not persisted by the local implementation. Reconciliation across daily screenshots and durable historical audit are follow-up work before production use.
