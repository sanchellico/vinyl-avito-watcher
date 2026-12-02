<?php
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/image.php';

$manifest = json_decode(file_get_contents('/tmp/jcid-moba-manifest.json'), true);
if (!$manifest) { echo "NO MANIFEST\n"; exit(1); }

$ok = 0; $fail = 0;
foreach ($manifest as $row) {
  $pid = (int)$row['id'];
  $file = '/tmp/moba-jcid-imgs/' . $row['file'];
  if (!is_readable($file) || !get_post($pid)) {
    echo "SKIP $pid\n";
    $fail++;
    continue;
  }
  $upload = wp_upload_dir();
  $dest = trailingslashit($upload['path']) . 'jcid-moba-' . $pid . '-' . time() . '.jpg';
  if (!copy($file, $dest)) { echo "COPYFAIL $pid\n"; $fail++; continue; }
  $attach_id = wp_insert_attachment([
    'post_mime_type' => 'image/jpeg',
    'post_title' => get_the_title($pid) . ' — moba',
    'post_status' => 'inherit',
    'post_parent' => $pid,
  ], $dest);
  wp_update_attachment_metadata($attach_id, wp_generate_attachment_metadata($attach_id, $dest));
  set_post_thumbnail($pid, $attach_id);
  echo "OK $pid attach=$attach_id\n";
  $ok++;
}
echo "DONE ok=$ok fail=$fail\n";
