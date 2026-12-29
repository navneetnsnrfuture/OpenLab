# Offline Prometheus snapshot cardinality

This local-only optional command helps a developer estimate the number of exposed time series in one trusted, sanitized Prometheus text-format 0.0.4 snapshot. It is **not** a Prometheus server or scraper.

```sh
python tools/prometheus_cardinality.py < sanitized-sample.prom
```

Input is explicitly supplied through stdin. The bounded ASCII sample name / label subset permits quoted label escapes and optional integer timestamps. Comments, HELP and TYPE metadata are ignored, not validated; unsupported syntax, duplicate series, missing newline, and over-limit input fail with a generic error and no output report. Empty label values are treated like absent labels. Only aggregate counts are output: sample names, labels, values and timestamps are never printed. The largest counts are by literal sample name (histogram buckets and summary quantiles count separately), not family. No actual metrics values, usage rates, operational savings, trends or price are computed. Neither a source file nor remote endpoint is opened automatically; there is no scheduled collection or stored history.

Use case: review a sanitized snapshot before considering the effect of series cardinality on monitoring costs and querying. Compare observations manually against verified provider pricing, scrape intervals and retention; do not estimate actual bills from this report alone.

Specification: [Prometheus exposition formats](https://prometheus.io/docs/instrumenting/exposition_formats/) and [data model](https://prometheus.io/docs/concepts/data_model/).

CI tests exercise synthetic samples, duplicate/invalid input, redaction, bounded input, stdin and actual JSON command invocation. No live provider or real user infrastructure is accessed.
