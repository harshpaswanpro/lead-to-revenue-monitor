-- One row per lead, carrying everything that happened to it afterwards.
create or replace table mart_leads as
with good_deals as (
    select * from stg_deals
    where lead_id not in (select lead_id from quarantine)
),
sales as (
    select
        d.seller_id,
        min(o.ordered_at)                                           as first_sale_at,
        sum(o.revenue)                                              as revenue_total,
        sum(o.revenue) filter (
            where o.ordered_at < d.won_at + to_days($revenue_days)) as revenue_window
    from good_deals d
    join stg_orders o using (seller_id)
    where o.status not in ('canceled', 'unavailable')
      and o.ordered_at >= d.won_at
      and cast(o.ordered_at as date) <= $last_order_date
    group by d.seller_id
)
select
    l.lead_id,
    l.lead_date,
    cast(date_trunc('month', l.lead_date) as date)          as lead_month,
    cast(date_trunc('week', l.lead_date) as date)           as lead_week,
    l.source,
    l.landing_page,
    d.lead_id is not null                                   as won_ever,
    cast(d.won_at as date)                                  as won_date,
    date_diff('day', l.lead_date, cast(d.won_at as date))   as days_to_win,
    coalesce(date_diff('day', l.lead_date, cast(d.won_at as date)) <= $alert_days, false)  as won_fast,
    coalesce(date_diff('day', l.lead_date, cast(d.won_at as date)) <= $report_days, false) as won,
    d.segment,
    d.lead_type,
    d.sales_rep,
    d.seller_id,
    cast(s.first_sale_at as date)                           as first_sale_date,
    date_diff('day', cast(d.won_at as date), cast(s.first_sale_at as date)) as days_to_first_sale,
    coalesce(s.revenue_total, 0)                            as revenue_total,
    coalesce(s.revenue_window, 0)                           as revenue_window,
    -- True only when the full revenue window fits inside the order data.
    coalesce(cast(d.won_at as date) + cast($revenue_days as integer) <= $last_order_date, false) as revenue_complete,
    l.lead_date between $first_lead_date and $last_lead_date as in_scope
from stg_leads l
left join good_deals d using (lead_id)
left join sales s using (seller_id);
