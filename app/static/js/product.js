(() => {
  const SVG_NS = 'http://www.w3.org/2000/svg';
  const hasBrowserDom = () =>
    typeof document !== 'undefined' &&
    Boolean(document.body) &&
    typeof document.body.append === 'function';

  function createIconSvg(tone) {
    if (typeof document.createElementNS !== 'function') {
      const span = document.createElement('span');
      span.className = 'vl-icon-fallback';
      span.textContent = tone === 'success' ? '✓' : tone === 'error' ? '!' : tone === 'warning' ? '▲' : 'i';
      return span;
    }
    const svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('width', '20');
    svg.setAttribute('height', '20');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    svg.setAttribute('aria-hidden', 'true');

    const addPath = (d) => {
      const p = document.createElementNS(SVG_NS, 'path');
      p.setAttribute('d', d);
      svg.append(p);
    };
    const addCircle = (cx, cy, r) => {
      const c = document.createElementNS(SVG_NS, 'circle');
      c.setAttribute('cx', String(cx));
      c.setAttribute('cy', String(cy));
      c.setAttribute('r', String(r));
      svg.append(c);
    };

    if (tone === 'success') {
      addCircle(12, 12, 9);
      addPath('M8.5 12.5l2.5 2.5 4.8-5.2');
    } else if (tone === 'error' || tone === 'danger') {
      addCircle(12, 12, 9);
      addPath('M15 9l-6 6M9 9l6 6');
    } else if (tone === 'warning') {
      addPath('M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z');
      addPath('M12 9v4M12 17h.01');
    } else {
      addCircle(12, 12, 9);
      addPath('M12 16v-4M12 8h.01');
    }
    return svg;
  }

  function inferTone(message) {
    const text = String(message || '').toLowerCase();
    if (/(không thể|lỗi|mất kết nối|thất bại|chưa sẵn sàng|chạm giới hạn)/.test(text)) {
      return 'error';
    }
    if (/(đã dừng|quá nhanh|cảnh báo|phiên làm việc|đã đạt giới hạn|không thể hoàn tác)/.test(text)) {
      return 'warning';
    }
    if (/(đã sao chép|đã lưu|đã cập nhật|đã ghim|đã xóa|đã đổi tên|thành công|đã ghi nhận|đã tạo|đã mở)/.test(text)) {
      return 'success';
    }
    return 'info';
  }

  const TONE_TITLES = {
    success: 'Thành công',
    error: 'Có lỗi xảy ra',
    warning: 'Lưu ý',
    info: 'Thông báo',
    danger: 'Xác nhận thao tác',
  };

  function ensureToastStack() {
    let stack = document.getElementById('vl-toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'vl-toast-stack';
      stack.className = 'vl-toast-stack';
      stack.setAttribute('role', 'region');
      stack.setAttribute('aria-label', 'Thông báo hệ thống');
      stack.setAttribute('aria-live', 'polite');
      document.body.append(stack);
    }
    return stack;
  }

  function setCssVar(el, name, val) {
    if (!el || !el.style) return;
    if (typeof el.style.setProperty === 'function') {
      el.style.setProperty(name, val);
    } else {
      el.style[name] = val;
    }
  }

  function showToast(message, options = {}) {
    const text = String(message || '').trim();
    if (!text) return null;
    if (!hasBrowserDom()) return null;

    const legacyToast = document.getElementById('toast');
    if (legacyToast) legacyToast.hidden = true;

    const tone = options.type || inferTone(text);
    const title = options.title || TONE_TITLES[tone] || TONE_TITLES.info;
    const duration = typeof options.duration === 'number' ? options.duration : (tone === 'error' ? 5400 : 3800);

    const stack = ensureToastStack();
    while (stack.children && stack.children.length >= 4) {
      stack.children[0]?.remove?.();
    }

    const card = document.createElement('article');
    card.className = `vl-toast vl-toast--${tone}${duration > 4500 ? ' vl-toast--long' : ''}`;
    card.setAttribute('role', tone === 'error' ? 'alert' : 'status');

    const iconWrap = document.createElement('span');
    iconWrap.className = 'vl-toast-icon';
    iconWrap.setAttribute('aria-hidden', 'true');
    iconWrap.append(createIconSvg(tone));

    const body = document.createElement('div');
    body.className = 'vl-toast-body';
    const heading = document.createElement('strong');
    heading.className = 'vl-toast-title';
    heading.textContent = title;
    const desc = document.createElement('p');
    desc.className = 'vl-toast-message';
    desc.textContent = text;
    body.append(heading, desc);

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'vl-toast-close';
    closeBtn.setAttribute('aria-label', 'Đóng thông báo');
    closeBtn.textContent = '×';

    const progress = document.createElement('span');
    progress.className = 'vl-toast-progress';
    progress.setAttribute('aria-hidden', 'true');

    card.append(iconWrap, body, closeBtn, progress);
    stack.append(card);

    let timerId = null;
    let remaining = duration;
    let startedAt = Date.now();
    const dismiss = () => {
      if (timerId) clearTimeout(timerId);
      card.classList.add('is-leaving');
      setTimeout(() => card.remove(), 160);
    };
    const schedule = () => {
      if (remaining > 0) {
        startedAt = Date.now();
        timerId = setTimeout(dismiss, remaining);
      }
    };
    closeBtn.addEventListener('click', dismiss);
    card.addEventListener('mouseenter', () => {
      if (timerId) clearTimeout(timerId);
      timerId = null;
      remaining = Math.max(250, remaining - (Date.now() - startedAt));
      card.classList.add('is-paused');
    });
    card.addEventListener('mouseleave', () => {
      card.classList.remove('is-paused');
      schedule();
    });
    schedule();
    return card;
  }

  function showDialog(kind, options) {
    const opts = typeof options === 'string' ? { message: options } : (options || {});
    const messageText = String(opts.message || '');
    if (!hasBrowserDom()) {
      if (kind === 'confirm') {
        return Promise.resolve(typeof confirm === 'function' ? Boolean(confirm(messageText)) : true);
      }
      return Promise.resolve(typeof prompt === 'function' ? prompt(messageText, opts.defaultValue || '') : null);
    }

    const returnFocus = document.activeElement;
    const isDanger =
      opts.tone === 'danger' ||
      /(xóa|vô hiệu hóa|thu hồi|không thể hoàn tác|quyền truy cập|vai trò)/i.test(messageText);
    const tone = opts.tone || (isDanger ? 'danger' : 'info');

    return new Promise((resolve) => {
      document.querySelectorAll('.vl-dialog-backdrop').forEach((n) => n.remove());

      const backdrop = document.createElement('div');
      backdrop.className = 'vl-dialog-backdrop';

      const dialog = document.createElement('section');
      dialog.className = `vl-dialog vl-dialog--${tone}`;
      dialog.setAttribute('role', kind === 'confirm' ? 'alertdialog' : 'dialog');
      dialog.setAttribute('aria-modal', 'true');

      const header = document.createElement('div');
      header.className = 'vl-dialog-header';

      const badge = document.createElement('span');
      badge.className = 'vl-dialog-badge';
      badge.setAttribute('aria-hidden', 'true');
      badge.append(createIconSvg(tone));

      const titleWrap = document.createElement('div');
      const eyebrow = document.createElement('span');
      eyebrow.className = 'vl-dialog-eyebrow';
      eyebrow.textContent = isDanger ? 'Thao tác cần lưu ý' : 'VietLex · Xác nhận';
      const titleEl = document.createElement('h2');
      titleEl.className = 'vl-dialog-title';
      titleEl.textContent =
        opts.title ||
        (kind === 'prompt'
          ? 'Nhập thông tin'
          : isDanger
            ? 'Xác nhận thao tác quan trọng'
            : 'Xác nhận tiếp tục');
      titleWrap.append(eyebrow, titleEl);
      const headerCloseBtn = document.createElement('button');
      headerCloseBtn.type = 'button';
      headerCloseBtn.className = 'vl-dialog-close';
      headerCloseBtn.setAttribute('aria-label', 'Đóng hộp thoại');
      headerCloseBtn.textContent = '×';
      header.append(badge, titleWrap, headerCloseBtn);

      const body = document.createElement('div');
      body.className = 'vl-dialog-body';
      if (messageText) {
        const p = document.createElement('p');
        p.textContent = messageText;
        body.append(p);
      }

      let inputEl = null;
      const formEl = document.createElement('form');
      formEl.className = 'vl-dialog-form';
      if (kind === 'prompt') {
        inputEl = document.createElement('input');
        inputEl.type = 'text';
        inputEl.className = 'vl-dialog-input';
        inputEl.value = String(opts.defaultValue ?? '');
        if (opts.placeholder) inputEl.placeholder = String(opts.placeholder);
        inputEl.setAttribute('aria-label', opts.title || messageText || 'Giá trị nhập');
        formEl.append(inputEl);
      }

      const footer = document.createElement('div');
      footer.className = 'vl-dialog-footer';
      const actions = document.createElement('div');
      actions.className = 'vl-dialog-actions';

      const cancelBtn = document.createElement('button');
      cancelBtn.type = 'button';
      cancelBtn.className = 'button button-quiet';
      cancelBtn.setAttribute('data-vl-cancel', '');
      cancelBtn.textContent = opts.cancelText || 'Hủy bỏ';

      const confirmBtn = document.createElement('button');
      confirmBtn.type = kind === 'prompt' ? 'submit' : 'button';
      confirmBtn.className = isDanger ? 'button vl-button-danger' : 'button button-primary';
      confirmBtn.setAttribute('data-vl-confirm', '');
      confirmBtn.textContent = opts.confirmText || (isDanger ? 'Xác nhận thực hiện' : 'Đồng ý');

      actions.append(cancelBtn, confirmBtn);
      footer.append(actions);
      formEl.append(footer);
      dialog.append(header, body, formEl);
      backdrop.append(dialog);
      document.body.append(backdrop);

      let settled = false;
      const finish = (value) => {
        if (settled) return;
        settled = true;
        document.removeEventListener('keydown', onKeyDown);
        backdrop.remove();
        if (returnFocus && typeof returnFocus.focus === 'function') {
          try { returnFocus.focus(); } catch {}
        }
        resolve(value);
      };

      const onKeyDown = (event) => {
        if (event.key === 'Escape') {
          event.preventDefault?.();
          finish(kind === 'confirm' ? false : null);
        }
      };
      document.addEventListener('keydown', onKeyDown);

      backdrop.addEventListener('click', (event) => {
        if (event.target === backdrop) finish(kind === 'confirm' ? false : null);
      });
      headerCloseBtn.addEventListener('click', () => finish(kind === 'confirm' ? false : null));
      cancelBtn.addEventListener('click', () => finish(kind === 'confirm' ? false : null));
      if (kind === 'confirm') {
        confirmBtn.addEventListener('click', () => finish(true));
      }
      formEl.addEventListener('submit', (event) => {
        event.preventDefault?.();
        if (kind === 'prompt') {
          const val = String(inputEl?.value ?? '').trim();
          finish(val || null);
        } else {
          finish(true);
        }
      });

      if (inputEl) {
        inputEl.focus?.();
        inputEl.select?.();
      } else {
        (isDanger ? cancelBtn : confirmBtn).focus?.();
      }
    });
  }

  const FLASH_TOAST_KEY = 'vl_flash_toast';

  function queueFlashToast(message, type = 'success', title) {
    const text = String(message || '').trim();
    if (!text) return;
    try {
      if (typeof sessionStorage !== 'undefined') {
        sessionStorage.setItem(
          FLASH_TOAST_KEY,
          JSON.stringify({ message: text, type, title }),
        );
      }
    } catch { /* Browser storage may be unavailable. */ }
  }

  function flushFlashToast() {
    if (!hasBrowserDom()) return;
    let raw = null;
    try {
      if (typeof sessionStorage !== 'undefined') {
        raw = sessionStorage.getItem(FLASH_TOAST_KEY);
        if (raw !== null) sessionStorage.removeItem(FLASH_TOAST_KEY);
      }
    } catch {
      return;
    }
    if (raw) {
      try {
        const parsed = JSON.parse(raw);
        if (parsed?.message) {
          showToast(parsed.message, {
            type: parsed.type || 'success',
            title: parsed.title,
          });
        }
      } catch { /* Ignore malformed storage payload. */ }
    }
    for (const node of document.querySelectorAll('[role="status"], [role="alert"]')) {
      const text = node?.textContent?.trim();
      if (!text) continue;
      const isAccountBanner = Boolean(node.closest?.('.account-page')) && !node.closest?.('.settings-page');
      const isAdminAlert = Boolean(node.closest?.('.admin-section')) && node.getAttribute?.('role') === 'alert';
      if (isAccountBanner || isAdminAlert) {
        showToast(text, { type: isAdminAlert ? 'error' : undefined });
        break;
      }
    }
  }

  function inferRedirectSuccessMessage(form) {
    if (form?.dataset?.successToast) return form.dataset.successToast;
    const action = String(form?.action || '');
    if (/\/admin\/users\/[^/]+\/status(?:[?#]|$)/.test(action)) {
      return 'Đã cập nhật trạng thái tài khoản.';
    }
    if (/\/admin\/users\/[^/]+\/role(?:[?#]|$)/.test(action)) {
      return 'Đã cập nhật vai trò tài khoản.';
    }
    if (/\/admin\/users\/[^/]+\/revoke-sessions(?:[?#]|$)/.test(action)) {
      return 'Đã thu hồi toàn bộ phiên đăng nhập của tài khoản.';
    }
    if (/\/admin\/feedback\//.test(action)) {
      return 'Đã cập nhật trạng thái xử lý phản hồi.';
    }
    if (/\/account\/sessions\//.test(action)) {
      return 'Đã thu hồi phiên đăng nhập.';
    }
    if (/\/account\/history\/delete(?:[?#]|$)/.test(action)) {
      return 'Đã xóa lịch sử hội thoại và hồ sơ nghiên cứu.';
    }
    if (/\/logout(?:[?#]|$)/.test(action)) {
      return 'Đã đăng xuất khỏi tài khoản.';
    }
    return 'Đã thực hiện thay đổi thành công.';
  }

  function initSidebarResize(config = {}) {
    if (!hasBrowserDom()) return null;
    const scope = String(config.scope || '').trim();
    const containerSelector = config.containerSelector;
    if (!scope || !containerSelector) return null;
    const minWidth = Number(config.minWidth) || 210;
    const maxWidth = Number(config.maxWidth) || 460;
    const defaultWidth = Number(config.defaultWidth) || 280;
    const cssVar = String(config.cssVar || `--${scope}-sidebar-w`);

    const container = document.querySelector(containerSelector);
    const resizer = document.querySelector(`[data-sidebar-resizer="${scope}"]`);
    if (
      !container ||
      !container.classList ||
      typeof container.classList.toggle !== 'function' ||
      !resizer ||
      typeof resizer.addEventListener !== 'function'
    ) {
      return null;
    }

    const toggleBtn = document.querySelector(`[data-sidebar-toggle="${scope}"]`);
    const reopenBtn = document.querySelector(`[data-sidebar-reopen="${scope}"]`);
    const widthKey = `vl_sidebar_width_${scope}`;
    const collapsedKey = `vl_sidebar_collapsed_${scope}`;

    const readStore = (key) => {
      try {
        return typeof localStorage !== 'undefined' ? localStorage.getItem(key) : null;
      } catch {
        return null;
      }
    };
    const writeStore = (key, val) => {
      try {
        if (typeof localStorage !== 'undefined' && typeof localStorage.setItem === 'function') {
          localStorage.setItem(key, String(val));
        }
      } catch { /* Ignore storage access failures. */ }
    };

    const currentWidth = () => {
      const fromStyle = parseInt(
        container.style?.getPropertyValue?.(cssVar) || container.style?.[cssVar] || '',
        10
      );
      if (Number.isFinite(fromStyle) && fromStyle > 0) return fromStyle;
      const fromAttr = parseInt(resizer.getAttribute?.('aria-valuenow') || '', 10);
      return Number.isFinite(fromAttr) && fromAttr > 0 ? fromAttr : defaultWidth;
    };

    const applyWidth = (rawWidth, persist = false) => {
      const numeric = Number(rawWidth);
      const clamped = Math.max(
        minWidth,
        Math.min(maxWidth, Math.round(Number.isFinite(numeric) && numeric > 0 ? numeric : defaultWidth))
      );
      setCssVar(container, cssVar, `${clamped}px`);
      resizer.setAttribute?.('aria-valuenow', String(clamped));
      if (persist) writeStore(widthKey, String(clamped));
      return clamped;
    };

    const setCollapsed = (collapsed, persist = true) => {
      const flag = Boolean(collapsed);
      container.classList.toggle('is-sidebar-collapsed', flag);
      if (reopenBtn) reopenBtn.hidden = !flag;
      if (toggleBtn) toggleBtn.setAttribute?.('aria-expanded', String(!flag));
      if (persist) writeStore(collapsedKey, flag ? '1' : '0');
    };

    const savedWidth = readStore(widthKey);
    applyWidth(savedWidth || defaultWidth, false);
    if (readStore(collapsedKey) === '1') setCollapsed(true, false);
    else setCollapsed(false, false);

    resizer.addEventListener('keydown', (event) => {
      const cur = currentWidth();
      let next = null;
      if (event.key === 'ArrowRight') next = cur + 16;
      else if (event.key === 'ArrowLeft') next = cur - 16;
      else if (event.key === 'Home') next = minWidth;
      else if (event.key === 'End') next = maxWidth;
      if (next !== null) {
        event.preventDefault?.();
        applyWidth(next, true);
      }
    });

    resizer.addEventListener('dblclick', () => {
      applyWidth(defaultWidth, true);
      setCollapsed(false, true);
    });

    const startDrag = (event) => {
      if (event.button !== undefined && event.button !== 0) return;
      event.preventDefault?.();
      const sidebarEl = container.querySelector?.('aside');
      const rectW = sidebarEl?.getBoundingClientRect?.().width;
      const startX = Number(event.clientX) || 0;
      const startW = Number.isFinite(rectW) && rectW > 0 ? rectW : currentWidth();
      container.classList.add('is-resizing');
      document.body?.classList?.add('vl-is-resizing');

      const onMove = (moveEvent) => {
        const dx = (Number(moveEvent.clientX) || 0) - startX;
        applyWidth(startW + dx, false);
      };
      const onUp = () => {
        container.classList.remove('is-resizing');
        document.body?.classList?.remove('vl-is-resizing');
        applyWidth(currentWidth(), true);
        if (typeof window !== 'undefined' && typeof window.removeEventListener === 'function') {
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          window.removeEventListener('mousemove', onMove);
          window.removeEventListener('mouseup', onUp);
        }
      };
      if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
        window.addEventListener('mousemove', onMove);
        window.addEventListener('mouseup', onUp);
      }
    };

    resizer.addEventListener('pointerdown', startDrag);
    resizer.addEventListener('mousedown', startDrag);

    if (toggleBtn && typeof toggleBtn.addEventListener === 'function') {
      toggleBtn.addEventListener('click', () => {
        setCollapsed(!container.classList.contains('is-sidebar-collapsed'), true);
      });
    }
    if (reopenBtn && typeof reopenBtn.addEventListener === 'function') {
      reopenBtn.addEventListener('click', () => {
        setCollapsed(false, true);
      });
    }

    return { applyWidth, setCollapsed };
  }

  const VietLexUI = {
    toast: showToast,
    queueToast: queueFlashToast,
    confirm: (options) => showDialog('confirm', options),
    prompt: (options) => showDialog('prompt', options),
    initSidebarResize,
  };
  globalThis.VietLexUI = VietLexUI;
  if (typeof window !== 'undefined') window.VietLexUI = VietLexUI;
  flushFlashToast();
  initSidebarResize({ scope: 'chat', containerSelector: '.workspace', minWidth: 220, maxWidth: 480, defaultWidth: 300, cssVar: '--chat-sidebar-w' });
  initSidebarResize({ scope: 'admin', containerSelector: '.admin-app', minWidth: 210, maxWidth: 420, defaultWidth: 260, cssVar: '--admin-sidebar-w' });

  document.querySelectorAll('[data-reader-workspaces]').forEach(select => select.addEventListener('focus', async () => {
    if (select.dataset.loaded || select.dataset.loading) return;
    select.dataset.loading = 'true';
    const status = select.closest('form').querySelector('[role="status"]');
    try {
      const response = await fetch('/api/workspaces', {credentials: 'same-origin'});
      if (!response.ok) throw new Error('workspace_options_unavailable');
      const data = await response.json();
      for (const item of data.workspaces) {
        const option = document.createElement('option');
        option.value = item.workspace_id; option.textContent = item.title;
        select.append(option);
      }
      select.dataset.loaded = 'true';
      status.textContent = data.workspaces.length ? '' : 'Chưa có hồ sơ. Tạo hồ sơ rồi tải lại trang.';
    } catch {
      status.textContent = 'Không tải được hồ sơ. Chọn lại để thử lại.';
      showToast('Không tải được danh sách hồ sơ.', { type: 'error' });
    }
    finally { delete select.dataset.loading; }
  }));
  document.querySelectorAll('[data-print-report]').forEach(button => button.addEventListener('click', () => window.print()));
  document.querySelectorAll('[data-outline-search]').forEach(input => input.addEventListener('input', () => {
    const needle = input.value.trim().toLowerCase();
    input.closest('.document-outline')?.querySelectorAll('a[href^="#"]').forEach(link => {
      link.hidden = Boolean(needle) && !link.textContent.toLowerCase().includes(needle);
    });
  }));
  const views = [...document.querySelectorAll('[data-workspace-view]')];
  if (views.length) {
    const legacyViewMap = {
      overview: 'sources',
      documents: 'sources',
      review: 'analysis',
      compare: 'analysis',
      verify: 'analysis',
      claims: 'analysis',
      obligations: 'analysis',
      timeline: 'analysis',
      redline: 'analysis',
      contract: 'analysis',
      models: 'analysis',
      'legal-effect': 'analysis',
    };
    const legacyToolMap = {
      compare: 'compare',
      verify: 'claims',
      claims: 'claims',
      obligations: 'obligations',
      review: 'contract',
      contract: 'contract',
      timeline: 'timeline',
      redline: 'redline',
      models: 'models',
      'legal-effect': 'legal-effect',
    };
    const showView = () => {
      const hash = (typeof location !== 'undefined' && location.hash ? location.hash : '').slice(1);
      const mapped = legacyViewMap[hash] || hash;
      const view = views.some(link => link.dataset.workspaceView === mapped)
        ? mapped
        : hash.startsWith('evidence-')
          ? 'sources'
          : (views[0]?.dataset.workspaceView || 'sources');
      document.querySelectorAll('[data-workspace-panel]').forEach(panel => {
        panel.hidden = !panel.dataset.workspacePanel.split(' ').includes(view);
      });
      if (legacyToolMap[hash]) {
        const picker = document.querySelector('[data-tool-picker]');
        if (picker) {
          picker.value = legacyToolMap[hash];
          if (typeof picker.dispatchEvent === 'function' && typeof CustomEvent === 'function') {
            picker.dispatchEvent(new CustomEvent('change', { detail: { fromHash: true } }));
          }
        }
      }
      if (document.body?.dataset) document.body.dataset.workspaceView = view;
      views.forEach(link => {
        if (link.dataset.workspaceView === view) link.setAttribute('aria-current', 'page');
        else link.removeAttribute('aria-current');
      });
    };
    if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      window.addEventListener('hashchange', showView);
    } else if (typeof addEventListener === 'function') {
      addEventListener('hashchange', showView);
    }
    showView();
  }
  document.querySelectorAll('[data-copy-section]').forEach(button => button.addEventListener('click', async () => {
    const section = button.closest('.legal-section');
    const url = new URL(location.href); url.hash = section.id;
    const text = button.dataset.copySection === 'text' ? section.querySelector('[data-section-text], pre').textContent : button.dataset.copySection === 'citation' ? button.dataset.citation + '\n' + url.href : url.href;
    const status = section.querySelector('[role="status"]');
    try {
      await navigator.clipboard.writeText(text);
      if (status) status.textContent = 'Đã sao chép.';
      showToast('Đã sao chép nội dung vào bộ nhớ tạm.', { type: 'success' });
    }
    catch {
      if (status) status.textContent = 'Không truy cập được clipboard. Hãy chọn và sao chép nội dung trực tiếp.';
      showToast('Không truy cập được clipboard trên trình duyệt này.', { type: 'warning' });
    }
  }));
  try {
    const theme = localStorage.getItem('vietlex-theme');
    if (theme === 'light' || theme === 'dark') document.documentElement.dataset.theme = theme;
  } catch { /* Browser storage may be unavailable; forms must still work. */ }
  document.querySelectorAll('[data-theme-switch]').forEach(button => button.addEventListener('click', () => {
    const next = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('vietlex-theme', next); } catch { /* Keep this page usable. */ }
  }));
  document.addEventListener('submit', async event => {
    const form = event.target;
    if (!form.matches('[data-product-form]')) return;
    event.preventDefault();
    if (form.dataset.busy) return;
    if (form.dataset.confirm) {
      form.dataset.busy = 'true';
      let confirmed = false;
      try {
        confirmed = await VietLexUI.confirm({
          message: form.dataset.confirm,
          tone: form.dataset.confirmTone || undefined,
        });
      } finally {
        delete form.dataset.busy;
      }
      if (!confirmed) return;
    }
    let message = form.querySelector('[role="status"]');
    if (!message) { message = document.createElement('p'); message.setAttribute('role', 'status'); form.append(message); }
    const buttons = form.querySelectorAll('button');
    form.dataset.busy = 'true'; buttons.forEach(button => button.disabled = true);
    message.textContent = 'Đang xử lý…';
    try {
      const method = (form.method || 'get').toUpperCase();
      const data = new FormData(form);
      if (method === 'GET') for (const [key, value] of [...data.entries()]) if (value === '') data.delete(key);
      const url = new URL(form.action);
      if (method === 'GET') url.search = new URLSearchParams(data).toString();
      const response = await fetch(url, {method, body: method === 'GET' ? undefined : data, credentials: 'same-origin'});
      if (!response.ok) {
        const payload = typeof response.json === 'function' ? await response.json().catch(() => null) : null;
        const serverDetail = typeof payload?.detail === 'string' && payload.detail.trim().length > 0 && payload.detail.trim().length <= 240 && !/^[a-z0-9_]+$/.test(payload.detail.trim())
          ? payload.detail.trim()
          : '';
        const errMsg = serverDetail
          || (response.status === 403 ? 'Phiên làm việc đã thay đổi. Tải lại trang rồi thử lại.' : response.status === 409 ? 'Dữ liệu đã thay đổi hoặc chạm giới hạn lưu trữ. Sao chép nội dung đang sửa, tải lại trang rồi thử lại.' : response.status === 429 ? 'Bạn thao tác quá nhanh. Vui lòng đợi một lát.' : 'Không thể hoàn tất. Vui lòng thử lại sau.');
        const inTable = typeof form.closest === 'function' && Boolean(form.closest('.admin-table'));
        message.textContent = inTable ? 'Không thể thao tác.' : errMsg;
        showToast(errMsg, { type: response.status === 403 || response.status === 429 ? 'warning' : 'error' });
        return;
      }
      if (form.dataset.target) {
        const target = document.querySelector(form.dataset.target);
        // Only same-origin server-rendered, Jinja-escaped fragments are inserted.
        target.innerHTML = await response.text();
        message.textContent = 'Đã cập nhật kết quả.';
        showToast('Đã cập nhật kết quả.', { type: 'success' });
      } else if (response.redirected) {
        queueFlashToast(inferRedirectSuccessMessage(form), 'success');
        form.dataset.saved = 'true';
        location.assign(response.url);
      } else {
        message.textContent = 'Đã lưu thay đổi.';
        showToast('Đã lưu thay đổi.', { type: 'success' });
      }
    } catch {
      message.textContent = 'Mất kết nối. Kiểm tra mạng và thử lại.';
      showToast('Mất kết nối. Kiểm tra mạng và thử lại.', { type: 'error' });
    }
    finally { delete form.dataset.busy; buttons.forEach(button => button.disabled = false); }
  });
})();
