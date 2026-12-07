import json
import re
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import sample, search

QUERIES = [
    ('потеря связи','D2'),('компоненты системы журнал рейсов','D2'),
    ('стоимость трудозатраты','D4'),('назёмное сравнение 120 минут','D4'),
    ('грузоподъёмность 5 кг','D3'),('демонстрация допустимого маршрута','D3'),
    ('диспетчер заявки','D1'),('количественный спрос','D1'),
    ('обледенение и ветер','D5'),('критерии остановки пилота','D5')]


def baseline(case,query):
    q=set(re.findall(r'\w+',query.lower().replace('ё','е')))
    results=[]
    for doc in case['documents']:
        words=set(re.findall(r'\w+',(doc['title']+' '+doc['text']).lower().replace('ё','е')))
        results.append((len(q&words),doc['id']))
    return [d for s,d in sorted(results,key=lambda x:-x[0]) if s>0][:3]


def main():
    case=sample();rows=[]
    for q,expected in QUERIES:
        a=[d['id'] for d in search(case,q)];b=baseline(case,q)
        rows.append({'query':q,'expected':expected,'tfidf_trigram':a,'exact_words':b})
    metrics={}
    for method in ('tfidf_trigram','exact_words'):
        metrics[method]={'hit_at_1':sum(r[method][:1]==[r['expected']] for r in rows)/len(rows),'hit_at_3':sum(r['expected'] in r[method] for r in rows)/len(rows)}
    print(json.dumps({'dataset':'10 authored synthetic queries; not held-out','metrics':metrics,'rows':rows},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
