import copy
import json
import pytest
from fastapi.testclient import TestClient
from core import sample, audit, search, timing, jury, validate_case
from agent import nodes, initial, run_demo, execute
from app import app


def test_score():
    a=audit(sample())
    assert a['score']==55 and a['maximum']==100
    assert a['gaps'][0]['priority']==12.5


def test_all_confirmed():
    c=sample()
    for r in c['criteria']:
        for x in r['checks']:
            x.update(state='confirmed',source='D1')
    assert audit(c)['score']==100
    assert not audit(c)['gaps']


def test_all_missing():
    c=sample()
    for r in c['criteria']:
        for x in r['checks']:
            x.update(state='missing',source='')
    assert audit(c)['score']==0


@pytest.mark.parametrize('q,expected',[('потеря связи','D2'),('стоимость трудозатраты','D4'),('грузоподъёмность 5 кг','D3'),('диспетчер заявки','D1')])
def test_search(q,expected):
    assert search(sample(),q)[0]['id']==expected


def test_no_match():
    assert search(sample(),'zzzzzzzz')==[]


@pytest.mark.parametrize('minutes',[1,3,5,7.5,20])
def test_timing(minutes):
    t=timing(minutes)
    assert sum(s['seconds'] for s in t['sections'])+t['reserve']==t['total']==round(minutes*60)


@pytest.mark.parametrize('minutes',[0,21,'3',True])
def test_invalid_timing(minutes):
    with pytest.raises(ValueError): timing(minutes)


def test_jury():
    assert jury(sample())['gap']==audit(sample())['gaps'][0]


def test_invalid_source():
    c=sample();c['criteria'][0]['checks'][0]['source']='bad'
    with pytest.raises(ValueError):validate_case(c)


def test_duplicates():
    c=sample();c['documents'].append(c['documents'][0])
    with pytest.raises(ValueError):validate_case(c)


def test_skill_traversal():
    assert 'error' in execute(sample(),'skill',{'name':'../core'})


def test_demo_modes():
    for question, tool in [('аудит','audit'),('жюри','jury'),('тайминг на 3 минуты','timing'),('потеря связи','search')]:
        r=run_demo(sample(),question)
        assert r['answer'] and tool in [t['tool'] for t in r['trace']]


def test_agent_tool_feedback():
    def fake(messages):
        if messages[-1]['role']=='tool':
            assert json.loads(messages[-1]['content'])['score']==55
            return {'role':'assistant','content':'55 из 100'}
        return {'role':'assistant','content':None,'tool_calls':[{'id':'one','type':'function','function':{'name':'audit','arguments':'{}'}}]}
    think,act=nodes(sample(),fake)
    s=initial('Оцени',[]);s.update(think(s));s.update(act(s));s.update(think(s))
    assert s['answer']=='55 из 100' and len(s['trace'])==1


def test_agent_invalid_json():
    think,act=nodes(sample(),lambda _: {'role':'assistant','tool_calls':[{'id':'one','function':{'name':'audit','arguments':'not json'}}]})
    s=initial('x',[]);s.update(think(s));s.update(act(s));assert 'error' in s['trace'][0]['result']


def test_agent_budget():
    think,_=nodes(sample(),lambda _: pytest.fail('limit'))
    s=initial('x',[]);s['rounds']=6
    assert 'предел' in think(s)['answer']


def test_api():
    c=TestClient(app);r=c.get('/api/case');assert r.status_code==200
    assert c.get('/').status_code==200
    case=r.json()['case'];res=c.post('/api/chat',json={'question':'аудит','case':case});assert res.status_code==200 and res.json()['mode']=='demo'
    assert c.post('/api/audit',json={}).status_code==422
    assert c.post('/api/chat',json={'question':'аудит','case':case,'mode':'x'}).status_code==422


def test_live_without_key(monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    assert TestClient(app).post('/api/chat',json={'question':'аудит','case':sample(),'mode':'live'}).status_code==400


def test_langgraph_integration(monkeypatch):
    pytest.importorskip('langgraph.graph')
    import agent
    def fake(messages):
        if messages[-1]['role']=='tool':
            return {'role':'assistant','content':'Проверка завершена'}
        return {'role':'assistant','tool_calls':[{'id':'one','type':'function','function':{'name':'audit','arguments':'{}'}}]}
    monkeypatch.setattr(agent,'model_call',fake)
    result=agent.run_live(sample(),'аудит',[])
    assert result['answer']=='Проверка завершена' and result['trace'][0]['result']['score']==55


def test_multiple_calls_and_history():
    def fake(messages):
        assert messages[1]['content']=='Предыдущий вопрос'
        return {'role':'assistant','tool_calls':[{'id':k,'function':{'name':name,'arguments':args}} for k,name,args in [('a','timing','{"minutes":3}'),('b','search','{"query":"потеря связи"}')]]}
    think,act=nodes(sample(),fake)
    s=initial('План и источники',[{'role':'user','content':'Предыдущий вопрос'}]);s.update(think(s));s.update(act(s))
    assert [t['tool'] for t in s['trace']]==['timing','search']
    assert [m['tool_call_id'] for m in s['messages'][-2:]]==['a','b']


def test_source_required():
    c=sample();c['criteria'][0]['checks'][0]['source']=''
    with pytest.raises(ValueError):validate_case(c)
