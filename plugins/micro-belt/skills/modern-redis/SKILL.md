---
name: modern-redis
description: >-
  Assess, implement, review, or troubleshoot Redis-backed caching, rate limits,
  queues, background jobs, pub/sub, Redis configuration, and operational safety
  in backend projects. Use when Redis is proposed or already present, including
  NestJS/BullMQ integrations, failures, and data-retention decisions.
---

# Modern Redis — Implementation Workflow

Apply only when Redis is relevant. Do not introduce Redis merely because this
skill exists. Follow the user's and the project's own rules on technical evidence, testing, cost,
and approvals; use the project's selected Redis client and queue tools.

## 1. Establish the use case first

1. Identify the actual requirement: cache, rate limiting, session/shared
   state, short-lived messaging, or durable/retryable background jobs.
2. Inspect existing data owners, database, deployment, Redis client/version,
   observed bottleneck or reliability requirement, and available alternatives.
3. Explain in plain words, in the user's language, why Redis helps here, what breaks when it is down,
   whether it adds another container/service, and what it costs to operate.
4. Specify expected consistency, acceptable data loss, TTL/retention, and
   recovery behavior before choosing a data structure or command.

## 2. Select a matching pattern

### Cache

1. Identify the source of truth and exact cache key/namespace.
2. Define expiration (TTL), invalidation on writes, serialization, and stale
   data behavior. Check cache hit/miss and memory use where measurable.
3. Decide how requests behave on cache miss or Redis outage; avoid making
   cache eviction corrupt persistent business data.
4. Configure memory limit/eviction only after confirming workload and whether
   all keys are disposable. Avoid applying cache eviction to critical queues.

### Background jobs / queues

1. Distinguish an asynchronous network call from a job requiring independent
   retries, scheduling, durability, or separate processing capacity.
2. If using BullMQ, inspect Queue, Worker, connection, retry/backoff, timeouts,
   concurrency, stalled-job behavior, and failure reporting for installed versions.
3. Design job handlers for idempotency: a retried/stalled job may run again.
   Use stable job identifiers or business-level deduplication where appropriate.
4. Confirm where the Worker runs; queueing CPU work does not itself move it to
   another Node.js thread. Choose a separate process or threaded worker when needed.
5. Treat Redis persistence, backup, eviction, and failure recovery as part of
   queue reliability. Do not treat a queue as the authoritative business database.

### Pub/Sub and rate limiting

- Use Pub/Sub only when missed messages are acceptable; Redis Pub/Sub is
  at-most-once, not a durable job queue. Consider Streams or a queue for
  requirements needing replay/acknowledgement.
- For rate limiting, examine atomic updates, expiry, multi-instance behavior,
  proxy/IP handling, and the effect of Redis unavailability.

## 3. Review security and operations

1. Keep Redis on trusted networks; do not expose its port publicly.
2. Verify access control, TLS when appropriate, secrets, and least privilege.
3. Review persistence (RDB/AOF/none), memory policy, retention, monitoring,
   backup/restore, and compatibility with actual failure guarantees.
4. With Docker Compose, use a separate Redis service only when required;
   determine whether its volume/data should survive container replacement.
5. Separate cache workloads from reliability-critical queues when their
   eviction, durability, or resource requirements conflict.

## 4. Confirm the implementation

- Check data flow for cache hit/miss, updates and invalidation, key expiry,
  Redis unavailability, and reconnect behavior as applicable.
- For queues, verify permitted unit-level cases for success, failure,
  duplicate processing, and retry logic; do not run restricted test types.
- Record the Redis memory/latency indicators needed after deployment and
  report verified behavior separately from untested operational assumptions.

## Official references

- Redis security: https://redis.io/docs/latest/operate/oss_and_stack/management/security/
- Redis persistence: https://redis.io/docs/latest/management/persistence/
- Redis eviction: https://redis.io/docs/latest/develop/reference/eviction/
- Redis Pub/Sub: https://redis.io/docs/latest/develop/pubsub/
- BullMQ workers: https://docs.bullmq.io/guide/workers
- BullMQ retries: https://docs.bullmq.io/guide/retrying-failing-jobs
- BullMQ idempotent jobs: https://docs.bullmq.io/patterns/idempotent-jobs
