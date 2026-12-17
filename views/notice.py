# 담당: 수인 — 공지. 내용은 core/config.py의 NOTICES에서 고친다.

import streamlit as st

from core.config import NOTICES
from core.ui import date_label, load, setup

setup("공지")
cfg = load()["config"]

for n in NOTICES:
    with st.container(border=True):
        st.markdown(f"**{n['title']}**")
        st.write(n["body"])

st.subheader("과목별 열람 기간")
rows = [{"과목": s["name"], "기간": f"{date_label(s['openFrom'])} ~ {date_label(s['openUntil'])}"} for s in cfg["subjects"]]
st.dataframe(rows, hide_index=True, use_container_width=True)
