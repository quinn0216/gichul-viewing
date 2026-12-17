# 담당: 시온
# 접근성 점수, 시나리오 시뮬레이터
# (형평성 지표인 지니계수는 수인 담당 equity.py에 있고, 시뮬레이터 결과의 쏠림을 잴 때 가져다 쓴다)
#
# 이 파일은 계산만 한다. 데이터는 화면이 저장소에서 받아 와서 넘겨준다.

import random

from core.equity import gini

# ---------------------------------------------------------------
# 1. 접근성 점수
# ---------------------------------------------------------------
# 15분 도시가 "15분 안에 기본 기능에 닿을 수 있는가"를 묻는 것처럼,
# 이 점수는 "내 빈 시간 안에 필요한 기출에 닿을 수 있는가"를 묻는다.
#
# 규칙: 한 시간대(슬롯)에는 한 과목만 볼 수 있다.
# 그래서 "내 빈 시간대에 필요한 과목을 하나씩 배정했을 때 최대 몇 과목을 볼 수 있나"를 구한다.
# 과목과 시간대를 짝짓는 문제(이분 매칭)라서, 앞에서부터 대충 배정하면 실제보다 적게 나올 수 있다.
# 그래서 이미 배정된 과목을 다른 시간대로 옮겨 가며 최대한 많이 맞춘다.


def can_view(subject, slot):
    """잔여석이 있고, 그 날짜가 과목 공개 기간 안이어야 한다. (날짜는 'YYYY-MM-DD'라 문자열 비교가 된다)"""
    return slot["remaining"] > 0 and subject["openFrom"] <= slot["date"] <= subject["openUntil"]


def accessibility_score(needed_subjects, free_slots):
    """
    needed_subjects: [{id, name, openFrom, openUntil}]  보고 싶은 과목
    free_slots:      [{id, date, period, remaining}]    내가 비는 시간대
    반환: {score, assigned{과목id: 슬롯id}, unreachable[{subject, reason}]}
    """
    if not needed_subjects:
        return {"score": 0.0, "assigned": {}, "unreachable": []}

    options = {s["id"]: [sl["id"] for sl in free_slots if can_view(s, sl)] for s in needed_subjects}
    slot_to_subject = {}

    def try_assign(subject_id, visited):
        for slot_id in options[subject_id]:
            if slot_id in visited:
                continue
            visited.add(slot_id)
            if slot_id not in slot_to_subject or try_assign(slot_to_subject[slot_id], visited):
                slot_to_subject[slot_id] = subject_id
                return True
        return False

    for s in needed_subjects:
        try_assign(s["id"], set())

    assigned = {subj: slot for slot, subj in slot_to_subject.items()}
    unreachable = []
    for s in needed_subjects:
        if s["id"] not in assigned:
            reason = ("빈 시간대 중에 공개 기간 안이면서 잔여석이 있는 시간대가 없음"
                      if not options[s["id"]] else "볼 수 있는 시간대가 다른 과목과 겹침 (빈 시간이 부족함)")
            unreachable.append({"subject": s, "reason": reason})
    return {"score": len(assigned) / len(needed_subjects), "assigned": assigned, "unreachable": unreachable}


# ---------------------------------------------------------------
# 2. 시나리오 시뮬레이터
# ---------------------------------------------------------------
# 단순 계산(공급 ÷ 수요)만으로는 "몇 %의 학생이 필요한 과목을 다 보나"를 알 수 없다.
# 학생마다 비는 시간이 다르고, 붐비는 시간대에는 자리가 모자라기 때문이다.
# 그래서 가상의 학생들을 만들어 열람 기간을 하루씩, 시간대별로 돌려 본다.
#
# 배정 방식 두 가지:
#   선착순: 정보가 빠른 학생(예약 소식을 먼저 듣는 학생)이 매번 먼저 자리를 잡는다.
#           '정보 속도'를 학생마다 한 번 정해 두고 계속 쓰므로, 빠른 학생이 반복해서 유리하다.
#   균형:   지금까지 덜 본 학생(필요량 대비)부터 자리를 준다.
#
# 모든 기본값은 가정이다. 인터뷰(좌석, 시간)와 설문(과목 수, 가능한 시간대)으로 바꾼다.

DEFAULT_SCENARIO = {
    "name": "사용자 설정",
    "n_students": 200,  # 학생 수 (가정)
    "mean_subjects": 5.0,  # 학생 1명이 보고 싶은 과목 수 평균 (설문 Q1)
    "seats": 20,  # 좌석 수 (인터뷰)
    "days": 5,  # 열람 일수 (인터뷰)
    "periods": ["점심"],  # 열람실을 여는 시간대
    "period_minutes": {"점심": 40, "자습1": 50, "자습2": 50},  # 시간대 길이 (인터뷰 + 시간표)
    "availability": {"점심": 0.5, "자습1": 0.7, "자습2": 0.7},  # 그 시간대에 시간이 되는 학생 비율 (설문 Q4)
    "minutes_per_subject": 20,  # 한 과목 기출을 보는 데 필요한 시간 (가정)
    "policy": "선착순",  # "선착순" 또는 "균형"
}


def simulate_once(sc, seed):
    rng = random.Random(seed)
    n = sc["n_students"]
    need = [min(12, max(1, round(rng.gauss(sc["mean_subjects"], 1.5)))) for _ in range(n)]
    speed = [rng.random() for _ in range(n)]  # 정보 속도: 작을수록 빠름 (고정)
    viewed = [0] * n

    for _day in range(sc["days"]):
        for p in sc["periods"]:
            per_visit = sc["period_minutes"][p] // sc["minutes_per_subject"]
            if per_visit == 0:
                continue  # 시간대가 너무 짧으면 한 과목도 다 못 봄
            free = [i for i in range(n) if viewed[i] < need[i] and rng.random() < sc["availability"][p]]
            if sc["policy"] == "균형":
                rng.shuffle(free)  # 같은 비율끼리는 무작위
                free.sort(key=lambda i: viewed[i] / need[i])
            else:
                key = {i: speed[i] + rng.random() * 0.1 for i in free}
                free.sort(key=lambda i: key[i])
            for i in free[: sc["seats"]]:
                viewed[i] = min(need[i], viewed[i] + per_visit)

    fractions = [v / need[i] for i, v in enumerate(viewed)]
    supply = sc["seats"] * sum(sc["period_minutes"][p] for p in sc["periods"]) * sc["days"]
    demand = sum(need) * sc["minutes_per_subject"]
    return {
        "met_ratio": sum(1 for i in range(n) if viewed[i] >= need[i]) / n,  # 필요한 과목을 다 본 학생 비율
        "never_ratio": sum(1 for v in viewed if v == 0) / n,  # 한 과목도 못 본 학생 비율
        "mean_fraction": sum(fractions) / n,  # 평균 충족도
        "gini": gini(fractions),  # 충족도의 쏠림
        "supply_demand": supply / demand,  # 공급 ÷ 수요 (단순 계산)
    }


def run_scenario(sc, reps=30):
    """무작위 요소가 있으니 여러 번 돌려 평균을 낸다. 같은 설정이면 결과가 항상 같다."""
    results = [simulate_once(sc, seed) for seed in range(reps)]
    out = {k: sum(r[k] for r in results) / reps for k in results[0]}
    m = out["met_ratio"]
    out["met_ratio_sd"] = (sum((r["met_ratio"] - m) ** 2 for r in results) / reps) ** 0.5
    return out


def preset_scenarios(base):
    """보고서의 세 시나리오. 공통 조건은 그대로 두고 운영 방식만 바꾼다."""
    return [
        {**base, "name": "1. 현행 (점심, 1주)", "periods": ["점심"], "days": 5},
        {**base, "name": "2. 자습 시간 확대", "periods": ["점심", "자습1", "자습2"], "days": 5},
        {**base, "name": "3. 기간 연장 (점심, 2주)", "periods": ["점심"], "days": 10},
    ]
