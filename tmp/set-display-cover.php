<?php
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$src = '/tmp/display-cover.jpg';
$term = get_term_by('slug', 'parts-display', 'product_cat');
if (!$term || !is_readable($src)) { echo "FAIL\n"; exit(1); }

$upload = wp_upload_dir();
$dest = trailingslashit($upload['path']) . 'cat-displey-avito-' . time() . '.jpg';
copy($src, $dest);
$id = wp_insert_attachment([
  'post_mime_type' => 'image/jpeg',
  'post_title' => 'Дисплей — обложка по Авито',
  'post_status' => 'inherit',
], $dest);
wp_update_attachment_metadata($id, wp_generate_attachment_metadata($id, $dest));
update_term_meta($term->term_id, 'thumbnail_id', (string) $id);
clean_term_cache($term->term_id, 'product_cat');
wp_cache_flush();
echo "OK term={$term->term_id} attach=$id url=" . wp_get_attachment_url($id) . "\n";
