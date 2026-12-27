# TTTC3213-Group26-Logistics

**Automated Logistics Data Pipeline for Delivery Performance and Customer Feedback Analysis**

A Malaysian parcel service needs to decide which deliveries to investigate first. The case uses Brazilian Olist orders from 2016–2018. It shows how the team could make that decision with its own records.

Of 96,470 deliveries with a known outcome, 6,534 arrived late (6.77%). In the rated subset, late orders averaged 2.27 out of 5 and on-time orders averaged 4.29. Rio de Janeiro had 1,495 late deliveries out of 12,350 (12.11%). São Paulo had more late deliveries, 1,820, across a much larger volume (40,494). We would check carrier handovers in RJ and keep tracking the count in SP.

## Start in a fresh GitHub Codespace

1. On the private repository, open **Code → Codespaces → Create codespace on main**. Use the default Linux image with Docker Compose and Python 3. Open a terminal at the repository root. No paid API or local credentials are required.
2. Run `bash project.sh start`. This sets up PostgreSQL with pgvector, SeaweedFS, Airflow and the dashboard. Keep ports **8080** and **8501** private. The first run downloads the tools, the data and the model. Allow time for the CPU to encode the whole text table.
3. Run `bash project.sh status` to check progress. Repeat the command until the latest run says **success** and all seven tasks have passed. In **Ports**, open **8080** and select **delivery_performance → Grid**. The first run is automatic. The Airflow viewer is read-only.
4. Run `bash project.sh gold` for actual table names, four late orders, state counts, ratings and topic counts as the reporting user. Run `bash project.sh check` for vector coverage, the 30 decisions and permission checks.
5. In **Ports**, open **8501**. Select **RJ**, inspect **Orders & sellers**, then return to **All destinations** for **Review topics** and **Weather pilot**. If a port is missing, use **Forward a Port** and enter its number. Use **Save offline copy** for a local interactive snapshot of the displayed dataset.
6. To demonstrate a new run after the first success, run `bash project.sh demo`. Follow its new manual run in Airflow. Refresh the dashboard after success. The replay reads the same historical bytes and reuses vectors only for identical text and model files. It repeats the joins, tagging, tests and access checks.
7. Run `bash project.sh stop` to stop services and stop the Codespace from GitHub. Use `bash project.sh start` to resume. Keep the same data directory and Docker volumes together.

## What we verified in Codespaces

The scheduled run completed in 16 minutes 36 seconds, including the initial encoding and a retry after fixing the loader’s temporary-table permission. A manual replay took 1 minute 37 seconds with cached inputs and vectors. This excludes the Docker build. Timings depend on the machine. All seven tasks passed, including seven input checks, seven Gold models with 28 dbt tests, and reporting-role checks. The reporting user can read Gold but cannot read Silver or write to the delivery fact.

The delay topic appeared in 49.05% of text reviews on late orders and 6.34% on on-time orders. The model matched 23 of 30 manual decisions, but found only two of nine manual positives. Use the topics to explore patterns. Determine delivery status from dates. In the weather pilot, the late rate was 8.34% at 1 mm of rain or more on the promised day, versus 5.01% below that level. This comparison covers only the five pilot cities.

## How the data moves

```mermaid
flowchart TD
  A[Olist CSV] --> C[SeaweedFS Bronze]
  B[Open-Meteo JSON] --> C
  C --> D[Python profiling and cleaning]
  D --> E[Silver checks]
  E --> F[PostgreSQL Silver]
  F --> G[MiniLM and pgvector]
  G --> H[Topic tags and 30 labels]
  H --> I[dbt Gold and tests]
  F --> I
  I --> J[Role checks]
  I --> K[Read-only Flask dashboard]
```

Airflow schedules a historical replay at 18:00 UTC, or 02:00 in Kuala Lumpur, while the Codespace is running. Each task has two retries 30 seconds apart. A failed check blocks downstream tasks. One run executes at a time. PostgreSQL holds both structured data and text vectors. The Airflow metadata database has its own login. Only the app ports are forwarded.

### Gold model

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_DELIVERY : "purchase, promise or arrival"
    DIM_DESTINATION ||--o{ FACT_DELIVERY : "destination_key"
    FACT_DELIVERY ||--o{ BRIDGE_ORDER_SELLER : "order_key"
    DIM_SELLER ||--o{ BRIDGE_ORDER_SELLER : "seller_key"
    FACT_DELIVERY ||--o{ FACT_REVIEW : "order_key"
    FACT_DELIVERY {
      text order_key PK
      date purchase_date FK
      date estimated_date FK
      date delivered_date FK
      text destination_key FK
      text delivery_group
      int delay_days
      int seller_count
      float order_score
      float precipitation_mm
    }
    FACT_REVIEW {
      text review_key PK
      text order_key FK
      int review_score
      text topic
    }
```

The delivery fact keeps all 99,441 orders. A null delay means the outcome is unknown. The review fact has one row per order and review pair with usable text. The seller bridge keeps one row per order and seller. A separate label_check table records manual and predicted decisions. dbt enforces column names and types on fact_delivery and tests keys, relationships, categories, date logic, order grain, text counts and weather coverage.

### Data and privacy

[Source links, licences and counting rules](docs/data.md) · [Manual review protocol](docs/evaluation.md) · [Presentation notes](docs/presentation.md)

The extractor needs no login. Bronze stores unchanged objects and verifies the readback. The Silver step omits customer identifiers, generalises destinations, replaces order, seller and review identifiers with keyed hashes and masks likely contacts and long numbers. Two cleaned review rows contain contact replacements and 214 contain number replacements. Masking can miss names. Keep the Codespace, source files, text, vectors, local keys and Docker volumes private. Never commit data or credentials. Restrict access to the course team and remove working copies when the assessment retention period ends.

The loader can write Silver and Gold. The dashboard has only Gold SELECT access as g26_read. Order and seller references on screen are shortened tokens. They change with a fresh local key. The web app uses Flask and Gunicorn to serve the four views without another analytics service. A snapshot can include tokens, so keep it private.

### Check a failure

- If the first run is still encoding reviews, `python3 ops/progress.py` shows progress. A restart reuses committed vectors.
- If the first build fails, check Docker storage with `docker system df` and inspect the last error. Retry `bash project.sh start` after resolving it. For a failed DAG run, correct the input or service failure, then use `bash project.sh demo`.
- To check the sources separately, run `bash collect.sh` while the DAG is idle. This optional diagnostic uses a separate Bronze volume. See [data notes](docs/data.md). The complete project only needs project.sh.
- Check `data/with_weather/profile.json` for raw field counts, `bronze.json` for checksums and `summary.json` for exclusions. dbt writes its results under `data/dbt_target`. Do not present a previous dashboard as evidence that a failed run succeeded.

### Software references

[Airflow](https://airflow.apache.org/docs/apache-airflow/2.10.5/) · [dbt data tests](https://docs.getdbt.com/docs/build/data-tests) · [Model contracts](https://docs.getdbt.com/docs/mesh/govern/model-contracts) · [PostgreSQL](https://www.postgresql.org/docs/16/) · [pgvector](https://github.com/pgvector/pgvector) · [Multilingual MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) · [ONNX Runtime](https://onnxruntime.ai/) · [Flask](https://flask.palletsprojects.com/)

The model runs locally. Its six Portuguese example groups are classification rules written for this project. Only actual Olist reviews enter the evaluation. The AI tool disclosure and individual contribution records belong in the report appendix.
