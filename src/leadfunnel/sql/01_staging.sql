-- Clean copies of the raw tables: typed dates, one name for a missing source.
create or replace table stg_leads as
select
    mql_id                                          as lead_id,
    cast(first_contact_date as date)                as lead_date,
    landing_page_id                                 as landing_page,
    coalesce(nullif(trim(origin), ''), 'unknown')   as source,
    nullif(trim(origin), '') is null                as source_blank
from raw_leads;

create or replace table stg_deals as
select
    mql_id                          as lead_id,
    seller_id,
    sdr_id,
    sr_id                           as sales_rep,
    cast(won_date as timestamp)     as won_at,
    business_segment                as segment,
    lead_type,
    declared_monthly_revenue
from raw_deals;

create or replace table stg_orders as
select
    seller_id,
    order_id,
    cast(ordered_at as timestamp)   as ordered_at,
    status,
    cast(revenue as double)         as revenue
from raw_orders;

-- Rows that break a hard rule are set aside, never silently dropped.
create or replace table quarantine as
select d.lead_id, d.seller_id, l.lead_date, d.won_at, 'deal won before first contact' as reason
from stg_deals d
join stg_leads l using (lead_id)
where cast(d.won_at as date) < l.lead_date;
