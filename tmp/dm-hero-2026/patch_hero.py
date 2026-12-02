#!/usr/bin/env python3
"""Deploy cinema hero carousel to DeviceMe.ru theme."""
from pathlib import Path
import shutil

THEME = Path(
    "/var/lib/docker/volumes/deviceme_wp_data/_data/wp-content/themes/deviceme-theme"
)
SRC = Path("/tmp/dm-hero-2026")
ASSETS = THEME / "assets" / "hero"
ASSETS.mkdir(parents=True, exist_ok=True)

for name in (
    "dm-hero-01-iphone.jpg",
    "dm-hero-02-macbook.jpg",
    "dm-hero-03-watch-airpods.jpg",
):
    shutil.copy2(SRC / name, ASSETS / name)
shutil.copy2(SRC / "hero-carousel.js", THEME / "assets" / "hero-carousel.js")
shutil.copy2(SRC / "hero-carousel.css", THEME / "assets" / "hero-carousel.css")
print("assets copied")

fp = THEME / "front-page.php"
text = fp.read_text()
old = """        <section class=\"dm-hero\">
            <div class=\"col-full\">
                <h1 class=\"dm-hero__title\">
                    <?php echo esc_html(get_theme_mod('deviceme_hero_title', 'Apple техника с гарантией')); ?>
                </h1>
                <p class=\"dm-hero__subtitle\">
                    <?php echo esc_html(get_theme_mod('deviceme_hero_subtitle', 'Лучшие устройства. Честные цены. Быстрая доставка.')); ?>
                </p>
                <div class=\"dm-hero__actions\">
                    <a href=\"<?php echo esc_url(get_permalink(wc_get_page_id('shop'))); ?>\" class=\"dm-hero__btn dm-hero__btn--primary\">
                        Каталог
                    </a>
                    <a href=\"<?php echo esc_url(home_url('/tradein/')); ?>\" class=\"dm-hero__btn dm-hero__btn--secondary\">
                        Trade-In
                    </a>
                    <a href=\"https://t.me/deviceme_ru\" class=\"dm-hero__btn dm-hero__btn--telegram\" target=\"_blank\" rel=\"noopener noreferrer\">
                        Telegram
                    </a>
                </div>
            </div>
        </section>"""

new = """        <?php
        $dm_hero_uri = get_stylesheet_directory_uri() . '/assets/hero';
        $dm_hero_slides = array(
            array(
                'src' => $dm_hero_uri . '/dm-hero-01-iphone.jpg',
                'alt' => 'iPhone — оригинальная техника Apple',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-02-macbook.jpg',
                'alt' => 'MacBook — техника Apple для работы',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-03-watch-airpods.jpg',
                'alt' => 'Apple Watch и AirPods',
            ),
        );
        ?>
        <section class=\"dm-hero dm-hero--cinema\" aria-roledescription=\"carousel\" aria-label=\"DeviceMe\">
            <div class=\"dm-hero__media\" aria-hidden=\"true\">
                <div class=\"dm-hero__slides\">
                    <?php foreach ($dm_hero_slides as $idx => $slide) : ?>
                        <figure class=\"dm-hero__slide<?php echo 0 === $idx ? ' is-active' : ''; ?>\">
                            <img
                                src=\"<?php echo esc_url($slide['src']); ?>\"
                                alt=\"\"
                                width=\"1280\"
                                height=\"720\"
                                decoding=\"async\"
                                <?php echo 0 === $idx ? 'fetchpriority=\"high\"' : 'loading=\"lazy\"'; ?>
                            >
                        </figure>
                    <?php endforeach; ?>
                </div>
                <div class=\"dm-hero__veil\"></div>
            </div>
            <div class=\"dm-hero__inner col-full\">
                <p class=\"dm-hero__brand\">DeviceMe</p>
                <h1 class=\"dm-hero__title\">
                    <?php echo esc_html(get_theme_mod('deviceme_hero_title', 'Apple техника с гарантией')); ?>
                </h1>
                <p class=\"dm-hero__subtitle\">
                    <?php echo esc_html(get_theme_mod('deviceme_hero_subtitle', 'Лучшие устройства. Честные цены. Быстрая доставка.')); ?>
                </p>
                <div class=\"dm-hero__actions\">
                    <a href=\"<?php echo esc_url(get_permalink(wc_get_page_id('shop'))); ?>\" class=\"dm-hero__btn dm-hero__btn--primary\">
                        Каталог
                    </a>
                    <a href=\"<?php echo esc_url(home_url('/tradein/')); ?>\" class=\"dm-hero__btn dm-hero__btn--secondary\">
                        Trade-In
                    </a>
                    <a href=\"https://t.me/deviceme_ru\" class=\"dm-hero__btn dm-hero__btn--telegram\" target=\"_blank\" rel=\"noopener noreferrer\">
                        Telegram
                    </a>
                </div>
                <div class=\"dm-hero__dots\" role=\"tablist\" aria-label=\"Слайды\">
                    <?php foreach ($dm_hero_slides as $idx => $slide) : ?>
                        <button
                            type=\"button\"
                            class=\"dm-hero__dot<?php echo 0 === $idx ? ' is-active' : ''; ?>\"
                            aria-label=\"<?php echo esc_attr(sprintf('Слайд %d', $idx + 1)); ?>\"
                            aria-current=\"<?php echo 0 === $idx ? 'true' : 'false'; ?>\"
                        ></button>
                    <?php endforeach; ?>
                </div>
            </div>
        </section>"""

if old not in text:
    raise SystemExit("FAIL: hero block not found in front-page.php")
fp.write_text(text.replace(old, new, 1))
print("front-page OK")

fn = THEME / "functions.php"
fsrc = fn.read_text()
if "deviceme_enqueue_hero_carousel" not in fsrc:
    hook = """
/**
 * Front-page cinema hero carousel.
 */
function deviceme_enqueue_hero_carousel() {
    if (!is_front_page()) {
        return;
    }
    wp_enqueue_style(
        'deviceme-hero-carousel',
        get_stylesheet_directory_uri() . '/assets/hero-carousel.css',
        array('deviceme-style'),
        '1.0.0'
    );
    wp_enqueue_script(
        'deviceme-hero-carousel',
        get_stylesheet_directory_uri() . '/assets/hero-carousel.js',
        array(),
        '1.0.0',
        true
    );
}
add_action('wp_enqueue_scripts', 'deviceme_enqueue_hero_carousel', 27);
"""
    # insert before tradein hero or at end before last closing
    marker = "function deviceme_enqueue_tradein_hero_storm"
    if marker in fsrc:
        fsrc = fsrc.replace(marker, hook + "\n" + marker, 1)
    else:
        fsrc = fsrc.rstrip() + "\n" + hook + "\n"
    # bump child theme style version lightly
    fsrc = fsrc.replace("'1.3.91'", "'1.3.93'", 1)
    fsrc = fsrc.replace("'1.3.92'", "'1.3.93'", 1)
    fn.write_text(fsrc)
    print("functions OK")
else:
    print("functions already has carousel enqueue")

# bump style.css Version header if present
css = THEME / "style.css"
c = css.read_text()
c2 = c.replace("Version:      1.3.92", "Version:      1.3.93", 1)
c2 = c2.replace("Version:      1.3.91", "Version:      1.3.93", 1)
if c2 != c:
    css.write_text(c2)
    print("style version bumped")
print("DONE")
