/* Кабинет покупателя — рендер состояний прототипа */
(function () {
  'use strict';

  const D = window.DATA;
  const $ = (id) => document.getElementById(id);

  /* ---------- утилиты ---------- */
  function fmtMoney(n) {
    // 131 786 ₽ — неразрывные пробелы, чтобы сумма не «переезжала»
    return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '\u00A0') + '\u00A0₽';
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }

  function initials(name) {
    const quoted = name.match(/«([А-ЯЁA-Z][^»]*)»/);
    const src = quoted ? quoted[1] : name;
    const words = src.split(/[\s-]+/).filter(Boolean);
    if (words.length >= 2) return (words[0][0] + words[1][0]).toUpperCase();
    return src.slice(0, 2).toUpperCase();
  }

  let toastTimer = null;
  function toast(msg) {
    const t = $('toast');
    t.textContent = msg;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 3200);
  }

  /* ---------- состояние ---------- */
  const downloaded = Object.create(null); // какие счёты уже «скачаны» в этой сессии
  let currentId = 'd2';                   // состояние по умолчанию — см. ПОЯСНЕНИЕ.md

  try {
    const saved = localStorage.getItem('kabinet.state');
    if (saved && D.states.some((s) => s.id === saved)) currentId = saved;
  } catch (e) { /* приватный режим — работаем без сохранения */ }

  const stateOf = (id) => D.states.find((s) => s.id === id);

  /* ---------- шапка и реквизиты ---------- */
  function renderStatic() {
    const o = D.order;
    $('orderNumber').textContent = o.number;
    $('orderDate').textContent = 'от ' + o.dateLong;
    $('orderUpdated').textContent = o.updated;
    $('topBuyerName').textContent = o.buyer.name;
    $('orderManager').innerHTML =
      'Менеджер: <strong>' + esc(o.manager.name) + '</strong> · ' +
      '<a href="tel:' + o.manager.phone.replace(/[^+\d]/g, '') + '">' + esc(o.manager.phone) + '</a>';

    const rows = (pairs) => pairs.map(([k, v, mono]) =>
      '<dt>' + esc(k) + '</dt><dd' + (mono ? ' class="mono"' : '') + '>' + esc(v) + '</dd>').join('');

    $('buyerFields').innerHTML = rows([
      ['Наименование', o.buyer.name],
      ['ИНН / КПП', o.buyer.inn + ' / ' + o.buyer.kpp, true],
      ['Юридический адрес', o.buyer.addr],
      ['Контактное лицо', o.buyer.contact + ' (' + o.buyer.role + ')'],
      ['Телефон', o.buyer.phone, true],
      ['E-mail', o.buyer.email, true],
      ['Расчётный счёт', o.buyer.bank + ', р/с ' + o.buyer.account + ', БИК ' + o.buyer.bik, true]
    ]);

    $('sellerFields').innerHTML = rows([
      ['Наименование', o.seller.name],
      ['ИНН / КПП', o.seller.inn + ' / ' + o.seller.kpp, true],
      ['Адрес', o.seller.addr],
      ['Телефон', o.seller.phone, true],
      ['E-mail', o.seller.email, true]
    ]);

    $('managerFields').innerHTML = rows([
      ['ФИО', o.manager.name],
      ['Роль', o.manager.role],
      ['Телефон', o.manager.phone, true],
      ['E-mail', o.manager.email, true]
    ]);
  }

  /* ---------- этапы ---------- */
  function renderStepper(stage) {
    $('stepper').innerHTML = D.stages.map((st, i) => {
      const cls = i < stage ? 'step step--done' : i === stage ? 'step step--current' : 'step';
      const mark = i < stage
        ? '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="#fff" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>'
        : '';
      const stateWord = i < stage ? ' (пройден)' : i === stage ? ' (сейчас)' : '';
      return '<li class="' + cls + '" aria-current="' + (i === stage ? 'step' : 'false') + '">' +
        '<span class="step__dot" aria-hidden="true">' + mark + '</span>' +
        '<span>' + esc(st.short) + '<span class="visually-hidden">' + stateWord + '</span></span></li>';
    }).join('');
  }

  /* ---------- позиции ---------- */
  function renderItems(state) {
    $('itemsList').innerHTML = D.items.map((it) => {
      const matched = it.n <= state.matched;
      const offer = matched ? (it.offer || it.offerReady) : null;

      const head =
        '<span class="item__n" aria-hidden="true">' + it.n + '</span>' +
        '<div class="item__req">' +
          '<span class="item__req-label">Позиция №' + it.n + ' · ваша заявка</span>' +
          '<span class="item__req-name">' + esc(it.req) + '</span>' +
        '</div>';

      if (!offer) {
        // Позиция ещё не подобрана: явно показываем, что она НЕ входит в итог
        return '<article class="item item--pending">' + head +
          '<div class="item__pending-box">' +
            '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 7v5l3 3"/></svg>' +
            '<div><span class="item__pending-title">В подборе — предложения пока нет</span>' +
            '<span class="item__pending-text">Менеджер уточняет наличие и сроки у поставщиков. Позиция не входит в итог: стоимость, срок отгрузки и сумма появятся здесь после подбора.</span></div>' +
          '</div>' +
          '<div class="item__pending-dash" aria-label="Данные пока не определены">' +
            numCell('Количество', '—') + numCell('Цена', '—') + numCell('Сумма', '—') +
          '</div>' +
        '</article>';
      }

      const sum = offer.qty * offer.price;
      return '<article class="item">' + head +
        '<div class="item__offer">' +
          '<div>' +
            '<div class="item__supplier">' +
              '<span class="item__avatar" aria-hidden="true">' + esc(initials(offer.supplier)) + '</span>' +
              '<span class="item__supplier-name">' + esc(offer.supplier) + '</span>' +
              '<span class="item__supplier-tag">поставщик</span>' +
            '</div>' +
            '<span class="item__offer-name"><span class="arrow" aria-hidden="true">↳</span>' +
              '<span class="item__supplier-tag" style="margin-right:6px">предложение:</span>' +
              esc(offer.name) + '</span>' +
          '</div>' +
          '<div class="item__nums">' +
            numCell('Количество', offer.qty + '\u00A0' + offer.unit) +
            numCell('Цена', fmtMoney(offer.price) + '/' + offer.unit) +
            numCell('Сумма', fmtMoney(sum), true) +
          '</div>' +
        '</div>' +
        '<div class="item__meta">' +
          '<span class="chip chip--ship">' +
            '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M1 3h15v13H1zM16 8h4l3 3v5h-7V8zM5.5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM18.5 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z"/></svg>' +
            'Отгрузка: ' + esc(offer.ship) + '</span>' +
          '<span class="chip">связь позиции и предложения подтверждена менеджером</span>' +
        '</div>' +
      '</article>';
    }).join('');
  }

  function numCell(label, value, isSum) {
    return '<div><span class="item__num-label">' + label + '</span>' +
      '<span class="item__num-value' + (isSum ? ' item__num-value--sum' : '') + '">' + esc(value) + '</span></div>';
  }

  /* ---------- сводка: итог, счёт, оплата ---------- */
  function renderSummary(state) {
    // Итог
    const totalValue = $('totalValue');
    if (state.total == null) {
      totalValue.textContent = '—';
      $('totalSub').textContent = 'итог сформируется после подбора позиций';
      $('totalNoteText').textContent = 'Ни одна позиция пока не подобрана — суммы нет. Это не ошибка: мы покажем итог, как только появятся предложения поставщиков.';
    } else {
      totalValue.textContent = fmtMoney(state.total);
      $('totalSub').textContent = state.matched === D.order.positionsTotal
        ? 'по всем ' + state.matched + ' позициям · цены с НДС'
        : 'по ' + state.matched + ' подобранным позициям из ' + D.order.positionsTotal + ' · цены с НДС';
      $('totalNoteText').textContent = state.matched === D.order.positionsTotal
        ? 'Итог по текущему предложению: цены и наличие подтверждены на 20.12.2026 и могут измениться до согласования поставки.'
        : 'Итог предварительный: учитывает только подобранные позиции. После подбора оставшейся позиции сумма может измениться.';
    }

    // Счёт
    const btn = $('invoiceBtn');
    const ph = $('invoicePlaceholder');
    const hint = $('invoiceHint');
    if (state.invoice) {
      ph.hidden = true;
      btn.hidden = false;
      btn.href = state.invoice;
      btn.setAttribute('download', '');
      const isPrelim = state.matched < D.order.positionsTotal;
      $('invoiceBtnText').textContent = isPrelim ? 'Скачать предварительный счёт (PDF)' : 'Скачать счёт (PDF)';
      hint.textContent = isPrelim
        ? 'Счёт на подобранные позиции. Позиция №10 будет добавлена после подбора.'
        : 'Счёт на все позиции заявки. Проверьте данные перед оплатой.';
    } else {
      ph.hidden = false;
      ph.textContent = 'Счёт появится после подбора позиций — мы подготовим его и сообщим здесь.';
      btn.hidden = true;
      hint.textContent = 'Обычно на это уходит 1–2 рабочих дня.';
    }

    // Оплата (отдельная ось, не зависит от этапа обработки)
    const p = D.payments[state.payment];
    const isDown = !!downloaded[state.id];
    const title = isDown && p.downloadedTitle ? p.downloadedTitle : p.title;
    const note = isDown && p.downloadedNote ? p.downloadedNote : p.note;
    const payTitle = $('payTitle');
    payTitle.textContent = title;
    payTitle.className = 'pay-title k-' + p.kind;
    $('payNote').textContent = note;
  }

  /* ---------- главное состояние ---------- */
  function render(id) {
    const state = stateOf(id);
    currentId = id;
    try { localStorage.setItem('kabinet.state', id); } catch (e) {}

    // Заголовок
    const headPill = $('headPill');
    headPill.textContent = state.title;
    headPill.className = 'pill pill--lg pill--' + state.badgeKind;

    // Карточка статуса
    $('stagePill').textContent = 'Этап ' + (state.stage + 1) + ' из ' + D.stages.length + ' · ' + D.stages[state.stage].title;
    $('stagePill').className = 'pill pill--' + (state.badgeKind === 'success' ? 'success' : 'info');
    $('actionPill').hidden = state.action !== 'agree';
    $('statusTitle').textContent = state.title;
    $('statusLead').textContent = state.lead;
    $('nextText').textContent = state.next;

    // Прогресс подбора
    const pct = Math.round((state.matched / D.order.positionsTotal) * 100);
    $('progressLabel').textContent = state.matched + ' из ' + D.order.positionsTotal;
    $('progressFill').style.width = pct + '%';
    $('progressBar').setAttribute('aria-valuenow', String(state.matched));

    renderStepper(state.stage);
    renderSummary(state);
    renderItems(state);
    renderActions(state);
    renderDemoList();

    document.title = 'Заявка ' + D.order.number + ' — ' + state.title + ' · ТехноСнаб Трейд';
  }

  /* ---------- действия в блоке «Что дальше» ---------- */
  function renderActions(state) {
    const box = $('nextActions');
    if (!state.action) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    box.innerHTML = '';

    if (state.invoice) {
      const a = document.createElement('a');
      a.className = 'btn btn--primary';
      a.href = state.invoice;
      a.download = '';
      a.innerHTML = '<svg viewBox="0 0 24 24" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/></svg>Скачать счёт';
      a.addEventListener('click', () => markDownloaded(state));
      box.appendChild(a);
    }
    if (state.action === 'agree') {
      const b = document.createElement('button');
      b.className = 'btn btn--ghost';
      b.type = 'button';
      b.textContent = 'Согласовать поставку';
      b.addEventListener('click', () => {
        render('d4');
        toast('Спасибо! В прототипе заявка переведена в состояние «Согласовано».');
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });
      box.appendChild(b);
    }
  }

  function markDownloaded(state) {
    downloaded[state.id] = true;
    renderSummary(state);
    toast('Файл счёта скачан — статус оплаты обновлён.');
  }

  /* ---------- демо-панель ---------- */
  function renderDemoList() {
    $('demoList').innerHTML = D.states.map((s) =>
      '<button type="button" class="demo__btn' + (s.id === currentId ? ' is-active' : '') + '" data-state="' + s.id + '" aria-pressed="' + (s.id === currentId) + '">' +
        '<span class="check" aria-hidden="true"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg></span>' +
        esc(s.panel) +
      '</button>').join('');
  }

  function initDemo() {
    const panel = $('demoPanel');
    const toggle = $('demoToggle');
    // панель по умолчанию закрыта, чтобы не перекрывать сводку; выбор хранится
    let openByDefault = false;
    try {
      openByDefault = localStorage.getItem('kabinet.demoOpen') === '1';
    } catch (e) {}

    const setOpen = (open) => {
      panel.hidden = !open;
      toggle.setAttribute('aria-expanded', String(open));
      try { localStorage.setItem('kabinet.demoOpen', open ? '1' : '0'); } catch (e) {}
    };
    setOpen(openByDefault);

    toggle.addEventListener('click', () => setOpen(panel.hidden));

    $('demoList').addEventListener('click', (e) => {
      const b = e.target.closest('[data-state]');
      if (!b) return;
      render(b.dataset.state);
      toast('Демо: состояние «' + stateOf(b.dataset.state).title + '»');
    });
  }

  /* ---------- подключение счёта в сводке ---------- */
  function initInvoice() {
    $('invoiceBtn').addEventListener('click', () => {
      const state = stateOf(currentId);
      if (state.invoice) markDownloaded(state);
    });
  }

  /* ---------- старт ---------- */
  renderStatic();
  initDemo();
  initInvoice();
  render(currentId);
})();
