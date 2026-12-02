<?php
/**
 * wp eval-file /tmp/set-flex-cat-thumb.php --allow-root
 */
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$term = get_term_by('slug', 'parts-flex', 'product_cat');
if (!$term) {
    echo "TERM_MISSING\n";
    exit(1);
}

$src = '/tmp/flex-cover-real-13.jpg';
if (!is_readable($src)) {
    echo "FILE_MISSING $src\n";
    exit(1);
}

$upload = wp_upload_dir();
$dest_name = 'parts-flex-cover-real.jpg';
$dest = trailingslashit($upload['path']) . $dest_name;
if (!@copy($src, $dest)) {
    echo "COPY_FAIL to $dest\n";
    exit(1);
}

$filetype = wp_check_filetype($dest_name, null);
$attachment = [
    'post_mime_type' => $filetype['type'] ?: 'image/jpeg',
    'post_title'     => 'Шлейф — обложка категории',
    'post_content'   => '',
    'post_status'    => 'inherit',
];
$attach_id = wp_insert_attachment($attachment, $dest);
if (is_wp_error($attach_id) || !$attach_id) {
    echo "ATTACH_FAIL\n";
    exit(1);
}
$meta = wp_generate_attachment_metadata($attach_id, $dest);
wp_update_attachment_metadata($attach_id, $meta);

update_term_meta($term->term_id, 'thumbnail_id', (string) $attach_id);
$url = wp_get_attachment_url($attach_id);
echo "OK term={$term->term_id} attach=$attach_id url=$url\n";
