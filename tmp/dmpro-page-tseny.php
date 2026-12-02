<?php
/**
 * Template Name: Прайс ремонта
 * Калькулятор: устройство → модель → дефект → ориентир цены.
 * Калькулятор ориентиров ремонта. Только Apple.
 */
get_header();

$rows = [
  'iPhone' => [
    ['Замена экрана', 'от модели'],
    ['Замена аккумулятора', 'от 4 900 ₽'],
    ['Замена разъёма зарядки', 'от 4 500 ₽'],
    ['Восстановление после влаги', 'от 5 500 ₽'],
  ],
  'MacBook' => [
    ['Замена экрана', 'от 16 000 ₽'],
    ['Замена аккумулятора', 'от 9 900 ₽'],
    ['Замена клавиатуры', 'от 10 900 ₽'],
    ['Апгрейд SSD / чистка', 'от 5 500 ₽'],
  ],
  'iPad' => [
    ['Замена экрана', 'от модели'],
    ['Замена аккумулятора', 'от 6 200 ₽'],
    ['Разъём зарядки', 'от 5 200 ₽'],
  ],
  'Apple Watch' => [
    ['Замена экрана', 'от модели'],
    ['Замена аккумулятора', 'от 6 500 ₽'],
  ],
];
?>
<section class="dmpro-hero dmpro-hero--page">
  <div class="dmpro-hero__media" aria-hidden="true"></div>
  <div class="dmpro-hero__veil"></div>
  <div class="dmpro-hero__inner">
    <p class="dmpro-hero__brand">Прайс ремонта</p>
    <p class="dmpro-hero__lead">Выберите модель и дефект — сразу увидите ориентир по стоимости. Точная смета после диагностики.</p>
  </div>
</section>

<section class="dmpro-section" id="calc">
  <div class="dmpro-section__head">
    <h2>Узнать стоимость</h2>
    <p>Только Apple. Ориентир по модели — точная смета после диагностики.</p>
  </div>
  <?php echo do_shortcode('[dmpro_price_calc]'); ?>
</section>

<section class="dmpro-section dmpro-section--muted">
  <div class="dmpro-section__inner">
    <div class="dmpro-section__head">
      <h2>Краткий прайс</h2>
      <p>Если модель ещё не выбрали — общие ориентиры «от».</p>
    </div>
    <?php foreach ($rows as $device => $items): ?>
    <div class="dmpro-price-block" style="margin-bottom:1.25rem;">
      <h3><?php echo esc_html($device); ?></h3>
      <table class="dmpro-price-table">
        <thead><tr><th>Работа</th><th>Цена</th></tr></thead>
        <tbody>
        <?php foreach ($items as [$work, $price]): ?>
          <tr><td><?php echo esc_html($work); ?></td><td><?php echo esc_html($price); ?></td></tr>
        <?php endforeach; ?>
        </tbody>
      </table>
    </div>
    <?php endforeach; ?>
  </div>
</section>

<section class="dmpro-section">
  <p class="dmpro-note">Цены указаны «от» и зависят от модели и комплектующих. Перед ремонтом согласуем смету. Samsung и Android не берём.</p>
  <p style="margin-top:1rem;">
    <a class="dmpro-btn dmpro-btn--accent" href="https://t.me/deviceme_ru" target="_blank" rel="noopener">Уточнить по вашей модели</a>
  </p>
</section>
<?php
get_footer();
