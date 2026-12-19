# TShop Product Catalogue Integration

The TShop catalogue is a separate integration from the Texitech knowledge
crawler. It prefers public WooCommerce API data, then falls back to public HTML
when an API is unavailable.

## Access Policy

- `robots.txt` is fetched and enforced before each product URL.
- The current TShop robots policy allows `User-agent: *` and declares
  `Content-Signal: search=yes,ai-train=no,use=reference`.
- The crawler uses `TexitechAISalesBot/0.1`.
- Direct HTTP requests are retried for transient failures.
- A Playwright Chromium fallback is available for browser-protected pages.
- The current TShop website responds with Cloudflare 403 challenges to direct
  HTTP and standalone Playwright requests. No CAPTCHA bypass or anti-bot
  evasion is implemented.

## Data Flow

```text
Product URL
    -> robots.txt check
    -> WooCommerce Store API
    -> public HTML fallback
    -> JSON-LD / DOM extraction
    -> verified Product model
    -> content hash
    -> catalogue repository
    -> Supabase product/source/price-history tables
```

## Extracted Fields

The extractor captures only fields that are present in the public response:

- Product name
- Product URL
- Description
- Brand
- Category
- Specifications
- Published price
- Discounted price
- Currency
- Availability
- Image URLs
- Variants
- Source URL
- Retrieval timestamp
- Content hash

Missing fields remain `None`. The catalogue never assumes that a product is in
stock because its page exists.

## API Preference

The crawler first checks:

```text
/wp-json/wc/store/v1/products?slug=<product-slug>
```

If the endpoint is unavailable or returns a non-JSON/403 response, the crawler
uses public HTML. It does not use a paid API or purchase a service.

## Catalogue Operations

`ProductCatalogueService` supports:

- Search by product name, description, brand, category, or specification.
- Category filtering.
- Verified-field product comparison.
- Price refresh.
- Changed-product detection through a SHA-256 content hash.
- Stale-data detection using retrieval timestamps.

Comparison output uses `None` for unavailable fields and never fills missing
facts from assumptions.

## Persistence

`SupabaseProductRepository` writes:

- Canonical product identity to `public.products`.
- Source URL, external ID, retrieval timestamp, raw snapshot, and content hash
  to `public.product_sources`.
- Published price, discounted price, currency, availability, and observation
  time to `public.product_price_history`.

Migration `004_tshop_price_history.sql` adds the discounted-price column.

## Real Data Test

`tests/integration/test_tshop_real_data.py` uses
`tests/fixtures/tshop_lenovo_real.json`, a snapshot of real TShop product data
captured through the integrated browser. It verifies:

- Product name and SKU
- Brand and category
- Published price and PKR currency
- InStock availability
- Specifications
- Source URL
- Retrieval timestamp

This test does not use a fabricated mock response.

An optional live test is available:

```powershell
$env:RUN_TSHOP_LIVE='1'
python -m pytest tests/integration/test_tshop_live.py -v
```

The live test is skipped by default. The standalone local browser currently
cannot pass TShop's Cloudflare challenge, so the live test is not counted as a
successful integration in this environment.

