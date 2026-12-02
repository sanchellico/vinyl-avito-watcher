(function () {
  var root = document.querySelector("[data-price-calc]");
  if (!root || !window.DMPRO_PRICE_CATALOG) return;

  var catalog = window.DMPRO_PRICE_CATALOG;
  var familyId = null;
  var modelId = null;
  var defectId = null;

  var elFamily = root.querySelector("[data-calc-families]");
  var elModels = root.querySelector("[data-calc-models]");
  var elModelWrap = root.querySelector("[data-calc-models-wrap]");
  var elDefects = root.querySelector("[data-calc-defects]");
  var elDefectWrap = root.querySelector("[data-calc-defects-wrap]");
  var elResult = root.querySelector("[data-calc-result]");
  var elSearch = root.querySelector("[data-calc-search]");
  var elStepModel = root.querySelector("[data-calc-step-model]");
  var elStepDefect = root.querySelector("[data-calc-step-defect]");

  function money(n) {
    return (
      "от " +
      Math.round(n)
        .toString()
        .replace(/\B(?=(\d{3})+(?!\d))/g, "\u00a0") +
      "\u00a0₽"
    );
  }

  function family() {
    return familyId ? catalog.families[familyId] : null;
  }

  function model() {
    var f = family();
    if (!f) return null;
    for (var i = 0; i < f.models.length; i++) {
      if (f.models[i].id === modelId) return f.models[i];
    }
    return null;
  }

  function defect() {
    var f = family();
    if (!f) return null;
    for (var i = 0; i < f.defects.length; i++) {
      if (f.defects[i].id === defectId) return f.defects[i];
    }
    return null;
  }

  function estimate() {
    var f = family();
    var m = model();
    var d = defect();
    if (!f || !m || !d) return null;

    if (d.kind === "display") {
      if (m.display == null) {
        return {
          total: d.price || catalog.labor[f.labor_key] + 10000,
          parts: null,
          labor: catalog.labor[f.labor_key],
          note: "Ориентир по работе; точная цена дисплея — после диагностики модели.",
        };
      }
      var labor = catalog.labor[f.labor_key] || 0;
      return {
        total: m.display + labor,
        parts: m.display,
        labor: labor,
          note: "Ориентир: запчасть + работа. Точная смета — после диагностики.",
      };
    }

    return {
      total: d.price,
      parts: null,
      labor: null,
      note: "Ориентир «от». Фиксируем смету до начала работ.",
    };
  }

  function setActive(container, btn) {
    if (!container) return;
    container.querySelectorAll("[aria-pressed]").forEach(function (b) {
      b.setAttribute("aria-pressed", "false");
      b.classList.remove("is-active");
    });
    if (btn) {
      btn.setAttribute("aria-pressed", "true");
      btn.classList.add("is-active");
    }
  }

  function renderFamilies() {
    elFamily.innerHTML = "";
    Object.keys(catalog.families).forEach(function (id) {
      var fam = catalog.families[id];
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dmpro-calc__chip";
      btn.setAttribute("aria-pressed", "false");
      btn.textContent = fam.label;
      btn.addEventListener("click", function () {
        familyId = id;
        modelId = null;
        defectId = null;
        setActive(elFamily, btn);
        try {
          btn.focus({ preventScroll: true });
        } catch (e) {}
        elModelWrap.hidden = false;
        elDefectWrap.hidden = true;
        elResult.hidden = true;
        if (elSearch) elSearch.value = "";
        root.querySelectorAll(".dmpro-calc__step").forEach(function (s) {
          s.classList.remove("is-current");
        });
        if (elStepModel) elStepModel.classList.add("is-current");
        renderModels();
      });
      elFamily.appendChild(btn);
    });
  }

  function renderModels() {
    var f = family();
    elModels.innerHTML = "";
    if (!f) return;
    var q = (elSearch && elSearch.value ? elSearch.value : "")
      .trim()
      .toLowerCase();
    f.models.forEach(function (m) {
      if (q && m.name.toLowerCase().indexOf(q) === -1) return;
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dmpro-calc__choice";
      btn.setAttribute("aria-pressed", "false");
      btn.textContent = m.name;
      btn.addEventListener("click", function () {
        modelId = m.id;
        defectId = null;
        setActive(elModels, btn);
        elDefectWrap.hidden = false;
        elResult.hidden = true;
        if (elStepDefect) elStepDefect.classList.add("is-current");
        renderDefects();
        elDefectWrap.scrollIntoView({ behavior: "smooth", block: "nearest" });
      });
      elModels.appendChild(btn);
    });
  }

  function renderDefects() {
    var f = family();
    elDefects.innerHTML = "";
    if (!f) return;
    f.defects.forEach(function (d) {
      var btn = document.createElement("button");
      btn.type = "button";
      btn.className = "dmpro-calc__choice dmpro-calc__choice--defect";
      btn.setAttribute("aria-pressed", "false");
      btn.innerHTML =
        "<strong>" +
        escapeHtml(d.label) +
        "</strong><span>" +
        escapeHtml(d.work) +
        "</span>";
      btn.addEventListener("click", function () {
        defectId = d.id;
        setActive(elDefects, btn);
        renderResult();
      });
      elDefects.appendChild(btn);
    });
  }

  function escapeHtml(s) {
    return String(s)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderResult() {
    var est = estimate();
    var f = family();
    var m = model();
    var d = defect();
    if (!est || !f || !m || !d) {
      elResult.hidden = true;
      return;
    }
    elResult.hidden = false;

    var partsLine =
      est.parts != null
        ? "<li>Дисплей (ориентир): <strong>" +
          money(est.parts).replace(/^от /, "") +
          "</strong></li><li>Работа: <strong>" +
          money(est.labor).replace(/^от /, "") +
          "</strong></li>"
        : "";

    var tgText = encodeURIComponent(
      "Здравствуйте! Оценка ремонта: " +
        m.name +
        " — " +
        d.work +
        ". На сайте: " +
        money(est.total)
    );

    elResult.innerHTML =
      '<div class="dmpro-calc__result-card">' +
      '<p class="dmpro-calc__result-label">Ориентировочная стоимость</p>' +
      '<p class="dmpro-calc__result-price">' +
      money(est.total) +
      "</p>" +
      '<p class="dmpro-calc__result-meta">' +
      escapeHtml(m.name) +
      " · " +
      escapeHtml(d.work) +
      "</p>" +
      (partsLine
        ? '<ul class="dmpro-calc__result-break">' + partsLine + "</ul>"
        : "") +
      '<p class="dmpro-calc__result-note">' +
      escapeHtml(est.note) +
      "</p>" +
      '<div class="dmpro-calc__result-cta">' +
      '<a class="dmpro-btn dmpro-btn--accent" href="https://t.me/deviceme_ru?text=' +
      tgText +
      '" target="_blank" rel="noopener">Уточнить в Telegram</a>' +
      "</div></div>";

    elResult.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  if (elSearch) {
    elSearch.addEventListener("input", function () {
      if (familyId) renderModels();
    });
  }

  renderFamilies();
})();
