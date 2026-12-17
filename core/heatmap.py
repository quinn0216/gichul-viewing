# 담당: 시온
# 혼잡도 히트맵: 날짜 × 시간대별로 얼마나 붐비는지를 색으로 보여 준다.
# (지리 연계: 교통 혼잡도 지도나 인구 분포도처럼 값의 크기를 색의 진하기로 나타내는 단계구분도 방식)


def crowd_level(remaining, capacity):
    """혼잡도 = 찬 자리 ÷ 정원 (0이면 텅 빔, 1이면 마감)."""
    if not capacity or capacity <= 0:
        return 1.0
    used = capacity - max(0, remaining)
    return min(1.0, max(0.0, used / capacity))


# 연속된 값을 5단계로 나눈다. 단계를 나누면 색 차이가 눈에 잘 띄고 범례로 설명하기 쉽다.
LEVELS = [
    {"max": 0.2, "label": "여유", "color": "#eef4fb", "text": "#1b2a3a"},
    {"max": 0.4, "label": "보통", "color": "#c6dbef", "text": "#1b2a3a"},
    {"max": 0.6, "label": "조금 붐빔", "color": "#6baed6", "text": "#0b1a2a"},
    {"max": 0.8, "label": "붐빔", "color": "#2171b5", "text": "#ffffff"},
    {"max": 1.0, "label": "매우 붐빔", "color": "#08306b", "text": "#ffffff"},
]
FULL = {"label": "마감", "color": "#4a4a4a", "text": "#ffffff"}


def level_for(level, is_full=False):
    if is_full:
        return FULL
    for lv in LEVELS:
        if level <= lv["max"]:
            return lv
    return LEVELS[-1]


def build_grid(slots, dates, periods, value=None):
    """rows = 날짜, cols = 시간대. 값이 없는 칸은 None.
    value(slot)로 무엇을 색칠할지 고른다(기본: 혼잡도)."""
    if value is None:
        value = lambda s: crowd_level(s["remaining"], s["capacity"])
    by_id = {(s["date"], s["period"]): s for s in slots}
    grid = []
    for d in dates:
        row = []
        for p in periods:
            s = by_id.get((d, p))
            row.append({"slot": s, "level": value(s), "full": s["remaining"] <= 0} if s else None)
        grid.append(row)
    return grid


def extremes(grid):
    """가장 붐비는 칸과 가장 한산한 칸."""
    cells = [c for row in grid for c in row if c]
    if not cells:
        return None, None
    cells.sort(key=lambda c: c["level"], reverse=True)
    return cells[0], cells[-1]
