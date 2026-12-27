with sellers as (
    select order_key, count(distinct seller_key) as n, count(*) as rows_seen
    from {{ ref('bridge_order_seller') }} group by 1
)
select order_key from {{ ref('fact_delivery') }}
left join sellers using (order_key)
where seller_count <> coalesce(n,0) or rows_seen <> n
