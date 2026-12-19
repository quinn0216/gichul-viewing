import streamlit as st

from core.rules import ACTIVE
from core.ui import build_slots, date_label, load, setup, subject_label, subject_names

setup("기출 열람")
state = load()
cfg, res = state["config"], state["reservations"]
slots = build_slots(cfg, res)
names = subject_names(cfg)

nick = st.session_state.get("nick", "").strip()
mine = [r for r in res if r["nickname"] == nick and r["status"] in ACTIVE] if nick else []

capacity = sum(s["capacity"] for s in slots)
used = sum(s["used"] for s in slots)

c1, c2, c3 = st.columns(3)
c1.metric("남은 자리", capacity - used, help="열람 기간 전체")
c2.metric("전체 예약", len([r for r in res if r["status"] in ACTIVE]))
c3.metric("내 예약", len(mine) if nick else "–")

st.subheader("내 예약")
if not nick:
    st.caption("왼쪽에서 닉네임을 입력하면 보여요.")
elif not mine:
    st.caption("아직 예약이 없어요. 예약 메뉴에서 시간대를 골라 보세요.")
else:
    for r in sorted(mine, key=lambda r: (r["date"], r["period"])):
        with st.container(border=True):
            a, b = st.columns([3, 1])
            a.markdown(f"**{date_label(r['date'])} {r['period']}**  \n{subject_label(r['subject'], names)}")
            b.markdown(f"`{r['status']}`")

st.subheader("가까운 열람 시간")
for s in [s for s in slots if s["remaining"] > 0][:4]:
    with st.container(border=True):
        a, b = st.columns([3, 1])
        a.markdown(f"**{date_label(s['date'])} {s['period']}**")
        b.markdown(f"{s['remaining']}/{s['capacity']}석")
