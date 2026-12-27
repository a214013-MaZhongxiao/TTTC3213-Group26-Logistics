"""Summarise local task logs without dumping environment variables or review text."""
from pathlib import Path
import json
import re

root = Path('data/logs/dag_id=delivery_performance')
runs = list(root.glob('run_id=*'))
if not runs:
    print('No tasks started yet. Try bash project.sh status')
else:
    latest = max(runs, key=lambda d: d.stat().st_mtime)
    print(latest.name)
    for task in sorted(latest.glob('task_id=*'), key=lambda d:d.stat().st_mtime):
        files = list(task.glob('attempt=*.log'))
        if not files:
            continue
        log = max(files,key=lambda p:p.stat().st_mtime)
        messages = [line.split('INFO - ',1)[-1] for line in log.read_text(errors='replace').splitlines()
                    if 'subprocess.py' in line and 'INFO - ' in line and 'Running command' not in line]
        label = 'running'
        if messages and 'return code' in messages[-1]:
            label = 'OK' if messages[-1].endswith('code 0') else 'failed'
        print(task.name[8:], log.stem, label)
        if label != 'OK':
            for line in messages[-6:]:
                if not re.search('password|postgresql://|token=|secret|https://',line,re.I):
                    print('  ',re.sub('[a-f0-9]{40,}', '[redacted]',line)[:140])
result=Path('data/dbt_target/run_results.json')
if result.exists():
    results=json.loads(result.read_text())['results']
    print('dbt',sum(r['status']=='pass' for r in results),'tests passed,',
          sum(r['status']=='success' for r in results),'models built')
