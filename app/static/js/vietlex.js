(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const csrf = () => $('#chat-form input[name="csrf_token"]')?.value || '';
  const initialWelcomeHtml = $('#welcome-container')?.outerHTML || '';
  const toast = (message, options) => {
    if (globalThis.VietLexUI?.toast) {
      globalThis.VietLexUI.toast(message, options);
      return;
    }
    const node=$('#toast'); if(!node)return; node.textContent=message; node.hidden=false; clearTimeout(node._timer); node._timer=setTimeout(()=>node.hidden=true,2200);
  };

  function appendSafeFormattedText(text, parent) {
    const normalized = String(text || '').replace(/\\([*`_#-])/g, '$1');
    const pattern = /(\*\*[^*\n]+\*\*|`[^`\n]+`|\*[^*\n]+\*)/g;
    let last = 0;
    for (const match of normalized.matchAll(pattern)) {
      const plain = normalized.slice(last, match.index).replace(/\*\*/g, '');
      if (plain) parent.append(document.createTextNode(plain));
      const token = match[0];
      const tag = token.startsWith('**') ? 'strong' : token.startsWith('`') ? 'code' : 'em';
      const node = document.createElement(tag);
      node.textContent = token.startsWith('**') ? token.slice(2, -2) : token.slice(1, -1);
      parent.append(node);
      last = match.index + token.length;
    }
    const tail = normalized.slice(last).replace(/\*\*/g, '');
    if (tail) parent.append(document.createTextNode(tail));
  }

  function renderInlineMarkdown(text, parent) {
    const linkPattern = /\[([^\]\n]+)\]\((https?:\/\/[^\s)]+|\/(?![\/\\])[^\s)]+)\)/g;
    let last = 0;
    for (const match of String(text || '').matchAll(linkPattern)) {
      appendSafeFormattedText(text.slice(last, match.index), parent);
      const anchor = document.createElement('a');
      anchor.href = match[2];
      if (match[2].startsWith('http')) {
        anchor.target = '_blank';
        anchor.rel = 'noopener noreferrer';
      }
      appendSafeFormattedText(match[1], anchor);
      parent.append(anchor);
      last = match.index + match[0].length;
    }
    appendSafeFormattedText(String(text || '').slice(last), parent);
  }

  function renderMarkdownTarget(target) {
    const source=target.previousElementSibling?.textContent||''; target.replaceChildren();
    const lines=source.replace(/\r/g,'').split('\n'); let index=0;
    while(index<lines.length){
      const line=lines[index].trim(); if(!line){index++;continue;}
      if(/^---+$/.test(line)){target.append(document.createElement('hr'));index++;continue;}
      if(/^>\s?/.test(line)){const quote=document.createElement('blockquote');const parts=[];while(index<lines.length&&/^\s*>\s?/.test(lines[index])){parts.push(lines[index].replace(/^\s*>\s?/,'').trim());index++;}const p=document.createElement('p');renderInlineMarkdown(parts.join(' '),p);quote.append(p);target.append(quote);continue;}
      const heading=line.match(/^(#{1,3})\s+(.+)$/);
      if(heading){const node=document.createElement(`h${heading[1].length}`);renderInlineMarkdown(heading[2],node);target.append(node);index++;continue;}
      if(/^[-*]\s+/.test(line)){const list=document.createElement('ul');while(index<lines.length&&/^\s*[-*]\s+/.test(lines[index])){const li=document.createElement('li');renderInlineMarkdown(lines[index].replace(/^\s*[-*]\s+/,''),li);list.append(li);index++;}target.append(list);continue;}
      if(/^\d+\.\s+/.test(line)){const list=document.createElement('ol');list.className='ordered-list';while(index<lines.length&&/^\s*\d+\.\s+/.test(lines[index])){const li=document.createElement('li');renderInlineMarkdown(lines[index].replace(/^\s*\d+\.\s+/,''),li);list.append(li);index++;}target.append(list);continue;}
      const parts=[];while(index<lines.length&&lines[index].trim()&&!/^(#{1,3})\s+|^\s*[-*]\s+|^\s*\d+\.\s+|^\s*>\s?|^---+$/.test(lines[index])){parts.push(lines[index].trim());index++;}
      const paragraph=document.createElement('p');renderInlineMarkdown(parts.join(' '),paragraph);target.append(paragraph);
    }
    target.dataset.rendered='true';
  }

  function renderMarkdown(root=document){$$('[data-markdown]:not([data-rendered])',root).forEach(renderMarkdownTarget);}

  async function streamAnswer(target,isCurrent=()=>true){
    if(!isCurrent())return;
    if(target)renderMarkdownTarget(target);
  }

  async function loadSessions(search=''){const list=$('#sidebar-sessions-list');if(!list)return;try{const response=await fetch(`/sessions?search=${encodeURIComponent(search)}`,{credentials:'same-origin'});list.innerHTML=await response.text();}catch{list.textContent='Không thể tải lịch sử.';}}

  async function installPartial(html,mode='append',stream=false,isCurrent=()=>true){
    if(!isCurrent())return;
    const history=$('#chat-history');const wrapper=document.createElement('div');wrapper.innerHTML=html;const sessionInput=wrapper.querySelector('#session-id-input');
    if(sessionInput){$('#session-id-input').value=sessionInput.value;sessionInput.remove();}
    const nodes=[...wrapper.childNodes];if(mode==='replace')history.replaceChildren(...nodes);else history.append(...nodes);
    if(stream){const target=[...nodes].reverse().map(node=>node.querySelector?.('[data-markdown]')).find(Boolean);await streamAnswer(target,isCurrent);}else renderMarkdown(history);
    if(!isCurrent())return;
    history.scrollTop=history.scrollHeight;
  }

  let chatNavigationRevision = 0;
  let chatNavigationPending = false;
  async function navigateChat(url,options={credentials:'same-origin'}){
    const revision=++chatNavigationRevision;
    chatNavigationPending=true;
    const isCurrent=()=>revision===chatNavigationRevision;
    try{
      const response=await fetch(url,options);
      const html=await response.text();
      if(!isCurrent())return;
      if(!response.ok)throw new Error('session_unavailable');
      await installPartial(html,'replace',false,isCurrent);
    }catch{if(isCurrent())toast('Không thể mở hội thoại. Vui lòng thử lại.');}
    finally{if(isCurrent())chatNavigationPending=false;}
  }

  function startProgress(requestId){
    const label=$('#pipeline-progress');const elapsed=$('#pipeline-elapsed');let stopped=false;
    const progressTransport=document.body.dataset.progressTransport||'sse';
    if(progressTransport==='polling'){
      const poll=async()=>{if(stopped)return;try{const response=await fetch(`/api/progress/${encodeURIComponent(requestId)}`,{credentials:'same-origin'});if(response.ok){const data=await response.json();label.textContent=data.label;elapsed.textContent=`${Number(data.elapsed_seconds||0).toFixed(1)}s`;if(data.complete){stopped=true;return;}}}catch{}if(!stopped)setTimeout(poll,1000);};poll();
      return()=>{stopped=true;};
    }
    const source=new EventSource(`/api/progress/${encodeURIComponent(requestId)}/stream`);
    source.onmessage=event=>{if(stopped)return;try{const data=JSON.parse(event.data);label.textContent=data.label||label.textContent;elapsed.textContent=`${Number(data.elapsed_seconds||0).toFixed(1)}s`;if(data.complete){stopped=true;source.close();}}catch{}};
    source.addEventListener('timeout',()=>{stopped=true;source.close();});
    source.onerror=()=>{source.close();};
    return()=>{stopped=true;source.close();};
  }

  async function submitChat(form){
    const loading=$('#chat-loading');const status=$('#chat-status');const submit=form.querySelector('[type="submit"]');const stopBtn=$('#chat-stop');if(submit.disabled||chatNavigationPending)return;
    const llmPicker=$('#chat-form [data-llm-target]');if(llmPicker){const [prov,mod]=String(llmPicker.value||'auto|').split('|');const pIn=$('#chat-form input[name="llm_provider"]');const mIn=$('#chat-form input[name="llm_model"]');if(pIn)pIn.value=prov||'auto';if(mIn)mIn.value=mod||'';}
    const revision=chatNavigationRevision;const isCurrent=()=>revision===chatNavigationRevision;const submittedMessage=form.querySelector('[name="message"]').value;const data=new FormData(form);const requestId=crypto.randomUUID?.()||`${Date.now()}-${Math.random()}`;data.set('request_id',requestId);
    const endpoint=form.dataset?.streamUrl||'/chat';
    const controller=typeof AbortController==='function'?new AbortController():null;
    activeChatController=controller;
    let completed=false;let aborted=false;const previewNodes=[];
    const clearPreviews=()=>{while(previewNodes.length){const n=previewNodes.pop();n?.remove?.();}};
    loading.hidden=false;submit.disabled=true;if(stopBtn)stopBtn.hidden=false;status.textContent='Đang xử lý câu hỏi';$('#pipeline-progress').textContent='Đang tiếp nhận câu hỏi';$('#pipeline-elapsed').textContent='0.0s';$('#welcome-container')?.remove();
    const stopProgress=endpoint==='/chat'?startProgress(requestId):()=>{};
    const startedAt=Date.now();
    const timer=endpoint!=='/chat'?setInterval(()=>{const el=$('#pipeline-elapsed');if(el)el.textContent=`${((Date.now()-startedAt)/1000).toFixed(1)}s`;},200):null;
    try{
      const reqOpts={method:'POST',body:data,credentials:'same-origin',...(controller?{signal:controller.signal}:{})};
      let response=await fetch(endpoint,reqOpts);
      if(endpoint!=='/chat'&&(response.status===404||response.status===405))response=await fetch('/chat',reqOpts);
      const isStream=response.ok&&response.body&&typeof response.body.getReader==='function'&&(endpoint==='/chat/stream'||String(response.headers?.get?.('content-type')||'').includes('application/x-ndjson'));
      if(isStream){
        const history=$('#chat-history');
        let userPreview=null,assistantPreview=null,sourceEl=null,markdownEl=null,accumulated='';
        const ensurePreview=()=>{
          if(assistantPreview||!isCurrent())return;
          userPreview=document.createElement('article');userPreview.className='message-row user streaming-preview';
          const uCard=document.createElement('div');uCard.className='message-card';uCard.textContent=submittedMessage;
          const uAv=document.createElement('div');uAv.className='avatar';uAv.setAttribute?.('aria-hidden','true');uAv.textContent='Bạn';
          userPreview.append?.(uCard,uAv);
          assistantPreview=document.createElement('article');assistantPreview.className='message-row assistant streaming-preview';
          const aAv=document.createElement('div');aAv.className='avatar';aAv.setAttribute?.('aria-hidden','true');aAv.textContent='VL';
          const aCard=document.createElement('div');aCard.className='message-card';
          sourceEl=document.createElement('div');sourceEl.className='answer-source sr-only';
          markdownEl=document.createElement('div');markdownEl.className='answer-text';markdownEl.dataset&&(markdownEl.dataset.markdown='');
          aCard.append?.(sourceEl,markdownEl);assistantPreview.append?.(aAv,aCard);
          history.append(userPreview,assistantPreview);
          previewNodes.push(userPreview,assistantPreview);
        };
        const reader=response.body.getReader();const decoder=new TextDecoder();let buffer='';
        let streamErrored=false,streamDone=false;
        const processLine=async rawLine=>{
          const trimmed=rawLine.trim();if(!trimmed||!isCurrent())return;
          let evt;try{evt=JSON.parse(trimmed);}catch{return;}
          if(evt.type==='stage'){if(evt.session_id){const sIn=$('#session-id-input');if(sIn)sIn.value=evt.session_id;}if(evt.label)$('#pipeline-progress').textContent=evt.label;}
          else if(evt.type==='delta'&&typeof evt.text==='string'){
            ensurePreview();accumulated+=evt.text;
            if(sourceEl)sourceEl.textContent=accumulated;
            if(markdownEl){delete markdownEl.dataset?.rendered;if(typeof renderMarkdownTarget==='function')renderMarkdownTarget(markdownEl);else markdownEl.textContent=accumulated;}
            history.scrollTop=history.scrollHeight;
          }else if(evt.type==='complete'&&typeof evt.html==='string'){
            clearPreviews();
            if(evt.session_id){$('#session-id-input').value=evt.session_id;}
            await installPartial(evt.html,'append',false,isCurrent);if(!isCurrent())return;
            completed=true;
            if(form.querySelector('[name="message"]').value===submittedMessage)form.querySelector('[name="message"]').value='';
            await loadSessions($('#session-search')?.value||'');
          }else if(evt.type==='error'){
            streamErrored=true;clearPreviews();
            appendChatErrorCard(evt.status||503,evt.message||'',null);
          }
        };
        while(true){
          const {value,done}=await reader.read();
          if(done)streamDone=true;
          buffer+=decoder.decode(value||new Uint8Array(),{stream:!done});
          const lines=buffer.split('\n');buffer=lines.pop()||'';
          for(const line of lines){await processLine(line);if(streamErrored)break;}
          if(done||streamErrored)break;
        }
        if(!streamErrored&&!completed&&buffer.trim())await processLine(buffer);
        if(streamErrored&&!streamDone){try{await reader.cancel?.();}catch{}}
        else if(!completed&&!streamErrored&&!aborted&&isCurrent()){clearPreviews();appendChatErrorCard(503,'Luồng trả lời đã đóng trước khi hoàn tất kiểm chứng.',null);}
      }else{
        const body=await response.text();if(!isCurrent())return;
        if(response.ok){
          await installPartial(body,'append',true,isCurrent);if(!isCurrent())return;
          completed=true;
          if(form.querySelector('[name="message"]').value===submittedMessage)form.querySelector('[name="message"]').value='';
          await loadSessions($('#session-search')?.value||'');
        }else{
          appendChatErrorCard(response.status,body,response.headers);
        }
      }
    }catch(error){
      if(error?.name==='AbortError'){aborted=true;clearPreviews();if(isCurrent())toast('Đã dừng tạo câu trả lời.');}
      else{clearPreviews();if(isCurrent())toast('Không thể kết nối tới VietLex.');}
    }
    finally{if(timer)clearInterval(timer);stopProgress();if(activeChatController===controller)activeChatController=null;loading.hidden=true;submit.disabled=false;if(stopBtn)stopBtn.hidden=true;if(isCurrent())status.textContent=completed?'Đã xử lý xong':aborted?'Đã dừng câu trả lời':'Chưa hoàn tất câu hỏi';}
  }
  var activeChatController=null;
  function stopActiveChat(){if(activeChatController){activeChatController.abort();activeChatController=null;}const stopBtn=$('#chat-stop');if(stopBtn)stopBtn.hidden=true;}
  function extractServerErrorMessage(rawText){
    const text=String(rawText||'').trim();if(!text)return '';
    try{const parsed=JSON.parse(text);const msg=parsed.message||parsed.detail;if(typeof msg==='string'&&msg.trim()&&!/^[a-z0-9_]+$/.test(msg.trim()))return msg.trim();}catch{}
    const ansMatch=text.match(/class="answer-source[^"]*"[^>]*>([\s\S]*?)<\/div>/i);
    if(ansMatch&&ansMatch[1].trim())return ansMatch[1].replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
    const stripped=text.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
    return stripped.length<=280?stripped:'';
  }
  function appendChatErrorCard(statusCode,rawBody,headers){
    const card=document.createElement('article');card.className='message-card error-message';
    if(statusCode===401){
      const serverMsg=extractServerErrorMessage(rawBody)||'Phiên dùng thử yêu cầu đăng nhập tài khoản đã xác minh.';
      card.textContent=`${serverMsg} `;
      if(typeof card.append==='function'){const link=document.createElement('a');link.href='/login';link.textContent='Đăng nhập ngay';card.append(link);}
      toast(serverMsg);
    }else if(statusCode===429){
      const seconds=Number(headers?.get?.('Retry-After'));
      const wait=Number.isFinite(seconds)&&seconds>0&&seconds<=86400
        ? `Thử lại sau khoảng ${seconds<60?`${Math.ceil(seconds)} giây`:`${Math.ceil(seconds/60)} phút`}.`
        : 'Vui lòng thử lại sau.';
      card.textContent=`Đã chạm giới hạn lượt dùng. ${wait} Câu hỏi vẫn được giữ.`;
      toast(card.textContent);
    }else{
      const serverMsg=extractServerErrorMessage(rawBody);
      card.textContent=serverMsg||'Yêu cầu chưa hoàn tất. Vui lòng thử lại sau.';
      toast(card.textContent);
    }
    $('#chat-history')?.append(card);
  }

  function openSource(button){const source=document.getElementById(button.dataset.sourceTarget);const drawer=$('#evidence-drawer');const content=$('#evidence-drawer-content');content.replaceChildren(source?.content?.cloneNode(true)||document.createTextNode('Không có nội dung nguồn.'));drawer.inert=false;drawer.classList.add('open');drawer.setAttribute('aria-hidden','false');$('#drawer-backdrop').hidden=false;drawer._returnFocus=button;drawer.querySelector('[data-action="close-drawer"]')?.focus();}
  function closeSource(){const drawer=$('#evidence-drawer');const returnFocus=drawer._returnFocus;const target=returnFocus?.isConnected?returnFocus:$('#chat-input');target?.focus();drawer.inert=true;drawer.classList.remove('open');drawer.setAttribute('aria-hidden','true');$('#drawer-backdrop').hidden=true;drawer._returnFocus=null;}
  const make=(tag,text,className)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=text;if(className)node.className=className;return node;};
  function metricCard(label,value,note){const card=make('div',undefined,'metric-card');card.append(make('strong',`${label}: ${value??'N/A'}`),make('small',note));return card;}
  function scoreText(value){return typeof value==='number'?value.toFixed(3):'Chưa có điểm';}

  function renderCodeEvaluation(panel,evaluation){
    panel.append(make('h3','Kiểm tra tự động của lượt trả lời','evaluation-title'));
    const table=make('table',undefined,'evaluation-table');const body=document.createElement('tbody');
    (evaluation.checks||[]).forEach(check=>{const row=document.createElement('tr');const badge=make('span',check.status==='pass'?'Đạt kiểm tra':'Không đạt',`check-badge ${check.status}`);const state=document.createElement('td');state.append(badge);row.append(make('th',check.label),state,make('td',String(check.value??'N/A')),make('td',check.meaning));body.append(row);});table.append(body);panel.append(table);
    if(evaluation.timings?.length){panel.append(make('h4','Thời gian quan sát'));const timing=make('table',undefined,'evaluation-table timing-table');const timingBody=document.createElement('tbody');evaluation.timings.forEach(item=>{const row=document.createElement('tr');row.append(make('th',item.label),make('td',`${Number(item.seconds).toFixed(4)}s`));timingBody.append(row);});timing.append(timingBody);panel.append(timing);}
    panel.append(make('p',evaluation.limitations?.[0]||'','muted'));
  }

  function renderRagas(panel,result){
    const ragas=result.ragas||{};panel.append(make('h3','Đánh giá chất lượng tham khảo bằng AI','evaluation-title'));
    if(ragas.status==='ok'){const grid=make('div',undefined,'metric-grid');grid.append(metricCard('Mức bám sát nguồn luật',scoreText(ragas.faithfulness),'Mức bám sát đoạn luật trích xuất (thang 0–1); không xác nhận hiệu lực hay kết luận pháp lý.'),metricCard('Mức đúng trọng tâm câu hỏi',scoreText(ragas.answer_relevance),'Mức giải quyết đúng câu hỏi (thang 0–1); không thay thế tư vấn pháp lý.'));panel.append(grid);}
    else{panel.append(make('p','Không có điểm Ragas','ragas-empty'));const reason=ragas.error?.message||({disabled:'Hệ thống chưa bật chế độ đánh giá tự động bằng AI.',quota_exceeded:'Đã hết lượt đánh giá bằng AI trong hôm nay.',skipped_no_context:'Chưa có đoạn nguồn pháp lý để đối chiếu.'}[ragas.status])||`Trạng thái: ${ragas.status||'unavailable'}`;panel.append(make('p',reason,'muted'));}
    const catalog=make('div',undefined,'metric-explainer');(result.ragas_metrics||[]).forEach(metric=>{const value=metric.applicable?scoreText(ragas[metric.key]):(metric.display_value||'N/A');const card=metricCard(metric.label,value,metric.meaning||'');if(!metric.applicable)card.append(make('small',metric.reason_not_applicable||''));card.append(make('small',`Lưu ý: ${metric.limitation||'Không có mô tả.'}`));catalog.append(card);});panel.append(catalog);
  }

  async function evaluateAnswer(button,runRagas=false){
    const panel=button.closest('.message-card').querySelector('.evaluation-panel');
    if(!runRagas&&!panel.hidden&&panel.dataset.loaded==='true'){panel.hidden=true;return;}
    panel.hidden=false;panel.textContent=runRagas?'Đang chấm điểm bằng AI…':'Đang kiểm tra lượt trả lời…';const data=new FormData();data.set('csrf_token',csrf());data.set('run_ragas',String(runRagas));
    try{const response=await fetch(`/api/evaluation/${encodeURIComponent(button.dataset.traceId)}`,{method:'POST',body:data,credentials:'same-origin'});const result=await response.json();if(!result.code_evaluation){panel.textContent=response.status===429?'Bạn thao tác quá nhanh. Vui lòng thử lại sau ít phút.':'Chưa thể kiểm tra câu trả lời lúc này.';return;}panel.replaceChildren();renderCodeEvaluation(panel,result.code_evaluation);if(runRagas)renderRagas(panel,result);else{const ragas=make('button','Nhờ AI đánh giá mức độ bám sát nguồn luật (tùy chọn)','button button-quiet');ragas.type='button';ragas.addEventListener('click',()=>evaluateAnswer(button,true));panel.append(ragas);}panel.dataset.loaded='true';}catch{panel.textContent='Không thể kết nối dịch vụ đánh giá.';}
  }

  function renderRetrievalTrace(panel,trace){
    const reqLabels={ok:'Hoàn tất',cache_hit:'Trả lời từ bộ nhớ tạm',no_evidence:'Chưa đủ nguồn trong kho',clarification:'Cần làm rõ thêm thông tin',unsupported_intent:'Ngoài phạm vi tra cứu',blocked_input:'Bị chặn ở bước kiểm tra đầu vào',blocked_output:'Bị chặn ở bước kiểm tra đầu ra',technical_error:'Sự cố kỹ thuật'};
    const stageLabels={pinecone_hits:'Kết quả tìm theo ngữ nghĩa',fts_hits:'Kết quả tìm theo từ khóa',merged_document_candidates:'Văn bản ứng viên sau gộp',resolved_document_candidates:'Văn bản tải được nội dung',structural_chunks_generated:'Đoạn trích tạo từ văn bản',locally_selected_chunks:'Đoạn giữ lại sau lọc cục bộ',reranker_input_chunks:'Đoạn đưa vào xếp hạng lại',reranker_output_chunks:'Đoạn sau xếp hạng lại',retrieval_selected_chunks:'Đoạn được chọn từ bộ truy xuất',final_evidence_chunks:'Đoạn bằng chứng cuối cùng',cache_response_contexts:'Đoạn nguồn lấy từ bộ nhớ tạm'};
    const timingLabels={t_guardrails_input:'Kiểm tra an toàn đầu vào',t_cache:'Tra cứu bộ nhớ tạm',t_rewrite:'Chuẩn hóa câu hỏi',t_retrieval:'Tìm kiếm văn bản luật',t_hybrid:'Tìm theo ngữ nghĩa',t_lexical:'Tìm theo từ khóa',t_candidate:'Gộp kết quả tìm kiếm',t_resolve_chunk:'Trích xuất điều khoản liên quan',t_evidence_fallback:'Tra cứu nguồn bổ sung',t_rerank:'Xếp hạng mức độ phù hợp',t_llm:'Tổng hợp câu trả lời',t_guardrails_output:'Kiểm tra an toàn đầu ra',t_total:'Tổng thời gian'};
    const guardModeLabel=v=>v==='enforce'?'Bắt buộc (enforce)':v==='shadow'?'Theo dõi (shadow)':v==='off'?'Tắt (off)':(v||'Chưa ghi nhận');
    const guardStatusLabel=v=>v==='passed'?'Đạt (passed)':v==='rejected'?'Từ chối (rejected)':v==='error'?'Lỗi (error)':v==='not_run'?'Chưa chạy (not_run)':(v||'Chưa ghi nhận');
    const boolLabel=v=>v===true?'Có':v===false?'Không':'Chưa ghi nhận';
    panel.replaceChildren();panel.hidden=false;panel.append(make('h3','Chi tiết quá trình tìm nguồn','evaluation-title'));
    if(trace.status!=='available')panel.append(make('p','Chi tiết quá trình tìm nguồn chưa được lưu cho lượt hỏi này; dưới đây là thông tin còn lại.','muted'));
    if(trace.query)panel.append(make('h4','Câu hỏi ban đầu'),make('p',trace.query));
    if(trace.rewritten_query)panel.append(make('h4','Câu hỏi sau khi chuẩn hóa từ khóa'),make('p',trace.rewritten_query));
    const overview=make('dl',undefined,'trace-overview');
    const guard=trace.guardrail_state||{};const safety=value=>value===true?'Đạt':value===false?'Không đạt':'Chưa đánh giá';
    [['Trạng thái',reqLabels[trace.request_status]||trace.request_status||'Không ghi nhận'],['Chế độ vận hành',trace.runtime_mode||'Không ghi nhận'],['Kho dữ liệu',trace.backend||'Không ghi nhận'],['Tập chỉ mục',trace.collection||'Không ghi nhận'],['Cách xếp hạng',trace.ranking||'Không ghi nhận'],['Hệ thống AI xử lý',`${trace.observed_provider||'Chưa ghi nhận'} / ${trace.observed_model||'Chưa ghi nhận'}`],['Bộ nhớ tạm',trace.cached?'Đã lưu sẵn':'Truy xuất mới'],['Số nguồn đã chọn',trace.final_evidence_count??'Không ghi nhận'],['Giới hạn độ dài trích dẫn',trace.context_budget_tokens?`${trace.context_budget_tokens} đơn vị xử lý`:'Không ghi nhận'],['Bộ lọc an toàn (chế độ / trạng thái)',`${guardModeLabel(guard.mode)} / ${guardStatusLabel(guard.status)}`],['Bộ lọc an toàn (yêu cầu / thực thi)',`${boolLabel(guard.requested)} / ${boolLabel(guard.executed)}`],['Kiểm tra đầu vào / đầu ra',`${safety(guard.input_safe)} / ${safety(guard.output_safe)}`],...Object.entries(guard.stages||{}).map(([stage,state])=>[`Bước lọc an toàn (${stage==='input'?'đầu vào':stage==='output'?'đầu ra':stage})`,`${guardStatusLabel(state.status)}: ${safety(state.safe)}${state.error?' ('+state.error.reason+')':''}`])].forEach(([label,value])=>{overview.append(make('dt',label),make('dd',String(value??'N/A')));});panel.append(overview);
    const counts=Object.entries(trace.candidate_counts||{});if(counts.length){panel.append(make('h4','Số văn bản lọc qua từng bước'));const table=make('table',undefined,'evaluation-table');const body=document.createElement('tbody');counts.forEach(([stage,count])=>{const row=document.createElement('tr');row.append(make('th',stageLabels[stage]||stage),make('td',String(count)));body.append(row);});table.append(body);panel.append(table);}
    const timings=Object.entries(trace.latency||{});if(timings.length){panel.append(make('h4','Thời gian xử lý từng bước'));const table=make('table',undefined,'evaluation-table');const body=document.createElement('tbody');timings.forEach(([stage,seconds])=>{const row=document.createElement('tr');row.append(make('th',timingLabels[stage]||stage),make('td',`${Number(seconds).toFixed(4)}s`));body.append(row);});table.append(body);panel.append(table);}
    if(trace.evidence?.length){panel.append(make('h4','Các đoạn luật được chọn để trả lời'));const list=make('ol');trace.evidence.forEach(item=>{const row=make('li');const button=make('button',item.citation||('Bằng chứng '+item.rank));button.type='button';button.dataset.action='open-source';button.dataset.sourceTarget='source-'+panel.closest('[data-trace-id]').dataset.traceId+'-'+item.rank;row.append(button);list.append(row);});panel.append(list);}
    if(trace.diagnostics){panel.append(make('h4','Thông tin chẩn đoán bổ sung'));Object.entries(trace.diagnostics).forEach(([key,value])=>panel.append(make('p',key+': '+String(value))));}
    panel.append(make('p','Chỉ hiển thị số liệu thực tế đã ghi nhận; không tự suy đoán.','muted'));
  }

  async function inspectRetrieval(button){
    const panel=button.closest('.message-card').querySelector('.retrieval-panel');
    if(!panel.hidden&&panel.dataset.loaded==='true'){panel.hidden=true;return;}
    panel.hidden=false;panel.textContent='Đang tải chi tiết quá trình tìm nguồn…';
    try{const response=await fetch(`/api/interactions/${encodeURIComponent(button.dataset.traceId)}/retrieval`,{credentials:'same-origin'});if(!response.ok){panel.textContent='Chưa thể mở chi tiết quá trình tìm nguồn.';return;}renderRetrievalTrace(panel,await response.json());panel.dataset.loaded='true';}catch{panel.textContent='Không thể kết nối mục xem cách tìm nguồn.';}
  }

  async function openPinEvidence(button){
    const dialog=$('#pin-evidence-dialog');const form=$('#pin-evidence-form');const select=form.querySelector('[name="workspace_id"]');const empty=$('#pin-evidence-empty');select.replaceChildren();form.querySelector('[name="trace_id"]').value=button.dataset.traceId;form.querySelector('[name="evidence_index"]').value=button.dataset.evidenceIndex;
    try{const response=await fetch('/api/workspaces',{credentials:'same-origin'});if(!response.ok)throw new Error('workspace_unavailable');const payload=await response.json();form.querySelector('[name="note"]').value='';(payload.workspaces||[]).forEach(item=>{const option=document.createElement('option');option.value=item.workspace_id;option.textContent=item.title;select.append(option);});empty.hidden=select.options.length>0;form.querySelector('[type="submit"]').disabled=select.options.length===0;dialog.showModal();}catch{toast('Không thể tải danh sách hồ sơ.');}
  }

  let readerFontStep = 0;
  let readerRawCopyText = '';
  let readerReturnFocus = null;
  function applyReaderFontStep() {
    const body = $('#message-reader-body');
    if (!body) return;
    body.classList.remove('is-lg', 'is-xl');
    if (readerFontStep === 1) body.classList.add('is-lg');
    if (readerFontStep >= 2) body.classList.add('is-xl');
  }
  function openMessageReader(card) {
    const modal = $('#message-reader-modal');
    const backdrop = $('#message-reader-backdrop');
    const body = $('#message-reader-body');
    const sourcesBox = $('#message-reader-sources');
    const eyebrow = $('#message-reader-eyebrow');
    const title = $('#message-reader-title');
    if (!card || !modal || !backdrop || !body) return;

    const row = card.closest('.message-row');
    const isAssistant = row?.classList.contains('assistant');
    if (eyebrow) eyebrow.textContent = isAssistant ? 'CÂU TRẢ LỜI PHÁP LÝ · CHẾ ĐỘ ĐỌC LỚN' : 'CÂU HỎI CỦA BẠN';
    if (title) title.textContent = isAssistant ? 'Nội dung tư vấn tham khảo VietLex' : 'Nội dung câu hỏi đã gửi';

    body.replaceChildren();
    const answerRendered = card.querySelector('.answer-text');
    const rawSource = card.querySelector('.answer-source');
    if (isAssistant && answerRendered) {
      const clone = answerRendered.cloneNode(true);
      clone.className = 'vl-reader-prose';
      body.append(clone);
      readerRawCopyText = rawSource?.textContent || answerRendered.textContent || '';
    } else {
      const p = document.createElement('p');
      p.className = 'vl-reader-user-text';
      p.textContent = card.textContent.trim();
      body.append(p);
      readerRawCopyText = p.textContent;
    }

    if (sourcesBox) {
      sourcesBox.replaceChildren();
      const sourceButtons = card.querySelectorAll('.sources .source-button');
      if (sourceButtons.length) {
        const heading = document.createElement('span');
        heading.className = 'vl-reader-sources-label';
        heading.textContent = `Nguồn đối chiếu (${sourceButtons.length}):`;
        const list = document.createElement('div');
        list.className = 'source-list';
        sourceButtons.forEach((btn) => {
          const clonedBtn = btn.cloneNode(true);
          list.append(clonedBtn);
        });
        sourcesBox.append(heading, list);
        sourcesBox.hidden = false;
      } else {
        sourcesBox.hidden = true;
      }
    }

    applyReaderFontStep();
    readerReturnFocus = document.activeElement;
    backdrop.hidden = false;
    modal.hidden = false;
    modal.setAttribute('aria-hidden', 'false');
    modal.querySelector('[data-action="close-message-reader"]')?.focus();
  }
  function closeMessageReader() {
    const modal = $('#message-reader-modal');
    const backdrop = $('#message-reader-backdrop');
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    modal.setAttribute('aria-hidden', 'true');
    if (backdrop) backdrop.hidden = true;
    if (readerReturnFocus?.isConnected && typeof readerReturnFocus.focus === 'function') {
      readerReturnFocus.focus();
    }
    readerReturnFocus = null;
  }

  document.addEventListener('change',event=>{const target=event.target;if(target?.matches?.('[data-llm-target]')){const [prov,mod]=String(target.value||'auto|').split('|');const pIn=$('#chat-form input[name="llm_provider"]');const mIn=$('#chat-form input[name="llm_model"]');if(pIn)pIn.value=prov||'auto';if(mIn)mIn.value=mod||'';}});
  document.addEventListener('submit',async event=>{const form=event.target;if(form.id==='pin-evidence-form'){event.preventDefault();const submit=form.querySelector('[type="submit"]');if(submit.disabled)return;submit.disabled=true;try{const workspaceId=form.querySelector('[name="workspace_id"]').value;const response=await fetch(`/workspaces/${encodeURIComponent(workspaceId)}/evidence`,{method:'POST',body:new FormData(form),credentials:'same-origin'});if(response.ok){$('#pin-evidence-dialog').close();toast('Đã lưu bằng chứng vào hồ sơ.',{type:'success'});}else toast(response.status===409?'Bằng chứng này đã có sẵn hoặc hồ sơ đã đủ số lượng tối đa.':'Không thể lưu bằng chứng vào hồ sơ.');}catch{toast('Không thể kết nối tới hồ sơ.');}finally{submit.disabled=false;}return;}if(form.id==='chat-form'){event.preventDefault();await submitChat(form);}if(form.matches('[data-feedback-form]')){event.preventDefault();const fbData=new FormData(form);if(!fbData.get('csrf_token'))fbData.set('csrf_token',csrf());const response=await fetch('/api/feedback',{method:'POST',body:fbData,credentials:'same-origin'});if(response.ok){const actions=form.closest('.message-actions');const state=make('span',form.querySelector('[name="rating"]').value==='up'?'✓ Hữu ích':'✓ Đã ghi nhận');actions.querySelectorAll('[data-feedback-form]').forEach(node=>node.remove());actions.append(state);toast('Đã ghi nhận phản hồi của bạn.',{type:'success'});}else toast('Không thể ghi nhận phản hồi.');}});
  document.addEventListener('click',async event=>{const target=event.target.closest('button,a');if(!target)return;if(target.dataset.prompt){$('#chat-input').value=target.dataset.prompt;$('#chat-form').requestSubmit();}const action=target.dataset.action;if(action==='stop-chat'){stopActiveChat();return;}if(action==='expand-message'){openMessageReader(target.closest('.message-card'));return;}if(action==='close-message-reader'){closeMessageReader();return;}if(action==='reader-font-up'){readerFontStep=Math.min(2,readerFontStep+1);applyReaderFontStep();return;}if(action==='reader-font-down'){readerFontStep=Math.max(0,readerFontStep-1);applyReaderFontStep();return;}if(action==='reader-copy'){await navigator.clipboard.writeText(readerRawCopyText||'');toast('Đã sao chép toàn bộ nội dung tin nhắn.',{type:'success'});return;}if(action==='toggle-tech-details'){const bar=target.closest('.message-meta')?.querySelector('.tech-details-bar');if(bar){bar.hidden=!bar.hidden;target.setAttribute('aria-expanded',String(!bar.hidden));}return;}if(action==='new-session'){stopActiveChat();const data=new FormData();data.set('csrf_token',csrf());await navigateChat('/sessions',{method:'POST',body:data,credentials:'same-origin'});loadSessions();}if(action==='select-session'){stopActiveChat();await navigateChat(`/sessions/${encodeURIComponent(target.dataset.sessionId)}`);}if(action==='delete-session'&&(globalThis.VietLexUI?.confirm?await globalThis.VietLexUI.confirm({title:'Xóa hội thoại',message:'Xóa hội thoại này? Nội dung đã lưu trong phiên sẽ bị xóa vĩnh viễn.',confirmText:'Xóa hội thoại',tone:'danger'}):confirm('Xóa hội thoại này?'))){const deletedId=target.dataset.sessionId;const delRes=await fetch(`/sessions/${deletedId}`,{method:'DELETE',headers:{'X-CSRF-Token':csrf()},credentials:'same-origin'});if(delRes.ok){const sIn=$('#session-id-input');if(sIn&&sIn.value===deletedId){sIn.value='';const h=$('#chat-history');if(h){if(initialWelcomeHtml){h.innerHTML=initialWelcomeHtml;}else{h.replaceChildren();}}if(typeof history!=='undefined'&&history.replaceState&&location?.search?.includes('session=')){history.replaceState(null,'','/');}}toast('Đã xóa hội thoại.',{type:'success'});loadSessions();}else{toast('Không thể xóa hội thoại. Vui lòng thử lại.',{type:'error'});}}if(action==='rename-session'){const name=globalThis.VietLexUI?.prompt?await globalThis.VietLexUI.prompt({title:'Đổi tên hội thoại',message:'Nhập tiêu đề mới để dễ tìm kiếm trong danh sách:',defaultValue:target.dataset.title||'',confirmText:'Lưu tên mới'}):prompt('Tên mới cho hội thoại:',target.dataset.title||'');if(name){await fetch(`/sessions/${target.dataset.sessionId}/rename`,{method:'POST',headers:{'HX-Prompt':name},body:new URLSearchParams({csrf_token:csrf()}),credentials:'same-origin'});toast('Đã đổi tên hội thoại.',{type:'success'});loadSessions();}}if(action==='open-source')openSource(target);if(action==='close-drawer')closeSource();if(action==='pin-evidence')await openPinEvidence(target);if(action==='close-pin-dialog')$('#pin-evidence-dialog').close();if(action==='copy-answer'){await navigator.clipboard.writeText(target.closest('.message-card').querySelector('.answer-source').textContent);toast('Đã sao chép câu trả lời');}if(action==='retry'){$('#chat-input').value=target.dataset.query||'';$('#chat-form').requestSubmit();}if(action==='inspect-retrieval')await inspectRetrieval(target);if(action==='evaluate')await evaluateAnswer(target,false);});
  document.addEventListener('click', event => {
    if (event.target.closest('a,button,input,textarea,select,summary,details,form,label,.retrieval-panel,.evaluation-panel,.message-meta,.sources,.claim-support,.legal-note')) return;
    const selected = window.getSelection?.()?.toString().trim();
    if (selected) return;
    const card = event.target.closest('.message-row:not(.streaming-preview) .message-card');
    if (card && !card.classList.contains('error-message')) openMessageReader(card);
  });
  $('#drawer-backdrop')?.addEventListener('click',closeSource);
  $('#message-reader-backdrop')?.addEventListener('click',closeMessageReader);
  document.addEventListener('keydown',event=>{if(event.key==='Escape'){if($('#evidence-drawer')?.classList.contains('open'))closeSource();else if(!$('#message-reader-modal')?.hidden)closeMessageReader();}});
  $('#chat-form')?.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();event.currentTarget.requestSubmit();}});let searchTimer;$('#session-search')?.addEventListener('input',event=>{clearTimeout(searchTimer);searchTimer=setTimeout(()=>loadSessions(event.target.value),180);});const savedTheme=localStorage.getItem('vietlex-theme');if(savedTheme)document.documentElement.dataset.theme=savedTheme;$('#theme-toggle')?.addEventListener('click',()=>{const next=document.documentElement.dataset.theme==='light'?'dark':'light';document.documentElement.dataset.theme=next;localStorage.setItem('vietlex-theme',next);});fetch('/readyz').then(async r=>({ok:r.ok,data:await r.json()})).then(({ok})=>{const node=$('#system-readiness');if(!node)return;node.textContent=ok?'Hệ thống sẵn sàng':'Hệ thống chưa sẵn sàng';node.classList.add(ok?'ready':'not-ready');}).catch(()=>{const node=$('#system-readiness');if(node)node.textContent='Không đọc được trạng thái';});loadSessions();renderMarkdown();
  const initialSession=new URLSearchParams(location.search).get('session');
  if(initialSession&&/^[A-Za-z0-9-]{1,100}$/.test(initialSession))void navigateChat('/sessions/'+encodeURIComponent(initialSession));
})();
