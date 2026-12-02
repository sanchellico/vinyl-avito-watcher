#!/usr/bin/env python3
from pathlib import Path

theme = Path(
    "/var/lib/docker/volumes/deviceme-pro_pro_wp_data/_data/wp-content/themes/deviceme-pro"
)

fn = theme / "functions.php"
src = fn.read_text()
old_fonts = (
    "https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700"
    "&family=Syne:wght@600;700;800&display=swap"
)
new_fonts = (
    "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@500;600;700"
    "&family=Manrope:wght@400;500;600;700&family=Syne:wght@600;700;800&display=swap"
)
if old_fonts not in src:
    raise SystemExit("FAIL: fonts url")
src = src.replace(old_fonts, new_fonts, 1)
if "'1.2.4'" in src:
    src = src.replace("'1.2.4'", "'1.2.5'", 1)
elif '"1.2.4"' in src:
    src = src.replace('"1.2.4"', '"1.2.5"', 1)
else:
    # bump whatever current version
    import re

    src2, n = re.subn(
        r"(get_stylesheet_directory_uri\(\) \. '/assets/css/pro\.css',\n"
        r"\s*\['blocksy-parent', 'deviceme-pro-fonts'\],\n"
        r"\s*)'([^']+)'",
        r"\1'1.2.5'",
        src,
        count=1,
    )
    if n != 1:
        raise SystemExit("FAIL: version")
    src = src2
fn.write_text(src)
print("functions OK")

css = theme / "assets/css/pro.css"
c = css.read_text()
if "--dmpro-product-title" not in c:
    needle = '  --dmpro-display: "Syne", "Manrope", sans-serif;\n'
    if needle not in c:
        raise SystemExit("FAIL: display var")
    c = c.replace(
        needle,
        needle
        + '  --dmpro-product-title: "IBM Plex Sans", "Manrope", system-ui, sans-serif;\n',
        1,
    )

if "font-family: var(--dmpro-product-title)" not in c:
    marker = "/* Woo */\n.woocommerce ul.products li.product,"
    if marker not in c:
        raise SystemExit("FAIL: woo marker")
    block = """/* Product card / product page titles */
.woocommerce ul.products li.product .woocommerce-loop-product__title,
.woocommerce-page ul.products li.product .woocommerce-loop-product__title,
[data-products] .woocommerce-loop-product__title,
.woocommerce-loop-product__title,
.woocommerce ul.products li.product .woocommerce-loop-product__title a,
.woocommerce-page ul.products li.product .woocommerce-loop-product__title a,
[data-products] .woocommerce-loop-product__title a,
.product_title,
.entry-summary .product_title,
h1.product_title {
  font-family: var(--dmpro-product-title) !important;
  font-weight: 600;
  letter-spacing: -0.015em;
}

"""
    c = c.replace(marker, block + marker, 1)

css.write_text(c)
print("css OK")
