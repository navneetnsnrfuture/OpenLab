# Digital twin: failure and traffic/caching/storage/price simulations

Use declared hard dependency edges (max 30 nodes, known unique IDs, no cycles), manually select hypothetical failed nodes, propagate blocked status to dependents and report restoration dependency order. Independent branches remain not affected in the model only. No real disaster recovery, availability, redundancy/quorum/failover, geographic routing or SLA verification. Existing runtime/fixed-cost twin separate.

Compare baseline and proposed traffic/cache/storage/price with manually source-dated equivalent rates. Every request goes through modeled cache tier, misses reach origin. Hit rate explicit; cost = cache requests, origin misses, storage, fixed fees. Unknowns remain unknown, exact per-month comparison only. Storage/user scaling tool separately handles explicit growth. No automatic cache changes, failure tests, operational execution or guarantees. Synthetic CI fixtures only.
