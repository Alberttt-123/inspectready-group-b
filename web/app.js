'use strict';

let current;
let actionLoadId = 0;
let suggestionLoadId = 0;

const $ = id => document.getElementById(id);
const esc = x => String(x ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));
const pct = x => (x * 100).toFixed(1) + '%';

const reportPicker = $('saved-report');
const openReportButton = $('open-report');
const generateButton = $('action-generate');
const refreshButton = $('action-refresh');
const draftList = $('action-drafts');
const draftStatus = $('action-draft-status');
const actionStatus = $('action-status');
const actionList = $('action-list');
const actionForm = $('action-form');
const actionFields = $('action-form-fields');
const actionFeedback = $('action-feedback');

async function api(url, options = {}) {
  const response = await fetch(url, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw Error(`Service returned a non-JSON response (HTTP ${response.status})`);
  }
  if (!response.ok) {
    throw Error(data?.error || response.statusText || `HTTP ${response.status}`);
  }
  return data;
}

function jsonRequest(method, body) {
  return {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  };
}

async function loadDatasets(selected) {
  const datasets = await api('/api/datasets');
  $('dataset').innerHTML = datasets.map(d =>
    `<option value="${esc(d.id)}">${esc(d.name)} (${esc(d.quality.usable_rows)} records)</option>`
  ).join('');
  if (selected) $('dataset').value = selected;
}

function addReportOption(report) {
  if ([...reportPicker.options].some(option => option.value === report.id)) return;

  const timestamp = new Date(report.created_at);
  const dateLabel = Number.isNaN(timestamp.getTime())
    ? report.created_at
    : timestamp.toLocaleString('en-US');

  reportPicker.add(new Option(
    `${report.dataset_name} | ${dateLabel} | ${report.id.slice(0, 8)}`,
    report.id
  ));
}

async function task(fn) {
  const buttons = [...document.querySelectorAll('button')]
    .filter(button => !button.closest('#actions') && !button.disabled);
  const pickerWasDisabled = reportPicker.disabled;

  buttons.forEach(button => { button.disabled = true; });
  reportPicker.disabled = true;

  try {
    await fn();
  } catch (error) {
    $('status').textContent = error.message;
  } finally {
    buttons.forEach(button => { button.disabled = false; });
    reportPicker.disabled = pickerWasDisabled;
    openReportButton.disabled = !reportPicker.value;
  }
}

$('upload').onsubmit = event => {
  event.preventDefault();
  const form = event.currentTarget;
  task(async () => {
    const dataset = await api('/api/datasets', {
      method: 'POST',
      body: new FormData(form)
    });
    await loadDatasets(dataset.id);
    $('quality').textContent =
      `${dataset.quality.usable_rows} usable records; ` +
      `${dataset.quality.excluded_or_duplicate_rows} excluded or duplicated.`;
    $('status').textContent = 'Dataset validated and saved. Ready to analyze.';
  });
};

$('analyze').onclick = () => task(async () => {
  if (!$('dataset').value) throw Error('Upload a dataset first.');
  $('status').textContent = 'Training on 2023, validating on 2024, evaluating on 2025…';
  const analysis = await api('/api/analyses', jsonRequest('POST', {
    dataset_id: $('dataset').value,
    budget_percent: Number($('budget').value)
  }));
  render(analysis);
});

reportPicker.onchange = () => {
  openReportButton.disabled = !reportPicker.value;
};

openReportButton.onclick = () => {
  const id = reportPicker.value;
  if (!id || id === current?.id) return;
  task(async () => {
    const report = await api(`/api/analyses/${encodeURIComponent(id)}`);
    render(report);
  });
};

function render(d) {
  const reportChanged = current?.id !== d.id;
  current = d;
  addReportOption(d);
  reportPicker.value = d.id;

  const r = d.result;
  const m = r.metrics;

  $('results').hidden = false;
  $('status').textContent = `Analysis saved · ${d.id}`;

  $('kpis').innerHTML = [
    ['Usable inspections', r.quality.usable_rows, 'Historical uploaded records'],
    ['Model failure capture', pct(m.model_fail_capture), `At ${m.budget_percent}% review budget`],
    ['Risk baseline capture', pct(m.risk_baseline_fail_capture), 'Same number of events reviewed'],
    ['Test ROC AUC', m.roc_auc.toFixed(3), 'Held-out 2025 records']
  ].map(([label, value, note]) => `
    <div class="kpi">
      <span>${esc(label)}</span><strong>${esc(value)}</strong><span>${esc(note)}</span>
    </div>
  `).join('');

  $('monthly').innerHTML = r.monthly.map(x => {
    const rate = x.inspections ? x.failures / x.inspections : 0;
    return `<div class="bar" tabindex="0" style="height:${Math.max(1, 100 * rate)}%"
      title="${esc(`${x.month}: ${x.failures}/${x.inspections} (${pct(rate)})`)}"
      aria-label="${esc(`${x.month} failure rate ${pct(rate)}`)}"></div>`;
  }).join('');

  $('violations').innerHTML = r.violations.map(x => `
    <div class="vrow">
      <span>Code ${esc(x.code)}<small>${esc(x.description)}</small></span>
      <strong>${esc(x.inspections)}</strong>
    </div>
  `).join('');

  $('ranking').innerHTML = r.ranking.map(x => `
    <tr>
      <td>${esc(x.inspection_id)}</td>
      <td>${esc(x.date)}</td>
      <td>${esc(x.risk)}</td>
      <td>${esc(pct(x.probability))}</td>
      <td>${esc(x.observed_result)}</td>
    </tr>
  `).join('');

  $('reportbody').innerHTML = Object.entries(r.report).map(([key, value]) =>
    `<h3>${esc(key.replaceAll('_', ' '))}</h3><p>${esc(value)}</p>`
  ).join('');

  $('metrics').textContent = JSON.stringify({
    dataset: d.dataset_name,
    metrics: m,
    failure_example: r.failure_example
  }, null, 2);

  if (reportChanged) resetActions(d);
}

$('download').onclick = () => {
  if (!current) return;
  const url = URL.createObjectURL(new Blob(
    [JSON.stringify(current, null, 2)],
    { type: 'application/json' }
  ));
  const link = document.createElement('a');
  link.href = url;
  link.download = 'InspectReady-report.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};

$('print-report').onclick = () => window.print();

$('profileform').onsubmit = event => {
  event.preventDefault();
  const form = event.currentTarget;
  task(async () => {
    await api('/api/profile', jsonRequest('PUT', Object.fromEntries(new FormData(form))));
    $('status').textContent = 'Profile saved.';
  });
};

function showActionFeedback(message, isError = false) {
  actionFeedback.classList.toggle('action-error', isError);
  actionFeedback.textContent = message;
}

function resetActions(report) {
  suggestionLoadId++;
  draftList.replaceChildren();
  actionList.replaceChildren();
  actionForm.reset();
  actionForm.hidden = true;
  actionFields.disabled = false;
  showActionFeedback('');
  $('action-report').textContent = `Current report: ${report.dataset_name} · ${report.id}`;
  draftStatus.textContent = 'No suggestions to review yet.';
  generateButton.disabled = false;
  void loadActions();
}

async function loadActions() {
  const reportId = current?.id;
  if (!reportId) return;

  const requestId = ++actionLoadId;
  refreshButton.disabled = true;
  actionStatus.textContent = 'Loading tasks…';

  try {
    const query = new URLSearchParams({ analysis_id: reportId });
    const actions = await api(`/api/actions?${query}`, { cache: 'no-store' });
    if (requestId !== actionLoadId) return;
    if (!Array.isArray(actions)) throw Error('Unexpected task list format.');

    const rows = actions.map(action => {
      const row = document.createElement('tr');
      const title = document.createElement('strong');
      title.textContent = action.title;
      row.insertCell().append(title, document.createTextNode(`\n${action.description}`));

      for (const value of [
        action.assignee, action.due_date, action.status, action.completion_criteria
      ]) {
        row.insertCell().textContent = value ?? '—';
      }
      return row;
    });

    actionList.replaceChildren(...rows);
    actionStatus.textContent = rows.length
      ? `${rows.length} saved ${rows.length === 1 ? 'task' : 'tasks'} for this report.`
      : 'No tasks saved for this report yet.';
  } catch (error) {
    if (requestId === actionLoadId) {
      actionStatus.textContent = `Could not load tasks: ${error.message} Use Refresh tasks to retry.`;
    }
  } finally {
    if (requestId === actionLoadId) refreshButton.disabled = false;
  }
}

function makeSuggestionCard(suggestion, report) {
  const card = document.createElement('div');
  card.className = 'action-draft';

  const title = document.createElement('h3');
  title.textContent = suggestion.title;

  const description = document.createElement('p');
  description.textContent = suggestion.description;

  const criteria = document.createElement('p');
  criteria.textContent = `Completion criteria: ${suggestion.completion_criteria}`;

  const use = document.createElement('button');
  use.type = 'button';
  use.className = 'action-secondary';
  use.textContent = 'Use suggestion';

  use.onclick = () => {
    if (current !== report || actionFields.disabled || !actionForm.hidden) return;

    actionForm.reset();
    for (const field of ['title', 'description', 'completion_criteria']) {
      actionForm.elements.namedItem(field).value = suggestion[field];
    }

    actionForm.hidden = false;
    showActionFeedback('Review the draft, then enter an assignee and a due date.');
    actionForm.elements.namedItem('title').focus();
  };

  card.append(title, description, criteria, use);
  return card;
}

generateButton.onclick = async () => {
  const report = current;
  if (!report || generateButton.disabled) return;

  const requestId = ++suggestionLoadId;
  generateButton.disabled = true;
  draftList.replaceChildren();
  draftStatus.textContent = 'Generating suggestions with DeepSeek…';

  try {
    const draft = await api('/api/actions/suggestions', jsonRequest('POST', {
      analysis_id: report.id
    }));
    if (requestId !== suggestionLoadId) return;

    if (
      draft?.analysis_id !== report.id ||
      draft.source !== 'deepseek' ||
      !Array.isArray(draft.suggestions) ||
      draft.suggestions.some(s => !s || ['title', 'description', 'completion_criteria']
        .some(field => typeof s[field] !== 'string' || !s[field].trim()))
    ) {
      throw Error('Unexpected suggestion response.');
    }

    draftList.replaceChildren(...draft.suggestions.map(s => makeSuggestionCard(s, report)));
    draftStatus.textContent = draft.suggestions.length
      ? 'DeepSeek suggestions ready to review. No tasks were created.'
      : 'No DeepSeek suggestions were returned.';
  } catch (error) {
    if (requestId === suggestionLoadId) {
      draftStatus.textContent = `Could not generate suggestions: ${error.message}`;
    }
  } finally {
    if (requestId === suggestionLoadId) generateButton.disabled = false;
  }
};

$('action-cancel').onclick = () => {
  if (actionFields.disabled) return;
  actionForm.reset();
  actionForm.hidden = true;
  showActionFeedback('');
  draftList.querySelector('button')?.focus();
};

actionForm.onsubmit = async event => {
  event.preventDefault();
  const report = current;
  if (!report || actionFields.disabled || actionForm.hidden) return;

  const payload = { analysis_id: report.id };
  for (const [key, value] of new FormData(actionForm)) {
    payload[key] = value.trim();
    if (!payload[key]) {
      showActionFeedback('Complete all task fields before creating the task.', true);
      actionForm.elements.namedItem(key).focus();
      return;
    }
  }

  actionFields.disabled = true;
  showActionFeedback('Saving task…');

  try {
    await api('/api/actions', jsonRequest('POST', payload));

    if (current === report) {
      actionForm.reset();
      actionForm.hidden = true;
      showActionFeedback('');
      draftStatus.textContent = 'Task created. The saved task list is being refreshed.';
      await loadActions();
    } else if (current?.id === report.id) {
      await loadActions();
    }
  } catch (error) {
    if (current === report) {
      showActionFeedback(
        `Could not confirm the save: ${error.message} Check Saved tasks before retrying.`,
        true
      );
      await loadActions();
    }
  } finally {
    if (current === report) actionFields.disabled = false;
  }
};

refreshButton.onclick = loadActions;

task(async () => {
  const profile = await api('/api/profile');
  for (const [key, value] of Object.entries(profile)) {
    const field = $('profileform').elements.namedItem(key);
    if (field) field.value = value ?? '';
  }

  await loadDatasets();

  const analyses = await api('/api/analyses');
  for (const report of [...analyses].reverse()) addReportOption(report);

  if (analyses.length) {
    const latest = analyses.at(-1);
    render(await api(`/api/analyses/${encodeURIComponent(latest.id)}`));
  }
});
