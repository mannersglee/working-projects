"""Validated task creation, updates, and deletion."""
from collections import Counter
from ..common.files import check_revision, read_source, single_line, write_checked
from .format import edit_block, normalize_due, normalize_tag, read_block_tasks
from .parser import TASK, read_tasks


def task_fields(payload):
    title = single_line(payload.get('title'), '任务名称')
    due = normalize_due(payload.get('due'))
    tag = normalize_tag(payload.get('tag'))
    return title, due, tag


def mutate_task(source, payload, reference=None, action='update'):
    raw, text = read_source(source)
    check_revision(text, payload.get('revision'))
    tasks = read_tasks(text, reference)
    if read_block_tasks(text) is not None:
        task = None if action == 'create' else next((item for item in tasks if type(payload.get('id')) is int and item['id'] == payload['id']), None)
        if action != 'create' and task is None:
            raise ValueError('未找到该任务，请重新生成后再操作。')
        fields = None if action == 'delete' else task_fields(payload)
        candidate = edit_block(text, tasks, task, action, fields, payload)
        updated = read_tasks(candidate, reference)
        expected_count = len(tasks) + (1 if action == 'create' else -1 if action == 'delete' else 0)
        if len(updated) != expected_count:
            raise ValueError('修改会影响其他任务，请检查 Markdown 标题。')
        expected = [item for item in tasks if task is None or item['id'] != task['id']]
        if fields is not None:
            expected.append({'title': fields[0], 'due': fields[1], 'tag': fields[2],
                             'status': payload.get('status', task['status'] if task else '未完成'),
                             'description': payload.get('description', task['description'] if task else '').replace('\r\n', '\n').replace('\r', '\n').strip()})
        def signature(items):
            return Counter(tuple(item[key] for key in ('title', 'due', 'tag', 'status', 'description')) for item in items)
        if signature(updated) != signature(expected):
            raise ValueError('任务名称或详细说明包含元数据格式，请检查输入。')
        write_checked(source, candidate, raw)
        return updated
    lines = text.splitlines(keepends=True)
    if action == 'create':
        prefix = f'{len(tasks) + 1}. '
        ending = '\r\n' if '\r\n' in text else '\n'
        index = len(tasks)
    else:
        task = next((task for task in tasks if type(payload.get('id')) is int and task['id'] == payload['id']), None)
        if task is None:
            raise ValueError('未找到该任务，请重新生成后再操作。')
        original = lines[task['line'] - 1]
        prefix = TASK.fullmatch(original.rstrip('\r\n'))['prefix']
        ending = '\r\n' if original.endswith('\r\n') else '\n' if original.endswith('\n') else ''
        index = task['id'] - 1
    if action == 'delete':
        del lines[task['line'] - 1]
        candidate = ''.join(lines)
        updated = read_tasks(candidate, reference)
        if len(updated) != len(tasks) - 1:
            raise ValueError('删除会影响其他任务，请检查 Markdown 格式。')
    else:
        title, due, tag = task_fields(payload)
        line = prefix + title + (f'（{due}）' if due else '')
        if tag != '无':
            line += f' <!-- tag:{tag} -->'
        if action == 'create':
            separator = '' if not text or text.endswith(('\n', '\r')) else ending
            candidate = text + separator + line + ending
        else:
            lines[task['line'] - 1] = line + ending
            candidate = ''.join(lines)
        updated = read_tasks(candidate, reference)
        expected_count = len(tasks) + (action == 'create')
        if len(updated) != expected_count or index >= len(updated):
            raise ValueError('无法添加任务，请检查文件末尾是否有未闭合的代码块。')
        edited = updated[index]
        if (edited['title'], edited['due'], edited['tag']) != (title, due, tag):
            raise ValueError('任务名称包含日期或标签格式，请将它们填入对应字段。')
    write_checked(source, candidate, raw)
    return updated


def update_task(source, payload, reference=None):
    return mutate_task(source, payload, reference)


def create_task(source, payload, reference=None):
    return mutate_task(source, payload, reference, action='create')


def delete_task(source, payload, reference=None):
    return mutate_task(source, payload, reference, action='delete')


