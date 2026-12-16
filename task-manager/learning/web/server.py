"""Local dashboard and task editing API."""
from http.server import BaseHTTPRequestHandler
import json
import threading
from urllib.parse import urlparse

from ..tasks.export import generate
from ..tasks.parser import read_tasks
from ..tasks.service import create_task, delete_task, update_task
from ..common.files import EditConflict, read_source, revision
from ..tasks.format import read_block_tasks
from ..config import STATIC_DIR
from .views import render_todo

ASSETS = {
    '/static/css/todo.css': (STATIC_DIR / 'css/todo.css', 'text/css'),
    '/static/js/todo.js': (STATIC_DIR / 'js/todo.js', 'text/javascript'),
}


def make_handler(todo_source, todo_output, todo_reference=None):
    todo_lock = threading.Lock()

    def task_state():
        text = read_source(todo_source)[1]
        return {'tasks': read_tasks(text, todo_reference), 'revision': revision(text),
                'format': 'block' if read_block_tasks(text) is not None else 'list'}

    class Handler(BaseHTTPRequestHandler):
        def send(self, payload, content_type='application/json; charset=utf-8', status=200):
            body = payload if isinstance(payload, bytes) else payload.encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(body)

        def json(self, payload, status=200):
            self.send(json.dumps(payload, ensure_ascii=False), status=status)

        def do_GET(self):
            url = urlparse(self.path)
            try:
                if url.path in ASSETS:
                    path, content_type = ASSETS[url.path]
                    self.send(path.read_text(encoding='utf-8'), content_type + '; charset=utf-8')
                elif url.path in ('/', '/todo', '/TODO/TODO.html'):
                    state = task_state()
                    self.send(render_todo(state['tasks'], state['revision'], state['format']), 'text/html; charset=utf-8')
                elif url.path == '/api/todos':
                    self.json(task_state())
                else:
                    self.json({'error': 'Not found'}, status=404)
            except (ValueError, OSError) as exc:
                self.json({'error': str(exc)}, status=400)

        def do_POST(self):
            if self.path not in ('/api/todos/regenerate', '/api/todos/update',
                                 '/api/todos/create', '/api/todos/delete'):
                self.json({'error': 'Not found'}, status=404)
                return
            origin = self.headers.get('Origin')
            host = self.headers.get('Host', '')
            if urlparse('//' + host).hostname not in ('127.0.0.1', 'localhost') or (origin and origin != 'http://' + host):
                self.json({'error': 'Origin rejected'}, status=403)
                return
            try:
                if self.path != '/api/todos/regenerate':
                    payload = self.read_json()
                    with todo_lock:
                        action = {'/api/todos/update': update_task, '/api/todos/create': create_task,
                                  '/api/todos/delete': delete_task}[self.path]
                        action(todo_source, payload, todo_reference)
                        state = task_state()
                    self.json(state)
                else:
                    with todo_lock:
                        generate(todo_source, todo_output, todo_reference)
                        state = task_state()
                    self.json(state)
            except EditConflict as exc:
                self.json({'error': str(exc)}, status=409)
            except (ValueError, OSError) as exc:
                self.json({'error': str(exc)}, status=400)

        def read_json(self):
            if self.headers.get_content_type() != 'application/json':
                raise ValueError('请使用 JSON 提交修改。')
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 2 * 1024 * 1024:
                raise ValueError('修改内容为空或超过 2 MB。')
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError('修改内容必须是 JSON 对象。')
            return payload

        def do_HEAD(self):
            self.do_GET()

    return Handler

