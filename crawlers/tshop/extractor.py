"""Extract verified TShop product facts from public HTML or WooCommerce API."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from itertools import product
from typing import Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from crawlers.tshop.errors import TShopParseError
from crawlers.tshop.models import TShopProduct, TShopVariant


class TShopExtractor:
    def extract(
        self,
        html: str,
        source_url: str,
        retrieved_at: datetime,
    ) -> TShopProduct:
        soup = BeautifulSoup(html, "html.parser")
        product_json = self._find_product_json(soup)
        if product_json is None:
            raise TShopParseError("No supported Product JSON-LD was found")

        name = _required_text(product_json.get("name"))
        external_id = self._external_id(product_json, source_url)
        description = _optional_text(product_json.get("description"))
        brand = self._brand(product_json, name)
        category = self._category(soup)
        specifications = self._specifications(soup)
        published_price, discounted_price, currency = self._prices(
            soup,
            product_json,
        )
        availability = self._availability(product_json)
        image_urls = self._images(soup, product_json, source_url)
        variants = self._variants(soup)

        values = {
            "external_id": external_id,
            "name": name,
            "source_url": source_url,
            "description": description,
            "brand": brand,
            "category": category,
            "specifications": specifications,
            "published_price": published_price,
            "discounted_price": discounted_price,
            "currency": currency,
            "availability": availability,
            "image_urls": image_urls,
            "variants": variants,
        }
        content_hash = _content_hash(values)
        return TShopProduct(
            external_id=external_id,
            name=name,
            source_url=source_url,
            retrieved_at=retrieved_at,
            content_hash=content_hash,
            description=description,
            brand=brand,
            category=category,
            specifications=specifications,
            published_price=published_price,
            discounted_price=discounted_price,
            currency=currency,
            availability=availability,
            image_urls=image_urls,
            variants=variants,
        )

    def extract_api(
        self,
        payload: dict[str, Any],
        source_url: str,
        retrieved_at: datetime,
    ) -> TShopProduct:
        if not payload:
            raise TShopParseError("WooCommerce API returned no product")

        name = _required_text(payload.get("name"))
        external_id = str(payload.get("id") or payload.get("sku") or "")
        if not external_id:
            raise TShopParseError("WooCommerce API product has no ID or SKU")

        prices = payload.get("prices") or {}
        published_price = _decimal(prices.get("regular_price"))
        discounted_price = _decimal(prices.get("sale_price"))
        if discounted_price == published_price:
            discounted_price = None
        currency = _optional_text(prices.get("currency_code"))
        in_stock = payload.get("is_in_stock")
        availability = (
            "InStock"
            if in_stock is True
            else "OutOfStock"
            if in_stock is False
            else None
        )

        values = {
            "external_id": external_id,
            "name": name,
            "source_url": source_url,
            "description": _html_text(payload.get("description")),
            "brand": _optional_text(payload.get("brand")),
            "category": self._api_category(payload),
            "specifications": self._api_specifications(payload),
            "published_price": published_price,
            "discounted_price": discounted_price,
            "currency": currency,
            "availability": availability,
            "image_urls": [
                image["src"]
                for image in payload.get("images", [])
                if isinstance(image, dict)
                and isinstance(image.get("src"), str)
            ],
            "variants": [],
        }
        content_hash = _content_hash(values)
        return TShopProduct(
            external_id=external_id,
            name=name,
            source_url=source_url,
            retrieved_at=retrieved_at,
            content_hash=content_hash,
            description=_html_text(payload.get("description")),
            brand=_optional_text(payload.get("brand")),
            category=self._api_category(payload),
            specifications=self._api_specifications(payload),
            published_price=published_price,
            discounted_price=discounted_price,
            currency=currency,
            availability=availability,
            image_urls=[
                image["src"]
                for image in payload.get("images", [])
                if isinstance(image, dict)
                and isinstance(image.get("src"), str)
            ],
            variants=[],
        )

    def _find_product_json(self, soup: BeautifulSoup) -> dict[str, Any] | None:
        for script in soup.select('script[type="application/ld+json"]'):
            try:
                payload = json.loads(script.string or "")
            except (json.JSONDecodeError, TypeError):
                continue
            candidates = _json_objects(payload)
            for candidate in candidates:
                if candidate.get("@type") == "Product":
                    return candidate
        return None

    def _external_id(
        self,
        product_json: dict[str, Any],
        source_url: str,
    ) -> str:
        sku = product_json.get("sku")
        if sku is not None:
            return str(sku)
        slug = source_url.rstrip("/").rsplit("/", 1)[-1]
        if not slug:
            raise TShopParseError("Product has no SKU or URL slug")
        return slug

    def _brand(
        self,
        product_json: dict[str, Any],
        name: str,
    ) -> str | None:
        brand = product_json.get("brand")
        if isinstance(brand, dict):
            brand = brand.get("name")
        if isinstance(brand, str) and brand.strip():
            return brand.strip()

        prefix = name.split(maxsplit=1)[0].strip()
        return prefix or None

    def _category(self, soup: BeautifulSoup) -> str | None:
        meta = soup.select_one(".product_meta")
        if meta:
            text = meta.get_text(" ", strip=True)
            match = re.search(r"Category:\s*(.+)", text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    def _specifications(self, soup: BeautifulSoup) -> dict[str, str]:
        specifications: dict[str, str] = {}
        section = ""
        for row in soup.select("table.SpecValueTable tr"):
            cells = [
                cell.get_text(" ", strip=True)
                for cell in row.select("th, td")
            ]
            cells = [cell for cell in cells if cell]
            if len(cells) == 1:
                section = cells[0]
            elif len(cells) >= 2:
                key = f"{section} / {cells[0]}" if section else cells[0]
                specifications[key] = " ".join(cells[1:])
        return specifications

    def _prices(
        self,
        soup: BeautifulSoup,
        product_json: dict[str, Any],
    ) -> tuple[Decimal | None, Decimal | None, str | None]:
        published_price = None
        discounted_price = None
        currency = None

        offer = product_json.get("offers")
        if isinstance(offer, list):
            offer = offer[0] if offer else {}
        if isinstance(offer, dict):
            published_price = _decimal(offer.get("price"))
            currency = _optional_text(offer.get("priceCurrency"))

        regular = soup.select_one(".price del .amount")
        sale = soup.select_one(".price ins .amount")
        if regular:
            published_price = _decimal(regular.get_text(" ", strip=True))
        if sale:
            discounted_price = _decimal(sale.get_text(" ", strip=True))
            if published_price is not None:
                discounted_price = _decimal(sale.get_text(" ", strip=True))

        if discounted_price == published_price:
            discounted_price = None
        return published_price, discounted_price, currency

    def _availability(self, product_json: dict[str, Any]) -> str | None:
        offer = product_json.get("offers")
        if isinstance(offer, list):
            offer = offer[0] if offer else {}
        if not isinstance(offer, dict):
            return None
        availability = offer.get("availability")
        if isinstance(availability, str):
            return availability.rsplit("/", 1)[-1]
        return None

    def _images(
        self,
        soup: BeautifulSoup,
        product_json: dict[str, Any],
        source_url: str,
    ) -> list[str]:
        urls: list[str] = []
        image = product_json.get("image")
        if isinstance(image, str):
            urls.append(image)
        elif isinstance(image, list):
            urls.extend(item for item in image if isinstance(item, str))

        for element in soup.select(
            ".woocommerce-main-thumb, .woocommerce-main-image"
        ):
            url = element.get("src") or element.get("data-src")
            if isinstance(url, str):
                urls.append(urljoin(source_url, url))

        return list(dict.fromkeys(urls))

    def _variants(self, soup: BeautifulSoup) -> list[TShopVariant]:
        selectors = soup.select("form.variations_form select[name^='attribute_']")
        if not selectors:
            return []

        attributes: list[tuple[str, list[str]]] = []
        for selector in selectors:
            name_value = selector.get("name")
            name = name_value if isinstance(name_value, str) else ""
            label_value = selector.get("aria-label")
            label = (
                label_value
                if isinstance(label_value, str)
                else name.replace("attribute_", "")
            )
            options = [
                option.get_text(" ", strip=True)
                for option in selector.select("option")
                if option.get("value")
            ]
            attributes.append((label, options))

        variants: list[TShopVariant] = []
        for combination in product(*(values for _, values in attributes)):
            values = dict(
                zip(
                    (name for name, _ in attributes),
                    combination,
                    strict=True,
                )
            )
            variants.append(
                TShopVariant(
                    name=" / ".join(combination),
                    attributes=values,
                )
            )
        return variants

    def _api_category(self, payload: dict[str, Any]) -> str | None:
        categories = payload.get("categories")
        if isinstance(categories, list) and categories:
            category = categories[0]
            if isinstance(category, dict):
                return _optional_text(category.get("name"))
        return None

    def _api_specifications(
        self,
        payload: dict[str, Any],
    ) -> dict[str, str]:
        attributes = payload.get("attributes")
        if not isinstance(attributes, list):
            return {}
        return {
            str(attribute["name"]): ", ".join(
                str(option)
                for option in attribute.get("options", [])
            )
            for attribute in attributes
            if isinstance(attribute, dict)
            and isinstance(attribute.get("name"), str)
        }


def _json_objects(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        result = [payload]
        graph = payload.get("@graph")
        if isinstance(graph, list):
            result.extend(item for item in graph if isinstance(item, dict))
        return result
    if isinstance(payload, list):
        return [
            item
            for value in payload
            for item in _json_objects(value)
        ]
    return []


def _required_text(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise TShopParseError("Required product text is missing")
    return value.strip()


def _optional_text(value: Any) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _html_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return BeautifulSoup(value, "html.parser").get_text(" ", strip=True) or None


def _decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^\d.,-]", "", str(value))
    cleaned = cleaned.replace(",", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _content_hash(values: dict[str, Any]) -> str:
    serialized = json.dumps(
        values,
        default=str,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
