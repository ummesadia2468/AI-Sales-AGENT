# Data Sources and Accuracy

## Source of Truth

- Texitech company and service facts: `https://www.texitech.com/`
- Published TShop product facts and prices:
  `https://www.t-shop.com.pk/`
- Existing Texitech inquiry form:
  `https://www.texitech.com/ai-sale-agent/`

## Rules

- Never invent prices, specifications, availability, warranties, delivery
  information, discounts, or company policies.
- Store source URL and retrieval timestamp for every product fact.
- Mark unavailable or unverified information explicitly.
- Detect stale product facts and verify important claims before recommendation.
- Do not submit an order or promise a purchase.
- Inspect the existing inquiry form and its submission mechanism before
  integration. Do not create a duplicate form.

## Crawl Policy

Crawlers must respect robots.txt and approved request limits. Crawl status,
page count, timestamps, and errors belong in `crawl_history`.

The TShop crawler uses `Content-Signal: use=reference` permission as a
reference-only source. It does not train models from TShop content.

The current TShop public pages are Cloudflare-protected. Direct HTTP and
WooCommerce API requests may return 403. The crawler detects challenges,
retries transient failures, and uses a browser fallback where supported.
It never bypasses a CAPTCHA or anti-bot control.

