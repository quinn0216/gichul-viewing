# 담당: 수인 — 형평성 지표 (지니계수)

import altair as alt
import pandas as pd
import streamlit as st

from core.equity import gini, lorenz_points, top_share
from core.ui import load, setup

setup("형평성 지표")
st.caption("열람 기회가 고르게 돌아갔는지 재요. 0이면 모두 똑같고, 1에 가까울수록 몇 명에게 쏠렸어요.")

state = load()
counts = {}
for r in state["reservations"]:
    if r["status"] in ("예약", "입실", "퇴실"):
        counts[r["nickname"]] = counts.get(r["nickname"], 0) + 1

values = list(counts.values())
if len(values) < 3:
    st.info("닉네임이 3명 이상 예약해야 계산할 수 있어요.")
    st.stop()

a, b, c = st.columns(3)
a.metric("지니계수", f"{gini(values):.2f}")
b.metric("상위 20%가 차지한 비율", f"{top_share(values):.0%}")
c.metric("예약한 학생", len(values))

pts = pd.DataFrame(lorenz_points(values), columns=["학생 누적 비율", "예약 누적 비율"])
line = alt.Chart(pts).mark_line(color="#2563eb", strokeWidth=3).encode(
    x=alt.X("학생 누적 비율", axis=alt.Axis(format="%")), y=alt.Y("예약 누적 비율", axis=alt.Axis(format="%")))
diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(color="#aab1bd", strokeDash=[5, 4]).encode(x="x", y="y")
st.subheader("로렌츠 곡선")
st.altair_chart((diag + line).properties(height=300), use_container_width=True)
st.caption("점선(완전 평등)에서 멀수록 쏠림이 커요.")
