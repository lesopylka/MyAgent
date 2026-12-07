import json
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent
STATES = {"confirmed": 1, "partial": 0.5, "missing": 0}


def sample():
    return json.loads((ROOT / "data/case.json").read_text(encoding="utf-8"))


def tokens(text):
    words = re.findall(r"[\w]+", text.lower().replace("ё", "е"))
    return Counter(w[i:i+3] for w in words if len(w) >= 3 for i in range(len(w)-2))


def search(case, query, limit=3):
    q = tokens(query)
    docs = case["documents"]
    vectors = [tokens(d["title"] + " " + d["text"]) for d in docs]
    df = Counter(t for v in vectors for t in v)
    def weight(t):
        return math.log((len(docs)+1)/(df[t]+1))+1
    def similarity(v):
        dot = sum(q[t]*v[t]*weight(t)**2 for t in q)
        norm = math.sqrt(sum(n*n*weight(t)**2 for t,n in q.items()) * sum(n*n*weight(t)**2 for t,n in v.items()))
        return dot/norm if norm else 0
    ranked = sorted(zip(docs, map(similarity, vectors)), key=lambda p: -p[1])
    return [{**d, "relevance": round(s, 3)} for d,s in ranked[:max(1,min(5,limit))] if s > 0.07]


def audit(case):
    rows = []
    for c in case["criteria"]:
        checks = c["checks"]
        score = c["points"]*sum(STATES[x["state"]] for x in checks)/len(checks)
        rows.append({**c,"score":round(score,2),"raw_score":score})
    maximum = sum(c["points"] for c in rows)
    gaps = [{"criterion":c["name"],"check":x["text"],"state":x["state"],"priority":c["points"]*(1-STATES[x["state"]])/len(c["checks"])} for c in rows for x in c["checks"] if x["state"] != "confirmed"]
    gaps.sort(key=lambda x: -x["priority"])
    return {"score":round(sum(c["raw_score"] for c in rows),2),"maximum":maximum,"rows":rows,"gaps":gaps}


def timing(minutes=3):
    if not isinstance(minutes, (float,int)) or isinstance(minutes,bool) or not 1 <= minutes <= 20:
        raise ValueError("Допустимая длительность: 1–20 минут")
    total = round(minutes*60)
    reserve = round(total*.1)
    available = total-reserve
    names = ["Проблема","Решение","Демонстрация","Результаты","Вывод"]
    weights = [.18,.23,.32,.19,.08]
    values = [int(available*w) for w in weights]
    for i in range(available-sum(values)):
        values[i] += 1
    return {"total":total,"reserve":reserve,"sections":[{"name":n,"seconds":s} for n,s in zip(names,values)]}


def jury(case):
    gaps = audit(case)["gaps"]
    if not gaps:
        return {"question":"Как воспроизвести результат независимому проверяющему?","focus":"Воспроизводимость"}
    gap = gaps[0]
    return {"question":f"Каким конкретным доказательством вы подтвердите «{gap['check']}»? Как независимый проверяющий сможет его воспроизвести?", "focus":gap["criterion"],"gap":gap}


def validate_case(case):
    if not isinstance(case,dict) or not isinstance(case.get("title"),str) or not case["title"].strip():
        raise ValueError("Нужно название проекта")
    docs, criteria = case.get("documents"), case.get("criteria")
    if not isinstance(docs,list) or not isinstance(criteria,list) or not 1<=len(criteria)<=25 or len(docs)>50:
        raise ValueError("Ограничение: 1–25 критериев, до 50 документов")
    ids = set()
    for d in docs:
        if not isinstance(d,dict) or not all(isinstance(d.get(k),str) for k in ("id","title","text")) or not re.fullmatch(r"[A-Za-z0-9_-]{1,30}",d["id"]) or d["id"] in ids or len(d["text"])>12000:
            raise ValueError("Некорректный документ или повтор ID")
        ids.add(d["id"])
    cids, checks = set(),set()
    for c in criteria:
        if not isinstance(c,dict) or not isinstance(c.get("id"),str) or not isinstance(c.get("name"),str) or c["id"] in cids or type(c.get("points")) not in (int,float) or not 0<c["points"]<=100 or not isinstance(c.get("checks"),list) or not 1<=len(c["checks"])<=20:
            raise ValueError("Некорректный критерий")
        cids.add(c["id"])
        for x in c["checks"]:
            if not isinstance(x,dict) or not all(isinstance(x.get(k),str) for k in ("id","text","state","source")) or x["id"] in checks or x["state"] not in STATES or (x["source"] and x["source"] not in ids) or (x["state"]!="missing" and not x["source"]):
                raise ValueError("Некорректное доказательство: проверьте статус и источник")
            checks.add(x["id"])
    return case
