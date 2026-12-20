/* PHC 管桩本机浏览器第一阶段前端（F01 主审兜底参考实现）。
 * 纯原生 JS，无框架、无外部请求。所有服务端/用户文本均用 textContent 写入。
 */
(function () {
  'use strict';

  var state = {
    meta: null,
    catalog: null,
    piles: [],
    selectedKey: null,
    selectedPile: null,
    lastRequest: null,
    lastRequestBody: null,
    lastCheck: null,
    view: 'select',
    busy: false
  };

  var NUMERIC_RE = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/;
  var VIEW_IDS = { select: 'view-select', form: 'view-form', result: 'view-result' };
  var STEP_IDS = { select: 'step-select', form: 'step-form', result: 'step-result' };
  var HEADING_IDS = { select: 'select-heading', form: 'form-heading', result: 'result-heading' };

  function $(id) {
    return document.getElementById(id);
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null && text !== '') node.textContent = String(text);
    return node;
  }

  function clear(node) {
    if (node) node.replaceChildren();
  }

  function UiError(message, fields, status, code) {
    this.name = 'UiError';
    this.message = message || '请求失败';
    this.fields = Array.isArray(fields) ? fields : [];
    this.status = status || 0;
    this.code = code || '';
  }
  UiError.prototype = Object.create(Error.prototype);
  UiError.prototype.constructor = UiError;

  function errorText(err) {
    var message = err && err.message ? String(err.message) : String(err);
    if (err && err.code) message = '[' + err.code + '] ' + message;
    return message;
  }

  function showErrorBox(box, err, prefix) {
    if (!box) return;
    box.replaceChildren();
    var p = el('p', '', (prefix || '') + errorText(err));
    box.appendChild(p);
    if (err && Array.isArray(err.fields) && err.fields.length) {
      box.appendChild(el('p', '', '涉及字段：' + err.fields.join('、')));
    }
    box.hidden = false;
  }

  function showMessagesBox(box, heading, messages) {
    if (!box) return;
    box.replaceChildren();
    if (!messages || !messages.length) {
      box.hidden = true;
      return;
    }
    box.appendChild(el('p', '', heading || '请修正以下问题：'));
    var ul = el('ul');
    messages.forEach(function (message) { ul.appendChild(el('li', '', message)); });
    box.appendChild(ul);
    box.hidden = false;
  }

  function hideBox(box) {
    if (!box) return;
    box.hidden = true;
    box.replaceChildren();
  }

  function setGlobalError(message) {
    var box = $('global-error');
    if (!box) return;
    if (message) {
      box.textContent = message;
      box.hidden = false;
    } else {
      box.textContent = '';
      box.hidden = true;
    }
  }

  function parseApiError(text, status) {
    var payload = null;
    try { payload = text ? JSON.parse(text) : null; } catch (err) { payload = null; }
    var detail = payload && typeof payload === 'object' ? payload.error : null;
    var message = detail && detail.message ? detail.message : '请求失败（HTTP ' + status + '）。';
    var fields = detail && Array.isArray(detail.fields) ? detail.fields : [];
    var code = detail && detail.code ? detail.code : '';
    return new UiError(message, fields, status, code);
  }

  async function requestJson(path, options) {
    var response;
    try {
      response = await fetch(path, options || {});
    } catch (err) {
      throw new UiError('无法连接本机服务。请确认服务仍在运行，然后重试。');
    }
    var text;
    try { text = await response.text(); } catch (err) {
      throw new UiError('读取服务响应失败。');
    }
    if (!response.ok) throw parseApiError(text, response.status);
    var payload;
    try { payload = text ? JSON.parse(text) : null; } catch (err) {
      throw new UiError('服务返回的内容不是有效 JSON。');
    }
    if (!payload) throw new UiError('服务返回了空响应。');
    return payload;
  }

  async function postReportHtml(body) {
    var response;
    try {
      response = await fetch('/api/report.html', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: body
      });
    } catch (err) {
      throw new UiError('无法连接本机服务。请确认服务仍在运行，然后重试。');
    }
    var text;
    try { text = await response.text(); } catch (err) {
      throw new UiError('读取报告响应失败。');
    }
    if (!response.ok) throw parseApiError(text, response.status);
    return text;
  }

  function updateSteps(viewName) {
    var order = ['select', 'form', 'result'];
    var index = order.indexOf(viewName);
    order.forEach(function (name, i) {
      var node = $(STEP_IDS[name]);
      if (!node) return;
      node.dataset.active = i === index ? 'true' : 'false';
      node.dataset.done = i < index ? 'true' : 'false';
      if (i === index) node.setAttribute('aria-current', 'step');
      else node.removeAttribute('aria-current');
    });
  }

  function showView(viewName) {
    Object.keys(VIEW_IDS).forEach(function (name) {
      var node = $(VIEW_IDS[name]);
      if (node) node.hidden = name !== viewName;
    });
    state.view = viewName;
    updateSteps(viewName);
    var heading = $(HEADING_IDS[viewName]);
    if (heading) {
      try { heading.focus({ preventScroll: true }); } catch (err) { try { heading.focus(); } catch (e) {} }
    }
    window.scrollTo(0, 0);
  }

  function renderMeta() {
    var meta = state.meta || {};
    $('meta-scope').textContent = meta.scope ? String(meta.scope) : '未提供适用范围。';
    var list = $('meta-limitations');
    list.replaceChildren();
    var limitations = Array.isArray(meta.limitations) ? meta.limitations : [];
    if (limitations.length) {
      limitations.forEach(function (item) { list.appendChild(el('li', '', String(item))); });
    } else {
      list.appendChild(el('li', '', '未提供限制说明。'));
    }
    var parts = [];
    if (meta.method) parts.push('计算版本 ' + meta.method);
    if (meta.inputs_label) parts.push('桩库 ' + meta.inputs_label);
    if (meta.total_keys !== undefined && meta.total_keys !== null) parts.push('有效键 ' + meta.total_keys);
    if (meta.rejected_keys !== undefined && meta.rejected_keys !== null) parts.push('拒绝键 ' + meta.rejected_keys);
    $('meta-source').textContent = parts.join(' · ');
  }

  function clearChildrenBeyondFirst(select) {
    while (select.options.length > 1) select.remove(1);
  }

  function populateOptions() {
    var meta = state.meta || {};
    var process = $('opt-process');
    clearChildrenBeyondFirst(process);
    (Array.isArray(meta.processes) ? meta.processes : []).forEach(function (item) {
      if (!item || item.value === undefined) return;
      var option = document.createElement('option');
      option.value = String(item.value);
      option.textContent = (item.label ? item.label + '（' + item.value + '）' : String(item.value));
      process.appendChild(option);
    });
    process.value = '';

    var datalist = $('environment-options');
    datalist.replaceChildren();
    var environments = Array.isArray(meta.environments) ? meta.environments : [];
    environments.forEach(function (env) {
      var option = document.createElement('option');
      option.value = String(env);
      datalist.appendChild(option);
    });
    if (environments.length) {
      $('environment-hint').textContent = '可输入受支持类别：' + environments.join('、') + '；也可保留为空。';
    }

    var region = $('opt-section-region');
    clearChildrenBeyondFirst(region);
    (Array.isArray(meta.section_regions) ? meta.section_regions : []).forEach(function (item) {
      if (!item || item.value === undefined) return;
      var option = document.createElement('option');
      option.value = String(item.value);
      option.textContent = item.label ? String(item.label) : String(item.value);
      region.appendChild(option);
    });
    region.value = '';

    var moment = $('opt-moment-basis');
    clearChildrenBeyondFirst(moment);
    (Array.isArray(meta.moment_bases) ? meta.moment_bases : []).forEach(function (item) {
      if (!item || item.value === undefined) return;
      var option = document.createElement('option');
      option.value = String(item.value);
      option.textContent = item.label ? String(item.label) : String(item.value);
      moment.appendChild(option);
    });
    moment.value = '';

    if (meta.eta_note) {
      $('eta-hint').textContent = String(meta.eta_note) + ' 留空表示未提供。';
    }
  }

  function sortedUnique(values, numeric) {
    var seen = {};
    var result = [];
    values.forEach(function (value) {
      if (value === undefined || value === null) return;
      var key = String(value);
      if (!seen[key]) { seen[key] = true; result.push(value); }
    });
    result.sort(function (a, b) {
      if (numeric) return Number(a) - Number(b);
      return String(a).localeCompare(String(b), 'zh-CN');
    });
    return result;
  }

  function fillFilter(select, values, labeler) {
    clearChildrenBeyondFirst(select);
    values.forEach(function (value) {
      var option = document.createElement('option');
      option.value = String(value);
      option.textContent = labeler ? labeler(value) : String(value);
      select.appendChild(option);
    });
    select.value = '';
  }

  function populateFilters() {
    var pileFields = state.piles.map(function (item) { return item.pile || {}; });
    fillFilter($('filter-series'), sortedUnique(pileFields.map(function (p) { return p.series; }), false));
    fillFilter($('filter-kind'), sortedUnique(pileFields.map(function (p) { return p.kind; }), false));
    fillFilter($('filter-diameter'), sortedUnique(pileFields.map(function (p) { return p.d_mm; }), true), function (v) { return String(v) + ' mm'; });
    fillFilter($('filter-wall'), sortedUnique(pileFields.map(function (p) { return p.t_mm; }), true), function (v) { return String(v) + ' mm'; });
  }

  function pileSummary(pile) {
    var p = pile || {};
    var parts = [];
    if (p.series) parts.push(String(p.series));
    if (p.kind) parts.push(String(p.kind));
    if (p.d_mm !== undefined && p.d_mm !== null) parts.push('D=' + p.d_mm + ' mm');
    if (p.t_mm !== undefined && p.t_mm !== null) parts.push('t=' + p.t_mm + ' mm');
    if (p.bars !== undefined && p.bars !== null && p.diam_mm !== undefined && p.diam_mm !== null) {
      parts.push(p.bars + '×' + p.diam_mm);
    }
    return parts.join(' · ');
  }

  function applyFilters() {
    var keyword = $('filter-keyword').value.trim().toLowerCase();
    var series = $('filter-series').value;
    var kind = $('filter-kind').value;
    var diameter = $('filter-diameter').value;
    var wall = $('filter-wall').value;
    var filtered = state.piles.filter(function (item) {
      var p = item.pile || {};
      if (keyword) {
        var haystack = (String(item.key || '') + ' ' + String(item.pile_line || '')).toLowerCase();
        if (haystack.indexOf(keyword) === -1) return false;
      }
      if (series && String(p.series) !== series) return false;
      if (kind && String(p.kind) !== kind) return false;
      if (diameter && String(p.d_mm) !== diameter) return false;
      if (wall && String(p.t_mm) !== wall) return false;
      return true;
    });
    renderPileList(filtered);
  }

  function renderPileList(piles) {
    var list = $('pile-list');
    list.replaceChildren();
    var shown = Array.isArray(piles) ? piles : state.piles;
    var total = state.piles.length;
    $('list-summary').textContent = '显示 ' + shown.length + ' / ' + total + ' 个有效桩键';
    if (!shown.length) {
      list.appendChild(el('li', 'empty-state', total ? '没有匹配的桩键。请清除筛选或使用上方的桩型查询。' : '桩库为空或尚未加载成功。'));
      return;
    }
    shown.forEach(function (item) {
      var li = el('li', 'pile-item');
      var button = el('button', 'pile-button');
      button.type = 'button';
      button.dataset.key = String(item.key || '');
      button.appendChild(el('span', 'pile-key', String(item.key || '')));
      button.appendChild(el('span', 'pile-meta', pileSummary(item.pile)));
      button.setAttribute('aria-label', '选择桩键 ' + String(item.key || ''));
      li.appendChild(button);
      list.appendChild(li);
    });
  }

  function setSelectMessage(kind, text) {
    var box = $('select-message');
    box.className = 'notice ' + kind;
    box.textContent = text;
    box.hidden = false;
  }

  function hideCandidates() {
    $('candidate-area').hidden = true;
    clear($('candidate-list'));
  }

  function showCandidates(candidates) {
    var area = $('candidate-area');
    var list = $('candidate-list');
    list.replaceChildren();
    if (!candidates || !candidates.length) {
      area.hidden = true;
      return;
    }
    candidates.forEach(function (candidate) {
      var button = el('button', 'candidate-card');
      button.type = 'button';
      button.dataset.key = String(candidate.key || '');
      button.appendChild(el('span', 'candidate-key', String(candidate.key || '')));
      button.appendChild(el('span', 'candidate-line', String(candidate.pile_line || '')));
      button.addEventListener('click', function () { choosePile(candidate.key, candidate.pile); });
      list.appendChild(button);
    });
    area.hidden = false;
  }

  function renderSelectedPile() {
    var box = $('selected-pile');
    box.replaceChildren();
    var pile = state.selectedPile;
    if (!pile) {
      box.appendChild(el('p', 'empty', '尚未选择桩。'));
      return;
    }
    var p = pile.pile || {};
    box.appendChild(el('p', 'selected-key', String(pile.key || '')));
    box.appendChild(el('p', 'selected-line', String(pile.pile_line || '')));
    var chips = el('div', 'selected-chips');
    var values = [];
    if (p.series) values.push(String(p.series));
    if (p.kind) values.push(String(p.kind));
    if (p.d_mm !== undefined && p.d_mm !== null) values.push('D=' + p.d_mm + ' mm');
    if (p.t_mm !== undefined && p.t_mm !== null) values.push('t=' + p.t_mm + ' mm');
    if (p.bars !== undefined && p.bars !== null && p.diam_mm !== undefined && p.diam_mm !== null) values.push(p.bars + '×' + p.diam_mm);
    values.forEach(function (value) { chips.appendChild(el('span', 'chip', value)); });
    box.appendChild(chips);
  }

  function clearInvalid() {
    var form = $('check-form');
    Array.prototype.forEach.call(form.querySelectorAll('[aria-invalid="true"]'), function (node) {
      node.removeAttribute('aria-invalid');
    });
  }

  function markInvalid(node) {
    if (node) node.setAttribute('aria-invalid', 'true');
  }

  function clearFormFields() {
    $('check-form').reset();
    clearInvalid();
    hideBox($('form-error'));
  }

  function clearResultDom() {
    ['candidates-content', 'missing-content', 'warnings-content', 'snapshot-content',
      'checks-content', 'diagnostics-content', 'legend-content', 'result-meta'].forEach(function (id) {
      clear($(id));
    });
    $('result-candidates').hidden = true;
    hideBox($('result-error'));
    $('verdict').dataset.tone = 'undetermined';
    $('verdict-badge').textContent = '–';
    $('verdict-headline').textContent = '';
    $('verdict-detail').textContent = '';
    $('verdict-status').textContent = '';
    $('verdict-conclusion').textContent = '';
  }

  function resetFormForNewPile() {
    clearFormFields();
    state.lastRequest = null;
    state.lastRequestBody = null;
    state.lastCheck = null;
    clearResultDom();
  }

  function choosePile(key, pileOverride) {
    var pile = null;
    if (key) {
      pile = state.piles.find(function (item) { return item.key === key; }) || null;
      if (!pile && pileOverride && pileOverride.key === key) {
        pile = { key: pileOverride.key, pile: pileOverride, pile_line: pileOverride.pile_line || '' };
      }
    }
    if (!pile) {
      setSelectMessage('error', '桩库中找不到桩键“' + String(key || '') + '”。请重新查询或从列表选择。');
      return;
    }
    if (state.selectedKey !== key) {
      resetFormForNewPile();
    }
    state.selectedKey = key;
    state.selectedPile = pile;
    renderSelectedPile();
    showView('form');
  }

  async function handleSearchSubmit(event) {
    event.preventDefault();
    hideBox($('select-message'));
    hideCandidates();
    var query = $('pile-query').value.trim();
    if (!query) {
      setSelectMessage('error', '请输入桩键或桩型后再查询。');
      $('pile-query').focus();
      return;
    }
    var button = $('query-button');
    var original = button.textContent;
    button.disabled = true;
    button.textContent = '查询中…';
    try {
      var result = await requestJson('/api/select', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query })
      });
      if (result.status === 'OK') {
        setSelectMessage('info', '已确认完整桩键：' + String(result.key || query) + '。进入验算输入。');
        choosePile(result.key, result.pile);
      } else if (result.status === 'AMBIGUOUS') {
        var candidates = Array.isArray(result.candidates) ? result.candidates : [];
        setSelectMessage('info', '桩型 ' + String(result.query || query) + ' 有 ' + candidates.length +
          ' 个同名候选，未自动选择。请点击下方完整键后继续。');
        showCandidates(candidates);
      } else {
        setSelectMessage('error', '无法选择：' + String(result.reason || '未找到可用桩键。'));
      }
    } catch (err) {
      setSelectMessage('error', errorText(err));
    } finally {
      button.disabled = false;
      button.textContent = original;
    }
  }

  function optionalText(input) {
    var value = input.value.trim();
    return value === '' ? null : value;
  }

  function optionalSelect(select) {
    return select.value === '' ? null : select.value;
  }

  function triState(select) {
    if (select.value === 'true') return true;
    if (select.value === 'false') return false;
    return null;
  }

  function readOptionalNumber(input, label, errors) {
    var raw = input.value.trim();
    if (raw === '') return { empty: true, invalid: false, value: null };
    if (!NUMERIC_RE.test(raw)) {
      errors.push(label + ' 须为十进制数值（不能是 abc、NaN 或 Infinity）。');
      markInvalid(input);
      return { empty: false, invalid: true, value: null };
    }
    var value = Number(raw);
    if (!Number.isFinite(value)) {
      errors.push(label + ' 须为有限数值。');
      markInvalid(input);
      return { empty: false, invalid: true, value: null };
    }
    return { empty: false, invalid: false, value: value };
  }

  function readLoad(prefix, label, errors) {
    var nInput = $(prefix + '-n');
    var mInput = $(prefix + '-m');
    var nRaw = nInput.value.trim();
    var mRaw = mInput.value.trim();
    if (nRaw === '' && mRaw === '') return null;
    if (nRaw === '' || mRaw === '') {
      errors.push(label + '：请同时填写 N 和 M，或两项都留空表示未提供。');
      if (nRaw === '') markInvalid(nInput);
      if (mRaw === '') markInvalid(mInput);
      if (nRaw !== '') readOptionalNumber(nInput, label + ' N', errors);
      if (mRaw !== '') readOptionalNumber(mInput, label + ' M', errors);
      return null;
    }
    var nResult = readOptionalNumber(nInput, label + ' N', errors);
    var mResult = readOptionalNumber(mInput, label + ' M', errors);
    if (nResult.invalid || mResult.invalid) return null;
    return { n_kn: nResult.value, m_knm: mResult.value };
  }

  function collectRequest() {
    var errors = [];
    var processInput = $('opt-process');
    var process = processInput.value;
    if (!process) {
      errors.push('请先选择工艺（不会默认使用任何工艺）。');
      markInvalid(processInput);
    }
    var etaResult = readOptionalNumber($('opt-eta'), '偏心距增大系数 η', errors);
    var eta = etaResult.empty || etaResult.invalid ? null : etaResult.value;
    var design = readLoad('design', '设计组合', errors);
    var standard = readLoad('standard', '标准组合', errors);
    var quasi = readLoad('quasi', '准永久组合', errors);
    if (!state.selectedKey) errors.push('尚未选择配筋桩，请返回步骤 1 选择完整桩键。');
    var request = {
      key: state.selectedKey,
      options: {
        process: process || null,
        environment: optionalText($('opt-environment')),
        section_region: optionalSelect($('opt-section-region')),
        needs_buckling: triState($('opt-needs-buckling')),
        eta: eta,
        eta_source: optionalText($('opt-eta-source')),
        moment_basis: optionalSelect($('opt-moment-basis'))
      },
      design: design,
      standard: standard,
      quasi_permanent: quasi
    };
    return { ok: errors.length === 0, errors: errors, request: request };
  }

  async function handleCheckSubmit(event) {
    event.preventDefault();
    if (state.busy) return;
    hideBox($('form-error'));
    clearInvalid();
    var built = collectRequest();
    if (!built.ok) {
      showMessagesBox($('form-error'), '无法提交，请先修正以下问题：', built.errors);
      var firstInvalid = $('check-form').querySelector('[aria-invalid="true"]');
      if (firstInvalid) firstInvalid.focus();
      return;
    }
    var button = $('submit-check');
    var original = button.textContent;
    state.busy = true;
    button.disabled = true;
    button.textContent = '验算中…';
    var body = JSON.stringify(built.request);
    try {
      var payload = await requestJson('/api/check', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: body
      });
      state.lastRequest = built.request;
      state.lastRequestBody = body;
      state.lastCheck = payload;
      renderResult(payload);
      showView('result');
    } catch (err) {
      if (err && Array.isArray(err.fields) && err.fields.length) {
        showErrorBox($('form-error'), err, '验算请求失败：');
      } else {
        showErrorBox($('form-error'), err, '验算请求失败：');
      }
    } finally {
      state.busy = false;
      button.disabled = false;
      button.textContent = original;
    }
  }

  function buildTable(headers, rows) {
    var wrap = el('div', 'table-wrap');
    var table = el('table');
    var thead = el('thead');
    var headRow = el('tr');
    headers.forEach(function (header) { headRow.appendChild(el('th', '', header)); });
    thead.appendChild(headRow);
    table.appendChild(thead);
    var tbody = el('tbody');
    rows.forEach(function (cells) {
      var tr = el('tr');
      cells.forEach(function (cell) {
        var td = el('td');
        if (cell && typeof cell === 'object' && typeof cell.nodeType === 'number') td.appendChild(cell);
        else td.textContent = cell === undefined || cell === null ? '' : String(cell);
        tr.appendChild(td);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  function codeNode(value) {
    return el('code', '', value === undefined || value === null ? '' : String(value));
  }

  function renderResultMeta(view) {
    var box = $('result-meta');
    box.replaceChildren();
    var meta = view.meta || {};
    var entries = [
      ['计算版本 method', meta.method],
      ['生成时间 generated_at', meta.generated_at],
      ['桩库 inputs_label', meta.inputs_label],
      ['视图模型 schema', meta.schema]
    ];
    if (view.title) {
      var title = el('div', 'meta-item meta-wide');
      title.appendChild(el('span', 'meta-label', '报告标题'));
      title.appendChild(el('span', 'meta-value', String(view.title)));
      box.appendChild(title);
    }
    entries.forEach(function (entry) {
      var item = el('div', 'meta-item');
      item.appendChild(el('span', 'meta-label', entry[0]));
      item.appendChild(el('span', 'meta-value', entry[1] === undefined || entry[1] === null ? '未提供' : String(entry[1])));
      box.appendChild(item);
    });
    if (view.notice) {
      var notice = el('p', 'meta-notice', String(view.notice));
      box.appendChild(notice);
    }
  }

  function renderVerdict(payload) {
    var view = payload.view || {};
    var result = payload.result || {};
    var verdict = view.verdict || {};
    var tone = ['pass', 'fail', 'undetermined'].indexOf(verdict.tone) !== -1 ? verdict.tone : 'undetermined';
    var box = $('verdict');
    box.dataset.tone = tone;
    $('verdict-badge').textContent = String(verdict.conclusion || '—');
    $('verdict-headline').textContent = String(verdict.headline || '');
    $('verdict-detail').textContent = String(verdict.detail || '');
    $('verdict-status').textContent = String(result.status !== undefined ? result.status : (verdict.status !== undefined ? verdict.status : '—'));
    $('verdict-conclusion').textContent = String(result.conclusion !== undefined ? result.conclusion : (verdict.conclusion !== undefined ? verdict.conclusion : '—'));
  }

  function renderCandidates(candidates) {
    var section = $('result-candidates');
    var box = $('candidates-content');
    box.replaceChildren();
    var rows = Array.isArray(candidates) ? candidates : [];
    if (!rows.length) {
      section.hidden = true;
      return;
    }
    section.hidden = false;
    rows.forEach(function (candidate) {
      var item = el('div', 'candidate-result');
      item.appendChild(el('p', 'candidate-key', String(candidate.key || '')));
      if (candidate.pile_line) item.appendChild(el('p', 'candidate-line', String(candidate.pile_line)));
      box.appendChild(item);
    });
  }

  function renderMissing(missing) {
    var box = $('missing-content');
    box.replaceChildren();
    var rows = Array.isArray(missing) ? missing : [];
    if (!rows.length) {
      box.appendChild(el('p', 'empty', '无缺失项。'));
      return;
    }
    var list = el('ul', 'missing-list');
    rows.forEach(function (item) {
      var li = el('li');
      li.appendChild(el('strong', '', String(item.label || item.field || '')));
      if (item.field) {
        li.appendChild(document.createTextNode('（'));
        li.appendChild(el('code', '', String(item.field)));
        li.appendChild(document.createTextNode('）'));
      }
      list.appendChild(li);
    });
    box.appendChild(list);
  }

  function renderWarnings(warnings) {
    var box = $('warnings-content');
    box.replaceChildren();
    var rows = Array.isArray(warnings) ? warnings : [];
    if (!rows.length) {
      box.appendChild(el('p', 'empty', '无警告。'));
      return;
    }
    var list = el('ul', 'warning-list');
    rows.forEach(function (item) {
      var li = el('li');
      li.appendChild(el('code', '', String(item.code || '')));
      li.appendChild(document.createTextNode(' '));
      li.appendChild(el('span', '', String(item.text || '')));
      list.appendChild(li);
    });
    box.appendChild(list);
  }

  function renderSnapshot(snapshot) {
    var box = $('snapshot-content');
    box.replaceChildren();
    var snap = snapshot || {};
    if (!snap.key) {
      box.appendChild(el('p', 'empty', '无输入快照。'));
      return;
    }
    var keyLine = el('p');
    keyLine.appendChild(el('strong', '', '配筋键：'));
    keyLine.appendChild(el('code', '', String(snap.key)));
    box.appendChild(keyLine);
    if (snap.pile_line) box.appendChild(el('p', 'selected-line', String(snap.pile_line)));
    box.appendChild(el('p', 'table-caption', '工况与门槛'));
    var options = Array.isArray(snap.options) ? snap.options : [];
    if (!options.length) {
      box.appendChild(el('p', 'empty', '无选项快照。'));
    } else {
      box.appendChild(buildTable(['项目', '显示值'], options.map(function (item) {
        return [String(item.label || item.name || ''), String(item.text === undefined || item.text === null ? '未提供' : item.text)];
      })));
    }
    box.appendChild(el('p', 'table-caption', '荷载组合（N 压正拉负，kN；M，kN·m）'));
    var loads = Array.isArray(snap.loads) ? snap.loads : [];
    if (!loads.length) {
      box.appendChild(el('p', 'empty', '无荷载快照。'));
    } else {
      box.appendChild(buildTable(['组合', '是否提供', '显示值'], loads.map(function (item) {
        return [String(item.label || item.name || ''), item.present === true ? '已提供' : '未提供',
          String(item.text === undefined || item.text === null ? '未提供' : item.text)];
      })));
    }
  }

  function renderCheck(check) {
    var article = el('article', 'check');
    article.dataset.status = String(check.status || '');
    article.dataset.checkId = String(check.id || '');
    var head = el('div', 'check-head');
    head.appendChild(el('h4', 'check-title', String(check.title || '')));
    var pill = el('span', 'status-pill', String(check.status || '—'));
    pill.dataset.status = String(check.status || '');
    head.appendChild(pill);
    article.appendChild(head);
    if (check.clause) article.appendChild(el('p', 'check-meta', '条款：' + String(check.clause)));
    if (check.reason) article.appendChild(el('p', 'check-reason', '说明：' + String(check.reason)));
    var details = Array.isArray(check.details) ? check.details : [];
    if (!details.length) {
      article.appendChild(el('p', 'empty', '无明细字段。'));
    } else {
      article.appendChild(buildTable(['字段', '显示值'], details.map(function (item) {
        return [codeNode(item.name), String(item.text === undefined || item.text === null ? '' : item.text)];
      })));
    }
    return article;
  }

  function renderSections(sections) {
    var box = $('checks-content');
    box.replaceChildren();
    var rows = Array.isArray(sections) ? sections : [];
    if (!rows.length) {
      box.appendChild(el('p', 'empty', '无已执行检查项（未执行验算或输入存在歧义）。'));
      return;
    }
    rows.forEach(function (section) {
      var wrap = el('div', 'check-section');
      wrap.appendChild(el('h4', 'check-section-title', String(section.title || '')));
      var checks = Array.isArray(section.checks) ? section.checks : [];
      if (!checks.length) wrap.appendChild(el('p', 'empty', '该分组没有已执行检查项。'));
      checks.forEach(function (check) { wrap.appendChild(renderCheck(check)); });
      box.appendChild(wrap);
    });
  }

  function renderDiagnostics(diagnostics) {
    var box = $('diagnostics-content');
    box.replaceChildren();
    var rows = Array.isArray(diagnostics) ? diagnostics : [];
    if (!rows.length) {
      box.appendChild(el('p', 'empty', '无诊断量。'));
      return;
    }
    rows.forEach(function (diag) {
      var wrap = el('div', 'diag');
      wrap.appendChild(el('h4', '', String(diag.title || '诊断量')));
      var detailRows = Array.isArray(diag.rows) ? diag.rows : [];
      if (!detailRows.length) {
        wrap.appendChild(el('p', 'empty', '无诊断明细。'));
      } else {
        wrap.appendChild(buildTable(['字段', '显示值'], detailRows.map(function (item) {
          return [codeNode(item.name), String(item.text === undefined || item.text === null ? '' : item.text)];
        })));
      }
      box.appendChild(wrap);
    });
  }

  function renderLegend(legend) {
    var list = $('legend-content');
    list.replaceChildren();
    var rows = Array.isArray(legend) ? legend : [];
    if (!rows.length) {
      list.appendChild(el('li', 'empty', '无说明。'));
      return;
    }
    rows.forEach(function (item) { list.appendChild(el('li', '', String(item))); });
  }

  function renderResult(payload) {
    var view = payload.view || {};
    document.title = (view.title ? String(view.title) : 'PHC 验算结果') +
      (view.snapshot && view.snapshot.key ? '｜' + view.snapshot.key : '');
    renderVerdict(payload);
    renderResultMeta(view);
    renderCandidates(view.candidates);
    renderMissing(view.missing);
    renderWarnings(view.warnings);
    renderSnapshot(view.snapshot);
    renderSections(view.sections);
    renderDiagnostics(view.diagnostics);
    renderLegend(view.legend);
    hideBox($('result-error'));
  }

  function safeKey(key) {
    var value = String(key || 'pile').replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '');
    return value || 'pile';
  }

  function stamp() {
    var d = new Date();
    function p(n) { return (n < 10 ? '0' : '') + n; }
    return '' + d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate()) + '-' +
      p(d.getHours()) + p(d.getMinutes()) + p(d.getSeconds());
  }

  function downloadBlob(content, type, filename) {
    var blob = new Blob([content], { type: type });
    var url = URL.createObjectURL(blob);
    var link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  function requireResultBody() {
    if (!state.lastRequestBody || !state.lastCheck) {
      showErrorBox($('result-error'), new UiError('尚无可导出的验算结果，请先重新验算。'));
      return null;
    }
    return state.lastRequestBody;
  }

  function resultFilename(extension) {
    var key = state.lastCheck && state.lastCheck.view && state.lastCheck.view.snapshot ?
      state.lastCheck.view.snapshot.key : state.selectedKey;
    return 'phc-check-' + safeKey(key) + '-' + stamp() + '.' + extension;
  }

  async function openReport() {
    var body = requireResultBody();
    if (!body) return;
    hideBox($('result-error'));
    var button = $('open-report');
    var original = button.textContent;
    var win = null;
    try { win = window.open('about:blank', '_blank'); } catch (err) { win = null; }
    if (!win) {
      showErrorBox($('result-error'), new UiError('浏览器阻止了新标签页。请允许弹出窗口，或使用“下载 HTML 报告”。'));
      return;
    }
    button.disabled = true;
    button.textContent = '生成报告中…';
    try {
      var html = await postReportHtml(body);
      var blob = new Blob([html], { type: 'text/html;charset=utf-8' });
      var url = URL.createObjectURL(blob);
      win.location.href = url;
      window.setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
    } catch (err) {
      try { win.close(); } catch (e) {}
      showErrorBox($('result-error'), err, '打开报告失败：');
    } finally {
      button.disabled = false;
      button.textContent = original;
    }
  }

  async function downloadReport() {
    var body = requireResultBody();
    if (!body) return;
    hideBox($('result-error'));
    var button = $('download-report');
    var original = button.textContent;
    button.disabled = true;
    button.textContent = '生成报告中…';
    try {
      var html = await postReportHtml(body);
      downloadBlob(html, 'text/html;charset=utf-8', resultFilename('html'));
    } catch (err) {
      showErrorBox($('result-error'), err, '下载报告失败：');
    } finally {
      button.disabled = false;
      button.textContent = original;
    }
  }

  function downloadJson() {
    if (!requireResultBody()) return;
    hideBox($('result-error'));
    downloadBlob(JSON.stringify(state.lastCheck, null, 2), 'application/json;charset=utf-8', resultFilename('json'));
  }

  function init() {
    $('search-form').addEventListener('submit', handleSearchSubmit);
    $('pile-list').addEventListener('click', function (event) {
      var target = event.target;
      if (!target || !target.closest) return;
      var button = target.closest('button[data-key]');
      if (button) choosePile(button.dataset.key);
    });
    $('filter-keyword').addEventListener('input', applyFilters);
    ['filter-series', 'filter-kind', 'filter-diameter', 'filter-wall'].forEach(function (id) {
      $(id).addEventListener('change', applyFilters);
    });
    $('reset-filters').addEventListener('click', function () {
      $('filter-keyword').value = '';
      ['filter-series', 'filter-kind', 'filter-diameter', 'filter-wall'].forEach(function (id) { $(id).value = ''; });
      applyFilters();
    });
    $('back-to-select').addEventListener('click', function () { showView('select'); });
    $('check-form').addEventListener('submit', handleCheckSubmit);
    $('check-form').addEventListener('input', function (event) {
      if (event.target && event.target.getAttribute && event.target.getAttribute('aria-invalid') === 'true') {
        event.target.removeAttribute('aria-invalid');
      }
    });
    $('clear-form').addEventListener('click', function () {
      clearFormFields();
      state.lastRequest = null;
      state.lastRequestBody = null;
      state.lastCheck = null;
    });
    $('back-to-form').addEventListener('click', function () { showView('form'); });
    $('new-pile').addEventListener('click', function () { showView('select'); });
    $('open-report').addEventListener('click', openReport);
    $('download-report').addEventListener('click', downloadReport);
    $('download-json').addEventListener('click', downloadJson);

    updateSteps('select');
    loadInitial();
  }

  async function loadInitial() {
    try {
      var results = await Promise.all([
        requestJson('/api/meta'),
        requestJson('/api/catalog')
      ]);
      state.meta = results[0];
      state.catalog = results[1];
      state.piles = Array.isArray(state.catalog.piles) ? state.catalog.piles : [];
      $('catalog-count').textContent = String(state.piles.length);
      renderMeta();
      populateOptions();
      populateFilters();
      renderPileList(state.piles);
    } catch (err) {
      setGlobalError('初始化失败：' + errorText(err));
      $('list-summary').textContent = '桩库加载失败。请确认本机服务仍在运行，然后刷新页面。';
      $('meta-scope').textContent = '无法加载适用范围与限制。';
      $('query-button').disabled = true;
      $('reset-filters').disabled = true;
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
