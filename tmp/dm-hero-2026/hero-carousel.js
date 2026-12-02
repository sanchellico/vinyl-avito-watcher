(function () {
  var root = document.querySelector(".dm-hero--cinema");
  if (!root) return;

  var slides = Array.prototype.slice.call(root.querySelectorAll(".dm-hero__slide"));
  var dots = Array.prototype.slice.call(root.querySelectorAll(".dm-hero__dot"));
  if (slides.length < 2) return;

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var i = 0;
  var timer = null;
  var INTERVAL = 6500;

  function go(n) {
    slides[i].classList.remove("is-active");
    if (dots[i]) {
      dots[i].classList.remove("is-active");
      dots[i].setAttribute("aria-current", "false");
    }
    i = (n + slides.length) % slides.length;
    slides[i].classList.add("is-active");
    if (dots[i]) {
      dots[i].classList.add("is-active");
      dots[i].setAttribute("aria-current", "true");
    }
  }

  function start() {
    if (reduce || timer) return;
    timer = window.setInterval(function () {
      go(i + 1);
    }, INTERVAL);
  }

  function stop() {
    if (!timer) return;
    window.clearInterval(timer);
    timer = null;
  }

  dots.forEach(function (dot, idx) {
    dot.addEventListener("click", function () {
      go(idx);
      stop();
      start();
    });
  });

  root.addEventListener("mouseenter", stop);
  root.addEventListener("mouseleave", start);
  root.addEventListener("focusin", stop);
  root.addEventListener("focusout", start);

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) stop();
    else start();
  });

  start();
})();
