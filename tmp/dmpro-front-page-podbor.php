<?php
/**
 * Front page — сервис (Réparation Mac / Macshowroom) + магазин (MacWay)
 */
get_header();

$shop = function_exists('wc_get_page_permalink') ? wc_get_page_permalink('shop') : home_url('/shop/');
?>
<section class="dmpro-hero dmpro-hero--garage" data-garage-hero>
  <div class="dmpro-hero__scene" aria-hidden="true">
    <div class="dmpro-hero__media"></div>
    <div
      class="dmpro-garage-shutter"
      data-garage-shutter
      style="--shutter: 0.06;"
    ></div>
  </div>
  <div class="dmpro-garage-controls" role="group" aria-label="Роллета гаража">
    <button
      type="button"
      class="dmpro-garage-btn dmpro-garage-btn--up"
      data-garage-up
      aria-label="Поднять роллету"
      title="Поднять"
    ></button>
    <button
      type="button"
      class="dmpro-garage-btn dmpro-garage-btn--down"
      data-garage-down
      aria-label="Опустить роллету"
      title="Опустить"
    ></button>
  </div>
  <div class="dmpro-hero__veil"></div>
  <div class="dmpro-hero__inner">
    <p class="dmpro-hero__brand dmpro-hero__brand--photo" aria-label="DeviceMe.Pro">
      <span class="screen-reader-text">DeviceMe.Pro</span>
    </p>
    <h1 class="dmpro-hero__title">Сервис и запчасти Apple</h1>
    <p class="dmpro-hero__lead">
      Прозрачная смета до ремонта и каталог оригинальных деталей — без сюрпризов по цене.
    </p>
    <div class="dmpro-hero__cta">
      <a class="dmpro-btn dmpro-btn--primary" href="<?php echo esc_url(home_url('/remont/')); ?>">Записаться на ремонт</a>
      <a class="dmpro-btn dmpro-btn--ghost" href="<?php echo esc_url($shop); ?>">Каталог запчастей</a>
    </div>
  </div>
</section>

<section class="dmpro-section dmpro-section--tight">
  <div class="dmpro-modes">
    <a class="dmpro-mode" href="<?php echo esc_url(home_url('/remont/')); ?>">
      <span class="dmpro-mode__label">Сервис</span>
      <strong>Ремонт техники</strong>
      <span>Диагностика → смета → ремонт → проверка</span>
    </a>
    <a class="dmpro-mode" href="<?php echo esc_url(home_url('/podbor/')); ?>">
      <span class="dmpro-mode__label">Подбор</span>
      <strong>Техника Apple</strong>
      <span>Проверенные устройства без скрытых дефектов</span>
    </a>
    <a class="dmpro-mode" href="<?php echo esc_url($shop); ?>">
      <span class="dmpro-mode__label">Магазин</span>
      <strong>Запчасти и инструменты</strong>
      <span>Экраны, батареи, шлейфы — с актуальным наличием</span>
    </a>
  </div>
</section>

<section class="dmpro-section">
  <div class="dmpro-section__head">
    <h2>Ремонт по устройствам</h2>
    <p>Как в atelier: сначала устройство, затем понятный список работ.</p>
  </div>
  <?php echo do_shortcode('[dmpro_device_cards]'); ?>
</section>

<section class="dmpro-section dmpro-section--muted">
  <div class="dmpro-section__inner">
    <div class="dmpro-section__head">
      <h2>Как мы работаем</h2>
      <p>Четыре шага — цена фиксируется до начала работ.</p>
    </div>
    <?php echo do_shortcode('[dmpro_process]'); ?>
  </div>
</section>

<section class="dmpro-section">
  <div class="dmpro-section__head dmpro-section__head--row">
    <div>
      <h2>Прайс ремонта</h2>
      <p>Ориентиры «от». Точная смета — после диагностики модели.</p>
    </div>
    <a class="dmpro-text-link" href="<?php echo esc_url(home_url('/tseny/')); ?>">Весь прайс →</a>
  </div>
  <?php echo do_shortcode('[dmpro_price_preview]'); ?>
</section>

<section class="dmpro-section">
  <div class="dmpro-section__head dmpro-section__head--row">
    <div>
      <h2>Запчасти</h2>
      <p>Каталог по категориям. Новые позиции появляются из Telegram-бота.</p>
    </div>
    <a class="dmpro-text-link" href="<?php echo esc_url($shop); ?>">Весь каталог →</a>
  </div>
  <?php echo do_shortcode('[dmpro_parts_cats]'); ?>
  <?php echo do_shortcode('[dmpro_featured_parts]'); ?>
</section>

<section class="dmpro-section">
  <div class="dmpro-trust">
    <div>
      <h3>Гарантия и открытый ремонт</h3>
      <p>Согласуем смету до работ. Можете наблюдать за процессом — как открытая кухня в ресторане.</p>
    </div>
    <ul class="dmpro-trust__list">
      <li>Смета до начала ремонта</li>
      <li>Оригинал и проверенные детали</li>
      <li>Гарантия на выполненные работы</li>
      <li>Санкт-Петербург</li>
    </ul>
  </div>
</section>

<section class="dmpro-cta-band">
  <div class="dmpro-cta-band__inner">
    <div>
      <h2>Нужна оценка?</h2>
      <p>Пришлите модель и фото в Telegram — ответим по сроку и стоимости.</p>
    </div>
    <a class="dmpro-btn dmpro-btn--primary" href="https://t.me/deviceme_ru" target="_blank" rel="noopener">@deviceme_ru</a>
  </div>
</section>
<?php
get_footer();
