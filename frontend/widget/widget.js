(function () {
  "strict";

  const API_URL = (
    window.TEXITECH_AI_API_URL ||
    document.currentScript?.dataset.apiUrl ||
    ""
  ).replace(/\/$/, "");

  if (document.querySelector("#texitech-ai-widget")) return;

  let conversationId = null;
  let inquiryOfferShown = false;

  const launcher = document.createElement("button");
  launcher.type = "button";
  launcher.id = "texitech-ai-launcher";
  launcher.className = "texitech-ai-launcher";
  launcher.setAttribute("aria-label", "Open Texitech AI Sales Representative");
  launcher.setAttribute("aria-expanded", "false");
  launcher.setAttribute("aria-controls", "texitech-ai-widget");
  launcher.innerHTML =
    '<span class="texitech-ai-launcher-mark" aria-hidden="true">T</span>' +
    '<span class="texitech-ai-launcher-label">Need help choosing?</span>' +
    '<span class="texitech-ai-launcher-online" aria-hidden="true"></span>';

  const widget = document.createElement("section");
  widget.id = "texitech-ai-widget";
  widget.className = "texitech-ai-widget";
  widget.setAttribute("role", "dialog");
  widget.setAttribute("aria-label", "Texitech AI Sales Representative");
  widget.setAttribute("aria-modal", "false");
  widget.hidden = true;
  widget.innerHTML =
    '<header class="texitech-ai-header">' +
      '<div class="texitech-ai-representative">' +
        '<div class="texitech-ai-avatar" aria-hidden="true">T</div>' +
        '<div>' +
          '<strong>Texitech Sales Representative</strong>' +
          '<span><i aria-hidden="true"></i> Available to help</span>' +
        '</div>' +
      '</div>' +
      '<button class="texitech-ai-close" type="button" aria-label="Close sales representative">×</button>' +
    "</header>" +
    '<div id="texitech-ai-messages" class="texitech-ai-messages" aria-live="polite" aria-relevant="additions"></div>' +
    '<div class="texitech-ai-composer-wrap">' +
      '<div class="texitech-ai-actions" aria-label="Conversation options">' +
        '<button type="button" class="texitech-ai-action" data-action="human">Talk to a human</button>' +
        '<button type="button" class="texitech-ai-action" data-action="inquiry">Inquiry form</button>' +
      "</div>" +
      '<form id="texitech-ai-form" class="texitech-ai-form">' +
        '<label class="texitech-ai-visually-hidden" for="texitech-ai-input">Message Texitech Sales Representative</label>' +
        '<textarea id="texitech-ai-input" name="message" rows="1" maxlength="4000" required placeholder="Tell us what you need..." aria-label="Message"></textarea>' +
        '<button type="submit" aria-label="Send message">' +
          '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 20l18-8L3 4v6l13 2-13 2v6z"/></svg>' +
        "</button>" +
      "</form>" +
    "</div>";

  document.body.append(launcher, widget);

  const closeButton = widget.querySelector(".texitech-ai-close");
  const messages = widget.querySelector("#texitech-ai-messages");
  const form = widget.querySelector("#texitech-ai-form");
  const input = widget.querySelector("#texitech-ai-input");

  addAssistantMessage(
    "Hello. I’m your Texitech sales representative. Tell me what you’re looking for, and I’ll help you find the right product or solution.",
  );

  launcher.addEventListener("click", () => openWidget());
  closeButton.addEventListener("click", () => closeWidget());

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !widget.hidden) closeWidget();
  });

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 96)}px`;
  });

  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    addUserMessage(message);
    input.value = "";
    input.style.height = "auto";
    await sendMessage(message);
  });

  widget.querySelector('[data-action="human"]').addEventListener("click", () => {
    addAssistantMessage(
      "A Texitech team member can assist with complex or high-value requirements. When you’re ready, use the inquiry form below; it will preserve your details and the original Texitech validation.",
    );
    showInquiryOffer({
      inquiry_form_embed_supported: true,
      inquiry_form_url:
        "https://www.texitech.com/ai-sale-agent/" +
        (conversationId ? `?conversation_id=${encodeURIComponent(conversationId)}&source=ai_sales_widget` : ""),
    });
  });

  widget.querySelector('[data-action="inquiry"]').addEventListener("click", () => {
    showInquiryOffer({
      inquiry_form_embed_supported: true,
      inquiry_form_url:
        "https://www.texitech.com/ai-sale-agent/" +
        (conversationId ? `?conversation_id=${encodeURIComponent(conversationId)}&source=ai_sales_widget` : ""),
    });
  });

  function openWidget() {
    widget.hidden = false;
    launcher.setAttribute("aria-expanded", "true");
    requestAnimationFrame(() => {
      widget.classList.add("texitech-ai-widget-open");
      launcher.classList.add("texitech-ai-launcher-hidden");
      input.focus();
    });
  }

  function closeWidget() {
    widget.classList.remove("texitech-ai-widget-open");
    launcher.setAttribute("aria-expanded", "false");
    launcher.classList.remove("texitech-ai-launcher-hidden");
    window.setTimeout(() => {
      if (!widget.classList.contains("texitech-ai-widget-open")) {
        widget.hidden = true;
      }
    }, 220);
  }

  function escapeHtml(value) {
    const node = document.createElement("span");
    node.textContent = String(value);
    return node.innerHTML;
  }

  function addUserMessage(text) {
    const row = document.createElement("div");
    row.className = "texitech-ai-message texitech-ai-message-user";
    row.innerHTML =
      '<span class="texitech-ai-bubble"></span>';
    row.querySelector(".texitech-ai-bubble").textContent = text;
    messages.append(row);
    scrollToLatest();
  }

  function addAssistantMessage(text) {
    const row = document.createElement("div");
    row.className = "texitech-ai-message texitech-ai-message-assistant";
    row.innerHTML =
      '<div class="texitech-ai-mini-avatar" aria-hidden="true">T</div>' +
      '<div class="texitech-ai-bubble"></div>';
    row.querySelector(".texitech-ai-bubble").textContent = text;
    messages.append(row);
    scrollToLatest();
  }

  function showTyping() {
    const typing = document.createElement("div");
    typing.className =
      "texitech-ai-message texitech-ai-message-assistant texitech-ai-typing";
    typing.setAttribute("aria-label", "Sales representative is typing");
    typing.innerHTML =
      '<div class="texitech-ai-mini-avatar" aria-hidden="true">T</div>' +
      '<div class="texitech-ai-bubble"><i></i><i></i><i></i></div>';
    messages.append(typing);
    scrollToLatest();
    return typing;
  }

  async function sendMessage(message) {
    const typing = showTyping();
    try {
      if (!API_URL) {
        throw new Error("Texitech API URL is not configured");
      }
      const response = await fetch(`${API_URL}/api/v1/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          message,
          conversation_id: conversationId,
        }),
      });
      if (!response.ok) {
        throw new Error(`Chat request failed with status ${response.status}`);
      }
      const data = await response.json();
      conversationId = data.conversation_id || conversationId;
      typing.remove();
      addAssistantMessage(data.reply);

      if (
        Array.isArray(data.product_recommendations) &&
        data.product_recommendations.length
      ) {
        showProductCards(data.product_recommendations);
      }
      if (data.offer_inquiry_form) {
        showInquiryOffer(data);
      }
    } catch (error) {
      typing.remove();
      addAssistantMessage(
        "I’m unable to reach the sales service right now. Please try again shortly, or open the Texitech inquiry form for direct assistance.",
      );
      showErrorActions();
    }
  }

  function showErrorActions() {
    const existing = messages.querySelector(".texitech-ai-error-actions");
    if (existing) existing.remove();
    const actions = document.createElement("div");
    actions.className = "texitech-ai-error-actions";
    actions.innerHTML =
      '<button type="button" data-retry>Try again</button>' +
      '<a href="https://www.texitech.com/ai-sale-agent/" target="_blank" rel="noopener noreferrer">Open inquiry form</a>';
    actions.querySelector("[data-retry]").addEventListener("click", () => {
      input.focus();
    });
    messages.append(actions);
    scrollToLatest();
  }

  function showProductCards(products) {
    const grid = document.createElement("div");
    grid.className = "texitech-ai-product-grid";

    for (const product of products) {
      if (!product || !product.name || !product.source_url) continue;
      const card = document.createElement("article");
      card.className = "texitech-ai-product-card";

      if (product.image_url) {
        const image = document.createElement("img");
        image.src = product.image_url;
        image.alt = product.name;
        image.loading = "lazy";
        image.addEventListener("error", () => image.remove());
        card.append(image);
      }

      const content = document.createElement("div");
      content.className = "texitech-ai-product-content";

      const title = document.createElement("strong");
      title.textContent = product.name;
      content.append(title);

      if (product.stale) {
        const stale = document.createElement("span");
        stale.className = "texitech-ai-product-status";
        stale.textContent = "Price unavailable — record needs refresh";
        content.append(stale);
      } else if (product.verified_price) {
        const price = document.createElement("span");
        price.className = "texitech-ai-product-price";
        price.textContent = product.discounted_price
          ? `Sale ${product.currency || "PKR"} ${product.discounted_price}`
          : `${product.currency || "PKR"} ${product.verified_price}`;
        content.append(price);
        if (product.availability) {
          const availability = document.createElement("span");
          availability.className = "texitech-ai-product-status";
          availability.textContent = product.availability;
          content.append(availability);
        }
      }

      if (product.category) {
        const category = document.createElement("span");
        category.className = "texitech-ai-product-status";
        category.textContent = product.category;
        content.append(category);
      }

      if (
        !product.stale &&
        product.specifications &&
        typeof product.specifications === "object"
      ) {
        const entries = Object.entries(product.specifications).slice(0, 3);
        if (entries.length) {
          const specifications = document.createElement("span");
          specifications.className = "texitech-ai-product-status";
          specifications.textContent = entries
            .map(([name, value]) => `${name}: ${value}`)
            .join(" · ");
          content.append(specifications);
        }
      }

      const link = document.createElement("a");
      link.href = product.source_url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = "View verified product";
      content.append(link);
      card.append(content);
      grid.append(card);
    }

    if (grid.children.length) {
      messages.append(grid);
      scrollToLatest();
    }
  }

  function showInquiryOffer(data) {
    if (inquiryOfferShown) return;
    inquiryOfferShown = true;

    const offer = document.createElement("section");
    offer.className = "texitech-ai-inquiry";
    offer.setAttribute("aria-label", "Existing Texitech inquiry form");

    const text = document.createElement("p");
    text.textContent =
      "Continue with Texitech’s existing inquiry form. It is optional, and nothing is submitted until you choose to submit it.";
    offer.append(text);

    if (data.inquiry_form_embed_supported) {
      const iframe = document.createElement("iframe");
      iframe.title = "Texitech AI Sales Agent inquiry form";
      iframe.src = data.inquiry_form_url;
      iframe.loading = "lazy";
      iframe.referrerPolicy = "strict-origin-when-cross-origin";
      iframe.setAttribute(
        "sandbox",
        "allow-forms allow-scripts allow-same-origin allow-popups",
      );
      offer.append(iframe);
    } else {
      addInquiryLink(offer, data.inquiry_form_url);
    }

    messages.append(offer);
    scrollToLatest();
  }

  function addInquiryLink(container, url) {
    const link = document.createElement("a");
    link.className = "texitech-ai-inquiry-link";
    link.href = url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Open the existing Texitech inquiry form";
    container.append(link);
  }

  function scrollToLatest() {
    requestAnimationFrame(() => {
      messages.scrollTop = messages.scrollHeight;
    });
  }
})();
