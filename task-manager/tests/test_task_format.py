"""Heading TODOs retain their sections, details and precise local deadlines."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from learning.common.files import EditConflict, read_source, revision
from learning.tasks.service import create_task, delete_task, update_task
from learning.tasks.parser import read_tasks
from learning.tasks.format import normalize_due

SOURCE = '''# TODO

## 未完成

### Task A

> 2026-12-07 09:30
>
> 优先级：紧急重要

详细说明 **bold**
- This is a detail, not a task.

#### Notes

```markdown
### Not a task
> 2026-12-08
```

### Task B

> 2026-12-08
>
> 优先级：

Keep B description.

## 已完成

### Finished

> 优先级：无

Completed notes.
'''


class TaskFormatTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'TODO.md'
        self.path.write_text(SOURCE, encoding='utf-8', newline='')

    def payload(self, index=0, **changes):
        task = read_tasks(read_source(self.path)[1])[index]
        payload = {key: task[key] for key in ('id', 'revision', 'title', 'due', 'tag')}
        payload.update(changes)
        return payload

    def test_read_new_format_metadata_and_multiline_details(self):
        tasks = read_tasks(SOURCE)
        self.assertEqual([task['title'] for task in tasks], ['Task A', 'Task B', 'Finished'])
        self.assertEqual(tasks[0]['due'], '2026-12-07T09:30')
        self.assertEqual(tasks[0]['tag'], '重要紧急')
        self.assertEqual(tasks[1]['due'], '2026-12-08')
        self.assertEqual(tasks[1]['tag'], '无')
        self.assertEqual(tasks[2]['tag'], '无')
        self.assertEqual(tasks[2]['status'], '已完成')
        self.assertIn('- This is a detail', tasks[0]['description'])
        self.assertIn('### Not a task', tasks[0]['description'])
        self.assertEqual(tasks[2]['description'], 'Completed notes.')

    def test_description_markdown_is_rendered_and_raw_html_is_escaped(self):
        description = ('#### Notes\n\n**Bold** and [reference](https://example.com)\n\n'
                       '- [x] Task\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n\n'
                       '```python\nprint(1)\n```\n\n<script>alert(1)</script>\n\n'
                       '[unsafe](javascript:alert(1))')
        task = read_tasks('## 未完成\n### Render test\n\n' + description)[0]
        html = task['description_html']
        self.assertIn('<strong>Bold</strong>', html)
        self.assertIn('<table>', html)
        self.assertIn('<pre><code', html)
        self.assertIn('checkbox', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('<script>', html)
        self.assertNotIn('href="javascript:', html)

    def test_edit_minute_deadline_and_clear_priority_preserves_other_tasks(self):
        tasks = update_task(self.path, self.payload(title='Renamed', due='2026-12-07T23:59', tag=''))
        self.assertEqual(tasks[0]['due'], '2026-12-07T23:59')
        self.assertEqual(tasks[0]['tag'], '无')
        self.assertEqual(tasks[0]['description'], read_tasks(SOURCE)[0]['description'])
        text = self.path.read_text(encoding='utf-8')
        self.assertIn('> 2026-12-07 23:59', text)
        self.assertEqual(text.split('### Task B', 1)[1], SOURCE.split('### Task B', 1)[1])
        tasks = update_task(self.path, self.payload(due=None, tag=None, description='New **details**'))
        self.assertIsNone(tasks[0]['due'])
        self.assertEqual(tasks[0]['description'], 'New **details**')

    def test_create_places_task_before_completed_section(self):
        tasks = create_task(self.path, {'revision': revision(SOURCE), 'title': 'Created', 'due': '2027-01-05 18:45',
                                        'tag': None, 'description': 'Created details'})
        self.assertEqual([task['title'] for task in tasks], ['Task A', 'Task B', 'Created', 'Finished'])
        self.assertEqual(tasks[2]['due'], '2027-01-05T18:45')
        self.assertEqual(tasks[2]['tag'], '无')
        text = self.path.read_text(encoding='utf-8')
        self.assertLess(text.index('### Created'), text.index('## 已完成'))
        self.assertEqual(text.split('## 已完成')[1], SOURCE.split('## 已完成')[1])

    def test_completion_moves_entire_record_and_can_move_back(self):
        tasks = update_task(self.path, self.payload(status='已完成'))
        self.assertEqual([task['title'] for task in tasks], ['Task B', 'Finished', 'Task A'])
        self.assertEqual(tasks[-1]['status'], '已完成')
        self.assertIn('详细说明', tasks[-1]['description'])
        tasks = update_task(self.path, self.payload(2, status='未完成'))
        self.assertEqual([task['title'] for task in tasks], ['Task B', 'Task A', 'Finished'])
        self.assertEqual(tasks[1]['status'], '未完成')

    def test_delete_removes_whole_block_not_neighbor_or_section(self):
        tasks = delete_task(self.path, self.payload())
        text = self.path.read_text(encoding='utf-8')
        self.assertNotIn('### Task A', text)
        self.assertNotIn('详细说明', text)
        self.assertIn('## 未完成', text)
        self.assertIn('## 已完成', text)
        self.assertEqual(text.split('### Task B', 1)[1], SOURCE.split('### Task B', 1)[1])
        for task in reversed(tasks):
            current = read_tasks(read_source(self.path)[1])
            delete_task(self.path, {'id': current[-1]['id'], 'revision': current[-1]['revision']})
        self.assertEqual(read_tasks(read_source(self.path)[1]), [])
        text = read_source(self.path)[1]
        tasks = create_task(self.path, {'revision': revision(text), 'title': 'Again', 'due': None, 'tag': '无'})
        self.assertEqual(tasks[0]['format'], 'block')
        self.assertIn('### Again', self.path.read_text(encoding='utf-8'))

    def test_invalid_times_and_structural_edits_do_not_write(self):
        for due in ('2026-12-07T24:00', '2026-12-07 09:60', '2026-02-30 12:30', '2026-12-07T09:30:05', '2026-12-07T09:30Z'):
            with self.assertRaises(ValueError):
                update_task(self.path, self.payload(due=due))
            self.assertEqual(self.path.read_text(encoding='utf-8'), SOURCE)
        for description in ('### Injected', '## 已完成', '```\nunclosed', '> 2027-01-01'):
            with self.assertRaises(ValueError):
                update_task(self.path, self.payload(description=description))
            self.assertEqual(self.path.read_text(encoding='utf-8'), SOURCE)
        self.path.write_text(SOURCE + 'External note.\n', encoding='utf-8')
        with self.assertRaises(EditConflict):
            update_task(self.path, dict(self.payload(), revision=revision(SOURCE)))

    def test_priority_omitted_blank_null_and_aliases(self):
        for value in (None, '', ' ', '无'):
            tasks = update_task(self.path, self.payload(tag=value))
            self.assertEqual(tasks[0]['tag'], '无')
        self.assertEqual(normalize_due('2026-12-07 00:01'), '2026-12-07T00:01')
        self.assertEqual(normalize_due('2026-12-07'), '2026-12-07')
        for quote in ('> 2026-12-07 25:00', '> 优先级：Unknown'):
            with self.assertRaises(ValueError):
                read_tasks('## 未完成\n### Invalid\n' + quote)

    def test_crlf_bom_and_duplicate_titles_are_not_merged(self):
        source = '## 未完成\r\n### Same\r\n> 2026-12-07 01:01\r\n\r\n### Same\r\nKeep me\r\n## 已完成\r\n'
        self.path.write_bytes(b'\xef\xbb\xbf' + source.encode())
        tasks = update_task(self.path, self.payload(title='Changed', due='2026-12-07T12:12'))
        self.assertEqual([task['title'] for task in tasks], ['Changed', 'Same'])
        raw = self.path.read_bytes()
        self.assertTrue(raw.startswith(b'\xef\xbb\xbf'))
        self.assertNotIn(b'\n', raw.replace(b'\r\n', b''))
        self.assertIn(b'### Same\r\nKeep me\r\n##', raw)


if __name__ == '__main__':
    unittest.main()
