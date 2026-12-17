# 열람 일정 기본값과 공지 내용.
# 실제 서비스에서는 앱스크립트(Code.gs)의 CONFIG가 기준이고, 이 값은 로컬 테스트용이다.
# 두 곳의 값이 같아야 하므로 바꿀 때 함께 고친다.

DEFAULT_CONFIG = {
    "dates": ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"],
    "periods": {
        "점심": {"seats": 20, "minutes": 40},
        "자습1": {"seats": 15, "minutes": 50},
        "자습2": {"seats": 15, "minutes": 50},
    },
    "subjects": [
        {"id": "kor", "name": "국어", "openFrom": "2026-12-21", "openUntil": "2026-12-25"},
        {"id": "eng", "name": "영어", "openFrom": "2026-12-21", "openUntil": "2026-12-25"},
        {"id": "math", "name": "수학", "openFrom": "2026-12-21", "openUntil": "2026-12-24"},
        {"id": "phil", "name": "비철", "openFrom": "2026-12-22", "openUntil": "2026-12-25"},
        {"id": "econ", "name": "경제", "openFrom": "2026-12-22", "openUntil": "2026-12-25"},
        {"id": "modern", "name": "현세", "openFrom": "2026-12-21", "openUntil": "2026-12-23"},
        {"id": "justice", "name": "공정", "openFrom": "2026-12-23", "openUntil": "2026-12-25"},
        {"id": "intlaw", "name": "국제법", "openFrom": "2026-12-21", "openUntil": "2026-12-23"},
        {"id": "spanish", "name": "스페인어", "openFrom": "2026-12-22", "openUntil": "2026-12-24"},
    ],
}

# 담당: 수인 — 공지는 여기에서 고친다.
# 담당: 수인 — 공지. 내용은 core/config.py의 NOTICES에서 고친다.
# 흐름: 열람에 필요한 정보(기간, 시간대, 과목, 규칙)를 한곳에 모은다.
# (오스트롬 연계: 누가, 언제, 어떻게 쓸 수 있는지 경계를 분명히 한다)

import streamlit as st

from core.config import NOTICES
from core.ui import date_label, load, setup

setup("공지")
cfg = load()["config"]

c1, c2 = st.columns(2)
c1.metric("열람 기간", f"{date_label(cfg['dates'][0])} ~ {date_label(cfg['dates'][-1])}")
c2.metric("공개 과목", f"{len(cfg['subjects'])}과목")

for n in NOTICES:
    with st.container(border=True):
        st.markdown(f"**{n['title']}**")
        st.write(n["body"])

st.subheader("시간대별 자리와 열람 시간")
st.dataframe(
    [{"시간대": p, "자리": f"{v['seats']}석", "열람 시간": f"{v['minutes']}분"} for p, v in cfg["periods"].items()],
    hide_index=True, use_container_width=True,
)

st.subheader("과목별 열람 기간")
rows = [{"과목": s["name"], "기간": f"{date_label(s['openFrom'])} ~ {date_label(s['openUntil'])}"} for s in cfg["subjects"]]
st.dataframe(rows, hide_index=True, use_container_width=True)
