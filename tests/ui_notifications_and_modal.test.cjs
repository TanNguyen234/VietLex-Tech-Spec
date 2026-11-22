'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const productScript = fs.readFileSync(
  path.join(__dirname, '../app/static/js/product.js'),
  'utf8',
);

function createFakeDom({ confirmImpl, promptImpl } = {}) {
  const byId = new Map();
  const docListeners = new Map();
  const winListeners = new Map();

  function matchSelector(el, sel) {
    if (!el || el.nodeType !== 1) return false;
    if (sel.startsWith('#')) return el.id === sel.slice(1);
    if (sel.startsWith('.')) {
      const cls = sel.slice(1).split('.');
      return cls.every((c) => el.classList.contains(c));
    }
    if (sel.startsWith('[') && sel.endsWith(']')) {
      const inner = sel.slice(1, -1);
      const eq = inner.indexOf('=');
      if (eq === -1) {
        if (inner in el.attributes) return true;
        if (inner.startsWith('data-')) {
          const camel = inner.slice(5).replace(/-([a-z])/g, (_, ch) => ch.toUpperCase());
          return camel in el.dataset;
        }
        return false;
      }
      const k = inner.slice(0, eq);
      const v = inner.slice(eq + 1).replace(/^["']|["']$/g, '');
      return el.attributes[k] === v;
    }
    return el.tagName.toLowerCase() === sel.toLowerCase();
  }

  function makeEl(tagName) {
    const classes = new Set();
    const attrs = {};
    const listeners = new Map();
    const el = {
      nodeType: 1,
      tagName: tagName.toUpperCase(),
      attributes: attrs,
      dataset: {},
      style: {},
      children: [],
      parentNode: null,
      hidden: false,
      disabled: false,
      value: '',
      _text: '',
      _id: '',
      get id() { return this._id; },
      set id(val) {
        if (this._id && byId.get(this._id) === this) byId.delete(this._id);
        this._id = String(val || '');
        if (this._id) byId.set(this._id, this);
      },
      get textContent() {
        if (this.children.length === 0) return this._text;
        return this._text + this.children.map((c) => c.textContent || '').join('');
      },
      set textContent(val) {
        this._text = String(val ?? '');
        this.children = [];
      },
      get className() { return [...classes].join(' '); },
      set className(val) {
        classes.clear();
        String(val || '').split(/\s+/).filter(Boolean).forEach((c) => classes.add(c));
      },
      classList: {
        add(...items) { items.forEach((c) => classes.add(c)); },
        remove(...items) { items.forEach((c) => classes.delete(c)); },
        contains(c) { return classes.has(c); },
      },
      setAttribute(k, v) {
        attrs[k] = String(v);
        if (k === 'id') this.id = String(v);
        if (k.startsWith('data-')) {
          const camel = k.slice(5).replace(/-([a-z])/g, (_, ch) => ch.toUpperCase());
          this.dataset[camel] = String(v);
        }
      },
      getAttribute(k) { return k in attrs ? attrs[k] : null; },
      removeAttribute(k) { delete attrs[k]; },
      append(...nodes) {
        for (const n of nodes) {
          if (typeof n === 'string') {
            this.children.push({ nodeType: 3, textContent: n });
          } else if (n) {
            n.parentNode = this;
            this.children.push(n);
          }
        }
      },
      replaceChildren(...nodes) {
        this.children = [];
        this.append(...nodes);
      },
      remove() {
        if (this.parentNode) {
          this.parentNode.children = this.parentNode.children.filter((c) => c !== this);
          this.parentNode = null;
        }
      },
      addEventListener(type, fn) {
        if (!listeners.has(type)) listeners.set(type, []);
        listeners.get(type).push(fn);
      },
      dispatchEvent(evt) {
        evt.target = evt.target || this;
        evt.currentTarget = this;
        evt.preventDefault = evt.preventDefault || (() => { evt.defaultPrevented = true; });
        for (const fn of listeners.get(evt.type) || []) fn(evt);
      },
      click() {
        this.dispatchEvent({ type: 'click', target: this });
      },
      focus() { doc.activeElement = this; },
      select() {},
      matches(sel) {
        return sel.split(',').some((part) => {
          const tokens = part.trim().match(/(#[-\w]+|\.[-\w]+|\[[^\]]+\]|^[a-zA-Z]+)/g) || [part.trim()];
          return tokens.every((tk) => matchSelector(this, tk));
        });
      },
      querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
      querySelectorAll(sel) {
        const out = [];
        const walk = (node) => {
          for (const ch of node.children || []) {
            if (ch.nodeType === 1) {
              if (ch.matches(sel)) out.push(ch);
              walk(ch);
            }
          }
        };
        walk(this);
        return out;
      },
      closest(sel) {
        let cur = this;
        while (cur && cur.nodeType === 1) {
          if (cur.matches(sel)) return cur;
          cur = cur.parentNode;
        }
        return null;
      },
    };
    return el;
  }

  const body = makeEl('body');
  const htmlEl = makeEl('html');
  htmlEl.append(body);
  const doc = {
    documentElement: htmlEl,
    body,
    activeElement: null,
    createElement(tag) { return makeEl(tag); },
    createElementNS(_ns, tag) { return makeEl(tag); },
    getElementById(id) { return byId.get(id) || null; },
    querySelector(sel) {
      if (sel.startsWith('#')) return byId.get(sel.slice(1)) || null;
      return htmlEl.querySelector(sel);
    },
    querySelectorAll(sel) { return htmlEl.querySelectorAll(sel); },
    addEventListener(type, fn) {
      if (!docListeners.has(type)) docListeners.set(type, []);
      docListeners.get(type).push(fn);
    },
    removeEventListener(type, fn) {
      if (!docListeners.has(type)) return;
      docListeners.set(type, docListeners.get(type).filter((h) => h !== fn));
    },
    dispatchEvent(evt) {
      for (const fn of docListeners.get(evt.type) || []) fn(evt);
    },
  };
  const win = {
    addEventListener(type, fn) {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
  };

  return { doc, win, body, makeEl, docListeners, confirmImpl, promptImpl };
}

function loadProductInBrowserDom({ fetchImpl, confirmImpl, promptImpl, sessionStorageImpl, locationImpl } = {}) {
  const dom = createFakeDom({ confirmImpl, promptImpl });
  const ctx = {
    document: dom.doc,
    window: dom.win,
    globalThis: null,
    localStorage: { getItem() { return null; }, setItem() {} },
    sessionStorage: sessionStorageImpl || { getItem() { return null; }, setItem() {}, removeItem() {} },
    URL,
    URLSearchParams,
    FormData: class extends Map { constructor() { super(); } },
    fetch: fetchImpl || (async () => ({ ok: true })),
    location: locationImpl || { assign() {} },
    setTimeout,
    clearTimeout,
    requestAnimationFrame: (cb) => cb(),
    confirm: confirmImpl || (() => { throw new Error('native confirm() must NOT be called'); }),
    prompt: promptImpl || (() => { throw new Error('native prompt() must NOT be called'); }),
  };
  ctx.globalThis = ctx;
  ctx.window.document = dom.doc;
  vm.runInNewContext(productScript, ctx);
  return { dom, ctx, ui: ctx.VietLexUI };
}

test('VietLexUI exposes toast, confirm, and prompt in browser DOM', () => {
  const { ui } = loadProductInBrowserDom();
  assert.ok(ui && typeof ui === 'object', 'VietLexUI should be exported');
  assert.equal(typeof ui.toast, 'function');
  assert.equal(typeof ui.confirm, 'function');
  assert.equal(typeof ui.prompt, 'function');
});

test('VietLexUI.toast renders typed toast cards inside #vl-toast-stack', () => {
  const { dom, ui } = loadProductInBrowserDom();
  ui.toast('Đã lưu thay đổi.', { type: 'success' });
  ui.toast('Không thể kết nối tới máy chủ.', { type: 'error' });

  const stack = dom.doc.getElementById('vl-toast-stack');
  assert.ok(stack, '#vl-toast-stack should exist in document.body');
  const toasts = stack.querySelectorAll('.vl-toast');
  assert.equal(toasts.length, 2);
  assert.ok(toasts[0].classList.contains('vl-toast--success'));
  assert.ok(toasts[1].classList.contains('vl-toast--error'));
  assert.match(toasts[0].textContent, /Đã lưu thay đổi/);
});

test('VietLexUI.confirm opens custom dialog and resolves without native confirm()', async () => {
  const { dom, ui } = loadProductInBrowserDom();
  const pending = ui.confirm({
    title: 'Xóa hồ sơ',
    message: 'Xóa vĩnh viễn hồ sơ nghiên cứu này?',
    tone: 'danger',
    confirmText: 'Xác nhận xóa',
  });

  const dialog = dom.body.querySelector('.vl-dialog');
  assert.ok(dialog, 'custom .vl-dialog must render');
  assert.equal(dialog.getAttribute('role'), 'alertdialog');
  assert.match(dialog.textContent, /Xóa vĩnh viễn hồ sơ nghiên cứu/);

  const confirmBtn = dialog.querySelector('[data-vl-confirm]');
  assert.ok(confirmBtn);
  confirmBtn.click();
  const result = await pending;
  assert.equal(result, true);
  assert.equal(dom.body.querySelector('.vl-dialog'), null, 'dialog should close after decision');

  const cancelled = ui.confirm('Thao tác này không thể hoàn tác.');
  const dialog2 = dom.body.querySelector('.vl-dialog');
  assert.ok(dialog2);
  dialog2.querySelector('[data-vl-cancel]').click();
  assert.equal(await cancelled, false);
});

test('VietLexUI.prompt opens custom input dialog and returns trimmed string or null', async () => {
  const { dom, ui } = loadProductInBrowserDom();
  const pending = ui.prompt({
    title: 'Đổi tên hội thoại',
    message: 'Nhập tên mới:',
    defaultValue: 'Tên cũ',
  });

  const dialog = dom.body.querySelector('.vl-dialog');
  assert.ok(dialog);
  const input = dialog.querySelector('input');
  assert.ok(input);
  assert.equal(input.value, 'Tên cũ');
  input.value = '  Hồ sơ lao động 2026  ';
  dialog.querySelector('form').dispatchEvent({ type: 'submit', preventDefault() {} });
  assert.equal(await pending, 'Hồ sơ lao động 2026');
});

test('data-product-form with data-confirm uses VietLexUI.confirm and fires success toast', async () => {
  let fetchCalls = 0;
  const { dom, ctx } = loadProductInBrowserDom({
    fetchImpl: async () => {
      fetchCalls++;
      return { ok: true, redirected: false };
    },
  });

  const form = dom.makeEl('form');
  form.method = 'post';
  form.action = 'http://localhost/admin/users/1/status';
  form.dataset.productForm = '';
  form.dataset.confirm = 'Xác nhận thay đổi quyền truy cập của tài khoản này?';
  const btn = dom.makeEl('button');
  form.append(btn);
  dom.body.append(form);

  const submitPromise = dom.docListeners.get('submit')[0]({
    target: form,
    preventDefault() {},
  });

  const dialog = dom.body.querySelector('.vl-dialog');
  assert.ok(dialog, 'admin data-confirm must open custom .vl-dialog instead of native confirm()');
  assert.ok(dialog.classList.contains('vl-dialog--danger'), 'access control confirmation must use danger tone');
  dialog.querySelector('[data-vl-confirm]').click();
  await submitPromise;

  assert.equal(fetchCalls, 1);
  const stack = dom.doc.getElementById('vl-toast-stack');
  assert.ok(stack && stack.querySelectorAll('.vl-toast--success').length >= 1);
  assert.ok(ctx);
});

test('data-product-form 303 redirect queues flash toast in sessionStorage and flushes on next load', async () => {
  const storage = new Map();
  const sessionStorageImpl = {
    getItem(k) { return storage.has(k) ? storage.get(k) : null; },
    setItem(k, v) { storage.set(k, String(v)); },
    removeItem(k) { storage.delete(k); },
  };
  const navigated = [];
  const { dom } = loadProductInBrowserDom({
    sessionStorageImpl,
    locationImpl: { assign(u) { navigated.push(u); } },
    fetchImpl: async () => ({ ok: true, redirected: true, url: 'http://localhost/admin/users' }),
  });

  const form = dom.makeEl('form');
  form.method = 'post';
  form.action = 'http://localhost/admin/users/u1/revoke-sessions';
  form.dataset.productForm = '';
  form.dataset.confirm = 'Xác nhận thay đổi quyền truy cập của tài khoản này?';
  form.append(dom.makeEl('button'));
  dom.body.append(form);

  const submitPromise = dom.docListeners.get('submit')[0]({
    target: form,
    preventDefault() {},
  });
  const dialog = dom.body.querySelector('.vl-dialog');
  assert.ok(dialog && dialog.classList.contains('vl-dialog--danger'));
  dialog.querySelector('[data-vl-confirm]').click();
  await submitPromise;

  assert.deepEqual(navigated, ['http://localhost/admin/users']);
  assert.ok(storage.has('vl_flash_toast'), 'redirect submit must queue vl_flash_toast');
  const rawQueued = JSON.parse(storage.get('vl_flash_toast'));
  assert.match(rawQueued.message, /thu hồi toàn bộ phiên/i);

  // Next page load consumes vl_flash_toast and renders a .vl-toast card inside #vl-toast-stack.
  const nextPage = loadProductInBrowserDom({ sessionStorageImpl });
  assert.equal(storage.has('vl_flash_toast'), false, 'vl_flash_toast must be cleared after flush');
  const stack = nextPage.dom.doc.getElementById('vl-toast-stack');
  assert.ok(stack, '#vl-toast-stack must be created on flush');
  const cards = stack.querySelectorAll('.vl-toast--success');
  assert.equal(cards.length, 1);
  assert.match(cards[0].textContent, /thu hồi toàn bộ phiên/i);
});

test('data-product-form redirect survives broken sessionStorage without throwing', async () => {
  const navigated = [];
  const brokenSessionStorage = {
    getItem() { throw new Error('blocked'); },
    setItem() { throw new Error('blocked'); },
    removeItem() { throw new Error('blocked'); },
  };
  const { dom } = loadProductInBrowserDom({
    sessionStorageImpl: brokenSessionStorage,
    locationImpl: { assign(u) { navigated.push(u); } },
    fetchImpl: async () => ({ ok: true, redirected: true, url: 'http://localhost/settings' }),
  });

  const form = dom.makeEl('form');
  form.method = 'post';
  form.action = 'http://localhost/account/sessions/revoke-others';
  form.dataset.productForm = '';
  form.append(dom.makeEl('button'));
  dom.body.append(form);

  await dom.docListeners.get('submit')[0]({
    target: form,
    preventDefault() {},
  });
  assert.deepEqual(navigated, ['http://localhost/settings']);
});

test('VietLexUI.toast renders countdown .vl-toast-progress bar and .vl-toast--long without inline styles', () => {
  const { dom, ui } = loadProductInBrowserDom();
  const shortCard = ui.toast('Ngắn gọn', { type: 'info', duration: 3000 });
  const longCard = ui.toast('Thông báo dài hơn mặc định', { type: 'success', duration: 7000 });
  assert.ok(shortCard.querySelector('.vl-toast-progress'), 'toast must include .vl-toast-progress countdown bar');
  assert.equal(shortCard.classList.contains('vl-toast--long'), false);
  assert.equal(shortCard.getAttribute('style'), null);
  assert.ok(longCard.querySelector('.vl-toast-progress'));
  assert.equal(longCard.classList.contains('vl-toast--long'), true);
  assert.equal(longCard.getAttribute('style'), null);
  assert.ok(dom.doc.getElementById('vl-toast-stack'));
});

test('VietLexUI.confirm includes close button and .vl-dialog-footer strip', async () => {
  const { dom, ui } = loadProductInBrowserDom();
  const pending = ui.confirm('Xác nhận xóa mục này?', { danger: true });
  const backdrop = dom.doc.querySelector('.vl-dialog-backdrop');
  assert.ok(backdrop, 'dialog backdrop should be mounted');
  assert.ok(backdrop.querySelector('.vl-dialog-footer'), 'dialog should render .vl-dialog-footer action strip');
  const closeBtn = backdrop.querySelector('.vl-dialog-close');
  assert.ok(closeBtn, 'dialog should render .vl-dialog-close header button');
  closeBtn.click();
  const result = await pending;
  assert.equal(result, false);
});

function createSidebarAndViewHarness({ initialHash = '#overview', throwStorage = false } = {}) {
  const storage = new Map();
  const winListeners = {};
  function makeNode(tag, attrs = {}) {
    const classes = new Set();
    const listeners = {};
    const children = [];
    const styleVars = {};
    const node = {
      tagName: tag.toUpperCase(),
      hidden: false,
      id: attrs.id || '',
      href: (attrs.attributes && attrs.attributes.href) || '',
      dataset: { ...(attrs.dataset || {}) },
      attributes: { ...(attrs.attributes || {}) },
      style: {
        setProperty(k, v) { styleVars[k] = String(v); },
        getPropertyValue(k) { return styleVars[k] || ''; },
      },
      classList: {
        add(...xs) { xs.forEach((x) => classes.add(x)); },
        remove(...xs) { xs.forEach((x) => classes.delete(x)); },
        toggle(x, force) {
          if (force === true) { classes.add(x); return true; }
          if (force === false) { classes.delete(x); return false; }
          if (classes.has(x)) { classes.delete(x); return false; }
          classes.add(x); return true;
        },
        contains(x) { return classes.has(x); },
      },
      children,
      append(...xs) { children.push(...xs); },
      setAttribute(k, v) { node.attributes[k] = String(v); },
      removeAttribute(k) { delete node.attributes[k]; },
      getAttribute(k) { return Object.prototype.hasOwnProperty.call(node.attributes, k) ? node.attributes[k] : null; },
      addEventListener(type, fn) { (listeners[type] ||= []).push(fn); },
      dispatchEvent(ev) {
        for (const fn of listeners[ev.type] || []) fn({ preventDefault() {}, ...ev, currentTarget: node });
      },
      getBoundingClientRect() { return { left: 0, right: 300, width: parseInt(styleVars['--chat-sidebar-w'] || '300', 10) }; },
      querySelector() { return null; },
      querySelectorAll() { return []; },
      closest() { return null; },
    };
    return node;
  }

  const workspace = makeNode('main');
  const panelSources = makeNode('section', { id: 'sources', dataset: { workspacePanel: 'sources' } });
  const panelAnalysis = makeNode('section', { id: 'analysis', dataset: { workspacePanel: 'analysis' } });
  const panelReports = makeNode('section', { id: 'reports', dataset: { workspacePanel: 'reports' } });
  const panelActivity = makeNode('section', { id: 'activity', dataset: { workspacePanel: 'activity' } });
  const tabSources = makeNode('a', { dataset: { workspaceView: 'sources' }, attributes: { href: '#sources' } });
  const tabAnalysis = makeNode('a', { dataset: { workspaceView: 'analysis' }, attributes: { href: '#analysis' } });
  const tabReports = makeNode('a', { dataset: { workspaceView: 'reports' }, attributes: { href: '#reports' } });
  const tabActivity = makeNode('a', { dataset: { workspaceView: 'activity' }, attributes: { href: '#activity' } });
  const toolPicker = makeNode('select', { dataset: { toolPicker: '' } });
  toolPicker.value = 'selected';

  const resizer = makeNode('div', { dataset: { sidebarResizer: 'chat' }, attributes: { 'aria-valuenow': '300' } });
  const toggleBtn = makeNode('button', { dataset: { sidebarToggle: 'chat' } });
  const reopenBtn = makeNode('button', { dataset: { sidebarReopen: 'chat' } });
  reopenBtn.hidden = true;

  const bySelector = {
    '.workspace': workspace,
    '[data-sidebar-resizer="chat"]': resizer,
    '[data-sidebar-toggle="chat"]': toggleBtn,
    '[data-sidebar-reopen="chat"]': reopenBtn,
    '[data-tool-picker]': toolPicker,
  };
  const allBySelector = {
    '[data-workspace-panel]': [panelSources, panelAnalysis, panelReports, panelActivity],
    '[data-workspace-view]': [tabSources, tabAnalysis, tabReports, tabActivity],
    '[data-product-form]': [],
    '.admin-table': [],
    'form[data-unsaved-form]': [],
  };

  const doc = {
    documentElement: makeNode('html'),
    body: makeNode('body'),
    querySelector(sel) { return bySelector[sel] || null; },
    querySelectorAll(sel) { return allBySelector[sel] || []; },
    getElementById(id) {
      return [panelSources, panelAnalysis, panelReports, panelActivity].find((n) => n.id === id) || null;
    },
    createElement(tag) { return makeNode(tag); },
    addEventListener(type, fn) { (winListeners['doc:' + type] ||= []).push(fn); },
  };
  const ctx = {
    document: doc,
    window: {
      location: { hash: initialHash },
      addEventListener(type, fn) { (winListeners[type] ||= []).push(fn); },
      dispatchEvent(ev) {
        for (const fn of winListeners[ev.type] || []) fn(ev);
      },
    },
    location: { hash: initialHash, assign() {} },
    localStorage: throwStorage
      ? {
          getItem() { throw new Error('blocked'); },
          setItem() { throw new Error('blocked'); },
          removeItem() { throw new Error('blocked'); },
        }
      : {
          getItem(k) { return storage.has(k) ? storage.get(k) : null; },
          setItem(k, v) { storage.set(k, String(v)); },
          removeItem(k) { storage.delete(k); },
        },
    sessionStorage: { getItem() { return null; }, setItem() {}, removeItem() {} },
    navigator: {},
    URL,
    URLSearchParams,
    FormData: class {},
    setTimeout,
    clearTimeout,
    CustomEvent: class { constructor(type, opts) { this.type = type; this.detail = opts && opts.detail; } },
  };
  ctx.location = ctx.window.location;
  vm.runInNewContext(productScript, ctx);
  return {
    ctx,
    ui: ctx.VietLexUI,
    workspace,
    resizer,
    toggleBtn,
    reopenBtn,
    toolPicker,
    panels: { panelSources, panelAnalysis, panelReports, panelActivity },
    storage,
    dispatchDoc(ev) {
      for (const fn of winListeners['doc:' + ev.type] || []) fn(ev);
    },
    dispatchWin(ev) {
      ctx.window.dispatchEvent(ev);
    },
  };
}

test('VietLexUI.initSidebarResize supports keyboard resize, dblclick reset, collapse toggle, and safe localStorage', () => {
  const h = createSidebarAndViewHarness();
  assert.equal(typeof h.ui.initSidebarResize, 'function');

  h.resizer.dispatchEvent({ type: 'keydown', key: 'ArrowRight' });
  assert.equal(h.workspace.style.getPropertyValue('--chat-sidebar-w'), '316px');
  assert.equal(h.storage.get('vl_sidebar_width_chat'), '316');

  h.resizer.dispatchEvent({ type: 'dblclick' });
  assert.equal(h.workspace.style.getPropertyValue('--chat-sidebar-w'), '300px');

  h.toggleBtn.dispatchEvent({ type: 'click' });
  assert.equal(h.workspace.classList.contains('is-sidebar-collapsed'), true);
  assert.equal(h.reopenBtn.hidden, false);
  h.reopenBtn.dispatchEvent({ type: 'click' });
  assert.equal(h.workspace.classList.contains('is-sidebar-collapsed'), false);
  assert.equal(h.reopenBtn.hidden, true);

  const safe = createSidebarAndViewHarness({ throwStorage: true });
  safe.resizer.dispatchEvent({ type: 'keydown', key: 'ArrowLeft' });
  assert.equal(safe.workspace.style.getPropertyValue('--chat-sidebar-w'), '284px');
});

test('showView maps legacy hashes (#overview, #compare, #verify, #obligations) to 3-step workspace panels', () => {
  const h = createSidebarAndViewHarness({ initialHash: '#overview' });
  assert.equal(h.panels.panelSources.hidden, false);
  assert.equal(h.panels.panelAnalysis.hidden, true);

  h.ctx.location.hash = '#compare';
  h.dispatchWin({ type: 'hashchange' });
  assert.equal(h.panels.panelAnalysis.hidden, false);
  assert.equal(h.panels.panelSources.hidden, true);
  assert.equal(h.toolPicker.value, 'compare');
});
