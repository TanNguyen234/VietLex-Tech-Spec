// Trang tìm văn bản: sao chép trích dẫn và lưu tìm kiếm gần đây (chỉ trên máy người dùng).
// Tách ra file riêng vì CSP của VietLex chặn script inline (script-src 'self').
(function () {
  'use strict';

  var RECENT_KEY = 'vietlex.recentSearches';
  var RECENT_LIMIT = 8;

  function copyCitation(button) {
    var text = button.getAttribute('data-citation') || '';
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(
        function () { button.textContent = 'Đã sao chép'; },
        function () { button.textContent = 'Không sao chép được'; }
      );
    } else {
      button.textContent = 'Trình duyệt chặn sao chép';
    }
  }

  function loadRecent() {
    try {
      var value = JSON.parse(window.localStorage.getItem(RECENT_KEY) || '[]');
      return Array.isArray(value) ? value.filter(function (item) { return typeof item === 'string'; }) : [];
    } catch (error) {
      return [];
    }
  }

  function saveRecent(list) {
    try {
      window.localStorage.setItem(RECENT_KEY, JSON.stringify(list.slice(0, RECENT_LIMIT)));
    } catch (error) {
      // Trình duyệt chặn bộ nhớ cục bộ: bỏ qua, trang vẫn tìm kiếm bình thường.
    }
  }

  function renderRecent(box) {
    var list = loadRecent();
    box.textContent = '';
    if (!list.length) {
      box.hidden = true;
      return;
    }
    var label = document.createElement('span');
    label.textContent = 'Tìm gần đây: ';
    box.appendChild(label);
    list.forEach(function (query) {
      var link = document.createElement('a');
      link.href = '/search?q=' + encodeURIComponent(query);
      link.textContent = query;
      link.className = 'recent-search-link';
      box.appendChild(link);
    });
    box.hidden = false;
  }

  var activePinTrigger = null;

  function setDialogStatus(statusEl, message, kind) {
    if (!statusEl) return;
    statusEl.hidden = !message;
    statusEl.textContent = message || '';
    statusEl.classList.toggle('is-error', kind === 'error');
    statusEl.classList.toggle('is-ok', kind === 'ok');
  }

  function closePinDialog(dialog) {
    if (!dialog) return;
    if (typeof dialog.close === 'function' && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute('open');
    }
  }

  function openPinDialog(triggerBtn) {
    var dialog = document.getElementById('search-pin-dialog');
    var form = dialog ? dialog.querySelector('[data-search-pin-form]') : null;
    var select = dialog ? dialog.querySelector('[data-search-pin-workspace]') : null;
    var emptyNotice = dialog ? dialog.querySelector('[data-search-pin-empty]') : null;
    var summary = dialog ? dialog.querySelector('[data-search-pin-summary]') : null;
    var statusEl = dialog ? dialog.querySelector('[data-search-pin-status]') : null;
    if (!dialog || !form || !select) return;

    activePinTrigger = triggerBtn;
    form.querySelector('input[name="document_id"]').value = triggerBtn.getAttribute('data-document-id') || '';
    form.querySelector('input[name="section_id"]').value = triggerBtn.getAttribute('data-section-id') || '';
    var noteInput = form.querySelector('textarea[name="note"]');
    if (noteInput) noteInput.value = '';
    setDialogStatus(statusEl, '', '');

    var docNum = triggerBtn.getAttribute('data-document-number') || '';
    var docTitle = triggerBtn.getAttribute('data-document-title') || '';
    if (summary) {
      summary.textContent = docNum ? docNum + ' · ' + docTitle : docTitle;
    }

    select.textContent = '';
    var loadingOpt = document.createElement('option');
    loadingOpt.value = '';
    loadingOpt.textContent = 'Đang tải danh sách hồ sơ…';
    select.appendChild(loadingOpt);
    if (emptyNotice) emptyNotice.hidden = true;

    if (typeof dialog.showModal === 'function') {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.setAttribute('open', 'open');
    }

    fetch('/api/workspaces', { credentials: 'same-origin' })
      .then(function (resp) { return resp.json(); })
      .then(function (data) {
        var workspaces = Array.isArray(data && data.workspaces) ? data.workspaces : [];
        select.textContent = '';
        if (!workspaces.length) {
          var noneOpt = document.createElement('option');
          noneOpt.value = '';
          noneOpt.textContent = 'Chưa có hồ sơ nào';
          select.appendChild(noneOpt);
          if (emptyNotice) emptyNotice.hidden = false;
          return;
        }
        var preferredId = (document.body.dataset && document.body.dataset.workspaceId) || '';
        workspaces.forEach(function (ws) {
          var opt = document.createElement('option');
          opt.value = ws.workspace_id || '';
          opt.textContent = ws.title || ws.workspace_id || 'Hồ sơ không tên';
          if (preferredId && opt.value === preferredId) opt.selected = true;
          select.appendChild(opt);
        });
      })
      .catch(function () {
        select.textContent = '';
        var errOpt = document.createElement('option');
        errOpt.value = '';
        errOpt.textContent = 'Không tải được danh sách hồ sơ';
        select.appendChild(errOpt);
        setDialogStatus(statusEl, 'Không tải được danh sách hồ sơ của bạn.', 'error');
      });
  }

  document.addEventListener('click', function (event) {
    var target = event.target;
    var citationBtn = target && target.closest ? target.closest('button[data-citation]') : null;
    if (citationBtn) {
      copyCitation(citationBtn);
      return;
    }
    var pinBtn = target && target.closest ? target.closest('[data-action="pin-search-result"]') : null;
    if (pinBtn) {
      openPinDialog(pinBtn);
      return;
    }
    var closeBtn = target && target.closest ? target.closest('[data-close-search-pin]') : null;
    if (closeBtn) {
      closePinDialog(closeBtn.closest('#search-pin-dialog'));
    }
  });

  document.addEventListener('submit', function (event) {
    var pinForm = event.target && event.target.closest ? event.target.closest('[data-search-pin-form]') : null;
    if (!pinForm) return;
    event.preventDefault();
    var dialog = pinForm.closest('#search-pin-dialog');
    var statusEl = pinForm.querySelector('[data-search-pin-status]');
    var docId = (pinForm.querySelector('input[name="document_id"]')?.value || '').trim();
    var sectionId = (pinForm.querySelector('input[name="section_id"]')?.value || '').trim();
    var workspaceId = (pinForm.querySelector('[name="workspace_id"]')?.value || '').trim();
    var note = pinForm.querySelector('textarea[name="note"]')?.value || '';
    if (!docId || !workspaceId) {
      setDialogStatus(statusEl, 'Vui lòng chọn hồ sơ trước khi thêm văn bản.', 'error');
      return;
    }

    var submitBtn = pinForm.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;
    setDialogStatus(statusEl, 'Đang ghim văn bản vào hồ sơ…', '');

    var body = new FormData();
    body.set('csrf_token', (document.body.dataset && document.body.dataset.csrfToken) || '');
    body.set('workspace_id', workspaceId);
    body.set('section_id', sectionId);
    body.set('note', note);

    fetch('/documents/' + encodeURIComponent(docId) + '/pin', {
      method: 'POST',
      body: body,
      credentials: 'same-origin'
    })
      .then(function (resp) {
        return resp.text().then(function (raw) {
          var payload = {};
          try { payload = raw ? JSON.parse(raw) : {}; } catch (e) { payload = {}; }
          return { ok: resp.ok, status: resp.status, payload: payload };
        });
      })
      .then(function (res) {
        if (!res.ok) {
          throw new Error(res.payload.detail || ('http_' + res.status));
        }
        if (activePinTrigger) {
          activePinTrigger.textContent = '✓ Đã thêm vào hồ sơ';
          activePinTrigger.disabled = true;
        }
        closePinDialog(dialog);
        if (window.VietLexUI && window.VietLexUI.toast) {
          window.VietLexUI.toast('Đã thêm văn bản vào hồ sơ.');
        }
      })
      .catch(function (error) {
        var map = {
          duplicate_or_workspace_limit: 'Văn bản này đã được ghim trong hồ sơ hoặc hồ sơ đã đạt giới hạn 100 mục.',
          invalid_csrf: 'Phiên làm việc đã hết hạn; vui lòng tải lại trang.'
        };
        var msg = map[error.message] || 'Không thể thêm văn bản vào hồ sơ.';
        setDialogStatus(statusEl, msg, 'error');
        if (window.VietLexUI && window.VietLexUI.toast) {
          window.VietLexUI.toast(msg, { type: 'error' });
        }
      })
      .finally(function () {
        if (submitBtn) submitBtn.disabled = false;
      });
  });

  document.addEventListener('DOMContentLoaded', function () {
    var box = document.getElementById('recent-searches');
    var form = document.querySelector('form[action="/search"]');
    if (box) {
      renderRecent(box);
    }
    if (form) {
      form.addEventListener('submit', function () {
        var field = form.querySelector('input[name=q]');
        var query = field ? field.value.trim() : '';
        if (!query) {
          return;
        }
        var list = loadRecent().filter(function (item) { return item !== query; });
        list.unshift(query);
        saveRecent(list);
      });
    }
  });
})();
