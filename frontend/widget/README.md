# Standalone Texitech Sales Widget

This directory contains a browser-only, auto-injecting WordPress-compatible widget.

Add this before `</body>`:

```html
<script>
  window.TEXITECH_AI_API_URL = "https://your-approved-api.example";
</script>
<link rel="stylesheet" href="https://your-approved-static.example/widget.css" />
<script src="https://your-approved-static.example/widget.js" defer></script>
```

The widget creates its own launcher, conversation panel, typing indicator,
product cards, inquiry form, and human-assistance controls. It contains no
Supabase credentials, API secrets, or backend implementation.

The existing Texitech inquiry form is embedded only when the API marks it as
supported; otherwise, the widget presents its original external form link.

