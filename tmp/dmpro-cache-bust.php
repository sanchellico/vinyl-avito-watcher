<?php
/**
 * Bust browser/CDN cache for media URLs (mobile Safari is sticky).
 */
add_filter('wp_get_attachment_url', 'dmpro_bust_attachment_url', 20, 2);
function dmpro_bust_attachment_url($url, $post_id) {
    $file = get_attached_file($post_id);
    if (!$file || !file_exists($file)) {
        return $url;
    }
    return add_query_arg('ver', (string) filemtime($file), $url);
}

add_filter('wp_calculate_image_srcset', 'dmpro_bust_attachment_srcset', 20, 5);
function dmpro_bust_attachment_srcset($sources, $size_array, $image_src, $image_meta, $attachment_id) {
    $file = get_attached_file($attachment_id);
    if (!$file || !file_exists($file) || !is_array($sources)) {
        return $sources;
    }
    $ver = (string) filemtime($file);
    foreach ($sources as $w => $source) {
        if (!empty($source['url'])) {
            $sources[$w]['url'] = add_query_arg('ver', $ver, $source['url']);
        }
    }
    return $sources;
}
