# 기출 열람 예약 시스템 — 시작 파일
# 담당 표시: 파일 맨 위 주석에 적혀 있다. 시온 = 접근성·시뮬레이터·혼잡도, 수인 = 공지·예약·입실 확인·형평성.

import streamlit as st

st.set_page_config(page_title="기출 열람", page_icon="📚", layout="centered")

pages = {
    "": [st.Page("views/home.py", title="홈", icon=":material/home:", default=True)],
    "예약": [
        st.Page("views/notice.py", title="공지", icon=":material/campaign:"),
        st.Page("views/reserve.py", title="예약", icon=":material/event_available:"),
        st.Page("views/checkin.py", title="입실 확인", icon=":material/how_to_reg:"),
    ],
    "분석": [
        st.Page("views/access.py", title="접근성 점수", icon=":material/route:"),
        st.Page("views/simulator.py", title="시나리오 시뮬레이터", icon=":material/tune:"),
        st.Page("views/heatmap_page.py", title="혼잡도 히트맵", icon=":material/grid_view:"),
        st.Page("views/equity_page.py", title="형평성 지표", icon=":material/balance:"),
    ],
}

with st.sidebar:
    st.text_input("닉네임", key="nick", max_chars=20, placeholder="예: 파란고래 (실명 X)")
    st.caption("시연용 데이터 · 닉네임만 저장돼요")

st.navigation(pages).run()
