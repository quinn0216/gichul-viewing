# 담당: 수인 — 입실 확인 (내 예약 / 진행자 화면)
# 흐름: 진행자(사서 선생님)가 입실·퇴실·노쇼를 기록한다 → 이 기록이 형평성 지표의 데이터가 된다.
# (오스트롬 연계: 이용 상황을 확인한다 / 법사 연계: 공개는 유지하고 유출은 막는다)

import streamlit as st

from core.store import act
from core.ui import date_label, load, need_nickname, setup, subject_label, subject_names

setup("입실 확인")
nick = need_nickname()
state = load()
cfg = state["config"]
names = subject_names(cfg)
res = sorted(state["reservations"], key=lambda r: (r["date"], r["period"], r["nickname"]))


def admin_ok():
    """진행자 기능은 Streamlit Secrets의 ADMIN_PIN을 아는 사람만 쓴다. 설정이 없으면 잠가 둔다."""
    try:
        pin = str(st.secrets["ADMIN_PIN"])
    except Exception:
        return False
    return st.session_state.get("admin_pin", "") == pin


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
            a.markdown(f"**{date_label(r['date'])} {r['period']}**  \n{subject_label(r['subject'], names)} · `{r['status']}`")
            if r["status"] == "예약":
                if b.button("취소", key=f"c{r['id']}", use_container_width=True):
                    show(act("cancel", id=r["id"], nickname=nick))
            else:
                if b.button("퇴실", key=f"o{r['id']}", type="primary", use_container_width=True):
                    show(act("checkout", id=r["id"]))

with tab_all:
    st.text_input("진행자 비밀번호", type="password", key="admin_pin")
    dates = sorted({r["date"] for r in res})
    if not admin_ok():
        st.caption("진행자(사서 선생님)만 쓰는 화면이에요.")
    elif not dates:
        st.caption("예약이 아직 없어요.")
    else:
        d = st.selectbox("날짜", dates, format_func=date_label)
        day = [r for r in res if r["date"] == d]
        m1, m2, m3 = st.columns(3)
        m1.metric("입실 대기", sum(1 for r in day if r["status"] == "예약"))
        m2.metric("열람 중·완료", sum(1 for r in day if r["status"] in ("입실", "퇴실")))
        m3.metric("노쇼", sum(1 for r in day if r["status"] == "노쇼"))
        st.caption("입실 기록은 누가 언제 어느 시간대를 썼는지 남겨 유출을 막고, 형평성 지표 계산에도 쓰여요.")
        for r in [r for r in day if r["status"] in ("예약", "입실")]:
            with st.container(border=True):
                a, b, c = st.columns([3, 1, 1])
                since = f" · {r['checkinAt'][11:16]} 입실" if r.get("checkinAt") else ""
                a.markdown(f"**{r['period']}** {r['nickname']}  \n{subject_label(r['subject'], names)} · `{r['status']}`{since}")
                if r["status"] == "예약":
                    if b.button("입실", key=f"i{r['id']}", type="primary"):
                        show(act("checkin", id=r["id"]))
                    if c.button("노쇼", key=f"n{r['id']}"):
                        show(act("noshow", id=r["id"]))
                else:
                    if b.button("퇴실", key=f"x{r['id']}"):
                        show(act("checkout", id=r["id"]))

    if admin_ok():
        with st.expander("테스트 데이터 지우기"):
            word = st.text_input("확인을 위해 '초기화'를 입력", key="reset_word")
            if st.button("전체 초기화"):
                show(act("reset", confirm=word))
