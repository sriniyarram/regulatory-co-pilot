const state = {
  dashboard: {},
  regulations: [],
  gaps: [],
  workOrders: [],
  audit: [],
  assistant: {}
};

async function loadData() {
  const [dashboard, regulations, gaps, workOrders, audit, assistant] = await Promise.all([
    fetch('/api/dashboard').then(res => res.json()),
    fetch('/api/regulations').then(res => res.json()),
    fetch('/api/gaps').then(res => res.json()),
    fetch('/api/work-orders').then(res => res.json()),
    fetch('/api/audit').then(res => res.json()),
    fetch('/api/assistant/insights').then(res => res.json())
  ]);

  state.dashboard = dashboard;
  state.regulations = regulations;
  state.gaps = gaps;
  state.workOrders = workOrders;
  state.audit = audit;
  state.assistant = assistant;

  renderDashboard();
  renderRegulations();
  renderGaps();
  renderWorkOrders();
  renderAudit();
}

function renderDashboard() {
  const container = document.getElementById('dashboard-metrics');
  const metrics = [
    { label: 'New regulations', value: state.dashboard.regulations },
    { label: 'Open work orders', value: state.dashboard.openWorkOrders },
    { label: 'High-risk gaps', value: state.dashboard.highRiskGaps },
    { label: 'Audit events', value: state.dashboard.auditEvents }
  ];

  container.innerHTML = metrics.map(metric => `
    <div class="metric">
      <strong>${metric.value}</strong>
      <span>${metric.label}</span>
    </div>
  `).join('');
}

function renderRegulations() {
  const container = document.getElementById('regulations-list');
  container.innerHTML = state.regulations.map(item => `
    <div class="card">
      <h3>${item.title}</h3>
      <div class="meta">${item.jurisdiction} • Effective ${item.effectiveDate}</div>
      <p>${item.summary}</p>
      <span class="badge active">${item.status}</span>
    </div>
  `).join('');
}

function renderGaps() {
  const container = document.getElementById('gap-list');
  container.innerHTML = state.gaps.map(item => `
    <div class="card">
      <h3>${item.title}</h3>
      <div class="meta">${item.clause} • ${item.product}</div>
      <p>${item.reason}</p>
      <span class="badge ${item.level.toLowerCase()}">${item.level} risk</span>
    </div>
  `).join('');
}

function renderWorkOrders() {
  const container = document.getElementById('work-orders');
  const groups = ['Open', 'In Progress', 'Approved'];
  container.innerHTML = groups.map(group => {
    const items = state.workOrders.filter(item => item.status === group);
    return `
      <div class="column">
        <h4>${group}</h4>
        ${items.map(item => `
          <div class="task">
            <strong>${item.title}</strong>
            <div class="meta">Owner: ${item.owner}</div>
            <div class="meta">Due: ${item.dueDate}</div>
          </div>
        `).join('')}
      </div>
    `;
  }).join('');
}

function renderAudit() {
  const container = document.getElementById('audit-list');
  container.innerHTML = state.audit.map(item => `
    <div class="audit-item">
      <strong>${item.actor}</strong>
      <div class="meta">${item.timestamp}</div>
      <div>${item.action}</div>
    </div>
  `).join('');
}

async function submitAssistant(event) {
  event.preventDefault();
  const input = document.getElementById('assistant-input');
  const responseBox = document.getElementById('assistant-response');
  const response = await fetch('/api/assistant/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: input.value })
  }).then(res => res.json());

  responseBox.textContent = response.answer;
}

document.addEventListener('DOMContentLoaded', () => {
  loadData();
  document.getElementById('assistant-form').addEventListener('submit', submitAssistant);
});
