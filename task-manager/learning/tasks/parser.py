"""Read heading-based tasks and compatible legacy task lists."""
from datetime import date
import re
from ..common.files import revision
from .format import normalize_due, normalize_tag, read_block_tasks


TASK = re.compile(r"^(?P<prefix>\s*(?:\d+[.)]|[-*+])\s+(?:\[[ xX]\]\s+)?)(?P<title>\S.*)$")
TAG = re.compile(r'\s*<!--\s*tag:(.*?)\s*-->\s*$')
DEADLINE = re.compile(
    r"^(?P<title>.+?)\s*[（(]\s*"
    r"(?P<due>[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[ T][0-9]{2}:[0-9]{2})?|[0-9]{1,2}\.[0-9]{1,2})"
    r"\s*[）)]?\s*$"
)
LEGACY_CHART = re.compile(
    r"^<!-- TODO-GANTT reference=(?P<reference>\d{4}-\d{2}-\d{2}) -->\n"
    r".*?^<!-- /TODO-GANTT -->(?:\n|\Z)",
    re.MULTILINE | re.DOTALL,
)
def parse_due(value: str, reference: date) -> date:
    if "-" in value:
        return date.fromisoformat(value)

    month, day = map(int, value.split("."))
    candidates = []
    for year in range(reference.year - 1, reference.year + 2):
        try:
            candidates.append(date(year, month, day))
        except ValueError:
            continue
    if not candidates:
        raise ValueError(f"无效日期 {value}，请检查月日或填写完整日期。")
    return min(candidates, key=lambda candidate: abs(candidate - reference))


def read_tasks(source: str, reference=None) -> list:
    blocks = read_block_tasks(source)
    if blocks is not None:
        return render_descriptions(blocks)
    previous = LEGACY_CHART.search(source)
    if reference is None:
        reference = date.fromisoformat(previous["reference"]) if previous else date.today()

    tasks = []
    version = revision(source)
    masked = LEGACY_CHART.sub(lambda match: '\n' * match[0].count('\n'), source)
    fence = None
    for line_no, line in enumerate(masked.splitlines(), 1):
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
        match = TASK.fullmatch(line)
        if not match:
            continue
        title = match["title"].strip()
        tag = '无'
        tag_match = TAG.search(title)
        if tag_match:
            tag = normalize_tag(tag_match[1])
            title = title[:tag_match.start()].strip()
        deadline = DEADLINE.fullmatch(title)
        due = None
        if deadline:
            title = deadline["title"].strip()
            value = deadline["due"]
            due = normalize_due(value) if "-" in value else parse_due(value, reference).isoformat()
        tasks.append({"id": len(tasks) + 1, "title": title, "due": due, 'tag': tag,
                      'line': line_no, 'revision': version, 'format': 'list',
                      'status': '已完成' if re.search(r'\[[xX]\]', match['prefix']) else '未完成', 'description': ''})
    return render_descriptions(tasks)


def render_descriptions(tasks):
    from ..common.markdown import render_markdown

    for task in tasks:
        task['description_html'] = render_markdown(task.get('description', ''))
    return tasks


