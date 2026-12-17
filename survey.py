# 같이 쓰는 파일 (시온 + 수인)
# 추가 설문 원자료(data/survey2.csv)를 읽어서 응답자 한 명당 한 줄로 정리한다.
# 원자료에서 응답 시각 열은 지웠다. 이름·학번은 처음부터 받지 않았다.
#
# 정리 규칙 (보고서에도 그대로 적는다)
#   - 첫 문항(보고 싶었던 과목)을 비운 응답은 뺀다. (59개 중 3개, 나머지 칸도 거의 비어 있음)
#   - 갈 수 있는 날 수를 비운 칸은 '모름'(None)으로 둔다. 0일로 보지 않는다.
#   - 과목당 시간은 구간 가운데 값으로 바꾼다. '40분 이상'은 45분으로 본다(가정).

import csv
import os
from statistics import mean

PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "survey2.csv")

SUBJECTS = ["국어", "영어", "수학", "비철", "경제", "현세", "공정", "국제법", "스페인어"]
PERIODS = {"점심": "days_lunch", "자습1": "days_ya1", "자습2": "days_ya2"}
MINUTES = {"10분 이하": 5, "10~20분": 15, "20~30분": 25, "30~40분": 35, "40분 이상": 45}


def _subjects(cell):
    return [s for s in cell.split(";") if s]


def _days(cell):
    return int(cell.replace("일", "")) if cell else None


def load(path=PATH, over40=45):
    """응답자 목록. 각 응답자: want, library, photo(과목 목록), days{시간대: 0~5 또는 None}, minutes(분 또는 None)"""
    table = dict(MINUTES, **{"40분 이상": over40})
    people = []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            want = _subjects(row["want"])
            if not want:
                continue
            people.append({
                "want": want,
                "library": _subjects(row["library"]),
                "photo": _subjects(row["photo"]),
                "days": {p: _days(row[col]) for p, col in PERIODS.items()},
                "minutes": table.get(row["minutes"]),
            })
    return people


def summary(people):
    """보고서 표에 쓰는 요약값. 비운 칸은 빼고 평균을 낸다."""
    out = {"n": len(people), "mean_subjects": mean(len(p["want"]) for p in people)}
    for per in PERIODS:
        vals = [p["days"][per] for p in people if p["days"][per] is not None]
        out[f"avail_{per}"] = mean(vals) / 5
        out[f"answered_{per}"] = len(vals)
    mins = [p["minutes"] for p in people if p["minutes"] is not None]
    out["minutes_per_subject"] = mean(mins)
    out["answered_minutes"] = len(mins)
    out["want_count"] = {s: sum(s in p["want"] for p in people) for s in SUBJECTS}
    out["library_count"] = {s: sum(s in p["library"] for p in people) for s in SUBJECTS}
    out["photo_count"] = {s: sum(s in p["photo"] for p in people) for s in SUBJECTS}
    return out
