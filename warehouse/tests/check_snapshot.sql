select 1 as snapshot_mismatch
where (select count(*) from {{ ref('fact_delivery') }}) <> 99441
   or (select count(*) from {{ ref('fact_review') }}) <> 42687
   or (select count(*) from {{ ref('label_check') }}) <> 30
   or (select count(precipitation_mm) from {{ ref('fact_delivery') }} where delay_days is not null) <> 27903
