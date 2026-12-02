(() => {
  const TG = "https://t.me/deviceme_ru";
  const DATA_URL = "/wp-content/themes/deviceme-pro/assets/data/iphone-avito-market.json";

  function fmt(n) {
    return new Intl.NumberFormat("ru-RU").format(n) + " ₽";
  }

  function el(tag, cls, html) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  /** Custom picker — avoids Blocksy/native <select> glyph clipping. */
  function makePicker(labelText) {
    const field = el("div", "dmpro-podbor-modal__field");
    const lab = el("span", "", labelText);
    const wrap = el("div", "dmpro-podbor-modal__select");
    const btn = el("button", "dmpro-podbor-modal__pick");
    btn.type = "button";
    btn.setAttribute("aria-haspopup", "listbox");
    btn.setAttribute("aria-expanded", "false");
    const valueEl = el("span", "dmpro-podbor-modal__pick-value", "—");
    btn.appendChild(valueEl);
    const list = el("ul", "dmpro-podbor-modal__list");
    list.hidden = true;
    list.setAttribute("role", "listbox");
    wrap.appendChild(btn);
    wrap.appendChild(list);
    field.appendChild(lab);
    field.appendChild(wrap);

    let value = "";
    let onChange = null;

    function setOptions(items, preferred) {
      list.innerHTML = "";
      items.forEach((item) => {
        const li = el("li", "dmpro-podbor-modal__option");
        li.setAttribute("role", "option");
        li.dataset.value = item;
        li.textContent = item;
        li.tabIndex = -1;
        list.appendChild(li);
      });
      const next = items.includes(preferred) ? preferred : items[0] || "";
      setValue(next, false);
    }

    function setValue(v, fire) {
      value = v || "";
      valueEl.textContent = value || "—";
      [...list.children].forEach((li) => {
        const on = li.dataset.value === value;
        li.classList.toggle("is-active", on);
        li.setAttribute("aria-selected", on ? "true" : "false");
      });
      if (fire && onChange) onChange(value);
    }

    function closeList() {
      list.hidden = true;
      btn.setAttribute("aria-expanded", "false");
      wrap.classList.remove("is-open");
    }

    function openList() {
      document.querySelectorAll(".dmpro-podbor-modal__select.is-open").forEach((w) => {
        if (w !== wrap) {
          w.classList.remove("is-open");
          const b = w.querySelector(".dmpro-podbor-modal__pick");
          const l = w.querySelector(".dmpro-podbor-modal__list");
          if (b) b.setAttribute("aria-expanded", "false");
          if (l) l.hidden = true;
        }
      });
      list.hidden = false;
      btn.setAttribute("aria-expanded", "true");
      wrap.classList.add("is-open");
    }

    btn.addEventListener("click", (e) => {
      e.preventDefault();
      if (list.hidden) openList();
      else closeList();
    });

    list.addEventListener("click", (e) => {
      const li = e.target.closest("[data-value]");
      if (!li) return;
      setValue(li.dataset.value, true);
      closeList();
    });

    return {
      field,
      get value() {
        return value;
      },
      setOptions,
      setValue,
      onChange(fn) {
        onChange = fn;
      },
      closeList,
    };
  }

  function buildModal(catalog) {
    const root = el("div", "dmpro-podbor-modal");
    root.hidden = true;
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-modal", "true");
    root.setAttribute("aria-label", "Подбор iPhone");

    root.innerHTML = `
      <div class="dmpro-podbor-modal__backdrop" data-close></div>
      <div class="dmpro-podbor-modal__panel">
        <button type="button" class="dmpro-podbor-modal__x" data-close aria-label="Закрыть">×</button>
        <p class="dmpro-podbor-modal__label">Подбор iPhone</p>
        <h3 class="dmpro-podbor-modal__title">Выберите модель</h3>
        <p class="dmpro-podbor-modal__hint">Рыночный ориентир — медиана объявлений Avito по СПб (б/у).</p>
        <div data-fields></div>
        <div class="dmpro-podbor-modal__price" data-price-box>
          <span data-price-label>Средняя цена Avito · СПб</span>
          <strong data-price>—</strong>
          <small data-price-meta></small>
        </div>
        <a class="dmpro-btn dmpro-btn--primary dmpro-podbor-modal__cta" data-tg target="_blank" rel="noopener">Написать в Telegram</a>
      </div>
    `;

    const fields = root.querySelector("[data-fields]");
    const modelPicker = makePicker("Модель");
    const storagePicker = makePicker("Память");
    fields.appendChild(modelPicker.field);
    fields.appendChild(storagePicker.field);

    const priceEl = root.querySelector("[data-price]");
    const metaEl = root.querySelector("[data-price-meta]");
    const tg = root.querySelector("[data-tg]");

    const byName = {};
    for (const m of catalog.models || []) {
      if (!byName[m.name]) byName[m.name] = [];
      byName[m.name].push(m);
    }
    function modelRank(name) {
      const n = name.match(/iPhone\s+(\d+)/i);
      const gen = n ? +n[1] : 0;
      const tier = /Pro Max/i.test(name)
        ? 3
        : /Pro/i.test(name)
          ? 2
          : /Plus|Air/i.test(name)
            ? 1
            : /e\b/i.test(name)
              ? 0
              : 0.5;
      return gen * 10 + tier;
    }
    const names = Object.keys(byName).sort(
      (a, b) => modelRank(b) - modelRank(a) || a.localeCompare(b, "ru")
    );

    function current() {
      const name = modelPicker.value;
      const storage = storagePicker.value;
      return (byName[name] || []).find((x) => x.storage === storage) || (byName[name] || [])[0];
    }

    function storageRank(s) {
      const t = String(s).toLowerCase().replace(/\s+/g, "");
      if (t.includes("1тб") || t.includes("1tb")) return 1024;
      const n = parseInt(t, 10);
      return Number.isFinite(n) ? n : 0;
    }

    function fillStorage() {
      const list = [...(byName[modelPicker.value] || [])].sort(
        (a, b) => storageRank(a.storage) - storageRank(b.storage)
      );
      storagePicker.setOptions(
        list.map((m) => m.storage),
        storagePicker.value
      );
      update();
    }

    function update() {
      const m = current();
      if (!m) {
        priceEl.textContent = "—";
        metaEl.textContent = "";
        tg.href = TG;
        return;
      }
      const avg = m.avg || m.market;
      priceEl.textContent = fmt(avg);
      const bits = [];
      if (m.market) bits.push(`медиана ${fmt(m.market)}`);
      if (m.n) bits.push(`${m.n} объявл.`);
      if (m.min && m.max) bits.push(`диапазон ${fmt(m.min)}–${fmt(m.max)}`);
      metaEl.textContent = bits.length ? bits.join(" · ") : "ориентир Avito · СПб";
      const text = encodeURIComponent(
        `Подбор iPhone: ${m.name} ${m.storage}\nСредняя цена Avito (СПб): ${fmt(avg)}\nМедиана: ${fmt(m.market)}\nНужен проверенный оригинал без ремонтов и скрытых дефектов.`
      );
      tg.href = `${TG}?text=${text}`;
    }

    modelPicker.onChange(fillStorage);
    storagePicker.onChange(update);
    modelPicker.setOptions(names, byName["iPhone 15"] ? "iPhone 15" : names[0]);
    fillStorage();

    function open() {
      root.hidden = false;
      document.documentElement.classList.add("dmpro-podbor-lock");
    }
    function close() {
      modelPicker.closeList();
      storagePicker.closeList();
      root.hidden = true;
      document.documentElement.classList.remove("dmpro-podbor-lock");
    }
    root.querySelectorAll("[data-close]").forEach((n) => n.addEventListener("click", close));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !root.hidden) close();
    });
    document.addEventListener("click", (e) => {
      if (root.hidden) return;
      if (!e.target.closest(".dmpro-podbor-modal__select")) {
        modelPicker.closeList();
        storagePicker.closeList();
      }
    });

    document.body.appendChild(root);
    return { open, close };
  }

  async function init() {
    const triggers = [...document.querySelectorAll("[data-podbor-open], a[href='#podbor-order']")];
    if (!triggers.length) return;
    let catalog;
    try {
      const r = await fetch(DATA_URL + "?v=" + Date.now(), { credentials: "same-origin" });
      catalog = await r.json();
    } catch (e) {
      catalog = { models: [] };
    }
    const modal = buildModal(catalog);
    triggers.forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        modal.open();
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
