# WordPress Embed Instructions

## Approval requirement

Do not modify the live WordPress form or add script files until the Texitech
site owner approves the embed and static asset locations.

## Deployment steps

1. Publish `frontend/widget/widget.css` and `frontend/widget/widget.js` to an
   approved HTTPS static location or WordPress media/static location.
2. Add `window.TEXITECH_AI_API_URL` with only the approved backend HTTPS origin.
3. Add the CSS and JavaScript before `</body>`.
4. Test in staging WordPress first.
5. Test desktop, tablet, mobile, keyboard navigation, and iframe fallback.
6. Do not copy the live form fields into the JavaScript.
7. Keep the existing WordPress form submission handler and consent validation.
8. Confirm the form is framed successfully or use the direct link fallback.
9. Do not claim submission success unless WordPress confirms the submission.

```html
<script>
  window.TEXITECH_AI_API_URL = "https://api.approved-domain.example";
</script>
<link
  rel="stylesheet"
  href="https://cdn.approved-domain.example/widget/widget.css"
/>
<script
  src="https://cdn.approved-domain.example/widget/widget.js"
  defer
></script>
```

Configure WordPress CSP/frame policy only if approved. The existing form may
block embedding through future headers or CAPTCHA changes; then the direct
form page link must remain the fallback.
