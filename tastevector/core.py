"""Small, deterministic preference-learning reference, not a calibrated judge."""
import hashlib
import json
import math
import re
from pathlib import Path
from itertools import combinations

MAX_JSON = 2 * 1024 * 1024
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z")
MIN_VOTES, MIN_TASKS, MARGIN = 8, 3, .15
LAMBDA, STEPS, RATE = .1, 500, .5
ALGORITHM = {"id": "pairwise-logistic-gd", "version": 1,
             "l2": LAMBDA, "steps": STEPS, "rate": RATE}
PROFILE_KEYS = ("version", "scope", "rubric_id", "features", "weights", "ranges",
                "decisive_votes", "tasks", "nondecisive_votes")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")

class Invalid(ValueError): pass

def require(ok, code):
    if not ok: raise Invalid(code)

def pairs(items):
    out={}
    for k,v in items:
        require(k not in out, "duplicate_key");out[k]=v
    return out

def bad_constant(_): raise Invalid("nonfinite_json")

def load(path):
    with Path(path).open("rb") as f: raw=f.read(MAX_JSON+1)
    require(len(raw)<=MAX_JSON,"json_limit")
    try: return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad_constant)
    except (ValueError, UnicodeError, RecursionError, OverflowError) as e:
        if isinstance(e, Invalid): raise
        raise Invalid("invalid_json") from None

def keys(o, names, code): require(type(o) is dict and set(o)==set(names),code)
def ident(x): return type(x) is str and ID.fullmatch(x) is not None
def num(x):
    try:
        return type(x) in (int,float) and math.isfinite(x)
    except OverflowError:
        return False

def feature_names(f):
    require(type(f) is list and 1<=len(f)<=16 and all(ident(x) for x in f) and len(set(f))==len(f),"features")
    return f

def vector(x,n):
    require(type(x) is list and len(x)==n and all(num(v) and 0<=v<=1 for v in x),"vector")
    return x

def validate_data(d):
    keys(d,("version","scope","rubric_id","features","candidates","votes"),"dataset_keys")
    require(type(d["version"]) is int and d["version"]==1,"dataset_version")
    require(ident(d["scope"]) and ident(d["rubric_id"]),"scope")
    n=len(feature_names(d["features"]))
    require(type(d["candidates"]) is list and 1<=len(d["candidates"])<=2000,"candidate_count")
    require(type(d["votes"]) is list and len(d["votes"])<=10000,"vote_count")
    by={}
    for c in d["candidates"]:
        keys(c,("id","task_id","features"),"candidate_keys")
        require(ident(c["id"]) and ident(c["task_id"]) and c["id"] not in by,"candidate_id")
        vector(c["features"],n);by[c["id"]]=c
    seen=set()
    for v in d["votes"]:
        keys(v,("a","b","choice"),"vote_keys")
        a,b=v["a"],v["b"]
        require(ident(a) and ident(b) and a in by and b in by and a!=b,"vote_id")
        require(by[a]["task_id"]==by[b]["task_id"],"cross_task_vote")
        pair=tuple(sorted((a,b)))
        require(pair not in seen,"duplicate_vote");seen.add(pair)
        require(v["choice"] in ("a","b","tie","skip"),"vote_choice")
    return by

def dot(a,b): return sum(x*y for x,y in zip(a,b))

def canonical_digest(value):
    """SHA-256 of UTF-8 JSON, sorted keys, compact separators, ASCII escapes.

    Array order and JSON numeric representations are significant.
    """
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"),
                     ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def candidate_digest(dataset):
    return canonical_digest({key: value for key, value in dataset.items() if key != "votes"})


def logistic_gradient(weights, differences):
    """Gradient of mean pairwise logistic loss with L2 regularization."""
    gradient = [LAMBDA * weight for weight in weights]
    for difference in differences:
        score = dot(weights, difference)
        probability = 1 / (1 + math.exp(max(-60, min(60, score))))
        for index, value in enumerate(difference):
            gradient[index] -= probability * value / len(differences)
    return gradient


def loss_gradient(weights, differences):
    """Stable loss and gradient for independent numerical verification."""
    loss = LAMBDA * dot(weights, weights) / 2
    for difference in differences:
        score = dot(weights, difference)
        loss += (max(0, -score) + math.log1p(math.exp(-abs(score)))) / len(differences)
    return loss, logistic_gradient(weights, differences)


def train(d):
    by=validate_data(d);n=len(d["features"]);xs=[];tasks=set();observed=[]
    for v in d["votes"]:
        if v["choice"] not in ("a","b"): continue
        a,b=by[v["a"]],by[v["b"]]
        if v["choice"]=="b": a,b=b,a
        xs.append([x-y for x,y in zip(a["features"],b["features"])])
        tasks.add(a["task_id"]);observed.extend([a["features"],b["features"]])
    w=[0.0]*n
    if xs:
        for _ in range(STEPS):
            g = logistic_gradient(w, xs)
            w=[a-RATE*b for a,b in zip(w,g)]
    return {"version":2,"algorithm":dict(ALGORITHM),
            "provenance":{"dataset_sha256":canonical_digest(d),
                          "candidates_sha256":candidate_digest(d)},
            "scope":d["scope"],"rubric_id":d["rubric_id"],"features":d["features"].copy(),"weights":w,
            "ranges":[[min(x[j] for x in observed),max(x[j] for x in observed)] if observed else [0,0] for j in range(n)],
            "decisive_votes":len(xs),"tasks":len(tasks),"nondecisive_votes":len(d["votes"])-len(xs)}

def validate_profile(p,d):
    require(type(p) is dict, "profile_keys")
    version = p.get("version")
    require(type(version) is int and version in (1, 2), "profile_version")
    expected = PROFILE_KEYS + (("algorithm", "provenance") if version == 2 else ())
    keys(p, expected, "profile_keys")
    if version == 2:
        keys(p["algorithm"], ALGORITHM, "profile_algorithm")
        require(all(type(p["algorithm"][key]) is type(value) and
                    p["algorithm"][key] == value for key, value in ALGORITHM.items()),
                "profile_algorithm")
        keys(p["provenance"], ("dataset_sha256", "candidates_sha256"), "profile_provenance")
        require(all(type(value) is str and DIGEST.fullmatch(value)
                    for value in p["provenance"].values()), "profile_provenance")
    require(p["scope"]==d["scope"] and p["rubric_id"]==d["rubric_id"] and p["features"]==d["features"],"profile_scope_mismatch")
    n=len(d["features"])
    require(type(p["weights"]) is list and len(p["weights"])==n and all(num(x) and abs(x)<=100 for x in p["weights"]),"profile_weights")
    require(type(p["ranges"]) is list and len(p["ranges"])==n,"profile_ranges")
    for r in p["ranges"]:
        vector(r,2);require(r[0]<=r[1],"profile_range_order")
    for k in ("decisive_votes","tasks","nondecisive_votes"):
        require(type(p[k]) is int and 0<=p[k]<=10000,"profile_counts")
    require(p["tasks"]<=min(2000, p["decisive_votes"]) and
            p["decisive_votes"] + p["nondecisive_votes"] <= 10000 and
            (p["tasks"] == 0) == (p["decisive_votes"] == 0), "profile_counts")

def validate_portable_profile(profile):
    """Validate a detached v1/v2 profile without inventing training candidates."""
    require(type(profile) is dict, "profile_keys")
    require(ident(profile.get("scope")) and ident(profile.get("rubric_id")), "profile_scope")
    feature_names(profile.get("features"))
    validate_profile(profile, profile)
    return profile

def status(p,items,margin):
    if p["decisive_votes"]<MIN_VOTES or p["tasks"]<MIN_TASKS: return "insufficient_feedback"
    if len(items)<2: return "too_few_candidates"
    if any(not lo-1e-9<=x<=hi+1e-9 for c in items for x,(lo,hi) in zip(c["features"],p["ranges"])): return "outside_training_range"
    if margin<MARGIN: return "low_margin"
    return None

def rank(p, d, task, explain=False):
    by = validate_data(d)
    validate_profile(p, d)
    require(ident(task), "task_id")
    require(type(explain) is bool, "explanation_flag")
    items = [candidate for candidate in by.values() if candidate["task_id"] == task]
    require(items, "unknown_task")
    rows = sorted(
        [{"id": candidate["id"], "score": dot(p["weights"], candidate["features"])}
         for candidate in items], key=lambda row: (-row["score"], row["id"]))
    margin = rows[0]["score"] - rows[1]["score"] if len(rows) > 1 else 0
    reason = status(p, items, margin)
    result = {"task_id": task, "abstain": reason is not None, "reason": reason,
              "preferred_id": None if reason else rows[0]["id"], "ranking": rows,
              "score_semantics": "relative utility; not calibrated confidence"}
    if explain:
        top = by[rows[0]["id"]]
        runner_up = by[rows[1]["id"]] if len(rows) > 1 else None
        contributions = []
        if runner_up is not None:
            for feature, weight, first, second in zip(
                    p["features"], p["weights"], top["features"], runner_up["features"]):
                contributions.append({"feature": feature, "weight": weight,
                                      "top_value": first, "runner_up_value": second,
                                      "contribution": weight * (first - second)})
        result["explanation"] = {
            "abstain": result["abstain"], "reason": reason,
            "preferred_id": result["preferred_id"], "top_scored_id": top["id"],
            "runner_up_id": runner_up["id"] if runner_up is not None else None,
            "score_difference": margin if runner_up is not None else None,
            "contributions": contributions,
            "semantics": "weighted feature associations for the two highest scores; user makes the final choice"}
    return result

def next_pair(p,d,task):
    by=validate_data(d);validate_profile(p,d);require(ident(task),"task_id")
    items=sorted([c for c in by.values() if c["task_id"]==task],key=lambda c:c["id"])
    require(items,"unknown_task")
    seen={tuple(sorted((v["a"],v["b"]))) for v in d["votes"]}
    scores={c["id"]:dot(p["weights"],c["features"]) for c in items}
    candidates=((abs(scores[a["id"]]-scores[b["id"]]),a["id"],b["id"]) for a,b in combinations(items,2) if (a["id"],b["id"]) not in seen)
    best=min(candidates,default=None)
    if best is None: return {"pair":None}
    _,a,b=best;return {"pair":{"a":a,"b":b},"strategy":"lowest unvoted score margin"}

def evaluate(d):
    by=validate_data(d);groups=sorted({by[v["a"]]["task_id"] for v in d["votes"] if v["choice"] in ("a","b")})
    require(len(groups)<=30 and len(d["votes"])<=500,"evaluation_limit")
    total=correct=selected=select_correct=0
    for group in groups:
        training=[c for c in d["candidates"] if c["task_id"]!=group]
        if not training:
            total += sum(by[v["a"]]["task_id"] == group and v["choice"] in ("a", "b")
                         for v in d["votes"])
            continue
        train_d=dict(d,candidates=training,votes=[v for v in d["votes"] if by[v["a"]]["task_id"]!=group])
        p=train(train_d)
        for v in d["votes"]:
            if by[v["a"]]["task_id"]!=group or v["choice"] not in ("a","b"): continue
            a,b=by[v["a"]],by[v["b"]];diff=dot(p["weights"],a["features"])-dot(p["weights"],b["features"])
            hit=(diff>0 and v["choice"]=="a") or (diff<0 and v["choice"]=="b")
            total+=1;correct+=int(hit)
            if status(p,[a,b],abs(diff)) is None:
                selected+=1;select_correct+=int(hit)
    return {"method":"leave-one-task-out; ties incorrect; pair-level abstention", "tasks":len(groups),"decisive_pairs":total,"correct":correct,"nonabstained":selected,"nonabstained_correct":select_correct,"accuracy":correct/total if total else None,"coverage":selected/total if total else None,"selective_accuracy":select_correct/selected if selected else None,"random_expected_accuracy":.5 if total else None}
