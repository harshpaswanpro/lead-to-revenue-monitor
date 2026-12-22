-- name: funnel
select
    count(*)                                                        as leads,
    count(*) filter (where won)                                     as won,
    count(*) filter (where won and first_sale_date is not null)     as sold,
    round(sum(revenue_total) filter (where won), 2)                 as revenue
from mart_leads where in_scope;

-- name: by_month
select
    lead_month,
    count(*)                                as leads,
    count(*) filter (where won_fast)        as won_fast,
    count(*) filter (where won)             as won,
    count(*) filter (where won) / count(*)  as conversion
from mart_leads where in_scope
group by lead_month order by lead_month;

-- name: by_source
select
    source,
    count(*)                                                        as leads,
    count(*) filter (where won)                                     as won,
    count(*) filter (where won) / count(*)                          as conversion,
    count(*) filter (where won and first_sale_date is not null)     as sold,
    round(coalesce(sum(revenue_total) filter (where won), 0), 2)    as revenue,
    round(coalesce(sum(revenue_total) filter (where won), 0) / count(*), 2) as revenue_per_lead
from mart_leads where in_scope
group by source order by leads desc, source;

-- name: by_landing_page
select
    landing_page,
    count(*)                                as leads,
    count(*) filter (where won)             as won,
    count(*) filter (where won) / count(*)  as conversion
from mart_leads where in_scope
group by landing_page having count(*) >= 100
order by conversion desc, landing_page;

-- name: by_week
select
    lead_week,
    count(*)                                    as leads,
    count(*) filter (where won_fast)            as won_fast,
    count(*) filter (where won_fast) / count(*) as conversion
from mart_leads where in_scope
group by lead_week order by lead_week;

-- name: by_rep
select
    left(sales_rep, 8)                                              as sales_rep,
    count(*)                                                        as deals,
    median(days_to_win)                                             as median_days_to_win,
    count(*) filter (where first_sale_date is not null) / count(*)  as sold_share,
    round(sum(revenue_total), 2)                                    as revenue
from mart_leads where in_scope and won
group by sales_rep having count(*) >= 20
order by deals desc, sales_rep;

-- name: activation
-- Only deals with a full revenue window, so newer deals are not penalised.
select
    coalesce(lead_type, 'not recorded')                             as lead_type,
    count(*)                                                        as deals,
    count(*) filter (where revenue_window > 0)                      as sold_in_window,
    count(*) filter (where revenue_window > 0) / count(*)           as activation,
    round(sum(revenue_window), 2)                                   as revenue_window
from mart_leads where in_scope and won and revenue_complete
group by 1 order by deals desc, 1;

-- name: speed
select d.day_limit, count(*) filter (where m.days_to_win <= d.day_limit) as won,
       count(*) filter (where m.days_to_win <= d.day_limit) / count(*)   as share_of_won
from mart_leads m
cross join (values (7), (14), (30), (60), (90)) d(day_limit)
where m.in_scope and m.won
group by d.day_limit order by d.day_limit;

-- name: source_without_top_seller
-- One very large seller can make its whole source look valuable. Show both views.
with top as (
    select lead_id from mart_leads where in_scope and won
    order by revenue_total desc, lead_id limit 1
)
select
    source,
    round(coalesce(sum(revenue_total) filter (where won), 0) / count(*), 2)         as revenue_per_lead,
    round(coalesce(sum(revenue_total) filter (
        where won and lead_id not in (select lead_id from top)), 0) / count(*), 2)  as without_top_seller
from mart_leads where in_scope
group by source having count(*) >= 100
order by revenue_per_lead desc, source;

-- name: concentration
with ranked as (
    select revenue_total, row_number() over (order by revenue_total desc, lead_id) as place
    from mart_leads where in_scope and won
)
select
    sum(revenue_total) filter (where place = 1) / sum(revenue_total)    as top_1_share,
    sum(revenue_total) filter (where place <= 10) / sum(revenue_total)  as top_10_share
from ranked;
