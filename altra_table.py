"""Build an HTML table of Altra men's shoes by category.

Uses the Shopify product JSON for each men's collection saved under
/tmp/altra_collections. Outputs altra_mens_shoes.html.
"""
from __future__ import annotations

import json
from html import escape
from pathlib import Path

SRC = Path("/tmp/altra_collections")
OUT = Path(__file__).parent / "altra_mens_shoes.html"
SITE = "https://www.altrarunning.com"

# Order matters: Best Seller and New Arrival first as "best/greatest" markers.
COLLECTIONS: list[tuple[str, str]] = [
    ("mens-best-sellers",               "Best Seller"),
    ("mens-new-arrivals",               "New Arrival"),
    ("mens-podiatrist-recommended-shoes","Podiatrist Recommended"),
    ("mens-road-running-shoes",         "Road Running"),
    ("mens-trail-running-shoes",        "Trail Running"),
    ("mens-hiking-shoes",               "Hiking"),
    ("mens-walking-shoes",              "Walking"),
    ("mens-waterproof-shoes",           "Waterproof"),
    ("mens-wide-shoes",                 "Wide Fit"),
    ("mens-gym-and-training-shoes",     "Gym / Training"),
]


def load_collection(slug: str) -> list[dict]:
    p = SRC / f"{slug}.json"
    return json.loads(p.read_text()).get("products", [])


def main():
    # shoe_handle -> {title, url, price, image, categories: set}
    shoes: dict[str, dict] = {}
    for slug, label in COLLECTIONS:
        for p in load_collection(slug):
            handle = p["handle"]
            title = p["title"].replace("Men's ", "").strip()
            url = f"{SITE}/en-us/products/{handle}"
            variants = p.get("variants", [])
            price = variants[0].get("price") if variants else None
            images = p.get("images", [])
            image = images[0].get("src") if images else None
            rec = shoes.setdefault(handle, {
                "title": title, "url": url, "price": price,
                "image": image, "categories": set(),
            })
            rec["categories"].add(label)

    rows = sorted(shoes.values(),
                  key=lambda r: (
                      # Best Sellers first, then by name
                      0 if "Best Seller" in r["categories"] else 1,
                      r["title"].lower(),
                  ))

    # Build pretty HTML
    cat_order = [lbl for _, lbl in COLLECTIONS]
    BADGE = {
        "Best Seller":          "#d62728",
        "New Arrival":          "#2ca02c",
        "Podiatrist Recommended":"#8c564b",
        "Road Running":         "#1f77b4",
        "Trail Running":        "#bcbd22",
        "Hiking":               "#9467bd",
        "Walking":              "#17becf",
        "Waterproof":           "#7f7f7f",
        "Wide Fit":             "#ff7f0e",
        "Gym / Training":       "#e377c2",
    }

    def badge(label: str) -> str:
        c = BADGE.get(label, "#555")
        return (f'<span style="display:inline-block;padding:2px 8px;border-radius:10px;'
                f'background:{c};color:#fff;font-size:11px;font-weight:600;margin:1px 2px;'
                f'white-space:nowrap;">{escape(label)}</span>')

    parts: list[str] = []
    parts.append("<!doctype html><html lang='en'><head><meta charset='utf-8'>")
    parts.append("<title>Altra Men's Shoes — by Category</title>")
    parts.append("<style>"
                 "body{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;"
                 "margin:24px;color:#222;}"
                 "h1{margin:0 0 8px 0;}"
                 "p.intro{color:#555;margin:0 0 18px 0;}"
                 "table{border-collapse:collapse;width:100%;font-size:13px;}"
                 "th,td{padding:8px 10px;border-bottom:1px solid #e2e2e2;text-align:left;vertical-align:middle;}"
                 "th{background:#f5f5f5;position:sticky;top:0;}"
                 "tr:hover{background:#fafafa;}"
                 "td.thumb img{width:60px;height:60px;object-fit:contain;border-radius:6px;background:#fff;border:1px solid #eee;}"
                 "a.shoe{font-weight:600;color:#0a58ca;text-decoration:none;}"
                 "a.shoe:hover{text-decoration:underline;}"
                 "td.price{white-space:nowrap;color:#444;font-variant-numeric:tabular-nums;}"
                 "td.cats{max-width:480px;}"
                 ".legend{margin:6px 0 18px 0;}"
                 "</style></head><body>")

    parts.append(f"<h1>Altra Running — Men's Shoes</h1>")
    parts.append(f"<p class='intro'>Compiled from Altra's category collections. "
                 f"{len(rows)} unique shoes. Each badge marks a collection the shoe appears in "
                 f"(Best Seller / New Arrival / Podiatrist Recommended are Altra's 'best/greatest' markers).</p>")
    parts.append("<div class='legend'>")
    for c in cat_order:
        parts.append(badge(c))
    parts.append("</div>")

    parts.append("<table>")
    parts.append("<thead><tr>"
                 "<th></th><th>Shoe</th><th>Price</th><th>Categories / Best-fit</th>"
                 "</tr></thead><tbody>")

    for r in rows:
        cats_sorted = sorted(r["categories"], key=lambda c: cat_order.index(c))
        cat_html = "".join(badge(c) for c in cats_sorted)
        img_html = (f'<img src="{escape(r["image"])}" alt="" loading="lazy">'
                    if r["image"] else "")
        price = f"${r['price']}" if r["price"] else ""
        parts.append(
            f"<tr>"
            f"<td class='thumb'>{img_html}</td>"
            f"<td><a class='shoe' href='{escape(r['url'])}' target='_blank' rel='noopener'>{escape(r['title'])}</a></td>"
            f"<td class='price'>{escape(price)}</td>"
            f"<td class='cats'>{cat_html}</td>"
            f"</tr>"
        )

    parts.append("</tbody></table>")
    parts.append(f"<p style='color:#888;font-size:11px;margin-top:24px;'>"
                 f"Source: altrarunning.com Shopify collection endpoints, fetched 2026-06-19. "
                 f"Click a shoe name to open its product page.</p>")
    parts.append("</body></html>")

    OUT.write_text("".join(parts))
    print(f"Wrote {OUT}  ({len(rows)} shoes)")
    # quick category counts
    counts = {}
    for r in rows:
        for c in r["categories"]:
            counts[c] = counts.get(c, 0) + 1
    for c in cat_order:
        print(f"  {c:24s} {counts.get(c, 0)}")


if __name__ == "__main__":
    main()
