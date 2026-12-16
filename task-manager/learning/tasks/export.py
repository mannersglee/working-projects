"""Generate a portable HTML dashboard with all assets embedded."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from ..common.files import read_source, revision
from ..web.views import render_todo
from .format import read_block_tasks
from .parser import read_tasks


def render_html(tasks, version=None, task_format=None):
    return render_todo(tasks, version, task_format, inline_assets=True)


def generate(source: Path, output: Path, reference=None) -> list:
    output.parent.mkdir(parents=True, exist_ok=True)
    text = read_source(source)[1]
    tasks = read_tasks(text, reference)
    html = render_html(tasks, revision(text), 'block' if read_block_tasks(text) is not None else 'list')
    # Publish the complete page at once so readers never get a partial file.
    file = NamedTemporaryFile(dir=output.parent, mode="w", encoding="utf-8", delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(html)
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return tasks


