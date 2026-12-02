<?php
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$src = '/tmp/flex-cover-usbc.jpg';
$term = get_term_by('slug', 'parts-flex', 'product_cat');
if (!$term || !is_readable($src)) { echo "FAIL\n"; exit(1); }

$upload = wp_upload_dir();
$dest_name = 'cat-shleyf-usbc-' . time() . '.jpg';
$dest = trailingslashit($upload['path']) . $dest_name;
copy($src, $dest);
$id = wp_insert_attachment([
  'post_mime_type' => 'image/jpeg',
  'post_title' => 'Шлейф USB-C',
  'post_status' => 'inherit',
], $dest);
wp_update_attachment_metadata($id, wp_generate_attachment_metadata($id, $dest));
update_term_meta($term->term_id, 'thumbnail_id', (string)$id);

// overwrite every previous parts-flex-cover* with new bytes so phone caches die
$bytes = file_get_contents($src);
$basedir = trailingslashit($upload['basedir']) . '2026/11/';
$n = 0;
foreach (glob($basedir . '{parts-flex-cover*,cat-shleyf*}', GLOB_BRACE) as $path) {
  if (!is_file($path) || substr($path, -4) !== '.jpg') continue;
  if (preg_match('/-(\d+)x(\d+)\.jpg$/', basename($path), $m)) {
    $im = imagecreatefromjpeg($src);
    $dst = imagecreatetruecolor((int)$m[1], (int)$m[2]);
    imagecopyresampled($dst, $im, 0, 0, 0, 0, (int)$m[1], (int)$m[2], imagesx($im), imagesy($im));
    imagejpeg($dst, $path, 90);
    imagedestroy($im); imagedestroy($dst);
  } else {
    file_put_contents($path, $bytes);
  }
  touch($path);
  $n++;
}
clean_term_cache($term->term_id, 'product_cat');
wp_cache_flush();
echo "OK id=$id n=$n url=" . wp_get_attachment_url($id) . "\n";
