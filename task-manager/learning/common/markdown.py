"""Safe Markdown rendering and editable-body validation."""
import re
import mistune


def render_markdown(text):
    # Escape embedded HTML; the renderer also blocks harmful link protocols.
    renderer = mistune.create_markdown(escape=True, plugins=['table', 'strikethrough', 'task_lists', 'url'])
    return renderer(text)


def validate_content(content):
    fence = None
    for line in content.splitlines():
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence):
                fence = None
            continue
        if not fence and re.match(r'^#{1,3}\s+', line):
            raise ValueError('正文请使用四级及以下标题；任务名称和状态由页面管理。')
    if fence:
        raise ValueError('Markdown 代码块必须闭合。')


