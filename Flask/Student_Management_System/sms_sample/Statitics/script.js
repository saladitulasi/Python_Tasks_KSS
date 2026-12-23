const API = 'http://127.0.0.1:5000/api/students';
const $ = (id) => document.getElementById(id);
let students = [], filter = 'all', editing = null;

async function request(url, method = 'GET', body) {
  $('message').textContent = '';
  try {
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: body && JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(typeof err.detail === 'string' ? err.detail : 'Check the details and try again');
    }
    return res.status === 204 ? true : await res.json();
  } catch (e) {
    $('message').textContent = e.message;
    return null;
  }
}

async function load() {
  students = (await request(API)) || [];
  render();
}

function button(label, className, title, onClick) {
  const b = document.createElement('button');
  b.textContent = label;
  b.className = 'icon-btn ' + className;
  b.title = title;
  b.onclick = onClick;
  return b;
}

function render() {
  const shown = students.filter((s) =>
    filter === 'all' || (filter === 'completed') === s.completed);
  $('list').replaceChildren(...shown.map((s) => {
    const li = document.createElement('li');
    li.className = 'task-item' + (s.completed ? ' completed' : '');

    const text = document.createElement('div');
    text.className = 'task-text';
    const name = document.createElement('strong');
    name.textContent = s.name;
    const info = document.createElement('small');
    info.textContent = `${s.course} | ${s.email}`;
    text.append(name, info);

    const toggle = button(s.completed ? '✔' : '○', 'check-btn', 'Toggle completed', async () => {
      if (await request(`${API}/${s.id}`, 'PUT', { ...s, completed: !s.completed })) load();
    });
    const actions = document.createElement('div');
    actions.className = 'task-actions';
    actions.append(
      button('✎', 'edit-btn', 'Edit', () => openModal(s)),
      button('✕', 'delete-btn', 'Delete', async () => {
        if (confirm(`Delete ${s.name}?`) && await request(`${API}/${s.id}`, 'DELETE')) load();
      }),
    );
    li.append(toggle, text, actions);
    return li;
  }));
  $('empty').hidden = shown.length > 0;
}

function openModal(s) {
  editing = s;
  ['name', 'email', 'course'].forEach((k) => ($('edit-' + k).value = s[k]));
  $('modal').classList.add('visible');
}

const closeModal = () => $('modal').classList.remove('visible');
const values = (prefix) => Object.fromEntries(
  ['name', 'email', 'course'].map((k) => [k, $(prefix + k).value.trim()]));

$('student-form').onsubmit = async (e) => {
  e.preventDefault();
  if (await request(API, 'POST', values(''))) {
    e.target.reset();
    load();
  }
};

$('edit-form').onsubmit = async (e) => {
  e.preventDefault();
  const body = { ...values('edit-'), completed: editing.completed };
  if (await request(`${API}/${editing.id}`, 'PUT', body)) {
    closeModal();
    load();
  } else {
    alert($('message').textContent);
  }
};

$('cancel').onclick = closeModal;

document.querySelectorAll('.filter-btn').forEach((b) => {
  b.onclick = () => {
    document.querySelector('.filter-btn.active').classList.remove('active');
    b.classList.add('active');
    filter = b.dataset.filter;
    render();
  };
});

load();
