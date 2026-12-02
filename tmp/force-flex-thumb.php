<?php
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$term = get_term_by('slug', 'parts-flex', 'product_cat');
if (!$term) { echo "TERM_MISSING\n"; exit(1); }

$src = '/tmp/flex-cover-fresh.jpg';
if (!is_readable($src)) { echo "FILE_MISSING\n"; exit(1); }

$upload = wp_upload_dir();
$dest_name = 'parts-flex-cover-' . time() . '.jpg';
$dest = trailingslashit($upload['path']) . $dest_name;
if (!@copy($src, $dest)) { echo "COPY_FAIL\n"; exit(1); }

$filetype = wp_check_filetype($dest_name, null);
$attach_id = wp_insert_attachment([
  'post_mime_type' => $filetype['type'] ?: 'image/jpeg',
  'post_title'     => 'Шлейф — обложка',
  'post_content'   => '',
  'post_status'    => 'inherit',
], $dest);
if (is_wp_error($attach_id) || !$attach_id) { echo "ATTACH_FAIL\n"; exit(1); }
wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));

$old = (int) get_term_meta($term->term_id, 'thumbnail_id', true);
update_term_meta($term->term_id, 'thumbnail_id', (string) $attach_id);
clean_term_cache($term->term_id, 'product_cat');

// Blocksy / WC sometimes caches term featured image in object cache
if (function_exists('wp_cache_flush')) { wp_cache_flush(); }

echo "OK old=$old new=$attach_id url=" . wp_get_attachment_url($attach_id) . "\n";
