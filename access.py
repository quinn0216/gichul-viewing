# 담당: 시온 — 시간 접근성 (분 단위)

import json

import pandas as pd
import streamlit as st

from core.analysis import DEFAULT_SCENARIO, access_scenarios, accessibility_score, respondent_access, time_access
from core.ui import build_slots, load, setup, slot_label, subject_names

setup("접근성 점수")
st.caption("자리가 늘 있다고 볼 때, 내 시간으로 필요한 기출을 다 볼 수 있는지 재요. (갈 수 있는 시간 ÷ 필요한 시간)")

base = json.loads(json.dumps(DEFAULT_SCENARIO))


@st.cache_data(show_spinner=False)
def respondent_table(sc_json):
    rows = []
    for sc in access_scenarios(json.loads(sc_json)):
        s = respondent_access(sc)
        rows.append({
            "운영": sc["name"],
            "필요한 시간을 다 낼 수 있음": sum(x >= 1 for x in s) / len(s),
            "절반도 못 냄": sum(x < 0.5 for x in s) / len(s),
            "중앙값": sorted(s)[len(s) // 2],
            "응답자": len(s),
        })
    return pd.DataFrame(rows)


tab_survey, tab_me, tab_helper = st.tabs(["설문 응답자", "내 점수", "예약 도우미"])

with tab_survey:
    df = respondent_table(json.dumps(base, ensure_ascii=False, sort_keys=True))
    a, b = st.columns(2)
    a.metric("다 낼 수 있는 응답자 · 현행", f"{df.iloc[0]['필요한 시간을 다 낼 수 있음']:.0%}")
    b.metric("야자1까지 열면", f"{df.iloc[1]['필요한 시간을 다 낼 수 있음']:.0%}")
    st.dataframe(df, hide_index=True, use_container_width=True, column_config={
        "필요한 시간을 다 낼 수 있음": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
        "절반도 못 냄": st.column_config.NumberColumn(format="percent"),
        "중앙값": st.column_config.NumberColumn(format="percent"),
    })
    st.caption(f"모든 칸에 답한 설문 응답자 {int(df.iloc[0]['응답자'])}명 기준. 자리 경쟁은 넣지 않았어요. 경쟁까지 넣은 결과는 시뮬레이터에서 봐요.")

with tab_me:
    c1, c2 = st.columns(2)
    n = c1.number_input("보고 싶은 과목 수", 1, 9, 5)
    t = c2.select_slider("한 과목에 걸리는 시간(분)", [15, 25, 35, 45, 60], value=35)
    st.markdown("**열람 주간 5일 중 갈 수 있는 날**")
    cols = st.columns(3)
    days = {p: cols[i].number_input(label, 0, 5, d, key=f"d_{p}")
            for i, (p, label, d) in enumerate([("점심", "점심", 1), ("자습1", "야자1", 3), ("자습2", "야자2", 3)])}
    rows = []
    for sc in access_scenarios(base):
        s = time_access(n, t, days, sc["periods"], sc["period_minutes"], sc["days"])
        rows.append({"운영": sc["name"], "내 시간 접근성": s})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True, column_config={
        "내 시간 접근성": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1)})
    st.caption(f"필요한 시간 {n * t}분 · 열람 기간 {base['days']}일 · 점심 {base['period_minutes']['점심']}분, 야자 한 교시 {base['period_minutes']['자습1']}분")

with tab_helper:
    st.caption("예약할 때 쓰는 도구예요. 고른 시간대마다 한 과목씩, 자리와 공개 기간이 맞게 짝지어 줘요. 한 번에 한 과목을 다 본다고 가정해서, 위 점수와는 따로 봐요.")
    state = load()
    cfg = state["config"]
    slots = build_slots(cfg, state["reservations"])
    by_id = {s["id"]: s for s in slots}
    names = subject_names(cfg)
    by_subject = {s["id"]: s for s in cfg["subjects"]}
    need_ids = st.multiselect("보고 싶은 과목", list(by_subject), format_func=lambda i: names[i], default=["kor", "math", "econ"])
    free_ids = st.multiselect("내가 비는 시간대", [s["id"] for s in slots],
                              format_func=lambda i: f"{slot_label(by_id[i]['date'], by_id[i]['period'])} · {by_id[i]['remaining']}석",
                              default=[s["id"] for s in slots if s["period"] == "점심"][:3])
    if need_ids and free_ids:
        res = accessibility_score([by_subject[i] for i in need_ids], [by_id[i] for i in free_ids])
        if res["assigned"]:
            st.dataframe([{"과목": names[sid], "시간대": slot_label(by_id[slot]["date"], by_id[slot]["period"])}
                          for sid, slot in res["assigned"].items()], hide_index=True, use_container_width=True)
        for u in res["unreachable"]:
            st.markdown(f"- **{u['subject']['name']}** — {u['reason']}")
