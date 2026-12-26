EVIDENCE: AWS data layer (ElastiCache, RDS PostgreSQL 17, RDS Proxy, pgvector). Region us-east-1. All read 2026-12-25.
Sources: [EP] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonElastiCache/current/us-east-1/index.json (published 2026-12-24)
[RP] https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-1/index.json (published 2026-12-18)
EC = https://docs.aws.amazon.com/AmazonElastiCache/latest/dg  RDS = https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide

## Confirms
### ElastiCache price (USD per node-hour, on demand, [EP])
- cache.t4g.micro (0.5 GiB, 2 vCPU): Valkey 0.0128, Redis OSS 0.016 — "$0.0128 per T4G Micro Cache node-hour (or partial hour) running Valkey" — [EP]
- cache.t4g.small (1.37 GiB): Valkey 0.0256, Redis OSS 0.032 — "$0.0256 per T4G Small Cache node-hour ... Valkey" — [EP]
- cache.t4g.medium (3.09 GiB): Valkey 0.052, Redis OSS 0.065 — "$0.052 per T4G Medium Cache node-hour ... Valkey" — [EP]
- cache.m7g.large (6.38 GiB): Valkey 0.1264, Redis OSS 0.158 — "$0.1264 per Gen Purpose m7g.large node hour running Valkey" — [EP]
- Serverless storage: Valkey 0.084, Redis OSS 0.125 per GB-hour — "$0.084 per GB-hour for Valkey data storage" — [EP]
- Serverless ECPU: Valkey 0.0023, Redis OSS 0.0034 per million — "$0.0023 per million Valkey ECPUs" — [EP]
- Minimum metered storage: Valkey 100 MB, Redis OSS 1 GB — "100 MB per cache for ElastiCache Serverless for Valkey and 1 GB per cache for ... Redis OSS" — https://aws.amazon.com/elasticache/pricing/
- ECPU definition — "Simple reads and writes require 1 ECPU for each kilobyte (KB) of data transferred." — EC/WhatIs.corecomponents.html
### ElastiCache limits, security, HA
- maxmemory bytes: t4g.micro 536870912, t4g.small 1471026299, t4g.medium 3317862236, m7g.large 6854542746 — "| cache.t4g.micro | 536870912 |" — EC/ParameterGroups.Engine.html
- maxclients: t4g.micro 20000, default 65000 — "t4g.micro Default: 20000" — EC/ParameterGroups.Engine.html
- TLS modify on existing cluster: Valkey 7.2+, Redis OSS 7+ — "supported on replication groups running Valkey 7.2 and later, and Redis OSS version 7 and later" — EC/in-transit-encryption.html
- Minimum TLS 1.2 (Valkey 7.2+, Redis 6+) — "update the minimum supported TLS version to 1.2" (from 2026-04-28) — EC/in-transit-encryption.html
- RBAC versions — "This is available for Valkey 7.2 and onward, and Redis OSS 6.0 to 7.2." — EC/Clusters.RBAC.html
- RBAC needs TLS in required mode — "For a replication group, the transit encryption mode must be `required`." — EC/Clusters.RBAC.html
- Serverless access control is RBAC only — "RBAC is also the only way to control access to serverless caches." — EC/Clusters.RBAC.html
- At-rest encryption: Valkey 7.2+, Redis OSS 4.0.10+ — "supported on replication groups running Valkey 7.2 and later, and Redis OSS version 4.0.10 or later" — EC/at-rest-encryption.html
- Serverless always encrypted — "ElastiCache Serverless always encrypts data at rest and in transit using TLS." — https://aws.amazon.com/elasticache/features/
- Multi-AZ needs a replica in another AZ — "Multi-AZ requires at least one replica in a different Availability Zone from the primary." — EC/AutoFailover.html
- Cluster mode enabled: failover mandatory — "Automatic failover is always required and cannot be disabled." — EC/AutoFailover.html
- Failover time — "This process usually takes just a few seconds until you can write to the cluster again." — EC/AutoFailover.html
- Serverless is Multi-AZ — "All ElastiCache Serverless caches run Multi-AZ." — https://aws.amazon.com/elasticache/faqs/
- SLA 99.99% for node-based Multi-AZ — "your caches are eligible for the 99.99% availability SLA" — https://aws.amazon.com/elasticache/faqs/
### ElastiCache memory and eviction
- Default eviction volatile-lru — "Default: volatile-lru" — EC/ParameterGroups.Engine.html
- Options — "Valid values are: volatile-lru | allkeys-lru | volatile-random | allkeys-random | volatile-ttl | noeviction" (another table on the same page also lists allkeys-lfu, volatile-lfu) — EC/ParameterGroups.Engine.html
- Reserved memory 25% — "The `reserved-memory-percent` defaults to 25%. Do not reduce this value." — EC/redis-memory-management.html
- Eviction policy is a parameter-group setting assigned to a cluster — "create a custom parameter group and assign it to your cluster" — EC/ParameterGroups.Engine.html
- Vendor uses a separate cluster when one use needs allkeys-lru — "Use a dedicated cluster, because `allkeys-lru` can evict the keys of other applications." (KV-cache guide) — EC/distributed-kv-caching-configuration.html
- Serverless: parameters not modifiable (so no eviction-policy choice) — "parameter groups are not used and all Valkey or Redis OSS configuration is not modifiable" — EC/RedisConfiguration.html
### ElastiCache Serverless commands
- Lua supported — "`EVAL` Executes a server-side Lua script." — EC/SupportedCommands.html
- Functions (FCALL, FUNCTION) unavailable in serverless — "commands are unavailable for serverless caches: ... `fcall` ... `function`" — EC/SupportedCommands.html
- Streams supported (XADD, XREAD, XREADGROUP, XACK, XAUTOCLAIM, XGROUP listed) — "**Stream Commands** ... `XADD`" — EC/SupportedCommands.html
- SCAN supported, with warning — "heavy `SCAN` usage can slow the scaling (resharding) process" — EC/SupportedCommands.html
- Serverless is cluster mode: one-slot rule for WATCH/transactions — "All serverless caches are cluster mode enabled" — EC/RedisConfiguration.html
- Lua time limit 5000 ms — "`lua-time-limit` | 5000" — EC/RedisConfiguration.html

## RDS PostgreSQL ([RP], USD per hour; Multi-AZ = one standby)
- db.t4g.micro (2 vCPU, 1 GiB): Single 0.016, Multi 0.032 — "$ 0.016 per RDS db.t4g.micro Single-AZ instance hour" — [RP]
- db.t4g.medium (2, 4 GiB): 0.065 / 0.129 — "$ 0.129 per RDS db.t4g.medium Multi-AZ instance hour" — [RP]
- db.m7g.large (2, 8 GiB): 0.168 / 0.337 — "$ 0.168 per RDS db.m7g.large Single-AZ instance hour" — [RP]
- db.m7g.xlarge (4, 16 GiB): 0.337 / 0.674 — "$ 0.674 per RDS db.m7g.xlarge Multi-AZ instance hour" — [RP]
- db.r7g.large (2, 16 GiB): 0.239 / 0.478 — "$ 0.239 per RDS db.r7g.large Single-AZ instance hour" — [RP]
- db.r7g.xlarge (4, 32 GiB): 0.478 / 0.956 — "$ 0.956 per RDS db.r7g.xlarge Multi-AZ instance hour" — [RP]
- Newer generations are listed: m8g.large 0.168/0.336, r8g.large 0.239/0.478, m9g.large 0.183/0.366, r9g.large 0.2402/0.4804 — "USD 0.183 per RDS db.m9g.large Single-AZ instance hour" — [RP] (PG17 minor-version support per class not checked)
- gp3 storage: Single 0.115, Multi 0.23 per GB-month — "$0.23 per GB-month of provisioned GP3 storage for Multi-AZ deployments running PostgreSQL" — [RP]
- gp3 baseline below 400 GiB: 3000 IOPS / 125 MiB/s, not changeable — "20-399 GiB | 3,000 IOPS/125 MiB/s | Not applicable" — RDS/CHAP_Storage.html
- gp3 from 400 GiB: 12,000 IOPS / 500 MiB/s — "400-65,536 GiB | 12,000 IOPS/500 MiB/s" — RDS/CHAP_Storage.html
- Extra IOPS/throughput: 0.02 per IOPS-month and 0.08 per MiBps-month Single; 0.04 and 0.16 Multi — "$0.04 per IOPS-month of provisioned GP3 IOPS for Multi-AZ deployments" — [RP]
- max_connections default — "LEAST({DBInstanceClassMemory/9531392}, 5000)" — RDS/CHAP_Limits.html
- DBInstanceClassMemory is less than nominal RAM — "this memory size is smaller than the value in gibibytes (GiB)" — RDS/CHAP_Limits.html
- Multi-AZ failover — "Failover times are typically 60-120 seconds. However, large transactions or a lengthy recovery process can increase failover time." — RDS/Concepts.MultiAZ.Failover.html
- Backup retention max 35 days — "with options ranging from 1 to 35 days" — https://docs.aws.amazon.com/AmazonRDS/latest/gettingstartedguide/managing-backup-restore.html
- PITR lag — "RDS uploads transaction logs for DB instances to Amazon S3 every five minutes." — RDS/USER_PIT.html
- Free backup storage = 100% of provisioned DB storage per region — "free amount of backup storage equal to 100 percent of the total provisioned database storage" — RDS/USER_WorkingWithAutomatedBackups.html
- Extra backup storage 0.095 per GB-month — "$0.095 per additional GB-month of backup storage exceeding free allocation running PostgreSQL" — [RP]
- Blue/green PostgreSQL 11.1+ — "supported for version 11.1 and all higher major and minor versions" — RDS/Concepts.RDS_Fea_Regions_DB-eng.Feature.BlueGreenDeployments.html
- Blue/green minor or no upgrade uses physical replication; major upgrade uses logical — "Amazon RDS uses logical replication instead" — RDS/blue-green-deployments-replication-type.html
- pgvector on RDS PG17: 0.8.6 on 17.12; 0.8.2 on 17.11/17.10; 0.8.1 on 17.9/17.8 — "| pgvector | 0.8.6 | 0.8.2 | 0.8.2 | 0.8.2 | 0.8.1 |" — https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-extensions.html

## RDS Proxy
- Price 0.015 per vCPU-hour of the DB instance — "$0.015 per hour per vCPU of the RDS PostgreSQL instances associated with an RDS Proxy" — [RP]
- Minimum 2 vCPUs — "with a minimum charge for 2 vCPUs" — https://aws.amazon.com/rds/proxy/pricing/
- SET pins; SET LOCAL in a transaction does not — "RDS Proxy does not pin connections when you use `SET LOCAL` inside an explicit transaction block" — RDS/rds-proxy-pinning.html
- Transaction-local set_config DOES pin — "This exemption does not apply to `set_config(name, value, true)`, which does cause pinning." — RDS/rds-proxy-pinning.html
- SQL prepared statements pin — "Using `PREPARE`, `DISCARD`, `DEALLOCATE`, or `EXECUTE` commands" — RDS/rds-proxy-pinning.html
- Protocol-level prepared statements also pin (general section) — "This rule applies whether the prepared statement uses SQL text or the binary protocol." — RDS/rds-proxy-pinning.html
- Statement over 16 KB pins (matters for large vector literals in SQL text) — "Any statement with a text size greater than 16 KB causes the proxy to pin the session." — RDS/rds-proxy-pinning.html
- Transaction-level advisory locks do not pin — "RDS Proxy does not pin on transaction level advisory locks" — RDS/rds-proxy-pinning.html

## pgvector (README https://github.com/pgvector/pgvector; upstream latest 1.0.0, dated 2026-12-08 in CHANGELOG.md; RDS ships 0.8.x)
- HNSW need not fit in memory — "No, but like other index types, you'll likely see better performance if they do." — README master
- Build speed — "Indexes build significantly faster when the graph fits into `maintenance_work_mem`" — README
- halfvec size — "Each half vector takes `2 * dimensions + 8` bytes of storage." (up to 16,000 dims) — README
- Iterative scans in 0.8.x are opt-in — "Starting with 0.8.0, you can enable iterative index scans" — README v0.8.6
- Values: strict_order, relaxed_order (and off) — "SET hnsw.iterative_scan = relaxed_order;" — README v0.8.6
- max_scan_tuples default 20000 — "Specify the max number of tuples to visit (20,000 by default)" — README
- Scan memory = work_mem * hnsw.scan_mem_multiplier (default 1) — "Specify the max amount of memory to use, as a multiple of `work_mem` (1 by default)" — README
- Filtering applies after the index scan — "queries with filtering can return less results since filtering is applied *after* the index is scanned" — README v0.8.6
- Few filter values: partial index; many: partition — "If filtering by many different values, consider partitioning" — README
- Multi-tenant — "For tenant isolation, use list partitioning or separate tables." — README
- Shared index hurts other tenants — "vectors from one tenant can affect recall (and speed) for other tenants" — README

## Contradicts (assumptions these facts break)
- "Transaction-local settings are safe behind RDS Proxy" is false for set_config(..., true); only SET LOCAL inside BEGIN/COMMIT is exempt (see RDS Proxy).
- The maxmemory-policy value lists differ between two tables on the same AWS page (LFU appears in one only).

## Limits
- Listed per item above (maxmemory, maxclients, max_connections, gp3 baseline, 5-minute log upload, 35-day retention, 16 KB pinning).

## Vendor recommends
- 25% reserved memory, do not lower — EC/redis-memory-management.html (quoted above).
- Minimize SET to cut pinning; the pinning filter is unsupported for PostgreSQL — "for PostgreSQL targets ... this filter is not currently supported" — https://aws.amazon.com/blogs/database/improve-rds-proxy-multiplexing-for-postgresql-part-1-common-causes/

## Changes
- pgvector 1.0.0 enables HNSW iterative scans by default and drops PG13/14 — "Enabled iterative index scans by default for HNSW" — https://github.com/pgvector/pgvector/blob/master/CHANGELOG.md
- 1.0 can regress distance-filtered queries — "this can cause a performance regression for queries with a distance filter" — README

## Improvements
- Use SET LOCAL (not set_config) for per-transaction tenant/search settings, or skip RDS Proxy and pool in the app.
- On RDS pgvector 0.8.x set hnsw.iterative_scan explicitly (SET LOCAL) for filtered search; partition by tenant if tenants are few enough.
- One node has one eviction policy: separate clusters for evictable cache and must-keep data (queues, rate limits).
- Valkey is cheaper than Redis OSS (20% node, 33% serverless).

## NOT FOUND
- RDS PostgreSQL "LatestRestorableTime is typically within N minutes" as a sentence: only the 5-minute log upload and "up to the last 5 minutes" (https://aws.amazon.com/rds/features/) found.
- Explicit docs sentence that one node cannot have per-key-space eviction policies (inferred from parameter-group scope).
- Explicit docs sentence that pgvector HNSW index "should fit in memory" as a requirement (README says it need not).
- PG17 minor-version support per instance class (m9g/r9g): not checked.
- Gaps also: data transfer, snapshot price for ElastiCache, reserved pricing not collected.
