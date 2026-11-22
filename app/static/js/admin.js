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
          const answerPara = document.createElement('p');
          answerPara.className = 'eval-live-answer';
          answerPara.textContent = payload.answer || '';
          const metaPara = document.createElement('p');
          metaPara.className = 'muted';
          metaPara.textContent = 'Số đoạn luật tham khảo: ' + (payload.context_count ?? (payload.contexts || []).length) + ' · Mã tra cứu: ' + (payload.trace_id || '');
          resultBox.append(answerPara, metaPara);
        }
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
