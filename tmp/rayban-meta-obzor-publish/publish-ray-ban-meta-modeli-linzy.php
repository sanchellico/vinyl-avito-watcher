<?php
/**
 * wp eval-file /tmp/rayban-meta-obzor-publish/publish-ray-ban-meta-modeli-linzy.php --allow-root
 */
require_once ABSPATH . 'wp-admin/includes/image.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';

$dir = '/tmp/rayban-meta-obzor-publish';
$title = 'Ray-Ban Meta: чем отличаются модели, какие стёкла выбрать и стоит ли их покупать';
$slug = 'ray-ban-meta-modeli-linzy';
$excerpt = 'Wayfarer, Headliner и Skyler отличаются формой, а не камерой. Разбираем стёкла из прайса и кому какая пара подходит: студия, кухня, ремонт, образ и машина.';
$seo = 'Чем отличаются Wayfarer, Headliner и Skyler, какие стёкла Ray-Ban Meta выбрать для студии, кухни и машины, и сколько они держат батарею.';

$existing = get_posts(['name' => $slug, 'post_type' => 'post', 'post_status' => 'any', 'numberposts' => 1]);
if ($existing) {
    echo "SLUG_EXISTS id=" . $existing[0]->ID . "\n";
    exit(1);
}

$upload = wp_upload_dir();
$upload_path = $upload['path'];

$images = [
    'COVER' => [
        'src' => "$dir/rayban-cover.jpg",
        'dest' => 'rayban-meta-cover.jpg',
        'title' => 'Ray-Ban Meta: три формы оправы и зарядный кейс',
        'alt' => 'Три пары чёрных очков Ray-Ban Meta разной формы и зарядный кейс на деревянном столе',
    ],
    'FRAMES' => [
        'src' => "$dir/rayban-frames.jpg",
        'dest' => 'rayban-meta-frames.jpg',
        'title' => 'Формы оправ Ray-Ban Meta',
        'alt' => 'Три чёрные оправы: угловатый Wayfarer, округлый Headliner и кошачий глаз Skyler',
        'caption' => 'Слева классическая трапеция Wayfarer, в центре более круглый Headliner, справа кошачий глаз Skyler.',
    ],
    'LENSES' => [
        'src' => "$dir/rayban-lenses.jpg",
        'dest' => 'rayban-meta-lenses.jpg',
        'title' => 'Стёкла Ray-Ban Meta: зелёное, графит, аметист и сапфир',
        'alt' => 'Четыре пары очков со стёклами зелёного, серого, фиолетового и синего цвета',
        'caption' => 'Четыре характера стекла: постоянный зелёный, серый графит, фиолетовый Amethyst и синий Sapphire.',
    ],
    'BATTERY' => [
        'src' => "$dir/rayban-battery.jpg",
        'dest' => 'rayban-meta-battery.jpg',
        'title' => 'Зарядный кейс Ray-Ban Meta',
        'alt' => 'Чёрные очки лежат в открытом зарядном кейсе рядом с кабелем USB-C',
        'caption' => 'Кейс заряжает очки как наушники: около половины запаса возвращается за двадцать минут.',
    ],
    'WEAR' => [
        'src' => "$dir/rayban-wear.jpg",
        'dest' => 'rayban-meta-wear.jpg',
        'title' => 'Ray-Ban Meta на улице',
        'alt' => 'Человек в чёрных очках Wayfarer идёт по городской улице',
        'caption' => 'На улице пара читается как обычные солнцезащитные очки: камера почти не выделяется на оправе.',
    ],
];

function img_block($key, $ids, $urls, $images) {
    $id = $ids[$key];
    $url = $urls[$key];
    $alt = esc_attr($images[$key]['alt']);
    $html = "<figure class=\"wp-block-image size-large\"><img src=\"{$url}\" alt=\"{$alt}\" loading=\"lazy\" decoding=\"async\" class=\"wp-image-{$id}\" /></figure>";
    if (!empty($images[$key]['caption'])) {
        $html .= "\n<p><em>" . esc_html($images[$key]['caption']) . "</em></p>";
    }
    return $html;
}

$ids = [];
$urls = [];
foreach ($images as $key => $img) {
    if (!is_file($img['src'])) {
        echo "MISSING {$img['src']}\n";
        exit(1);
    }
    $dest = $upload_path . '/' . $img['dest'];
    if (!copy($img['src'], $dest)) {
        echo "COPY_FAILED {$key}\n";
        exit(1);
    }
    @chown($dest, 'www-data');
    @chgrp($dest, 'www-data');
    $attach_id = wp_insert_attachment([
        'post_mime_type' => 'image/jpeg',
        'post_title' => $img['title'],
        'post_content' => '',
        'post_status' => 'inherit',
    ], $dest);
    wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));
    update_post_meta($attach_id, '_wp_attachment_image_alt', $img['alt']);
    $ids[$key] = (int) $attach_id;
    $urls[$key] = wp_get_attachment_url($attach_id);
}

$body = file_get_contents($dir . '/body.html');
$body = str_replace('{{IMG_FRAMES}}', img_block('FRAMES', $ids, $urls, $images), $body);
$body = str_replace('{{IMG_LENSES}}', img_block('LENSES', $ids, $urls, $images), $body);
$body = str_replace('{{IMG_BATTERY}}', img_block('BATTERY', $ids, $urls, $images), $body);
$body = str_replace('{{IMG_WEAR}}', img_block('WEAR', $ids, $urls, $images), $body);
if (strpos($body, '{{IMG_') !== false || strpos($body, $urls['COVER']) !== false) {
    echo "BODY_PLACEHOLDER_OR_COVER\n";
    exit(1);
}

$post_id = wp_insert_post([
    'post_type' => 'post',
    'post_status' => 'publish',
    'post_title' => $title,
    'post_name' => $slug,
    'post_excerpt' => $excerpt,
    'post_content' => $body,
    'post_category' => [],
], true);

if (is_wp_error($post_id)) {
    echo $post_id->get_error_message() . "\n";
    exit(1);
}

wp_set_object_terms($post_id, ['lifestyle'], 'category');
set_post_thumbnail($post_id, $ids['COVER']);
update_post_meta($post_id, '_yoast_wpseo_metadesc', $seo);
echo "POST_ID=$post_id\nURL=" . get_permalink($post_id) . "\n";
