import json
import os
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent import run_live
from core import sample

if not os.getenv('OPENAI_API_KEY'):
    raise SystemExit('Set OPENAI_API_KEY first')
checks=[('Проведи аудит готовности и назови точный индекс.', 'audit'),('Что известно о потере связи? Укажи источник.', 'search'),('Составь тайминг на 3 минуты с резервом.', 'timing'),('Задай один вопрос строгого жюри.', 'jury')]
rows=[]
for question,expected in checks:
    r=run_live(sample(),question,[])
    names=[t['tool'] for t in r['trace']]
    rows.append({'question':question,'expected_tool':expected,'passed':expected in names,'answer':r['answer'],'trace':r['trace']})
print(json.dumps({'model':os.getenv('OPENAI_MODEL','gpt-4o-mini'),'cases':rows},ensure_ascii=False,indent=2))
raise SystemExit(0 if all(r['passed'] for r in rows) else 1)
