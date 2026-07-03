import { useEffect, useMemo, useState } from 'react';

async function requestJson(url, options = {}) {
  const token = localStorage.getItem('token');
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }
  const response = await fetch(url, { ...options, headers });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || 'Request failed');
  }
  return response.json();
}

function App() {
  const [user, setUser] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [regulations, setRegulations] = useState([]);
  const [workOrders, setWorkOrders] = useState([]);
  const [gapFindings, setGapFindings] = useState([]);
  const [policies, setPolicies] = useState([]);
  const [controls, setControls] = useState([]);
  const [mappings, setMappings] = useState([]);
  const [auditEvents, setAuditEvents] = useState([]);
  const [auditReport, setAuditReport] = useState(null);
  const [mode, setMode] = useState('login');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const [authForm, setAuthForm] = useState({ email: '', password: '', fullName: '', tenantId: '' });
  const [regulationForm, setRegulationForm] = useState({ title: '', issuer: '', jurisdiction: '', summary: '' });
  const [workOrderForm, setWorkOrderForm] = useState({ title: '', description: '', priority: 'medium' });
  const [policyForm, setPolicyForm] = useState({ title: '', version: 'v1', status: 'active' });
  const [controlForm, setControlForm] = useState({ name: '', type: 'system', systemRef: '' });
  const [mappingForm, setMappingForm] = useState({ policyId: '', controlId: '', confidence: '0.9', notes: '' });
  const [assistantQuery, setAssistantQuery] = useState('What is the highest risk gap?');
  const [assistantAnswer, setAssistantAnswer] = useState('');

  const loadData = async () => {
    try {
      const [dashboardData, regulationsData, workOrdersData, gapData, policiesData, controlsData, mappingsData, auditData, auditReportData, meData] = await Promise.all([
        requestJson('/api/dashboard'),
        requestJson('/api/regulations'),
        requestJson('/api/work-orders'),
        requestJson('/api/gap-findings'),
        requestJson('/api/policies'),
        requestJson('/api/controls'),
        requestJson('/api/control-mappings'),
        requestJson('/api/audit/events'),
        requestJson('/api/audit/report'),
        requestJson('/auth/me'),
      ]);
      setDashboard(dashboardData);
      setRegulations(regulationsData);
      setWorkOrders(workOrdersData);
      setGapFindings(gapData);
      setPolicies(policiesData);
      setControls(controlsData);
      setMappings(mappingsData);
      setAuditEvents(auditData);
      setAuditReport(auditReportData);
      setUser(meData);
      setMessage('Connected to the compliance workspace.');
    } catch (error) {
      setMessage(error.message);
      localStorage.removeItem('token');
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const token = localStorage.getItem('token');
    if (!token) {
      setLoading(false);
      return;
    }
    loadData();
  }, []);

  const handleAuth = async (event) => {
    event.preventDefault();
    setMessage('');
    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/register';
      const payload = mode === 'login'
        ? { username: authForm.email, password: authForm.password }
        : { email: authForm.email, password: authForm.password, full_name: authForm.fullName, tenant_id: authForm.tenantId || undefined };

      const headers = mode === 'login'
        ? { 'Content-Type': 'application/x-www-form-urlencoded' }
        : { 'Content-Type': 'application/json' };

      const options = mode === 'login'
        ? { method: 'POST', headers, body: new URLSearchParams(payload).toString() }
        : { method: 'POST', headers, body: JSON.stringify(payload) };

      const response = await fetch(endpoint, options);
      const text = await response.text();
      const result = text ? JSON.parse(text) : {};
      if (!response.ok) throw new Error(result.detail || 'Authentication failed');
      if (mode === 'login') {
        localStorage.setItem('token', result.access_token);
        setUser({ email: authForm.email });
        await loadData();
      } else {
        setMessage('User created. Please sign in.');
        setMode('login');
      }
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleCreatePolicy = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/policies', { method: 'POST', body: JSON.stringify(policyForm) });
      setPolicies([result, ...policies]);
      setPolicyForm({ title: '', version: 'v1', status: 'active' });
      setMessage('Policy registered for the current tenant.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleCreateControl = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/controls', { method: 'POST', body: JSON.stringify({ ...controlForm, system_ref: controlForm.systemRef }) });
      setControls([result, ...controls]);
      setControlForm({ name: '', type: 'system', systemRef: '' });
      setMessage('Control added to the tenant control registry.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleCreateMapping = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/control-mappings', { method: 'POST', body: JSON.stringify({ policy_id: mappingForm.policyId, control_id: mappingForm.controlId, confidence: Number(mappingForm.confidence), notes: mappingForm.notes }) });
      setMappings([result, ...mappings]);
      setMappingForm({ policyId: '', controlId: '', confidence: '0.9', notes: '' });
      setMessage('Control-policy mapping saved.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleCreateRegulation = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/regulations', { method: 'POST', body: JSON.stringify(regulationForm) });
      setRegulations([result, ...regulations]);
      setRegulationForm({ title: '', issuer: '', jurisdiction: '', summary: '' });
      setMessage('Regulation added to the registry.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleCreateWorkOrder = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/work-orders', { method: 'POST', body: JSON.stringify(workOrderForm) });
      setWorkOrders([result, ...workOrders]);
      setWorkOrderForm({ title: '', description: '', priority: 'medium' });
      setMessage('Work order created and logged.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleAssistantQuery = async (event) => {
    event.preventDefault();
    try {
      const result = await requestJson('/api/assistant/query', { method: 'POST', body: JSON.stringify({ query: assistantQuery }) });
      setAssistantAnswer(result.answer);
      setMessage('Assistant insight generated.');
    } catch (error) {
      setMessage(error.message);
    }
  };

  const handleGapAnalysis = async () => {
    try {
      const result = await requestJson('/api/gap-analysis/run', { method: 'POST' });
      setGapFindings(result.findings);
      setMessage(result.summary);
    } catch (error) {
      setMessage(error.message);
    }
  };

  const summaryCards = useMemo(() => [
    { label: 'Regulations', value: dashboard?.regulations ?? 0 },
    { label: 'Open work orders', value: dashboard?.openWorkOrders ?? 0 },
    { label: 'High-risk gaps', value: dashboard?.highRiskGaps ?? 0 },
    { label: 'Audit events', value: dashboard?.auditEvents ?? 0 },
  ], [dashboard]);

  if (loading) {
    return <div className="app-shell"><p>Loading compliance workspace…</p></div>;
  }

  if (!user) {
    return (
      <div className="app-shell auth-shell">
        <div className="card auth-card">
          <h1>Regulatory Co-Pilot</h1>
          <p>Secure compliance operations with authentication and auditable workflows.</p>
          <div className="tab-row">
            <button className={mode === 'login' ? 'active' : ''} onClick={() => setMode('login')}>Sign in</button>
            <button className={mode === 'register' ? 'active' : ''} onClick={() => setMode('register')}>Register</button>
          </div>
          <form onSubmit={handleAuth}>
            <input placeholder="Email" value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} />
            <input type="password" placeholder="Password" value={authForm.password} onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })} />
            {mode === 'register' && <input placeholder="Full name" value={authForm.fullName} onChange={(e) => setAuthForm({ ...authForm, fullName: e.target.value })} />}
            {mode === 'register' && <input placeholder="Tenant ID (optional)" value={authForm.tenantId} onChange={(e) => setAuthForm({ ...authForm, tenantId: e.target.value })} />}
            <button type="submit">{mode === 'login' ? 'Sign in' : 'Create account'}</button>
          </form>
          {message && <p className="message">{message}</p>}
        </div>
      </div>
    );
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">Agentic Compliance OS</p>
          <h1>Regulatory Co-Pilot for Banks</h1>
          <p>Track regulations, surface risk gaps, and convert them into auditable work orders.</p>
        </div>
        <div className="card user-card">
          <strong>{user.full_name || user.email}</strong>
          <p>{user.role || 'analyst'} • {dashboard?.tenantName || 'Tenant workspace'}</p>
          <button onClick={() => { localStorage.removeItem('token'); setUser(null); setDashboard(null); }}>Sign out</button>
        </div>
      </header>

      {message && <div className="message banner">{message}</div>}

      <section className="grid stats-grid">
        {summaryCards.map((card) => (
          <div key={card.label} className="card stat-card">
            <strong>{card.value}</strong>
            <span>{card.label}</span>
          </div>
        ))}
      </section>

      <section className="grid two-col">
        <div className="card">
          <h2>New regulation</h2>
          <form onSubmit={handleCreateRegulation} className="stacked-form">
            <input placeholder="Title" value={regulationForm.title} onChange={(e) => setRegulationForm({ ...regulationForm, title: e.target.value })} />
            <input placeholder="Issuer" value={regulationForm.issuer} onChange={(e) => setRegulationForm({ ...regulationForm, issuer: e.target.value })} />
            <input placeholder="Jurisdiction" value={regulationForm.jurisdiction} onChange={(e) => setRegulationForm({ ...regulationForm, jurisdiction: e.target.value })} />
            <textarea placeholder="Summary" value={regulationForm.summary} onChange={(e) => setRegulationForm({ ...regulationForm, summary: e.target.value })} />
            <button type="submit">Save regulation</button>
          </form>
        </div>

        <div className="card">
          <h2>Create work order</h2>
          <form onSubmit={handleCreateWorkOrder} className="stacked-form">
            <input placeholder="Title" value={workOrderForm.title} onChange={(e) => setWorkOrderForm({ ...workOrderForm, title: e.target.value })} />
            <textarea placeholder="Description" value={workOrderForm.description} onChange={(e) => setWorkOrderForm({ ...workOrderForm, description: e.target.value })} />
            <select value={workOrderForm.priority} onChange={(e) => setWorkOrderForm({ ...workOrderForm, priority: e.target.value })}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
            <button type="submit">Create work order</button>
          </form>
        </div>
      </section>

      <section className="grid two-col">
        <div className="card">
          <h2>Compliance assistant</h2>
          <form onSubmit={handleAssistantQuery} className="stacked-form">
            <input value={assistantQuery} onChange={(e) => setAssistantQuery(e.target.value)} placeholder="Ask about risks, work orders, or regulations" />
            <button type="submit">Ask assistant</button>
          </form>
          {assistantAnswer && <div className="assistant-answer">{assistantAnswer}</div>}
        </div>

        <div className="card">
          <h2>Gap analysis</h2>
          <button type="button" className="secondary-button" onClick={handleGapAnalysis}>Run analysis</button>
          {gapFindings.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.title}</strong>
              <p>{item.severity} • {item.status}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="grid two-col">
        <div className="card">
          <h2>Policy and control registry</h2>
          <form onSubmit={handleCreatePolicy} className="stacked-form">
            <input placeholder="Policy title" value={policyForm.title} onChange={(e) => setPolicyForm({ ...policyForm, title: e.target.value })} />
            <input placeholder="Version" value={policyForm.version} onChange={(e) => setPolicyForm({ ...policyForm, version: e.target.value })} />
            <select value={policyForm.status} onChange={(e) => setPolicyForm({ ...policyForm, status: e.target.value })}>
              <option value="active">Active</option>
              <option value="draft">Draft</option>
              <option value="retired">Retired</option>
            </select>
            <button type="submit">Save policy</button>
          </form>
          <form onSubmit={handleCreateControl} className="stacked-form" style={{ marginTop: '12px' }}>
            <input placeholder="Control name" value={controlForm.name} onChange={(e) => setControlForm({ ...controlForm, name: e.target.value })} />
            <select value={controlForm.type} onChange={(e) => setControlForm({ ...controlForm, type: e.target.value })}>
              <option value="system">System</option>
              <option value="manual">Manual</option>
              <option value="monitoring">Monitoring</option>
            </select>
            <input placeholder="System reference" value={controlForm.systemRef} onChange={(e) => setControlForm({ ...controlForm, systemRef: e.target.value })} />
            <button type="submit">Save control</button>
          </form>
          <form onSubmit={handleCreateMapping} className="stacked-form" style={{ marginTop: '12px' }}>
            <select value={mappingForm.policyId} onChange={(e) => setMappingForm({ ...mappingForm, policyId: e.target.value })}>
              <option value="">Select policy</option>
              {policies.map((item) => (<option key={item.id} value={item.id}>{item.title}</option>))}
            </select>
            <select value={mappingForm.controlId} onChange={(e) => setMappingForm({ ...mappingForm, controlId: e.target.value })}>
              <option value="">Select control</option>
              {controls.map((item) => (<option key={item.id} value={item.id}>{item.name}</option>))}
            </select>
            <input placeholder="Confidence" value={mappingForm.confidence} onChange={(e) => setMappingForm({ ...mappingForm, confidence: e.target.value })} />
            <textarea placeholder="Mapping notes" value={mappingForm.notes} onChange={(e) => setMappingForm({ ...mappingForm, notes: e.target.value })} />
            <button type="submit">Map control</button>
          </form>
        </div>

        <div className="card">
          <h2>Audit reporting</h2>
          {auditReport && <div className="assistant-answer">{auditReport.total_events} events captured • {Object.entries(auditReport.by_entity || {}).map(([key, value]) => `${key}:${value}`).join(', ')}</div>}
          {auditEvents.slice(0, 6).map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.action}</strong>
              <p>{item.details || 'Audit event'} • {item.created_at}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="grid three-col">
        <div className="card">
          <h2>Policies</h2>
          {policies.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.title}</strong>
              <p>{item.version} • {item.status}</p>
            </div>
          ))}
        </div>

        <div className="card">
          <h2>Control mappings</h2>
          {mappings.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.notes || 'Mapped control'}</strong>
              <p>confidence {item.confidence}</p>
            </div>
          ))}
        </div>

        <div className="card">
          <h2>Regulations</h2>
          {regulations.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.title}</strong>
              <p>{item.issuer} • {item.jurisdiction}</p>
            </div>
          ))}
        </div>

        <div className="card">
          <h2>Work orders</h2>
          {workOrders.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.title}</strong>
              <p>{item.priority} • {item.status}</p>
            </div>
          ))}
        </div>

        <div className="card">
          <h2>Audit trail</h2>
          {auditEvents.map((item) => (
            <div key={item.id} className="list-item">
              <strong>{item.action}</strong>
              <p>{item.created_at}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default App;
