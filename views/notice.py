# 담당: 수인 — 공지. 내용은 core/config.py의 NOTICES에서 고친다.
# 흐름: 열람에 필요한 정보(기간, 시간대, 과목, 규칙)를 한곳에 모은다.
# (오스트롬 연계: 누가, 언제, 어떻게 쓸 수 있는지 경계를 분명히 한다)
# (오스트롬 연계: 쓰는 사람이 규칙을 정하는 데 참여한다 → 맨 아래 '의견 보내기')

import streamlit as st

from core.config import NOTICES
from core.ui import date_label, load, setup

# 구글 폼 주소를 여기에 붙여 넣는다. 비워 두면 '준비 중'으로 보인다.
# 폼 설정: 이메일 수집 안 함, 로그인 필요 해제 (익명으로 받기)
SURVEY_URL = "https://docs.google.com/forms/d/e/1FAIpQLScOfGAfzL9BKrADNt7XnFzARVpb11MLfjg3d0gl4WUcjxNPqA/viewform"   # 이용 만족도 조사
SUGGEST_URL = "https://docs.google.com/forms/d/e/1FAIpQLSc_5oMwC-CGNFNA6z6IeM4xiy3yYq-aw9W0J37TNXDdG9CI6A/viewform"  # 익명 건의함

setup("공지")
cfg = load()["config"]

c1, c2 = st.columns(2)
c1.metric("열람 기간", f"{date_label(cfg['dates'][0])} ~ {date_label(cfg['dates'][-1])}")
c2.metric("공개 과목", f"{len(cfg['subjects'])}과목")

for n in NOTICES:
    with st.container(border=True):
        st.markdown(f"**{n['title']}**")
        st.write(n["body"])

st.subheader("시간대별 자리와 열람 시간")
st.dataframe(
    [{"시간대": p, "자리": f"{v['seats']}석", "열람 시간": f"{v['minutes']}분"} for p, v in cfg["periods"].items()],
    hide_index=True, use_container_width=True,
)

st.subheader("과목별 열람 기간")
rows = [{"과목": s["name"], "기간": f"{date_label(s['openFrom'])} ~ {date_label(s['openUntil'])}"} for s in cfg["subjects"]]
st.dataframe(rows, hide_index=True, use_container_width=True)

st.subheader("의견 보내기")
st.caption("열람 시간, 예약 횟수, 자리 배정 방식에 대한 의견을 받아요. 이름이나 닉네임은 받지 않아요.")
a, b = st.columns(2)
for col, label, url in ((a, "이용 만족도 조사", SURVEY_URL), (b, "익명 건의함", SUGGEST_URL)):
    if url:
        col.link_button(label, url, use_container_width=True)
    else:
        col.button(f"{label} (준비 중)", disabled=True, use_container_width=True)

with st.expander("모인 의견은 어떻게 쓰이나요?"):
    st.markdown(
        "1. 학생자치회와 학급 대표가 모인 의견을 읽고 규칙 변경안을 만들어요.\n"
        "2. 변경안을 학교와 협의해서 바꿀 수 있는지 검토해요.\n"
        "3. 규칙이 바뀌면 다음 열람 기간에 지니계수와 만족도를 다시 재서 효과를 확인해요."
    )
