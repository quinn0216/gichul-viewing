# 담당: 시온 — 접근성 점수

import streamlit as st

from core.analysis import accessibility_score
from core.ui import build_slots, date_label, load, setup, slot_label, subject_names

setup("접근성 점수")
st.caption("내 빈 시간 안에서 보고 싶은 과목에 얼마나 닿을 수 있는지 계산해요.")

state = load()
cfg = state["config"]
slots = build_slots(cfg, state["reservations"])
by_id = {s["id"]: s for s in slots}
names = subject_names(cfg)
by_subject = {s["id"]: s for s in cfg["subjects"]}

need_ids = st.multiselect("보고 싶은 과목", list(by_subject), format_func=lambda i: names[i],
                          default=["kor", "math", "econ", "justice"])
free_ids = st.multiselect("내가 비는 시간대", [s["id"] for s in slots],
                          format_func=lambda i: f"{slot_label(by_id[i]['date'], by_id[i]['period'])} · {by_id[i]['remaining']}석",
                          default=[s["id"] for s in slots if s["period"] == "점심"][:3])

if not need_ids or not free_ids:
    st.stop()

res = accessibility_score([by_subject[i] for i in need_ids], [by_id[i] for i in free_ids])
a, b = st.columns(2)
a.metric("접근성 점수", f"{res['score']:.0%}")
b.metric("볼 수 있는 과목", f"{len(res['assigned'])}/{len(need_ids)}")

if res["assigned"]:
    st.subheader("추천 배정")
    rows = [{"과목": names[sid], "시간대": slot_label(by_id[slot]["date"], by_id[slot]["period"])}
            for sid, slot in res["assigned"].items()]
    st.dataframe(rows, hide_index=True, use_container_width=True)

if res["unreachable"]:
    st.subheader("닿지 못하는 과목")
    for u in res["unreachable"]:
        st.markdown(f"- **{u['subject']['name']}** — {u['reason']}")
