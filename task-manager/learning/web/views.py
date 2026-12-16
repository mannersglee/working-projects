"""Render page templates and shared fragments, with optional inline export assets."""
import json

from ..config import HOST, TODO_PORT, TEMPLATE_DIR, STATIC_DIR
from ..tasks.format import TAGS

def template(name):
    return (TEMPLATE_DIR / name).read_text(encoding='utf-8')


def render_todo(tasks, version=None, task_format=None, *, inline_assets=False):
    if inline_assets:
        styles = (STATIC_DIR / 'css/todo.css').read_text(encoding='utf-8')
        css = f'<style>{styles}</style>'
        js = '<script>' + (STATIC_DIR / 'js/todo.js').read_text(encoding='utf-8') + '</script>'
    else:
        css = '<link rel="stylesheet" href="/static/css/todo.css">'
        js = '<script src="/static/js/todo.js" defer></script>'
    data = json.dumps(tasks, ensure_ascii=False).replace('<', r'\u003c')
    return (template('todo.html')
            .replace('__TODO_SERVER__', f'{HOST}:{TODO_PORT}')
            .replace('__TODO_REVISION__', version or (tasks[0]['revision'] if tasks else ''))
            .replace('__TODO_FORMAT__', task_format or ('block' if any(task.get('format') == 'block' for task in tasks) else 'list'))
            .replace('__TAG_OPTIONS__', ''.join(f'<option value="{tag}">{tag}</option>' for tag in TAGS))
            .replace('__TODO_CSS__', css)
            .replace('__TODO_JS__', js)
            .replace('__TODO_DATA__', data, 1))
