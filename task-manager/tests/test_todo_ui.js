// Exercise the event contract without opening or modifying a real task.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const source = fs.readFileSync(require('node:path').join(__dirname, '../web/static/js/todo.js'), 'utf8');
const start = source.indexOf("document.querySelector('.panels').addEventListener('click'");
const code = source.slice(start, source.lastIndexOf('render();'));
const listeners = {};
const opened = [];
const task = { id: 7, title: 'Task' };
const document = { querySelector: selector => ({ addEventListener: (name, fn) => { listeners[selector + ':' + name] = fn; } }) };
const result = new Function('document', 'opened', 'task', `
  const tasks = [task]; let selected = null; let highlighted = 0;
  const showSelection = () => { highlighted++; };
  const openTaskDetails = task => opened.push(task);
  ${code}
  return { get selected() { return selected; }, get highlighted() { return highlighted; } };
`)(document, opened, task);
const marker = { dataset: { task: '7' }, classList: { contains: () => false } };
const row = { dataset: { chartTask: '7' }, classList: { contains: () => false } };
const listTask = { dataset: { task: '7' }, classList: { contains: name => name === 'task' } };
const click = (target, detail = 1) => listeners['.panels:click']({ target: { closest: () => target }, detail });
click(marker);
assert.equal(result.selected, 7);
assert.equal(result.highlighted, 1);
assert.equal(opened.length, 0, 'A single chart click must only select');
click(row);
assert.equal(opened.length, 0, 'A row click must only select');
listeners['.timeline:dblclick']({ target: { closest: () => row } });
assert.deepEqual(opened, [task], 'Double-click must open the matching task');
click(listTask);
assert.equal(opened.length, 2, 'A list click must open task details');
click(marker, 0);
assert.equal(opened.length, 3, 'Keyboard activation must open task details');
assert.ok(!source.includes("node('button', 'edit-task'"), 'No independent list edit buttons');
console.log('PASS chart selection, double-click, list click and keyboard task details');
