# 담당: 수인
# 형평성 지표: 열람 기회가 고르게 돌아갔는지 잰다.
# (경제 연계: 지니계수는 소득 불평등을 재는 대표 지표)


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
