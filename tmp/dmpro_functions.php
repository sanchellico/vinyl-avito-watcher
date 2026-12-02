<?php
declare(strict_types=1);

require_once get_stylesheet_directory() . "/inc/dark-mode.php";

add_action('wp_enqueue_scripts', function (): void {
    wp_enqueue_style(
        'blocksy-parent',
        get_template_directory_uri() . '/style.css',
        [],
        wp_get_theme('blocksy')->get('Version')
    );
    wp_enqueue_style(
        'deviceme-pro-fonts',
        'https://fonts.googleapis.com/css2?family=Onest:wght@500;600;700&family=Manrope:wght@400;500;600;700&family=Syne:wght@600;700;800&display=swap',
        [],
        null
    );
    wp_enqueue_style(
        'deviceme-pro',
        get_stylesheet_directory_uri() . '/assets/css/pro.css',
        ['blocksy-parent', 'deviceme-pro-fonts'],
        '1.2.8'
    );
}, 20);

add_filter('blocksy:typography:css:variables', function (array $vars): array {
    $vars['fontFamily'] = '"Manrope", system-ui, sans-serif';
    return $vars;
});

add_action('after_setup_theme', function (): void {
    add_theme_support('woocommerce');
});

add_shortcode('dmpro_process', function (): string {
    ob_start();
    ?>
    <ol class="dmpro-process">
      <li class="dmpro-process__item"><span>01</span><h3>Диагностика</h3><p>Находим причину неисправности.</p></li>
      <li class="dmpro-process__item"><span>02</span><h3>Смета</h3><p>Фиксируем цену и срок до работ.</p></li>
      <li class="dmpro-process__item"><span>03</span><h3>Ремонт</h3><p>Оригинал или проверенные комплектующие.</p></li>
      <li class="dmpro-process__item"><span>04</span><h3>Проверка</h3><p>Тест после ремонта и гарантия.</p></li>
    </ol>
    <?php
    return (string) ob_get_clean();
});

add_shortcode('dmpro_device_cards', function (): string {
    $cards = [
        ['iPhone', 'Экраны, батареи, камеры, разъёмы', '/remont/iphone/'],
        ['MacBook', 'Экраны, клавиатуры, батареи, SSD', '/remont/macbook/'],
        ['iPad', 'Экраны, батареи, зарядка', '/remont/ipad/'],
        ['Apple Watch', 'Экраны, батареи, кнопки', '/remont/apple-watch/'],
    ];
    ob_start();
    echo '<div class="dmpro-devices">';
    foreach ($cards as [$title, $desc, $url]) {
        printf(
            '<a class="dmpro-device" href="%s"><h3>%s</h3><p>%s</p><span>Подробнее</span></a>',
            esc_url(home_url($url)),
            esc_html($title),
            esc_html($desc)
        );
    }
    echo '</div>';
    return (string) ob_get_clean();
});

add_shortcode('dmpro_parts_cats', function (): string {
    if (!taxonomy_exists('product_cat')) {
        return '';
    }
    $terms = get_terms([
        'taxonomy' => 'product_cat',
        'hide_empty' => false,
        'parent' => 0,
        'exclude' => array_filter([(int) get_option('default_product_cat')]),
    ]);
    if (is_wp_error($terms) || !$terms) {
        return '<p class="dmpro-note">Категории появятся после первых товаров из бота.</p>';
    }
    ob_start();
    echo '<div class="dmpro-parts">';
    foreach ($terms as $term) {
        if ($term->slug === 'uncategorized') {
            continue;
        }
        printf(
            '<a class="dmpro-part" href="%s"><h3>%s</h3><p>%d позиций</p></a>',
            esc_url(get_term_link($term)),
            esc_html($term->name),
            (int) $term->count
        );
    }
    echo '</div>';
    return (string) ob_get_clean();
});

add_shortcode('dmpro_price_preview', function (): string {
    $preview = [
        'iPhone' => [
            ['Замена экрана', 'от 4 500 ₽'],
            ['Замена аккумулятора', 'от 2 900 ₽'],
            ['Разъём зарядки', 'от 3 200 ₽'],
        ],
        'MacBook' => [
            ['Замена экрана', 'от 12 000 ₽'],
            ['Замена аккумулятора', 'от 7 500 ₽'],
            ['Апгрейд SSD / чистка', 'от 3 500 ₽'],
        ],
    ];
    ob_start();
    echo '<div class="dmpro-price-grid">';
    foreach ($preview as $device => $items) {
        echo '<div class="dmpro-price-block">';
        echo '<h3>' . esc_html($device) . '</h3>';
        echo '<table class="dmpro-price-table"><tbody>';
        foreach ($items as [$work, $price]) {
            printf(
                '<tr><td>%s</td><td>%s</td></tr>',
                esc_html($work),
                esc_html($price)
            );
        }
        echo '</tbody></table></div>';
    }
    echo '</div>';
    return (string) ob_get_clean();
});

add_shortcode('dmpro_featured_parts', function (): string {
    if (!function_exists('wc_get_products')) {
        return '';
    }
    $products = wc_get_products([
        'status' => 'publish',
        'limit' => 4,
        'orderby' => 'date',
        'order' => 'DESC',
    ]);
    if (!$products) {
        return '';
    }
    ob_start();
    echo '<div class="dmpro-featured">';
    echo '<h3 class="dmpro-featured__title">Свежие позиции</h3>';
    echo '<div class="dmpro-featured__grid">';
    foreach ($products as $product) {
        $img = $product->get_image('woocommerce_thumbnail');
        printf(
            '<a class="dmpro-featured__item" href="%s">%s<strong>%s</strong><span>%s</span></a>',
            esc_url($product->get_permalink()),
            $img,
            esc_html($product->get_name()),
            wp_kses_post($product->get_price_html())
        );
    }
    echo '</div></div>';
    return (string) ob_get_clean();
});

/**
 * Part-type filter chips for /shop/ and Запчасти category archives.
 */
function dmpro_shop_filter_terms(): array
{
    $defs = [
        ['Дисплей', 'parts-display'],
        ['Корпус', 'parts-body'],
        ['Камера', 'parts-camera'],
        ['Шлейф', 'parts-flex'],
        ['АКБ', 'parts-battery'],
        ['Плата', 'parts-board'],
        ['JC ID', 'jcid'],
    ];
    $out = [];
    foreach ($defs as [$label, $slug]) {
        $term = get_term_by('slug', $slug, 'product_cat');
        if (!$term || is_wp_error($term)) {
            continue;
        }
        $out[] = [
            'label' => $label,
            'slug' => $slug,
            'url' => get_term_link($term),
            'count' => (int) $term->count,
            'term_id' => (int) $term->term_id,
        ];
    }
    return $out;
}

function dmpro_should_show_shop_filters(): bool
{
    if (!function_exists('is_shop')) {
        return false;
    }
    if (is_shop()) {
        return true;
    }
    if (!is_product_category()) {
        return false;
    }
    $term = get_queried_object();
    if (!$term || empty($term->term_id)) {
        return false;
    }
    $filter_slugs = ['tip-zapchasti', 'parts-display', 'parts-body', 'parts-camera', 'parts-flex', 'parts-battery', 'parts-board', 'jcid', 'zapchasti-iphone'];
    if (in_array($term->slug, $filter_slugs, true)) {
        return true;
    }
    // Model cats under Запчасти iPhone
    if ((int) $term->parent === 16 || term_is_ancestor_of(16, (int) $term->term_id, 'product_cat')) {
        return true;
    }
    // Children of Тип запчасти
    $tip = get_term_by('slug', 'tip-zapchasti', 'product_cat');
    if ($tip && !is_wp_error($tip) && (int) $term->parent === (int) $tip->term_id) {
        return true;
    }
    return false;
}

function dmpro_render_shop_filters(): string
{
    if (!taxonomy_exists('product_cat')) {
        return '';
    }
    $terms = dmpro_shop_filter_terms();
    if (!$terms) {
        return '';
    }
    $current_id = 0;
    if (function_exists('is_product_category') && is_product_category()) {
        $q = get_queried_object();
        $current_id = $q ? (int) $q->term_id : 0;
    }
    ob_start();
    echo '<nav class="dmpro-shop-filters" aria-label="Тип запчасти">';
    echo '<span class="dmpro-shop-filters__label">Тип запчасти</span>';
    echo '<div class="dmpro-shop-filters__row">';
    if (function_exists('is_shop') && !is_shop() && function_exists('wc_get_page_id')) {
        $shop_url = get_permalink(wc_get_page_id('shop'));
        if ($shop_url) {
            printf(
                '<a class="dmpro-shop-filter" href="%s">Все</a>',
                esc_url($shop_url)
            );
        }
    }
    foreach ($terms as $t) {
        if (is_wp_error($t['url'])) {
            continue;
        }
        $active = $current_id && $current_id === $t['term_id'];
        printf(
            '<a class="dmpro-shop-filter%s" href="%s">%s</a>',
            $active ? ' is-active' : '',
            esc_url($t['url']),
            esc_html($t['label'])
        );
    }
    echo '</div></nav>';
    return (string) ob_get_clean();
}

add_shortcode('dmpro_shop_filters', static function (): string {
    return dmpro_render_shop_filters();
});

add_action('woocommerce_before_shop_loop', static function (): void {
    if (!dmpro_should_show_shop_filters()) {
        return;
    }
    echo dmpro_render_shop_filters();
}, 15);

add_action('woocommerce_archive_description', static function (): void {
    // Also above empty archives / before loop when description hook fires
    if (!dmpro_should_show_shop_filters()) {
        return;
    }
    // Avoid duplicate if before_shop_loop will also fire with products
    if (woocommerce_product_loop()) {
        return;
    }
    echo dmpro_render_shop_filters();
}, 15);
