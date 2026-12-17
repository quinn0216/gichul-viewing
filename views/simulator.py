# 담당: 시온 — 시나리오 시뮬레이터

import json

import pandas as pd
import streamlit as st

from core.analysis import DEFAULT_SCENARIO, preset_scenarios, run_scenario
from core.ui import load, setup

setup("시나리오 시뮬레이터")
st.caption("열람 방식을 바꾸면 필요한 기출을 다 보는 학생이 얼마나 늘어나는지 가상의 학생으로 돌려 봐요.")

cfg = load()["config"]
period_names = list(cfg["periods"])
base = {
    **DEFAULT_SCENARIO,
    "seats": cfg["periods"]["점심"]["seats"],
    "period_minutes": {p: cfg["periods"][p]["minutes"] for p in period_names},
}


@st.cache_data(show_spinner=False)
def run_cached(sc_json):
    return run_scenario(json.loads(sc_json))


with st.expander("가정값 바꾸기 (설문·인터뷰 결과 넣기)"):
    c1, c2 = st.columns(2)
    base["n_students"] = c1.number_input("학생 수", 20, 1000, base["n_students"], step=10)
    base["mean_subjects"] = c2.number_input("학생당 보고 싶은 과목 수 (설문 Q1)", 1.0, 12.0, base["mean_subjects"], step=0.5)
    base["seats"] = c1.number_input("좌석 수 (인터뷰)", 1, 200, base["seats"])
    base["minutes_per_subject"] = c2.number_input("과목당 필요한 시간(분)", 5, 60, base["minutes_per_subject"], step=5)
    st.markdown("**시간대별 가능한 학생 비율 (설문 Q4)**")
    cols = st.columns(len(period_names))
    for col, p in zip(cols, period_names):
        base["availability"][p] = col.slider(p, 0.0, 1.0, base["availability"][p], 0.05)

policy = st.radio("배정 방식", ["선착순", "균형"], horizontal=True,
                  help="선착순: 소식이 빠른 학생이 먼저 자리를 잡아요. 균형: 덜 본 학생에게 먼저 줘요.")
base["policy"] = policy

rows = []
for sc in preset_scenarios(base):
    r = run_cached(json.dumps(sc, ensure_ascii=False, sort_keys=True))
    rows.append({"시나리오": sc["name"], "다 본 학생": r["met_ratio"], "한 과목도 못 본 학생": r["never_ratio"],
                 "평균 충족도": r["mean_fraction"], "쏠림(지니)": r["gini"], "공급÷수요": r["supply_demand"]})
df = pd.DataFrame(rows)

best = df.loc[df["다 본 학생"].idxmax()]
a, b, c = st.columns(3)
a.metric("다 본 학생 (현행)", f"{df.iloc[0]['다 본 학생']:.0%}")
b.metric("다 본 학생 (최대)", f"{best['다 본 학생']:.0%}", help=best["시나리오"])
c.metric("한 과목도 못 본 학생 (현행)", f"{df.iloc[0]['한 과목도 못 본 학생']:.0%}")

st.subheader("시나리오 비교")
st.dataframe(
    df, hide_index=True, use_container_width=True,
    column_config={
        "다 본 학생": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
        "한 과목도 못 본 학생": st.column_config.NumberColumn(format="percent"),
        "평균 충족도": st.column_config.NumberColumn(format="percent"),
        "쏠림(지니)": st.column_config.NumberColumn(format="%.2f"),
        "공급÷수요": st.column_config.NumberColumn(format="%.2f"),
    },
)
st.caption("가상의 학생 30회 평균이에요. 설정이 같으면 결과도 같아요. 입력값이 가정이라 실제 수치로 읽으면 안 돼요.")
