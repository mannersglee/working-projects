let tasks = JSON.parse(document.getElementById('todo-data').textContent);
let todoRevision = document.getElementById('todo-data').dataset.revision;
let blockFormat = document.getElementById('todo-data').dataset.format === 'block';
function applyTaskState(result) {
  tasks = result.tasks;
  todoRevision = result.revision;
  blockFormat = result.format === 'block';
}
const elements = Object.fromEntries([
  'summary', 'search', 'tasks', 'list-empty', 'range', 'scale', 'timeline',
  'chart', 'chart-axis', 'chart-empty', 'chart-footer', 'legend', 'today-key', 'selection',
  'regenerate', 'regenerate-status', 'regenerate-help', 'tag-filter', 'status-filter',
].map(id => [id, document.getElementById(id)]));

const millisecondsPerDay = 86_400_000;
// UTC day numbers keep the calendar spacing independent of daylight saving changes.
// Map wall-clock dates/minutes to a continuous calendar axis without timezone shifts.
const dayOf = iso => {
  const [calendar, clock = '00:00'] = iso.replace(' ', 'T').split('T');
  const [year, month, day] = calendar.split('-').map(Number);
  const [hour, minute] = clock.split(':').map(Number);
  const date = new Date(0);
  date.setUTCFullYear(year, month - 1, day);
  date.setUTCHours(hour, minute, 0, 0);
  return date.getTime() / millisecondsPerDay;
};
const formatDue = due => due ? due.replace('T', ' ') : '无截止时间';
const compareDeadline = (a, b) => {
  if (!a.due) return b.due ? 1 : 0;
  if (!b.due) return -1;
  return dayOf(a.due) - dayOf(b.due);
};
const now = new Date();
const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / millisecondsPerDay;
let scale = 'week';
let selected = null;
let editingTask = null;
let savingTask = false;
let creatingTask = false;
let deletingTask = false;
const taskDialog = document.getElementById('task-dialog');
const taskField = name => document.getElementById('edit-task-' + name);
const taskEditStatus = document.getElementById('task-edit-status');
const tagClass = tag => ({ '重要紧急': 'urgent-important', '重要不紧急': 'important',
  '紧急不重要': 'urgent', '不紧急不重要': 'routine', '无': 'none' }[tag || '无']);

function openTaskDetails(task) {
  editingTask = task;
  creatingTask = false;
  document.getElementById('task-dialog-kicker').textContent = '任务详情';
  document.getElementById('task-dialog-title').textContent = task.title;
  document.getElementById('task-view-due').textContent = formatDue(task.due);
  document.getElementById('task-view-tag').className = 'tag-badge ' + tagClass(task.tag);
  document.getElementById('task-view-tag').textContent = task.tag || '无';
  document.getElementById('task-view-status').textContent = task.status || '未完成';
  const description = document.getElementById('task-description');
  // Rendered by the same server-side renderer as learning notes; raw HTML is escaped.
  if (task.description_html) description.innerHTML = task.description_html;
  else description.textContent = task.description || '暂无详细说明。点击「编辑任务」补充内容。';
  description.querySelectorAll('a').forEach(link => {
    if (['http:', 'https:'].includes(link.protocol)) {
      link.target = '_blank'; link.rel = 'noopener noreferrer';
    }
  });
  document.getElementById('task-view').hidden = false;
  document.getElementById('task-editor').hidden = true;
  if (!taskDialog.open) taskDialog.showModal();
  document.documentElement.classList.add('task-modal-open');
  document.getElementById('task-detail-scroll').scrollTop = 0;
  document.getElementById('close-task-dialog').focus();
}

function openTaskEditor(task = null) {
  creatingTask = task === null;
  editingTask = task || { revision: todoRevision };
  deletingTask = false;
  document.getElementById('task-dialog-kicker').textContent = creatingTask ? '新建任务' : '编辑任务';
  document.getElementById('task-dialog-title').textContent = creatingTask ? '添加任务' : task.title;
  document.getElementById('task-view').hidden = true;
  document.getElementById('task-editor').hidden = false;
  document.getElementById('task-delete-confirm').hidden = true;
  document.getElementById('delete-task').hidden = creatingTask;
  document.getElementById('delete-task').disabled = location.protocol === 'file:';
  document.getElementById('save-task').textContent = creatingTask ? '添加任务' : '保存修改';
  taskField('title').value = task?.title || '';
  const minutePrecision = Boolean(task?.due?.includes('T'));
  document.getElementById('task-include-time').checked = minutePrecision;
  taskField('due').type = minutePrecision ? 'datetime-local' : 'date';
  taskField('due').step = minutePrecision ? '60' : '1';
  taskField('due').value = task?.due || '';
  taskField('tag').value = task?.tag || '无';
  taskField('status').value = task?.status || '未完成';
  taskField('description').value = task?.description || '';
  document.getElementById('task-details-fields').hidden = !blockFormat;
  const offline = location.protocol === 'file:';
  taskEditStatus.textContent = offline ? '保存修改需要先运行 python app.py，并通过本地服务打开此页。' : '';
  document.getElementById('save-task').disabled = offline;
  if (!taskDialog.open) taskDialog.showModal();
  document.documentElement.classList.add('task-modal-open');
  document.querySelector('.task-form-scroll').scrollTop = 0;
  taskField('title').focus();
}

document.getElementById('edit-task-detail').onclick = () => openTaskEditor(editingTask);
document.getElementById('close-task-dialog').onclick = () => { if (!savingTask) taskDialog.close(); };
taskDialog.addEventListener('close', () => document.documentElement.classList.remove('task-modal-open'));
document.getElementById('task-include-time').onchange = event => {
  const value = taskField('due').value;
  taskField('due').type = event.target.checked ? 'datetime-local' : 'date';
  taskField('due').step = event.target.checked ? '60' : '1';
  taskField('due').value = value ? (event.target.checked ? value.slice(0, 10) + 'T00:00' : value.slice(0, 10)) : '';
};

document.getElementById('add-task').onclick = () => openTaskEditor();
document.getElementById('delete-task').onclick = () => {
  deletingTask = true;
  document.getElementById('task-delete-message').textContent = `确定从 Markdown 中删除「${editingTask.title}」？`;
  document.getElementById('task-delete-confirm').hidden = false;
  document.getElementById('delete-task').hidden = true;
  document.getElementById('save-task').disabled = true;
  document.getElementById('cancel-task-delete').focus();
};
document.getElementById('cancel-task-delete').onclick = () => {
  deletingTask = false;
  document.getElementById('task-delete-confirm').hidden = true;
  document.getElementById('delete-task').hidden = false;
  document.getElementById('save-task').disabled = false;
};
document.getElementById('confirm-task-delete').onclick = () => {
  if (deletingTask) saveTask('delete', { id: editingTask.id, revision: editingTask.revision });
};
document.getElementById('cancel-task-edit').onclick = () => {
  if (creatingTask) taskDialog.close();
  else openTaskDetails(editingTask);
};
taskDialog.addEventListener('cancel', event => { if (savingTask) event.preventDefault(); });
taskDialog.addEventListener('click', event => {
  if (savingTask || event.target !== taskDialog) return;
  const rect = taskDialog.getBoundingClientRect();
  if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) taskDialog.close();
});
document.getElementById('task-editor').addEventListener('submit', async event => {
  event.preventDefault();
  if (!editingTask || deletingTask) return;
  const payload = { id: editingTask.id, revision: editingTask.revision,
    title: taskField('title').value, due: taskField('due').value || null, tag: taskField('tag').value };
  if (blockFormat) {
    payload.description = taskField('description').value;
    payload.status = taskField('status').value;
  }
  await saveTask(creatingTask ? 'create' : 'update', payload);
});

async function saveTask(action, payload) {
  if (savingTask || location.protocol === 'file:') return;
  savingTask = true;
  const controls = [...document.querySelectorAll('#task-editor input, #task-editor select, #task-editor textarea, #task-editor button'), elements.regenerate, document.getElementById('add-task'), document.getElementById('close-task-dialog')];
  controls.forEach(control => { control.disabled = true; });
  taskEditStatus.textContent = '正在保存…';
  try {
    const response = await fetch('/api/todos/' + action, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || '保存失败');
    applyTaskState(result);
    selected = null;
    if (action === 'create') {
      elements.search.value = '';
      elements['tag-filter'].value = '';
      elements['status-filter'].value = payload.status || '未完成';
      selected = null;
    }
    render();
    taskDialog.close();
    elements['regenerate-status'].textContent = action === 'delete' ? '任务已从 Markdown 删除。' : '任务已保存到 Markdown。';
  } catch (error) {
    taskEditStatus.textContent = `保存失败：${error.message}`;
  } finally {
    savingTask = false;
    controls.forEach(control => { control.disabled = false; });
    document.getElementById('save-task').disabled = deletingTask;
  }
}

function node(tag, className, text = '') {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = text;
  return element;
}

function taskButton(task, className) {
  const button = node('button', className);
  button.type = 'button';
  button.dataset.task = task.id;
  if (className === 'milestone') button.setAttribute('aria-describedby', 'chart-instructions');
  else button.setAttribute('aria-haspopup', 'dialog');
  button.setAttribute('aria-label', `${task.title}，${formatDue(task.due)}，优先级${task.tag || '无'}，${task.status || '未完成'}`);
  return button;
}

function showSelection() {
  document.querySelectorAll('[data-task]').forEach(button => {
    const active = Number(button.dataset.task) === selected;
    button.setAttribute('aria-pressed', active);
    button.closest('.chart-row')?.classList.toggle('active', active);
  });
  const task = tasks.find(item => item.id === selected);
  elements.selection.textContent = task ? `${task.title} · ${formatDue(task.due)} · ${task.tag || '无'}` : '';
  elements['chart-footer'].hidden = elements.legend.hidden && !task;
}

function taskCell(task, index) {
  const cell = node('div', 'chart-name task-cell');
  const button = taskButton(task, 'task');
  button.title = `${task.title}\n${formatDue(task.due)} · ${task.tag || '无'} · ${task.status || '未完成'}`;
  const dateLabel = node(task.due ? 'time' : 'span', 'meta', formatDue(task.due));
  if (task.due) dateLabel.dateTime = task.due;
  dateLabel.append(node('span', 'tag-badge ' + tagClass(task.tag), task.tag || '无'));
  dateLabel.append(node('span', 'task-status', task.status || '未完成'));
  button.append(node('span', 'ordinal', String(index + 1)), node('span', 'name', task.title), dateLabel);
  cell.append(button);
  return cell;
}

function renderTimeline(visible, dated) {
  elements.timeline.hidden = !visible.length;
  elements['chart-empty'].hidden = !visible.length || dated.length > 0;
  elements.scale.hidden = !dated.length;
  elements.legend.hidden = !dated.length;
  elements.range.hidden = !dated.length;
  elements['chart-axis'].replaceChildren();
  elements.tasks.replaceChildren();
  elements['list-empty'].textContent = tasks.length ? '没有匹配的任务。' : '暂无任务，点击「添加」开始。';
  elements['list-empty'].hidden = visible.length > 0;
  if (!visible.length) return;

  const first = dated.length ? Math.floor(dayOf(dated[0].due)) : today;
  const last = dated.length ? Math.floor(dayOf(dated.at(-1).due)) : today;
  const mondayOffset = (((first - 2 + 3) % 7) + 7) % 7;
  const start = first - 2 - mondayOffset;
  const span = Math.max(7, last + 3 - start);
  const dayStep = scale === 'day' ? 1 : 7;
  const step = dayStep * Math.max(1, Math.ceil(span / (dayStep * 360)));
  const position = day => `${(day - start) / span * 100}%`;
  const todayVisible = dated.length > 0 && today >= start && today < start + span;

  elements.range.textContent = dated.length ? `${formatDue(dated[0].due)} 至 ${formatDue(dated.at(-1).due)}` : '';
  elements['today-key'].hidden = !todayVisible;
  elements.chart.style.setProperty('--plot-width', `${Math.max(470, Math.min(20_000, span * (scale === 'day' ? 46 : 13)))}px`);
  elements.chart.style.setProperty('--tick-size', `${step / span * 100}%`);

  function makeTrack() {
    const track = node('div', 'track');
    if (todayVisible) {
      const line = node('span', 'today-line');
      line.style.left = position(today);
      line.setAttribute('aria-hidden', 'true');
      track.append(line);
    }
    return track;
  }

  const axis = node('div', 'chart-row axis');
  const axisTrack = makeTrack();
  for (let day = start; dated.length && day < start + span; day += step) {
    const date = new Date(day * millisecondsPerDay);
    const label = node('span', 'tick-label', `${date.getUTCMonth() + 1}/${date.getUTCDate()}`);
    label.style.left = position(day);
    axisTrack.append(label);
  }
  if (!dated.length) axisTrack.append(node('span', 'axis-empty', '暂无截止时间'));
  axis.append(node('span', 'chart-name', '按截止时间排序'), axisTrack);
  elements['chart-axis'].append(axis);

  for (const [index, task] of visible.entries()) {
    const row = node('li', 'chart-row');
    row.dataset.chartTask = task.id;
    const track = makeTrack();
    if (task.due) {
      const marker = taskButton(task, 'milestone');
      marker.classList.add(tagClass(task.tag));
      marker.title = `${formatDue(task.due)} · ${task.title} · ${task.tag || '无'}`;
      marker.style.left = position(dayOf(task.due));
      track.append(marker);
    } else {
      track.append(node('span', 'undated-task', '未设置截止时间'));
    }
    row.append(taskCell(task, index), track);
    elements.tasks.append(row);
  }
}

function render() {
  const query = elements.search.value.trim().toLowerCase();
  const matches = task => `${task.title} ${formatDue(task.due)} ${task.tag || '无'} ${task.description || ''}`.toLowerCase().includes(query)
    && (!elements['tag-filter'].value || (task.tag || '无') === elements['tag-filter'].value)
    && (!elements['status-filter'].value || task.status === elements['status-filter'].value);
  const visible = tasks.filter(matches).sort(compareDeadline);
  const dated = visible.filter(task => task.due);
  if (!visible.some(task => task.id === selected)) selected = null;
  elements.summary.textContent = `${visible.length} / ${tasks.length} 项任务 · ${visible.filter(task => task.due).length} 项有截止日期`;
  renderTimeline(visible, dated);
  showSelection();
}

if (location.protocol === 'file:') {
  elements.regenerate.setAttribute('aria-controls', 'regenerate-help');
  elements.regenerate.setAttribute('aria-expanded', 'false');
}
elements.regenerate.addEventListener('click', async () => {
  if (location.protocol === 'file:') {
    const help = elements['regenerate-help'];
    help.hidden = !help.hidden;
    elements.regenerate.setAttribute('aria-expanded', String(!help.hidden));
    return;
  }
  const status = elements['regenerate-status'];
  elements.regenerate.disabled = true;
  status.textContent = '正在重新生成…';
  try {
    const response = await fetch('/api/todos/regenerate', {
      method: 'POST', headers: { 'X-Todo-Action': 'regenerate' },
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    applyTaskState(result);
    selected = null;
    render();
    status.textContent = `已更新看板，共 ${tasks.length} 项任务。`;
  } catch (error) {
    status.textContent = `重新生成失败：${error.message}`;
  } finally {
    elements.regenerate.disabled = false;
  }
});

elements.search.addEventListener('input', render);
elements['tag-filter'].addEventListener('change', render);
elements['status-filter'].addEventListener('change', render);
elements.scale.addEventListener('click', event => {
  const button = event.target.closest('[data-scale]');
  if (!button || scale === button.dataset.scale) return;
  const scrollRatio = elements.timeline.scrollLeft / elements.chart.offsetWidth;
  scale = button.dataset.scale;
  elements.scale.querySelectorAll('button').forEach(option => option.setAttribute('aria-pressed', option === button));
  render();
  elements.timeline.scrollLeft = scrollRatio * elements.chart.offsetWidth;
});

const board = document.getElementById('task-board');
const splitter = document.getElementById('task-list-splitter');
const splitStorageKey = 'working-projects.todo-list-ratio';
const defaultListWidth = parseFloat(getComputedStyle(board).getPropertyValue('--name-width')) || 315;
let listRatio = defaultListWidth / Math.max(board.clientWidth, 1);
let draggingPointer = null;
try {
  const saved = Number(localStorage.getItem(splitStorageKey));
  if (Number.isFinite(saved) && saved > 0 && saved < 1) listRatio = saved;
} catch { /* Saving the split preference is optional. */ }

function setListRatio(value, persist = false) {
  const total = board.clientWidth;
  if (!total) return;
  const minimum = Math.min(120, total * 0.4);
  const maximum = total - Math.min(160, total * 0.4);
  const width = Math.round(Math.max(minimum, Math.min(maximum, value * total)));
  listRatio = width / total;
  board.style.setProperty('--name-width', `${width}px`);
  const percent = Math.round(listRatio * 100);
  splitter.setAttribute('aria-valuemin', String(Math.ceil(minimum / total * 100)));
  splitter.setAttribute('aria-valuemax', String(Math.floor(maximum / total * 100)));
  splitter.setAttribute('aria-valuenow', String(percent));
  splitter.setAttribute('aria-valuetext', `任务列表 ${percent}%，甘特图 ${100 - percent}%`);
  if (persist) {
    try { localStorage.setItem(splitStorageKey, String(listRatio)); } catch { /* Optional preference. */ }
  }
}

splitter.addEventListener('pointerdown', event => {
  if (event.button !== 0) return;
  event.preventDefault();
  draggingPointer = event.pointerId;
  splitter.setPointerCapture(event.pointerId);
  document.documentElement.classList.add('board-resizing');
});
splitter.addEventListener('pointermove', event => {
  if (draggingPointer !== event.pointerId) return;
  const left = board.getBoundingClientRect().left + board.clientLeft;
  setListRatio((event.clientX - left) / board.clientWidth);
});
function finishSplit(event) {
  if (draggingPointer !== event.pointerId) return;
  if (event.type === 'pointerup') setListRatio(listRatio, true);
  draggingPointer = null;
  document.documentElement.classList.remove('board-resizing');
  if (splitter.hasPointerCapture(event.pointerId)) splitter.releasePointerCapture(event.pointerId);
}
splitter.addEventListener('pointerup', finishSplit);
splitter.addEventListener('pointercancel', finishSplit);
splitter.addEventListener('lostpointercapture', finishSplit);
splitter.addEventListener('keydown', event => {
  const step = event.shiftKey ? 0.05 : 0.02;
  const values = { ArrowLeft: listRatio - step, ArrowRight: listRatio + step, Home: 0, End: 1 };
  if (!(event.key in values)) return;
  event.preventDefault();
  setListRatio(values[event.key], true);
});
splitter.addEventListener('dblclick', () => setListRatio(defaultListWidth / board.clientWidth, true));
if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => setListRatio(listRatio)).observe(board);
else window.addEventListener('resize', () => setListRatio(listRatio));
setListRatio(listRatio);

document.querySelector('.panels').addEventListener('click', event => {
  const button = event.target.closest('[data-task], [data-chart-task]');
  if (!button) return;
  const id = Number(button.dataset.task || button.dataset.chartTask);
  selected = id;
  showSelection();
  const task = tasks.find(task => task.id === id);
  if (task && (button.classList.contains('task') || event.detail === 0)) openTaskDetails(task);
});

document.querySelector('.timeline').addEventListener('dblclick', event => {
  const row = event.target.closest('[data-chart-task]');
  if (!row) return;
  const task = tasks.find(task => task.id === Number(row.dataset.chartTask));
  if (task) openTaskDetails(task);
});

render();
