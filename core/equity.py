# 담당: 수인
# 형평성 지표: 열람 기회가 고르게 돌아갔는지 잰다.
# (경제 연계: 지니계수는 소득 불평등을 재는 대표 지표)
# (오스트롬 연계: 이용 상황을 확인하고, 그 결과로 규칙을 다시 정한다)

USED = ("입실", "퇴실")  # 실제로 열람실에 들어온 상태


def gini(values):
    """지니계수. 0이면 모두 똑같이 봤고, 1에 가까울수록 몇 명에게 쏠렸다는 뜻.
    G = (모든 두 학생 쌍의 차이 |x_i - x_j| 합) / (2 × n² × 평균)
    아래는 같은 값을 정렬해서 빠르게 계산하는 식이다."""
    xs = sorted(values)
    n = len(xs)
    total = sum(xs)
    if n == 0 or total == 0:
        return 0.0
    weighted = sum((2 * (i + 1) - n - 1) * x for i, x in enumerate(xs))
    return weighted / (n * total)


def lorenz_points(values):
    """로렌츠 곡선: 적게 본 학생부터 줄 세웠을 때 하위 x% 학생이 전체의 y%를 차지하는지.
    대각선에서 멀수록 불평등. [(0,0), ..., (1,1)] 반환."""
    xs = sorted(values)
    n, total = len(xs), sum(xs)
    if n == 0 or total == 0:
        return [(0.0, 0.0), (1.0, 1.0)]
    pts, cum = [(0.0, 0.0)], 0
    for i, v in enumerate(xs):
        cum += v
        pts.append(((i + 1) / n, cum / total))
    return pts


def top_share(values, top=0.2):
    """상위 20% 학생이 전체의 몇 %를 차지하는지 (지니계수보다 설명하기 쉬운 보조 지표)."""
    xs = sorted(values, reverse=True)
    total = sum(xs)
    if not xs or total == 0:
        return 0.0
    k = max(1, round(len(xs) * top))
    return sum(xs[:k]) / total


def usage_table(reservations, unmet, config):
    """학생별 실제 열람 시간(분)과 상태를 만든다.

    - 열람 시간은 예약이 아니라 입실 기록(입실, 퇴실)으로만 센다.
    - '신청한 학생'만 넣는다: 예약을 했거나, 마감이라 예약하지 못한 학생.
      예약을 스스로 취소만 한 학생은 이용할 뜻을 거둔 것으로 보고 뺀다.
    - 상태: 이용함 / 이용 전(예약만 있음) / 이용 못 함(노쇼 또는 마감)
    """
    people = {}

    def person(nick):
        return people.setdefault(nick, {"minutes": 0, "waiting": 0, "missed": 0})

    for r in reservations:
        p = person(r["nickname"])
        if r["status"] in USED:
            p["minutes"] += config["periods"].get(r["period"], {}).get("minutes", 0)
        elif r["status"] == "예약":
            p["waiting"] += 1
        elif r["status"] == "노쇼":
            p["missed"] += 1
    for u in unmet:
        if u.get("reason") == "마감":
            person(u["nickname"])["missed"] += 1

    rows = []
    for nick, p in people.items():
        if p["minutes"] > 0:
            status = "이용함"
        elif p["waiting"] > 0:
            status = "이용 전"
        elif p["missed"] > 0:
            status = "이용 못 함"
        else:
            continue  # 취소만 한 학생
        rows.append({"닉네임": nick, "열람 시간(분)": p["minutes"], "상태": status})
    return sorted(rows, key=lambda x: -x["열람 시간(분)"])


def rule_suggestions(g, rows, threshold):
    """지니계수와 이용 현황을 보고 규칙 조정안을 낸다. 결정은 사람이 한다."""
    missed = sum(1 for r in rows if r["상태"] == "이용 못 함")
    tips = []
    if g >= threshold:
        tips.append("1인당 하루 예약 수를 줄이기 (예: 하루 2칸 → 1칸)")
        tips.append("아직 한 번도 이용하지 못한 학생에게 먼저 자리 배정하기")
    if missed > 0:
        tips.append(f"이용하지 못한 학생 {missed}명: 마감이 잦은 시간대의 정원이나 열람 시간 늘리기 검토")
    return tips
