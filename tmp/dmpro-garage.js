(function () {
  var hero = document.querySelector("[data-garage-hero]");
  if (!hero) return;

  var shutter = hero.querySelector("[data-garage-shutter]");
  var up = hero.querySelector("[data-garage-up]");
  var down = hero.querySelector("[data-garage-down]");
  if (!shutter || !up || !down) return;

  // Mobile rest = shutter dropped ~20% of door length, flush with arch in open art.
  // Desktop keeps a near-zero peek; mobile CSS/images align at this min.
  var mobile = window.matchMedia("(max-width: 720px)").matches;
  // Rest = under metal roll (~0.399) + 20% of door travel → ~0.495 of frame
  var min = mobile ? 0.495 : 0;
  var max = 1;
  var level = mobile ? 0.495 : 0.06;
  var step = mobile ? 0.126 : 0.235;
  var movingTimer = null;

  function apply() {
    shutter.style.setProperty("--shutter", String(level));
    shutter.classList.add("is-moving");
    hero.classList.toggle("is-shutter-closed", level > 0.85);
    hero.classList.toggle("is-shutter-open", level <= min + 0.02);
    up.disabled = level <= min + 0.001;
    down.disabled = level >= max - 0.001;
    if (movingTimer) window.clearTimeout(movingTimer);
    movingTimer = window.setTimeout(function () {
      shutter.classList.remove("is-moving");
    }, 1200);
  }

  up.addEventListener("click", function () {
    level = Math.max(min, Math.round((level - step) * 1000) / 1000);
    apply();
  });

  down.addEventListener("click", function () {
    level = Math.min(max, Math.round((level + step) * 1000) / 1000);
    apply();
  });

  apply();
})();
