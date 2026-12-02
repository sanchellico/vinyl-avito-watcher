<?php
/**
 * wp eval-file /tmp/fix-flex-mobile.php --allow-root
 */
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$src = '/tmp/flex-cover-mobile.jpg';
if (!is_readable($src)) {
    echo "FILE_MISSING\n";
    exit(1);
}

$term = get_term_by('slug', 'parts-flex', 'product_cat');
if (!$term) {
    echo "TERM_MISSING\n";
    exit(1);
}

$upload = wp_upload_dir();
$dir = trailingslashit($upload['path']);
$basedir = trailingslashit($upload['basedir']) . '2026/11/';

// 1) New attachment with unique name
$dest_name = 'parts-flex-cover-m' . time() . '.jpg';
$dest = $dir . $dest_name;
if (!@copy($src, $dest)) {
    echo "COPY_FAIL\n";
    exit(1);
}
$attach_id = wp_insert_attachment([
    'post_mime_type' => 'image/jpeg',
    'post_title'     => 'Шлейф — обложка',
    'post_content'   => '',
    'post_status'    => 'inherit',
], $dest);
wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));
update_term_meta($term->term_id, 'thumbnail_id', (string) $attach_id);

// 2) Overwrite EVERY previous flex cover file so cached mobile HTML still gets new pixels
$bytes = file_get_contents($src);
$n = 0;
foreach (glob($basedir . 'parts-flex-cover*') as $path) {
    if (!is_file($path)) {
        continue;
    }
    // skip tiny derived? overwrite all jpg including sizes — then regenerate current attach only
    if (substr($path, -4) !== '.jpg') {
        continue;
    }
    // Don't overwrite the brand-new full file we just wrote with wrong dimensions for sized variants:
    // For sized files (*-300x300.jpg etc) write a resized copy.
    $base = basename($path);
    if (preg_match('/-(\d+)x(\d+)\.jpg$/', $base, $m)) {
        $im = imagecreatefromjpeg($src);
        $tw = (int) $m[1];
        $th = (int) $m[2];
        $sw = imagesx($im);
        $sh = imagesy($im);
        $dst = imagecreatetruecolor($tw, $th);
        imagecopyresampled($dst, $im, 0, 0, 0, 0, $tw, $th, $sw, $sh);
        imagejpeg($dst, $path, 90);
        imagedestroy($im);
        imagedestroy($dst);
    } else {
        file_put_contents($path, $bytes);
    }
    // touch mtime
    touch($path);
    $n++;
}

clean_term_cache($term->term_id, 'product_cat');
if (function_exists('wp_cache_flush')) {
    wp_cache_flush();
}

echo "OK attach=$attach_id overwritten=$n url=" . wp_get_attachment_url($attach_id) . "\n";
