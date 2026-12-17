# 담당: 수인 — 입실 확인 (내 예약 / 진행자 화면)

import streamlit as st

from core.store import act
from core.ui import date_label, load, need_nickname, setup, subject_names

setup("입실 확인")
nick = need_nickname()
state = load()
cfg = state["config"]
names = subject_names(cfg)
res = sorted(state["reservations"], key=lambda r: (r["date"], r["period"], r["nickname"]))


def show(msg):
    if msg.get("ok"):
        st.rerun()
    st.error(msg.get("error", "처리하지 못했어요."))


tab_me, tab_all = st.tabs(["내 예약", "진행자"])

with tab_me:
    mine = [r for r in res if r["nickname"] == nick and r["status"] in ("예약", "입실")]
    if not mine:
        st.caption("처리할 예약이 없어요.")
    for r in mine:
        with st.container(border=True):
            a, b = st.columns([3, 2])
            a.markdown(f"**{date_label(r['date'])} {r['period']}**  \n{names.get(r['subject'], r['subject'])} · `{r['status']}`")
            if r["status"] == "예약":
                if b.button("취소", key=f"c{r['id']}", use_container_width=True):
                    show(act("cancel", id=r["id"], nickname=nick))
            else:
                if b.button("퇴실", key=f"o{r['id']}", type="primary", use_container_width=True):
                    show(act("checkout", id=r["id"]))

with tab_all:
    dates = sorted({r["date"] for r in res})
    if not dates:
        st.caption("예약이 아직 없어요.")
    else:
        d = st.selectbox("날짜", dates, format_func=date_label)
        for r in [r for r in res if r["date"] == d and r["status"] in ("예약", "입실")]:
            with st.container(border=True):
                a, b, c = st.columns([3, 1, 1])
                a.markdown(f"**{r['period']}** {r['nickname']}  \n{names.get(r['subject'], r['subject'])} · `{r['status']}`")
                if r["status"] == "예약":
                    if b.button("입실", key=f"i{r['id']}", type="primary"):
                        show(act("checkin", id=r["id"]))
                    if c.button("노쇼", key=f"n{r['id']}"):
                        show(act("noshow", id=r["id"]))
                else:
                    if b.button("퇴실", key=f"x{r['id']}"):
                        show(act("checkout", id=r["id"]))

with st.expander("테스트 데이터 지우기"):
    word = st.text_input("확인을 위해 '초기화'를 입력", key="reset_word")
    if st.button("전체 초기화") :
        show(act("reset", confirm=word))
