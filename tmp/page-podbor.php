<?php
/**
 * Template Name: Подбор техники Apple
 */
get_header();

$hero = get_stylesheet_directory_uri() . '/assets/img/hero-podbor-apple.jpg';
?>
<section class="dmpro-hero dmpro-hero--page dmpro-hero--podbor" style="--dmpro-podbor-hero: url('<?php echo esc_url($hero); ?>?v=1.7.14');">
  <div class="dmpro-hero__media" aria-hidden="true"></div>
  <div class="dmpro-hero__veil"></div>
  <div class="dmpro-hero__inner">
    <p class="dmpro-hero__brand">Подбор техники Apple</p>
    <h1 class="dmpro-hero__title">Находим устройства, которым можно доверять</h1>
    <p class="dmpro-hero__lead">Проверенные iPhone, iPad, Mac и Watch — без скрытых сюрпризов и «отремонтированных» историй.</p>
    <div class="dmpro-hero__cta">
      <a class="dmpro-btn dmpro-btn--primary" href="#podbor-order" data-podbor-open>Заказать подбор</a>
      <a class="dmpro-btn dmpro-btn--ghost" href="<?php echo esc_url(home_url('/remont/')); ?>">Сервис и ремонт</a>
    </div>
  </div>
</section>

<section class="dmpro-section">
  <div class="dmpro-podbor-info">
    <p class="dmpro-podbor-info__label">Услуга</p>
    <h2>Поиск проверенной техники</h2>
    <p class="dmpro-podbor-info__text">
      Мы предоставляем услугу по нахождению проверенных, качественных и надёжных устройств
      без ремонтов и скрытых дефектов — в полном оригинальном состоянии,
      что обеспечит долговечную службу на долгие годы.
    </p>
    <ul class="dmpro-podbor-info__points">
      <li>Без ремонтов и следов вмешательства</li>
      <li>Без скрытых дефектов и «серых» сюрпризов</li>
      <li>Полностью оригинальное состояние</li>
      <li>Ориентир на долгий срок службы</li>
    </ul>
    <a class="dmpro-btn dmpro-btn--primary" href="#podbor-order" data-podbor-open>Заказать подбор</a>
  </div>
</section>

<section class="dmpro-section dmpro-section--muted">
  <div class="dmpro-section__inner">
    <div class="dmpro-section__head">
      <h2>Как проходит подбор</h2>
      <p>Короткий запрос — проверка кандидатов — рекомендация с понятными рисками.</p>
    </div>
    <ol class="dmpro-podbor-steps">
      <li>
        <strong>Запрос</strong>
        <span>Модель, бюджет, город и что важно именно вам.</span>
      </li>
      <li>
        <strong>Отбор</strong>
        <span>Смотрим историю, комплект, состояние и признаки ремонта.</span>
      </li>
      <li>
        <strong>Рекомендация</strong>
        <span>Даём понятный вердикт: брать / не брать и почему.</span>
      </li>
    </ol>
  </div>
</section>

<section class="dmpro-cta-band">
  <div class="dmpro-cta-band__inner">
    <div>
      <h2>Нужен надёжный Apple?</h2>
      <p>Выберите модель — покажем рыночный ориентир Avito и напишем в Telegram.</p>
    </div>
    <a class="dmpro-btn dmpro-btn--primary" href="#podbor-order" data-podbor-open>Заказать подбор</a>
  </div>
</section>
<?php
get_footer();
