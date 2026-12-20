# Isolated pre-merge checks

Subscription cache keying, coalescing of concurrent renders and bounded cache size. Uses the real cache module with fake payloads. Scope is limited to this component.

Use a fresh, disposable Linux checkout, with no secrets, configured application or mounted service sockets. Install dependencies as in the isolated-10k workflow, then run `bash quality/check.sh`. The test phase strips inherited settings and creates an isolated network namespace. A system without namespace support must fail closed. No URL or target argument is accepted. Use only a throwaway runner. Never run on production.

The driver opens 50, 100, 500, 1,000, 5,000 and 10,000 accepted Unix sockets, then a 50-client recovery wave. Each client submits one unique task. Four warm processes run repository code. End-to-end timings include local queue and driver overhead, excluding setup and connection admission. This is a synthetic burst, not sustained traffic, a full-stack capacity estimate or 10,000 simultaneous application workers. A local adapter returns a small validation result, so bulk data transfer is outside the measurement.

Every response must match its identity and scenario checks. The job fails on suite failure, lost or incorrect responses, invariant failure or a wave exceeding 120 seconds. That timeout is a safety bound, not a latency objective. Review the p50, p95, p99, throughput and recovery against comparable hardware and base before merge. Register the `isolated-10k` check as required and require an up-to-date branch where hosting permits. A workflow alone cannot block a manual merge.
