(() => {
  document.querySelectorAll('.admin-bar[data-bar-height]').forEach((bar) => {
    const pct = Number(bar.dataset.barHeight);
    if (Number.isFinite(pct) && pct >= 0 && pct <= 100) {
      bar.style.height = `${pct}%`;
    }
  });
  const navigation = document.querySelector('.admin-mobile-nav');
  if (!navigation) return;
  const mobile = window.matchMedia('(max-width: 760px)');
  const updateNavigation = () => { navigation.open = !mobile.matches; };
  updateNavigation();
  mobile.addEventListener('change', updateNavigation);

  const toast = (msg, type = 'info') => {
    if (window.VietLexUI && typeof window.VietLexUI.toast === 'function') {
      window.VietLexUI.toast(msg, { type });
    }
  };

  document.addEventListener('click', async (event) => {
    const scoreBtn = event.target.closest && event.target.closest('[data-eval-score-trace]');
    if (!scoreBtn) return;
    const traceId = scoreBtn.dataset.evalScoreTrace;
    if (!traceId || scoreBtn.disabled) return;
    const row = scoreBtn.closest('[data-eval-row]');
    const csrfToken = scoreBtn.dataset.csrfToken || document.querySelector('[data-eval-live-run] [name="csrf_token"]')?.value || '';
    const originalText = scoreBtn.textContent;
    scoreBtn.disabled = true;
    scoreBtn.textContent = 'Đang chấm...';
    try {
      const form = new FormData();
      form.append('csrf_token', csrfToken);
      const res = await fetch('/admin/evaluations/score/' + encodeURIComponent(traceId), {
        method: 'POST',
        body: form,
        credentials: 'same-origin',
      });
      const payload = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(payload.detail || 'Chưa chấm được điểm cho lượt hỏi đáp này.');
      }
      const scores = payload.ragas_scores || {};
      if (row) {
        const fCell = row.querySelector('[data-cell-faithfulness]');
        const rCell = row.querySelector('[data-cell-relevance]');
        const sCell = row.querySelector('[data-cell-status]');
        if (fCell && typeof scores.faithfulness === 'number') fCell.textContent = scores.faithfulness.toFixed(4);
        if (rCell && typeof scores.answer_relevance === 'number') rCell.textContent = scores.answer_relevance.toFixed(4);
        if (sCell) sCell.textContent = 'Đã chấm · ' + (payload.judge_provider || 'AI');
      }
      toast('Đã chấm điểm tự động (' + (payload.judge_provider || 'AI') + ').', 'success');
    } catch (error) {
      toast(error?.message || 'Lỗi khi chấm điểm tự động.', 'error');
    } finally {
      scoreBtn.disabled = false;
      scoreBtn.textContent = originalText;
    }
  });

  const appendInlineFormatted = (parent, text) => {
    const tokenRe = /\*\*(.+?)\*\*|\*(.+?)\*/g;
    let cursor = 0;
    let match;
    while ((match = tokenRe.exec(text)) !== null) {
      if (match.index > cursor) {
        parent.append(document.createTextNode(text.slice(cursor, match.index)));
      }
      const el = document.createElement(match[1] !== undefined ? 'strong' : 'em');
      el.textContent = match[1] !== undefined ? match[1] : match[2];
      parent.append(el);
      cursor = tokenRe.lastIndex;
    }
    if (cursor < text.length) {
      parent.append(document.createTextNode(text.slice(cursor)));
    }
  };

  const renderSafeAnswer = (container, rawText) => {
    const text = String(rawText || '').trim();
    if (!text) return;
    let currentList = null;
    for (const rawLine of text.split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line) {
        currentList = null;
        continue;
      }
      const listMatch = line.match(/^(?:\*|-|\d+\.)\s+(.*)$/);
      if (listMatch) {
        if (!currentList) {
          currentList = document.createElement('ul');
          currentList.className = 'eval-live-list';
          container.append(currentList);
        }
        const li = document.createElement('li');
        appendInlineFormatted(li, listMatch[1]);
        currentList.append(li);
      } else {
        currentList = null;
        const p = document.createElement('p');
        appendInlineFormatted(p, line);
        container.append(p);
      }
    }
  };

  const prependLiveLogRow = (payload) => {
    const tbody = document.querySelector('.eval-live-table tbody');
    if (!tbody || !payload?.trace_id) return;
    const cnt = Number(payload.context_count ?? (payload.contexts || []).length);
    if (!Number.isFinite(cnt) || cnt <= 0) return;
    const existing = tbody.querySelector(`[data-eval-row="${CSS.escape(payload.trace_id)}"]`);
    if (existing) existing.remove();
    const tr = document.createElement('tr');
    tr.dataset.evalRow = payload.trace_id;
    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    const tsText = `${pad(now.getUTCDate())}/${pad(now.getUTCMonth() + 1)}/${now.getUTCFullYear()} ${pad(now.getUTCHours())}:${pad(now.getUTCMinutes())} UTC`;
    const tdTime = document.createElement('td');
    tdTime.textContent = tsText;
    const tdQuery = document.createElement('td');
    const qStrong = document.createElement('strong');
    const qRaw = String(payload.query || '');
    qStrong.textContent = qRaw.length > 110 ? `${qRaw.slice(0, 107)}...` : qRaw;
    const traceLink = document.createElement('a');
    traceLink.className = 'muted eval-trace-id';
    traceLink.href = '/admin/details/' + encodeURIComponent(payload.trace_id);
    traceLink.textContent = payload.trace_id;
    tdQuery.append(qStrong, traceLink);
    const tdSys = document.createElement('td');
    tdSys.textContent = `${payload.judge_provider || 'vertex_ai'} · ${payload.judge_model || 'gemini'}`;
    const ctxSmall = document.createElement('small');
    ctxSmall.className = 'muted eval-trace-id';
    ctxSmall.textContent = `${cnt} đoạn luật`;
    tdSys.append(ctxSmall);
    const scores = payload.ragas_scores || {};
    const tdF = document.createElement('td');
    tdF.dataset.cellFaithfulness = '';
    tdF.textContent = typeof scores.faithfulness === 'number' ? scores.faithfulness.toFixed(4) : 'Chưa chấm';
    const tdR = document.createElement('td');
    tdR.dataset.cellRelevance = '';
    tdR.textContent = typeof scores.answer_relevance === 'number' ? scores.answer_relevance.toFixed(4) : 'Chưa chấm';
    const tdS = document.createElement('td');
    tdS.dataset.cellStatus = '';
    tdS.textContent = payload.ragas_error ? 'Lỗi chấm điểm' : (typeof scores.faithfulness === 'number' ? 'Đã chấm' : 'Chưa bật chấm tự động');
    const tdAct = document.createElement('td');
    const scoreBtn = document.createElement('button');
    scoreBtn.className = 'button button-quiet';
    scoreBtn.type = 'button';
    scoreBtn.dataset.evalScoreTrace = payload.trace_id;
    scoreBtn.dataset.csrfToken = document.querySelector('[data-eval-live-run] [name="csrf_token"]')?.value || '';
    scoreBtn.textContent = 'Chấm điểm AI';
    tdAct.append(scoreBtn);
    tr.append(tdTime, tdQuery, tdSys, tdF, tdR, tdS, tdAct);
    tbody.prepend(tr);
  };

  const liveForm = document.querySelector('[data-eval-live-run]');
  if (liveForm) {
    liveForm.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (liveForm.dataset.busy === 'true') return;
      const submitBtn = liveForm.querySelector('button[type="submit"]');
      const statusEl = liveForm.querySelector('[data-eval-live-status]');
      const resultBox = document.querySelector('[data-eval-live-result]');
      liveForm.dataset.busy = 'true';
      if (submitBtn) submitBtn.disabled = true;
      if (statusEl) statusEl.textContent = 'Đang tìm luật, trả lời và chấm điểm chất lượng...';
      try {
        const res = await fetch(liveForm.getAttribute('action') || '/admin/evaluations/live-run', {
          method: 'POST',
          body: new FormData(liveForm),
          credentials: 'same-origin',
        });
        const payload = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(payload.detail || 'Không thể chạy kiểm tra trực tiếp.');
        }
        if (resultBox) {
          resultBox.replaceChildren();
          resultBox.hidden = false;
          const heading = document.createElement('h3');
          heading.textContent = 'Kết quả kiểm tra trực tiếp · ' + (payload.judge_provider || 'Hệ thống AI') + (payload.judge_model ? ' (' + payload.judge_model + ')' : '');
          const scoresList = document.createElement('div');
          scoresList.className = 'eval-live-scores';
          const metricLabels = {
            faithfulness: 'Bám sát nguồn luật',
            answer_relevance: 'Đúng trọng tâm',
            answer_accuracy: 'Độ chính xác mẫu',
            context_precision: 'Tập trung nguồn luật',
            context_recall: 'Đầy đủ nguồn luật',
          };
          Object.entries(payload.ragas_scores || {}).forEach(([k, v]) => {
            const badge = document.createElement('span');
            badge.className = 'eval-score-chip';
            badge.textContent = (metricLabels[k] || k) + ': ' + (typeof v === 'number' ? v.toFixed(4) : String(v));
            scoresList.append(badge);
          });
          if (payload.ragas_error) {
            const errNote = document.createElement('p');
            errNote.className = 'legal-warning';
            errNote.textContent = 'Không thể chấm điểm tự động: ' + payload.ragas_error;
            resultBox.append(heading, errNote);
          } else {
            resultBox.append(heading, scoresList);
          }
          const answerBox = document.createElement('div');
          answerBox.className = 'eval-live-answer';
          renderSafeAnswer(answerBox, payload.answer || '');
          const metaPara = document.createElement('p');
          metaPara.className = 'muted';
          const ctxCount = payload.context_count ?? (payload.contexts || []).length;
          metaPara.append(document.createTextNode('Số đoạn luật tham khảo: ' + ctxCount + ' · Mã tra cứu: '));
          if (payload.trace_id) {
            const detailLink = document.createElement('a');
            detailLink.href = '/admin/details/' + encodeURIComponent(payload.trace_id);
            detailLink.textContent = payload.trace_id;
            metaPara.append(detailLink);
          }
          resultBox.append(answerBox, metaPara);
        }
        prependLiveLogRow(payload);
        if (statusEl) statusEl.textContent = 'Hoàn thành kiểm tra trực tiếp.';
        toast('Đã chạy xong kiểm tra trực tiếp.', 'success');
      } catch (error) {
        if (statusEl) statusEl.textContent = error?.message || 'Lỗi kiểm tra trực tiếp.';
        toast(error?.message || 'Không thể chạy kiểm tra trực tiếp.', 'error');
      } finally {
        delete liveForm.dataset.busy;
        if (submitBtn) submitBtn.disabled = false;
      }
    });
  }
})();
