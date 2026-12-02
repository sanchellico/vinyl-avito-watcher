<?php
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$src = '/tmp/shop-cover.jpg';
if (!is_readable($src)) { echo "FILE_MISSING\n"; exit(1); }

$shop_id = function_exists('wc_get_page_id') ? (int) wc_get_page_id('shop') : 5;
if ($shop_id <= 0) { echo "NO_SHOP\n"; exit(1); }

$upload = wp_upload_dir();
$dest = trailingslashit($upload['path']) . 'shop-metal-racks-' . time() . '.jpg';
copy($src, $dest);
$attach_id = wp_insert_attachment([
  'post_mime_type' => 'image/jpeg',
  'post_title'     => 'Shop — металлический стеллаж',
  'post_content'   => '',
  'post_status'    => 'inherit',
], $dest);
wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));
set_post_thumbnail($shop_id, $attach_id);

// Also set parent "Тип запчасти" category thumb if empty
$tip = get_term_by('slug', 'tip-zapchasti', 'product_cat');
if ($tip && !(int) get_term_meta($tip->term_id, 'thumbnail_id', true)) {
  update_term_meta($tip->term_id, 'thumbnail_id', (string) $attach_id);
}

clean_post_cache($shop_id);
wp_cache_flush();
echo "OK shop=$shop_id attach=$attach_id url=" . wp_get_attachment_url($attach_id) . "\n";
echo "shop_thumb=" . get_post_thumbnail_id($shop_id) . "\n";
