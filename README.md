# working-projects

## 任务管理快速启动

安装 Python 3.10+ 后，在本地双击 [task-manager/start.cmd](task-manager/start.cmd)，再点击 **[打开任务看板](http://127.0.0.1:8765/)**。首次启动时脚本会按需安装依赖。

也可以在仓库根目录运行以下命令。

```powershell
python -m pip install -r task-manager/requirements.txt
python task-manager/app.py
```

以后只需运行第二条命令，按 Ctrl+C 停止。

[任务清单](task-manager/data/TODO.md) · [操作与离线导出说明](task-manager/README.md)

## 项目维护

用于整理进行中的项目、项目文档和后续任务。

- 新项目可以在独立目录中记录目标、当前进展和下一步。
- 项目维护流程见 [SKILL.md](SKILL.md)。
