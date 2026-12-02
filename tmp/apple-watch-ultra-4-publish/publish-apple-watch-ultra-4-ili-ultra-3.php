<?php
/**
 * wp eval-file /tmp/apple-watch-ultra-4-publish/publish-apple-watch-ultra-4-ili-ultra-3.php --allow-root
 */
require_once ABSPATH . 'wp-admin/includes/image.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';

$dir = '/tmp/apple-watch-ultra-4-publish';
$title = 'Apple Watch Ultra 4 или Ultra 3: стоит ли переплачивать и что значит пропавший ГЛОНАСС';
$slug = 'apple-watch-ultra-4-ili-ultra-3';
$excerpt = 'Корпус у Ultra 4 и Ultra 3 один. Имеет смысл доплачивать за батарею и новый датчик пульса, а не за номер. ГЛОНАСС для обычной жизни в России почти ничего не меняет.';
$seo = 'Стоит ли брать Apple Watch Ultra 4 вместо Ultra 3: батарея, пульс и почему из часов убрали ГЛОНАСС. Насколько это заметно в России.';

$existing = get_posts(['name' => $slug, 'post_type' => 'post', 'post_status' => 'any', 'numberposts' => 1]);
if ($existing) {
    echo "SLUG_EXISTS id=" . $existing[0]->ID . "\n";
    exit(1);
}

$upload = wp_upload_dir();
$upload_path = $upload['path'];

$images = [
    'COVER' => [
        'src' => "$dir/ultra-cover.jpg",
        'dest' => 'ultra4-cover.jpg',
        'title' => 'Apple Watch Ultra: натуральный и чёрный титан',
        'alt' => 'Две пары Apple Watch Ultra с плоским прямоугольным экраном, натуральный и чёрный титан',
    ],
    'HAND' => [
        'src' => "$dir/ultra-hand.jpg",
        'dest' => 'ultra4-hand.jpg',
        'title' => 'Apple Watch Ultra на запястье',
        'alt' => 'Прямоугольные титановые часы Ultra на запястье, ладонь с пятью пальцами лежит на столе',
        'caption' => 'На руке поколение не читается: у Ultra 4 и Ultra 3 один и тот же плоский титановый корпус.',
    ],
    'CHARGE' => [
        'src' => "$dir/ultra-charge.jpg",
        'dest' => 'ultra4-charge.jpg',
        'title' => 'Apple Watch Ultra на зарядке',
        'alt' => 'Титановые часы Ultra с оранжевым кольцом коронки стоят на круглой зарядке',
        'caption' => 'Короткая зарядка у Ultra 4 возвращает больше часов работы, чем те же пятнадцать минут у Ultra 3.',
    ],
    'HIKE' => [
        'src' => "$dir/ultra-hike.jpg",
        'dest' => 'ultra4-hike.jpg',
        'title' => 'Apple Watch Ultra в походе',
        'alt' => 'Часы Ultra на запястье человека, который стоит на горной тропе',
        'caption' => 'На длинном дневном переходе восемь лишних часов батареи заметнее, чем отсутствие ГЛОНАСС.',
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
$body = str_replace('{{IMG_HAND}}', img_block('HAND', $ids, $urls, $images), $body);
$body = str_replace('{{IMG_CHARGE}}', img_block('CHARGE', $ids, $urls, $images), $body);
$body = str_replace('{{IMG_HIKE}}', img_block('HIKE', $ids, $urls, $images), $body);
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
