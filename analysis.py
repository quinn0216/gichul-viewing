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
# 2. 시나리오 시뮬레이터 (분 단위)
# ---------------------------------------------------------------
# 설문과 인터뷰로 고친 전제:
#   점심에 실제로 볼 수 있는 시간은 약 20분인데, 한 과목에 30~45분이 걸린다고 답한 학생이 많다.
#   그래서 "한 번 가면 몇 과목을 본다"로 세면 점심에는 아무도 한 과목을 못 끝낸다(20 ÷ 38 = 0).
#   실제로는 여러 번 나눠 본다. 그래서 학생마다 본 시간을 분 단위로 쌓고,
#   (보고 싶은 과목 수 × 과목당 시간)을 다 채우면 '다 본 학생'으로 센다.
#
# 가상의 학생은 설문 응답자를 무작위로 다시 뽑아서 만든다(재표본).
#   학생마다 응답자 한 명의 과목 수, 과목당 시간, 시간대별로 갈 수 있는 날 수를 그대로 가져온다.
#   그래서 "점심엔 못 오지만 야자엔 오는 학생"처럼 응답자 안의 조합이 살아 있다.
#   비운 칸은 그 문항에 답한 응답자 가운데 한 명의 값으로 채운다.
#
# 배정 방식:
#   선착순: 정보가 빠른 학생이 매번 먼저 자리를 잡는다(정보 속도는 학생마다 고정).
#   균형:   지금까지 덜 본 학생(필요량 대비)부터 자리를 준다.

from core import assumptions as A
from core import survey

DEFAULT_SCENARIO = {
    "name": "사용자 설정",
    "n_students": A.N_STUDENTS,
    "seats": A.INTERVIEW["seats"],
    "days": A.INTERVIEW["days"],
    "periods": ["점심"],
    "period_minutes": {"점심": A.INTERVIEW["lunch_minutes"], "자습1": A.ASSUMED["ya_minutes"], "자습2": A.ASSUMED["ya_minutes"]},
    "over40": 45,  # 설문 '40분 이상'을 몇 분으로 볼지
    "policy": "선착순",
}


def _students(sc, rng, people):
    pool_min = [p["minutes"] for p in people if p["minutes"] is not None]
    pool_day = {per: [p["days"][per] for p in people if p["days"][per] is not None] for per in survey.PERIODS}
    out = []
    for _ in range(sc["n_students"]):
        k = rng.randrange(len(people))
        p = people[k]
        t = p["minutes"] if p["minutes"] is not None else rng.choice(pool_min)
        days = {per: (p["days"][per] if p["days"][per] is not None else rng.choice(pool_day[per])) for per in survey.PERIODS}
        out.append({"src": k + 1, "n_subjects": len(p["want"]), "need_min": len(p["want"]) * t, "t": t, "days": days})
    return out


def simulate_once(sc, seed, people=None):
    """한 번 돌린 결과와 학생별 충족도(0~1)를 함께 돌려준다."""
    people = people or survey.load(over40=sc.get("over40", 45))
    rng = random.Random(seed)
    st = _students(sc, rng, people)
    n = len(st)
    speed = [rng.random() for _ in range(n)]  # 작을수록 소식이 빠름 (고정)
    viewed = [0] * n

    for _day in range(sc["days"]):
        for per in sc["periods"]:
            m = sc["period_minutes"][per]
            free = [i for i in range(n) if viewed[i] < st[i]["need_min"] and rng.random() < st[i]["days"][per] / 5]
            if sc["policy"] == "균형":
                rng.shuffle(free)
                free.sort(key=lambda i: viewed[i] / st[i]["need_min"])
            else:
                key = {i: speed[i] + rng.random() * 0.1 for i in free}
                free.sort(key=lambda i: key[i])
            for i in free[: sc["seats"]]:
                viewed[i] = min(st[i]["need_min"], viewed[i] + m)

    fractions = [viewed[i] / st[i]["need_min"] for i in range(n)]
    supply = sc["seats"] * sum(sc["period_minutes"][p] for p in sc["periods"]) * sc["days"]
    demand = sum(s["need_min"] for s in st)
    return {
        "met_ratio": sum(f >= 1 for f in fractions) / n,  # 보고 싶은 과목을 다 본 학생 비율
        "never_ratio": sum(v < s["t"] for v, s in zip(viewed, st)) / n,  # 한 과목도 다 못 본 학생 비율
        "mean_fraction": sum(fractions) / n,  # 평균 충족도
        "mean_subjects_done": sum(v // s["t"] for v, s in zip(viewed, st)) / n,  # 1인당 다 본 과목 수
        "gini": gini(fractions),  # 충족도의 쏠림 (지니계수 계산은 수인 담당 equity.py)
        "supply_demand": supply / demand,  # 공급 ÷ 수요 (단순 계산)
    }, fractions


def run_scenario(sc, reps=30, people=None):
    """여러 번 돌려 평균을 낸다. 설정이 같으면 결과도 항상 같다."""
    people = people or survey.load(over40=sc.get("over40", 45))
    results = [simulate_once(sc, seed, people)[0] for seed in range(reps)]
    out = {k: sum(r[k] for r in results) / reps for k in results[0]}
    m = out["met_ratio"]
    out["met_ratio_sd"] = (sum((r["met_ratio"] - m) ** 2 for r in results) / reps) ** 0.5
    return out


def scenario_fractions(sc, reps=30, people=None):
    """형평성 지표(수인)가 쓰는 학생별 충족도. reps번 돌린 결과를 모두 이어 붙인다."""
    people = people or survey.load(over40=sc.get("over40", 45))
    out = []
    for seed in range(reps):
        out.extend(simulate_once(sc, seed, people)[1])
    return out


def preset_scenarios(base):
    """보고서의 네 시나리오. 공간을 늘리는 것(2)과 같은 공간을 더 많은 시간대에 여는 것(3, 4)을 비교한다."""
    return [
        {**base, "name": "1. 현행 (점심 20분)", "periods": ["점심"]},
        # 자리가 차면 근처에 앉게 해 주므로, 공간을 '끝까지' 늘린 경우(좌석 상한 없음)를 본다
        {**base, "name": "2. 공간 확대 (좌석 상한 없음)", "periods": ["점심"], "seats": 10_000},
        {**base, "name": "3. 시간 확대 (점심 + 야자1)", "periods": ["점심", "자습1"]},
        {**base, "name": "4. 시간 확대 (점심 + 야자1·2)", "periods": ["점심", "자습1", "자습2"]},
        # 시간을 연 다음에는 좌석이 다시 병목이 되는지 본다 (병목의 이동)
        {**base, "name": "5. 시간 확대 + 좌석 2배", "periods": ["점심", "자습1", "자습2"], "seats": base["seats"] * 2},
    ]


def population_rows(base, seed=0, people=None):
    """가상 학년 인구 1세트(씨앗 seed)와 시나리오별 충족도. 수인이와 나눠 쓰는 CSV용."""
    people = people or survey.load(over40=base.get("over40", 45))
    st = _students(base, random.Random(seed), people)  # simulate_once와 같은 순서로 만들므로 같은 인구
    rows = [{"학생": i + 1, "원응답자": s["src"], "보고 싶은 과목 수": s["n_subjects"], "과목당 시간(분)": s["t"],
             "필요 시간(분)": s["need_min"], "점심 가능일(5일 중)": s["days"]["점심"],
             "야자1 가능일": s["days"]["자습1"], "야자2 가능일": s["days"]["자습2"]} for i, s in enumerate(st)]
    for pol in ["선착순", "균형"]:
        for sc in preset_scenarios({**base, "policy": pol}):
            _, fr = simulate_once(sc, seed, people)
            for row, f in zip(rows, fr):
                row[f"충족도 | {sc['name']} | {pol}"] = round(f, 4)
    return rows


# ---------------------------------------------------------------
# 3. 시간 접근성 (분 단위, 경쟁 없음)
# ---------------------------------------------------------------
# 시뮬레이터는 자리 경쟁까지 넣은 '실현 접근성'이고,
# 이 점수는 자리가 늘 있다고 볼 때 '내 시간으로 닿을 수 있는 정도'인 잠재 접근성이다.
#
#   시간 접근성 = 열람 기간 동안 내가 갈 수 있는 시간(분) ÷ 내가 필요한 시간(분), 최대 1
#   갈 수 있는 시간 = Σ (시간대별 5일 중 갈 수 있는 날 ÷ 5 × 열람 일수 × 그 시간대 길이)
#   필요한 시간   = 보고 싶은 과목 수 × 과목당 시간
#
# 설문 응답자는 비운 칸을 채우지 않고, 모든 칸에 답한 응답자만 쓴다.

def time_access(n_subjects, minutes_per_subject, days, periods, period_minutes, total_days):
    need = n_subjects * minutes_per_subject
    if need <= 0:
        return 0.0
    avail = sum(days[p] / 5 * total_days * period_minutes[p] for p in periods)
    return min(1.0, avail / need)


def respondent_access(sc, people=None):
    """설문 응답자별 시간 접근성 (모든 칸에 답한 응답자만)."""
    people = people or survey.load(over40=sc.get("over40", 45))
    full = [p for p in people if p["minutes"] is not None and all(v is not None for v in p["days"].values())]
    return [time_access(len(p["want"]), p["minutes"], p["days"], sc["periods"], sc["period_minutes"], sc["days"]) for p in full]


def access_scenarios(base):
    """시간 접근성은 자리 경쟁이 없으므로 시간대만 바꿔 비교한다."""
    return [
        {**base, "name": "현행 (점심 20분)", "periods": ["점심"]},
        {**base, "name": "점심 + 야자1", "periods": ["점심", "자습1"]},
        {**base, "name": "점심 + 야자1·2", "periods": ["점심", "자습1", "자습2"]},
    ]
