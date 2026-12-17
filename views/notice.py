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
