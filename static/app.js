// Chat page for the assistant. No libraries and no build step.
const $ = (id) => document.getElementById(id);
const chat = $('chat'), question = $('question'), send = $('send');

const SUGGESTIONS = [
  'How do I reset my password?',
  'Show me the project health report',
  'Book a 45 minute model review with Ananya and James on 2026-07-02 at 11:00',
  'The payments page returns 503 errors since 14:00. Critical priority.',
];

// What each tool is called on the page; true when it changes something.
const ACTIONS = {
  create_ticket: ['Created a ticket', true],
  update_ticket_status: ['Updated a ticket', true],
  search_tickets: ['Searched tickets'],
  generate_report: ['Ran a report'],
  lookup_employee: ['Looked up a colleague'],
  schedule_meeting: ['Booked a meeting', true],
  get_upcoming_meetings: ['Checked the calendar'],
  get_announcements: ['Read announcements'],
  send_notification: ['Sent a message', true],
  get_workload_summary: ['Checked workloads'],
  get_leave_overview: ['Checked leave'],
  search_knowledge_base: ['Searched the knowledge base'],
  set_user_preference: ['Saved a preference', true],
  get_user_preferences: ['Read your preferences'],
};

const userKey = localStorage.userKey ||= crypto.randomUUID?.() ?? String(Math.random()).slice(2);
let sessionId = localStorage.sessionId || null;
let chatNumber = 0;   // goes up with every new chat, so late answers to an old one are dropped

// ── Server ───────────────────────────────────────────────────────────────
async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (sessionStorage.accessKey) headers['X-API-Key'] = sessionStorage.accessKey;
  let response;
  try {
    response = await fetch(path, { ...options, headers });
  } catch {
    throw new Error('The assistant cannot be reached. Check your connection and try again.');
  }
  if (response.status === 401) {
    await askForKey();
    return api(path, options);
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(body.detail) ? body.detail[0]?.msg?.replace('Value error, ', '') : body.detail;
    throw Object.assign(new Error(detail || 'Something went wrong. Please try again.'), { status: response.status });
  }
  return body;
}

let keyPrompt = null;   // shared, so parallel requests open one dialog
function askForKey() {
  return keyPrompt ??= new Promise((resolve) => {
    $('key-error').hidden = !sessionStorage.accessKey;
    $('key').value = '';
    $('key-dialog').oncancel = (event) => event.preventDefault();
    // Browsers close a dialog on a second Escape whatever oncancel says.
    $('key-dialog').onclose = () => { if (keyPrompt) $('key-dialog').showModal(); };
    $('key-form').onsubmit = () => {
      // Copied keys can carry invisible characters, which a header cannot hold.
      sessionStorage.accessKey = $('key').value.replace(/[^\x21-\x7e]/g, '');
      keyPrompt = null;
      resolve();
    };
    $('key-dialog').showModal();
  });
}

// ── Drawing. Text only ever goes in as text, never as HTML. ──────────────
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function inline(text) {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`|<br\s*\/?>)/).filter(Boolean).map((part) => {
    if (/^\*\*.+\*\*$/.test(part)) return el('strong', {}, part.slice(2, -2));
    if (/^`.+`$/.test(part)) return el('code', {}, part.slice(1, -1));
    if (/^<br/.test(part)) return el('br');
    return part.replace(/(^|\s)[*_]([^*_]+)[*_](?=\W|$)/g, '$1$2');
  });
}

// The small part of Markdown that models use: headings, lists, tables, bold and code.
function markdown(text) {
  const out = [];
  let list = null, table = null;
  for (const raw of text.split('\n')) {
    const line = raw.trim();
    const item = line.match(/^(?:([-*•])|\d+[.)])\s+(.*)/);
    if (line.startsWith('|')) {
      list = null;
      const cells = line.replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
      if (cells.every((c) => /^:?-+:?$/.test(c))) continue;
      if (!table) out.push(el('div', { className: 'scroll' }, table = el('table')));
      const tag = table.rows.length ? 'td' : 'th';
      table.append(el('tr', {}, ...cells.map((c) => el(tag, {}, ...inline(c)))));
    } else if (item) {
      table = null;
      const tag = item[1] ? 'UL' : 'OL';
      if (list?.tagName !== tag) out.push(list = el(tag));
      list.append(el('li', {}, ...inline(item[2])));
    } else if (line) {
      list = table = null;
      const heading = line.match(/^#+\s+(.*)/);
      if (!/^-{3,}$/.test(line)) out.push(el('p', {}, ...(heading ? [el('strong', {}, ...inline(heading[1]))] : inline(line))));
    } else {
      table = null;
    }
  }
  return out;
}

function show(node) {
  document.body.classList.add('chatting');
  chat.append(node);
  chat.scrollTop = chat.scrollHeight;
  return node;
}

const showQuestion = (text) => show(el('div', { className: 'me' }, el('p', {}, text)));

function showAnswer(answer, actions = []) {
  const counts = new Map();
  for (const { name, result } of actions) {
    const failed = Boolean(result.error);
    const [label, changes] = ACTIONS[name] ?? [name];
    const id = failed ? '' : result.ticket_id ?? result.meeting_id ?? '';
    const text = failed ? `${label}: failed` : id ? `${label} (${id})` : label;
    counts.set(text, failed ? 'failed' : changes ? 'changed' : '');
  }
  const tables = actions.filter((a) => a.name === 'generate_report').flatMap((a) => reportTables(a.result));
  const done = el('div', { className: 'done' }, ...[...counts].map(([text, className]) => el('span', { className }, text)));
  show(el('div', { className: 'reply' }, ...(counts.size ? [done] : []), ...tables, ...markdown(answer)));
}

// Reports are drawn from the tool's own data, so their figures never depend on the model.
function reportTables({ report_type: type, data = {} }) {
  const table = (title, rows, columns) => el('div', { className: 'scroll' }, el('table', {},
    ...(title ? [el('caption', {}, title)] : []),
    el('tr', {}, ...Object.values(columns).map((c) => el('th', {}, c))),
    ...rows.map((row) => el('tr', {}, ...Object.keys(columns).map((key) => {
      const value = row[key];
      const text = typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value ?? '').replaceAll('_', ' ');
      return el('td', {}, key.endsWith('_pct') ? `${text}%` : text);
    })))));
  switch (type) {
    case 'ticket_status':
      return [table('', data.open_tickets, { id: 'Ticket', title: 'Title', status: 'Status', priority: 'Priority', assignee: 'Assignee' })];
    case 'project_health':
      return [table('', data.projects, { project: 'Project', status: 'Status', completion_pct: 'Done', velocity: 'Velocity', deadline: 'Deadline', budget_used_pct: 'Budget used', at_risk: 'At risk' })];
    case 'team_overview':
      return [table('', Object.entries(data.departments).map(([dept, people]) => ({ dept, people: people.join(', ') })), { dept: 'Department', people: 'People' })];
    case 'sprint_velocity':
      return Object.values(data).map((p) => table(`${p.project_name}, average ${p.avg_velocity}`, p.sprints, { sprint: 'Sprint', planned: 'Planned', completed: 'Completed' }));
    default:
      return [];
  }
}

// ── Chat ─────────────────────────────────────────────────────────────────
async function ask(text) {
  const chatOfThis = chatNumber;
  send.disabled = true;
  document.body.classList.remove('show-side');
  showQuestion(text);
  const waiting = show(el('p', { className: 'waiting' }, 'Working on it…'));
  const slow = setTimeout(() => { waiting.textContent = 'Still working. The language model is busy…'; }, 8000);
  try {
    const reply = await api('/ask', {
      method: 'POST',
      body: JSON.stringify({ question: text, session_id: sessionId, user_key: userKey }),
    });
    loadWorkspace();
    if (chatOfThis !== chatNumber) return;
    sessionId = localStorage.sessionId = reply.session_id;
    waiting.remove();
    showAnswer(reply.answer, reply.actions);
  } catch (error) {
    if (chatOfThis !== chatNumber) return;
    waiting.remove();
    const retry = el('button', { type: 'button' }, 'Try again');
    const box = show(el('div', { className: 'reply' }, el('p', { className: 'error' }, error.message), retry));
    retry.onclick = () => { box.previousElementSibling.remove(); box.remove(); ask(text); };
  } finally {
    clearTimeout(slow);
    if (chatOfThis === chatNumber) {
      send.disabled = false;
      question.focus();
    }
  }
}

$('form').onsubmit = (event) => {
  event.preventDefault();
  const text = question.value.trim();
  if (!text || send.disabled) return;
  question.value = '';
  question.style.height = '';
  ask(text);
};
question.oninput = () => {
  question.style.height = 'auto';
  question.style.height = `${question.scrollHeight + 2}px`;
};
question.onkeydown = (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    $('form').requestSubmit();
  }
};
$('new').onclick = () => {
  chatNumber += 1;
  send.disabled = false;
  sessionId = null;
  localStorage.removeItem('sessionId');
  [...chat.children].filter((c) => c.id !== 'welcome').forEach((c) => c.remove());
  document.body.classList.remove('chatting', 'show-side');
  question.focus();
};
$('menu').onclick = () => {
  $('menu').setAttribute('aria-expanded', document.body.classList.toggle('show-side'));
};
$('suggestions').append(...SUGGESTIONS.map((text) => el('button', { type: 'button', onclick: () => ask(text) }, text)));

// ── Side panel and start ─────────────────────────────────────────────────
async function loadWorkspace() {
  try {
    const [{ tickets }, { meetings }] = await Promise.all([api('/tickets'), api('/meetings')]);
    const open = tickets.filter((t) => ['open', 'in_progress'].includes(t.status)).reverse();
    $('ticket-count').textContent = `(${open.length})`;
    $('tickets').replaceChildren(...open.slice(0, 6).map((t) =>
      el('li', {}, t.title, el('small', {}, `${t.id}, ${t.priority}, ${t.assignee_name}`))));
    $('meetings').replaceChildren(...meetings.slice(0, 5).map((m) =>
      el('li', {}, m.title, el('small', {}, `${m.date} at ${m.time}, ${m.duration_min} min`))));
    if (!meetings.length) $('meetings').append(el('li', {}, 'Nothing scheduled'));
  } catch { /* the chat shows connection problems */ }
}

async function start() {
  try {
    const h = await api('/health');
    $('status').textContent = `Model: ${h.model}. Demo company data, dated ${h.today}.`;
  } catch (error) {
    $('status').textContent = error.message;
  }
  await loadWorkspace();
  if (sessionId) {
    try {
      const { messages } = await api(`/sessions/${encodeURIComponent(sessionId)}/history`);
      for (const m of messages) m.role === 'user' ? showQuestion(m.content) : showAnswer(m.content, m.actions);
    } catch (error) {
      if (error.status === 404) { sessionId = null; localStorage.removeItem('sessionId'); }
    }
  }
}
start();
