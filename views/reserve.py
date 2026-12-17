# 담당: 수인 — 예약

import streamlit as st

from core.store import act
from core.ui import build_slots, date_label, load, need_nickname, setup, subject_names

setup("예약")
nick = need_nickname()
state = load()
cfg = state["config"]
slots = {s["id"]: s for s in build_slots(cfg, state["reservations"])}
names = subject_names(cfg)

date = st.segmented_control("날짜", cfg["dates"], format_func=date_label, default=cfg["dates"][0], key="r_date")
period = st.segmented_control("시간대", list(cfg["periods"]), default=list(cfg["periods"])[0], key="r_period")

if not date or not period:
    st.stop()

slot = slots[f"{date}_{period}"]
with st.container(border=True):
    c1, c2 = st.columns(2)
    c1.metric("남은 자리", f"{slot['remaining']}/{slot['capacity']}")
    c2.metric("시간", f"{cfg['periods'][period]['minutes']}분")

open_subjects = [s for s in cfg["subjects"] if s["openFrom"] <= date <= s["openUntil"]]
if not open_subjects:
    st.warning("이 날짜에는 열람할 수 있는 과목이 없어요.")
    st.stop()

subject_id = st.selectbox("과목", [s["id"] for s in open_subjects], format_func=lambda i: names[i])

if st.button("예약하기", type="primary", use_container_width=True):
    result = act("reserve", nickname=nick, date=date, period=period, subject=subject_id)
    if result.get("ok"):
        st.success(f"{date_label(date)} {period} {names[subject_id]} 예약 완료")
    else:
        st.error(result.get("error", "예약하지 못했어요."))
