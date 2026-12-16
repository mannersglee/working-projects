"""Heading-based TODO records, with metadata and editable Markdown details."""
from datetime import datetime
import re

from ..common.files import revision

TAGS = ('重要紧急', '重要不紧急', '紧急不重要', '不紧急不重要', '无')
ALIASES = {'紧急重要': '重要紧急', '不紧急重要': '重要不紧急', '不重要紧急': '紧急不重要',
           '不重要不紧急': '不紧急不重要'}
STATUSES = ('未完成', '已完成')


def normalize_tag(value):
    if value is None or value == '':
        return '无'
    if not isinstance(value, str):
        raise ValueError('优先级必须是文本或留空。')
    value = value.strip() or '无'
    value = ALIASES.get(value, value)
    if value not in TAGS:
        raise ValueError(f'未知优先级：{value}')
    return value


def normalize_due(value):
    if value is None or value == '':
        return None
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?', value):
        raise ValueError('截止时间请使用 YYYY-MM-DD 或 YYYY-MM-DD HH:MM，或留空。')
    if len(value) == 10:
        datetime.strptime(value, '%Y-%m-%d')
        return value
    return datetime.strptime(value.replace('T', ' '), '%Y-%m-%d %H:%M').isoformat(timespec='minutes')


def structure(text):
    events, fence = [], None
    for index, line in enumerate(text.splitlines()):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if fence:
            continue
        heading = re.match(r'^(#{2,3})\s+(.+?)(?:\s+#+)?\s*$', line)
        if heading:
            events.append((index, len(heading[1]), heading[2].strip()))
    return events


def read_block_tasks(text):
    events = structure(text)
    if not any(level == 2 and title in STATUSES for _, level, title in events):
        return None
    lines = text.splitlines()
    tasks, status = [], None
    version = revision(text)
    for event_index, (start, level, title) in enumerate(events):
        if level == 2:
            status = title if title in STATUSES else None
            continue
        if status is None:
            continue
        end = events[event_index + 1][0] if event_index + 1 < len(events) else len(lines)
        due, tag, description = None, '无', []
        metadata = True
        seen = set()
        for line in lines[start + 1:end]:
            quote = re.fullmatch(r'\s*>\s*(.*?)\s*', line)
            value = quote[1] if quote else ''
            priority = re.fullmatch(r'优先级\s*[:：]\s*(.*)', value)
            deadline = re.fullmatch(r'(?:(?:截止时间|截止日期)\s*[:：]\s*)?(\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?)', value)
            empty_deadline = re.fullmatch(r'(?:截止时间|截止日期)\s*[:：]\s*', value)
            if metadata and (priority or deadline or empty_deadline):
                key = 'tag' if priority else 'due'
                if key in seen:
                    raise ValueError(f'第 {start + 1} 行的任务重复填写了{key}。')
                seen.add(key)
                if priority:
                    tag = normalize_tag(priority[1])
                else:
                    due = normalize_due(deadline[1]) if deadline else None
            elif metadata and (not line.strip() or (quote and not value)):
                continue
            else:
                # Invalid-looking date metadata should not silently become a missing deadline.
                if metadata and quote and re.match(r'(?:截止(?:时间|日期)|\d{4}-\d{2}-\d{2})', value):
                    raise ValueError(f'任务「{title}」的截止时间格式无效。')
                metadata = False
                description.append(line)
        tasks.append({'id': len(tasks) + 1, 'title': title, 'due': due, 'tag': tag,
                      'status': status, 'description': '\n'.join(description).strip(),
                      'format': 'block', 'line': start + 1, 'end_line': end, 'revision': version})
    return tasks


def block_text(title, due, tag, description, newline):
    from ..common.markdown import validate_content

    validate_content(description)
    result = f'### {title}{newline}{newline}'
    metadata = []
    if due:
        metadata.append('> ' + due.replace('T', ' '))
    if tag != '无':
        metadata.append('> 优先级：' + tag)
    if metadata:
        result += (newline + '>' + newline).join(metadata) + newline + newline
    if description:
        result += description.replace('\r\n', '\n').replace('\r', '\n').strip('\n').replace('\n', newline) + newline + newline
    return result


def edit_block(text, tasks, task, action, fields=None, payload=None):
    lines = text.splitlines(keepends=True)
    newline = '\r\n' if '\r\n' in text else '\n'
    if action == 'delete':
        del lines[task['line'] - 1:task['end_line']]
        return ''.join(lines)
    title, due, tag = fields
    description = payload.get('description', task.get('description', '') if task else '')
    if not isinstance(description, str):
        raise ValueError('详细说明必须是 Markdown 文本。')
    status = payload.get('status', task['status'] if task else '未完成')
    if status not in STATUSES:
        raise ValueError('任务状态必须为未完成或已完成。')
    block = block_text(title, due, tag, description, newline)
    if action == 'update' and status == task['status']:
        lines[task['line'] - 1:task['end_line']] = [block]
        return ''.join(lines)
    if task:
        del lines[task['line'] - 1:task['end_line']]
    candidate = ''.join(lines)
    events = structure(candidate)
    section = next((i for i, (_, level, name) in enumerate(events) if level == 2 and name == status), None)
    if section is None:
        prefix = candidate + (newline if candidate and not candidate.endswith('\n') else '')
        return prefix + newline + f'## {status}' + newline + newline + block
    start = events[section][0]
    end = next((line for line, level, _ in events[section + 1:] if level == 2), len(candidate.splitlines()))
    lines = candidate.splitlines(keepends=True)
    prefix = ''.join(lines[:end])
    if prefix and not prefix.endswith('\n'):
        prefix += newline
    return prefix + block + ''.join(lines[end:])
