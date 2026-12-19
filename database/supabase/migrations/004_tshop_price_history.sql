-- TShop catalogue price-history extension.
-- Apply after the primary schema and RLS migrations.

alter table public.product_price_history
add column if not exists discounted_price numeric(14, 2)
check (discounted_price is null or discounted_price >= 0);

create index if not exists idx_price_history_discounted
on public.product_price_history(discounted_price)
where discounted_price is not null;
