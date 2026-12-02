#!/usr/bin/env python3
"""Wire mobile hero sources via <picture> + CSS object-position."""
from pathlib import Path

FP = Path("/tmp/front-page.php")
CSS = Path("/tmp/hero-carousel.css")

# --- front-page.php ---
src = FP.read_text(encoding="utf-8")

old_slides = """        $dm_hero_slides = array(
            array(
                'src' => $dm_hero_uri . '/dm-hero-01-iphone.jpg',
                'alt' => 'iPhone Duo — оригинальная техника Apple',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-02-macbook.jpg',
                'alt' => 'MacBook — техника Apple для работы',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-03-watch-airpods.jpg',
                'alt' => 'Apple Watch и AirPods',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-04-iphone-duo.jpg',
                'alt' => 'DeviceMe.ru и DeviceMe.pro — магазин и сервис Apple',
            ),
        );
"""

new_slides = """        $dm_hero_slides = array(
            array(
                'src' => $dm_hero_uri . '/dm-hero-01-iphone.jpg',
                'src_mobile' => $dm_hero_uri . '/dm-hero-01-iphone-m.jpg',
                'alt' => 'iPhone Duo — оригинальная техника Apple',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-02-macbook.jpg',
                'src_mobile' => $dm_hero_uri . '/dm-hero-02-macbook-m.jpg',
                'alt' => 'MacBook — техника Apple для работы',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-03-watch-airpods.jpg',
                'src_mobile' => $dm_hero_uri . '/dm-hero-03-watch-airpods-m.jpg',
                'alt' => 'Apple Watch и AirPods',
            ),
            array(
                'src' => $dm_hero_uri . '/dm-hero-04-iphone-duo.jpg',
                'src_mobile' => $dm_hero_uri . '/dm-hero-04-iphone-duo-m.jpg',
                'alt' => 'DeviceMe.ru и DeviceMe.pro — магазин и сервис Apple',
            ),
        );
"""

if "src_mobile" in src and "dm-hero-01-iphone-m.jpg" in src:
    print("front-page slides already have src_mobile")
else:
    if old_slides not in src:
        raise SystemExit("slides block not found for mobile patch")
    src = src.replace(old_slides, new_slides, 1)
    print("OK slides src_mobile")

old_img = """                        <figure class="dm-hero__slide<?php echo 0 === $idx ? ' is-active' : ''; ?>">
                            <img
                                src="<?php echo esc_url($slide['src']); ?>"
                                alt=""
                                width="1280"
                                height="720"
                                decoding="async"
                                <?php echo 0 === $idx ? 'fetchpriority="high"' : 'loading="lazy"'; ?>
                            >
                        </figure>
"""

new_img = """                        <figure class="dm-hero__slide<?php echo 0 === $idx ? ' is-active' : ''; ?>">
                            <picture>
                                <?php if (!empty($slide['src_mobile'])) : ?>
                                    <source
                                        media="(max-width: 767px)"
                                        srcset="<?php echo esc_url($slide['src_mobile']); ?>"
                                        width="720"
                                        height="1280"
                                    >
                                <?php endif; ?>
                                <img
                                    src="<?php echo esc_url($slide['src']); ?>"
                                    alt=""
                                    width="1280"
                                    height="720"
                                    decoding="async"
                                    <?php echo 0 === $idx ? 'fetchpriority="high"' : 'loading="lazy"'; ?>
                                >
                            </picture>
                        </figure>
"""

if "<picture>" in src and "src_mobile" in src and "max-width: 767px" in src:
    print("front-page picture already wired")
else:
    if old_img not in src:
        raise SystemExit("img markup not found")
    src = src.replace(old_img, new_img, 1)
    print("OK picture markup")

FP.write_text(src, encoding="utf-8")

# --- CSS ---
css = CSS.read_text(encoding="utf-8")
old_mobile = """@media (max-width: 767px) {
  .dm-hero.dm-hero--cinema {
    min-height: min(78vh, 640px);
  }

  .dm-hero__slide img {
    object-position: 72% center;
  }
"""

new_mobile = """@media (max-width: 767px) {
  .dm-hero.dm-hero--cinema {
    min-height: min(82vh, 720px);
  }

  .dm-hero__slide img {
    object-position: center 35%;
  }

  .dm-hero__slide picture,
  .dm-hero__slide picture img {
    width: 100%;
    height: 100%;
    display: block;
  }
"""

if "object-position: center 35%" in css:
    print("CSS mobile already updated")
else:
    if old_mobile not in css:
        raise SystemExit("CSS mobile block not found")
    css = css.replace(old_mobile, new_mobile, 1)
    print("OK CSS mobile")

# Ensure picture fills slide on all viewports
if ".dm-hero__slide picture {" not in css:
    css = css.replace(
        ".dm-hero__slide img {",
        """.dm-hero__slide picture {
  width: 100%;
  height: 100%;
  display: block;
}

.dm-hero__slide img {""",
        1,
    )
    print("OK CSS picture fill")

CSS.write_text(css, encoding="utf-8")
print("done")
