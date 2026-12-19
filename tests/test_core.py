import random
from core import rules
from core.analysis import DEFAULT_SCENARIO, accessibility_score, preset_scenarios, run_scenario
from core.config import DEFAULT_CONFIG as C
import copy

C = copy.deepcopy(C)  # 공개 기간 검사용: 비철만 12-22부터
next(s for s in C["subjects"] if s["id"] == "phil")["openFrom"] = "2026-12-22"
from core.equity import gini, lorenz_points, top_share
from core.heatmap import build_grid, crowd_level, level_for
from core.ui import build_slots


def test_gini():
    assert gini([1, 1, 1, 1]) == 0
    assert abs(gini([0, 0, 0, 10]) - 0.75) < 1e-9
    xs = [random.random() for _ in range(50)]
    brute = sum(abs(a - b) for a in xs for b in xs) / (2 * len(xs) ** 2 * (sum(xs) / len(xs)))
    assert abs(gini(xs) - brute) < 1e-9
    assert top_share([1, 1, 1, 1, 6]) == 0.6
    assert lorenz_points([1, 1])[-1] == (1.0, 1.0)


def test_access_matching():
    subj = lambda i, f, u: {"id": i, "name": i, "openFrom": f, "openUntil": u}
    slot = lambda i, d, r=5: {"id": i, "date": d, "period": "점심", "remaining": r}
    # A는 21만, B는 21~22 → 일반 그리디(A먼저 21)는 맞지만, B를 먼저 21에 두면 A가 밀린다. 매칭은 둘 다 배정해야 함
    r = accessibility_score([subj("B", "2026-12-21", "2026-12-22"), subj("A", "2026-12-21", "2026-12-21")],
                            [slot("s21", "2026-12-21"), slot("s22", "2026-12-22")])
    assert r["score"] == 1.0 and r["assigned"] == {"B": "s22", "A": "s21"}
    # 잔여석 0이면 닿지 못함
    r = accessibility_score([subj("A", "2026-12-21", "2026-12-21")], [slot("s21", "2026-12-21", 0)])
    assert r["score"] == 0 and "잔여석" in r["unreachable"][0]["reason"]
    # 슬롯 부족
    r = accessibility_score([subj("A", "2026-12-21", "2026-12-22"), subj("B", "2026-12-21", "2026-12-22")], [slot("s", "2026-12-21")])
    assert r["score"] == 0.5 and "겹침" in r["unreachable"][0]["reason"]


def test_survey():
    from core import survey
    people = survey.load()
    s = survey.summary(people)
    assert s["n"] == 56 and abs(s["mean_subjects"] - 300 / 56) < 1e-9
    assert sum(s["want_count"].values()) == 300
    assert 0.2 < s["avail_점심"] < s["avail_자습1"] < s["avail_자습2"] < 0.8


def test_simulator():
    base = dict(DEFAULT_SCENARIO)
    a, b = run_scenario(base, reps=5), run_scenario(base, reps=5)
    assert a == b  # 같은 설정 → 같은 결과
    r = [run_scenario(sc, reps=5) for sc in preset_scenarios(base)]
    assert r[3]["met_ratio"] > r[2]["met_ratio"] > r[0]["met_ratio"]  # 시간을 늘릴수록 증가
    assert r[3]["met_ratio"] > r[1]["met_ratio"]  # 시간 확대 > 공간 확대
    # 분 단위: 점심 20분이어도 여러 번 가면 과목을 끝낼 수 있다
    assert r[0]["mean_subjects_done"] > 0
    assert r[4]["met_ratio"] > r[3]["met_ratio"]  # 시간을 연 뒤에는 좌석이 다음 병목
    from core.analysis import respondent_access, access_scenarios, time_access
    acc = [respondent_access(sc) for sc in access_scenarios(base)]
    assert len(acc[0]) == 43 and sum(a >= 1 for a in acc[0]) < sum(a >= 1 for a in acc[2])
    assert time_access(2, 30, {"점심": 5, "자습1": 0, "자습2": 0}, ["점심"], {"점심": 20}, 15) == 1.0
    assert abs(time_access(5, 40, {"점심": 1, "자습1": 0, "자습2": 0}, ["점심"], {"점심": 20}, 15) - 60 / 200) < 1e-9
    bal = run_scenario({**base, "policy": "균형"}, reps=5)
    assert bal["gini"] < r[0]["gini"]
    from core.analysis import scenario_fractions
    fr = scenario_fractions(base, reps=2)
    assert len(fr) == 2 * base["n_students"] and all(0 <= f <= 1 for f in fr)


def test_heatmap():
    assert crowd_level(20, 20) == 0 and crowd_level(0, 20) == 1 and crowd_level(5, 0) == 1
    assert level_for(0.1)["label"] == "여유" and level_for(0.5, True)["label"] == "마감"
    slots = build_slots(C, [])
    g = build_grid(slots, C["dates"], list(C["periods"]))
    assert len(g) == 5 and len(g[0]) == 3 and g[0][0]["level"] == 0


def test_local_rules():
    st = rules.empty_state()
    assert rules.reserve(st, C, {"nickname": "a", "date": "2026-12-21", "period": "점심", "subject": "kor"})["ok"]
    assert not rules.reserve(st, C, {"nickname": "a", "date": "2026-12-21", "period": "점심", "subject": "eng"})["ok"]
    assert not rules.reserve(st, C, {"nickname": "b", "date": "2026-12-21", "period": "점심", "subject": "phil"})["ok"]
    for i in range(19):
        assert rules.reserve(st, C, {"nickname": f"u{i}", "date": "2026-12-21", "period": "점심", "subject": "kor"})["ok"]
    r = rules.reserve(st, C, {"nickname": "late", "date": "2026-12-21", "period": "점심", "subject": "kor"})
    assert not r["ok"] and r["full"]
    assert [u["reason"] for u in st["unmet"]] == ["공개기간 아님", "마감"]
    rid = st["reservations"][0]["id"]
    assert not rules.apply(st, C, "cancel", {"id": rid, "nickname": "zz"})["ok"]
    assert rules.apply(st, C, "cancel", {"id": rid, "nickname": "a"})["ok"]
    assert rules.reserve(st, C, {"nickname": "late", "date": "2026-12-21", "period": "점심", "subject": "kor"})["ok"]
    assert not rules.apply(st, C, "reset", {"confirm": "x"})["ok"]
    assert rules.apply(st, C, "reset", {"confirm": "초기화"})["ok"] and not st["reservations"]


def test_multi_subject_reservation():
    st = rules.empty_state()
    r = rules.reserve(st, C, {"nickname": "a", "date": "2026-12-22", "period": "점심", "subjects": ["kor", "eng"]})
    assert r["ok"] and st["reservations"][0]["subject"] == "kor,eng"
    assert rules.reserve(st, C, {"nickname": "b", "date": "2026-12-22", "period": "점심", "subjects": ["kor", "eng", "math", "econ", "phil"]})["ok"]
    assert not rules.reserve(st, C, {"nickname": "c", "date": "2026-12-21", "period": "점심", "subjects": ["kor", "phil"]})["ok"]
    assert rules.reserve(st, C, {"nickname": "a", "date": "2026-12-22", "period": "자습1", "subjects": ["kor"]})["ok"]
    assert not rules.reserve(st, C, {"nickname": "a", "date": "2026-12-22", "period": "자습2", "subjects": ["kor"]})["ok"]
    from core.ui import subject_label
    assert subject_label("kor,eng", {"kor": "국어", "eng": "영어"}) == "국어, 영어"
