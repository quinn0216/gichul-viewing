# 담당: 시온 — 시나리오 시뮬레이터 (분 단위, 설문 응답자 재표본)

import json

import pandas as pd
import streamlit as st

from core import assumptions as A
from core import survey
from core.analysis import DEFAULT_SCENARIO, preset_scenarios, run_scenario
from core.ui import setup

setup("시나리오 시뮬레이터")
st.caption("설문 응답자를 바탕으로 우리 학년 195명을 만들고, 열람 방식마다 3주 동안 돌려 봐요.")


@st.cache_data(show_spinner=False)
def run_cached(sc_json):
    return run_scenario(json.loads(sc_json))


@st.cache_data(show_spinner=False)
def survey_summary():
    return survey.summary(survey.load())


base = json.loads(json.dumps(DEFAULT_SCENARIO))

with st.expander("입력값과 출처"):
    st.dataframe(pd.DataFrame(A.SOURCES, columns=["값", "내용", "출처"]), hide_index=True, use_container_width=True)
    s = survey_summary()
    st.caption(
        f"설문 응답 {s['n']}명 · 보고 싶은 과목 평균 {s['mean_subjects']:.1f}개 · 과목당 평균 {s['minutes_per_subject']:.0f}분 · "
        f"갈 수 있는 날 비율 점심 {s['avail_점심']:.0%}, 야자1 {s['avail_자습1']:.0%}, 야자2 {s['avail_자습2']:.0%}"
    )
    c1, c2, c3 = st.columns(3)
    base["seats"] = c1.number_input("좌석 수", 1, 200, base["seats"])
    base["period_minutes"]["점심"] = c2.number_input("점심 실제 열람(분)", 5, 60, base["period_minutes"]["점심"], step=5)
    ya = c3.number_input("야자 한 교시(분)", 10, 120, base["period_minutes"]["자습1"], step=5)
    base["period_minutes"]["자습1"] = base["period_minutes"]["자습2"] = ya
    base["over40"] = st.select_slider("설문 '40분 이상'을 몇 분으로 볼까", [40, 45, 50, 60], value=base["over40"])

base["policy"] = st.radio("배정 방식", ["선착순", "균형"], horizontal=True,
                          help="선착순: 소식이 빠른 학생이 먼저 자리를 잡아요. 균형: 덜 본 학생에게 먼저 줘요.")

rows = []
for sc in preset_scenarios(base):
    r = run_cached(json.dumps(sc, ensure_ascii=False, sort_keys=True))
    rows.append({"시나리오": sc["name"], "다 본 학생": r["met_ratio"], "한 과목도 못 끝낸 학생": r["never_ratio"],
                 "1인당 끝낸 과목": r["mean_subjects_done"], "평균 충족도": r["mean_fraction"],
                 "쏠림(지니)": r["gini"], "공급÷수요": r["supply_demand"]})
df = pd.DataFrame(rows)

a, b, c = st.columns(3)
a.metric("다 본 학생 · 현행", f"{df.iloc[0]['다 본 학생']:.0%}")
b.metric("공간 확대", f"{df.iloc[1]['다 본 학생']:.0%}")
c.metric("시간 확대 (야자1·2)", f"{df.iloc[3]['다 본 학생']:.0%}")

st.subheader("시나리오 비교")
st.dataframe(
    df, hide_index=True, use_container_width=True,
    column_config={
        "다 본 학생": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
        "한 과목도 못 끝낸 학생": st.column_config.NumberColumn(format="percent"),
        "1인당 끝낸 과목": st.column_config.NumberColumn(format="%.1f"),
        "평균 충족도": st.column_config.NumberColumn(format="percent"),
        "쏠림(지니)": st.column_config.NumberColumn(format="%.2f"),
        "공급÷수요": st.column_config.NumberColumn(format="%.2f"),
    },
)
st.caption("30회 평균. 설정이 같으면 결과도 같아요. 설문 응답자와 가정값에 기대는 추정이라 실측값이 아니에요.")
