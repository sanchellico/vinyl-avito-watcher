<?php
/**
 * Create / update Подбор техники Apple page and wire template + menu.
 * wp eval-file /tmp/publish-podbor.php --allow-root
 */
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$slug = 'podbor';
$title = 'Подбор техники Apple';
$existing = get_page_by_path($slug);
if ($existing) {
  $page_id = (int) $existing->ID;
  wp_update_post([
    'ID' => $page_id,
    'post_title' => $title,
    'post_status' => 'publish',
  ]);
  echo "UPDATED page=$page_id\n";
} else {
  $page_id = wp_insert_post([
    'post_title' => $title,
    'post_name' => $slug,
    'post_status' => 'publish',
    'post_type' => 'page',
    'post_content' => '',
  ], true);
  if (is_wp_error($page_id)) {
    echo 'FAIL ' . $page_id->get_error_message() . "\n";
    exit(1);
  }
  echo "CREATED page=$page_id\n";
}

update_post_meta($page_id, '_wp_page_template', 'page-podbor.php');

$src = '/tmp/hero-podbor-apple.jpg';
if (is_readable($src)) {
  $upload = wp_upload_dir();
  $dest = trailingslashit($upload['path']) . 'hero-podbor-apple-' . time() . '.jpg';
  copy($src, $dest);
  $attach_id = wp_insert_attachment([
    'post_mime_type' => 'image/jpeg',
    'post_title' => 'Подбор техники Apple — обложка',
    'post_status' => 'inherit',
    'post_parent' => $page_id,
  ], $dest);
  wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));
  set_post_thumbnail($page_id, $attach_id);
  echo "THUMB attach=$attach_id\n";
}

// Primary menu
$menu = wp_get_nav_menu_object('primary');
if ($menu) {
  $items = wp_get_nav_menu_items($menu->term_id) ?: [];
  $has = false;
  foreach ($items as $it) {
    if ((int) $it->object_id === $page_id || strpos((string) $it->url, '/podbor') !== false) {
      $has = true;
      break;
    }
  }
  if (!$has) {
    $item_id = wp_update_nav_menu_item($menu->term_id, 0, [
      'menu-item-title' => 'Подбор',
      'menu-item-object' => 'page',
      'menu-item-object-id' => $page_id,
      'menu-item-type' => 'post_type',
      'menu-item-status' => 'publish',
      'menu-item-position' => 3,
    ]);
    echo "MENU item=$item_id\n";
  } else {
    echo "MENU already has podbor\n";
  }
} else {
  echo "MENU primary missing\n";
}

clean_post_cache($page_id);
wp_cache_flush();
echo 'URL=' . get_permalink($page_id) . "\n";
