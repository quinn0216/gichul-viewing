# 담당: 수인 — 형평성 지표 (지니계수)
# 흐름: 입실 기록으로 학생별 열람 시간을 구한다 → 지니계수·로렌츠 곡선으로 쏠림을 잰다
#       → 기준을 넘으면 규칙 조정안을 보여 준다 (결정은 대의원회·학교운영위원회 건의로)

import altair as alt
import pandas as pd
import streamlit as st

from core.equity import gini, lorenz_points, rule_suggestions, top_share, usage_table
from core.ui import load, setup

setup("형평성 지표")
st.caption("열람 시간이 학생들에게 고르게 돌아갔는지 재요. 0이면 모두 똑같고, 1에 가까울수록 몇 명에게 쏠렸어요.")

with st.expander("이 화면의 근거"):
    st.markdown(
        "- **경제**: 지니계수와 로렌츠 곡선으로 불평등의 크기를 숫자와 그림으로 보여 줘요.\n"
        "- **오스트롬 『공유의 비극을 넘어』**: 함께 쓰는 자원은 이용 상황을 확인하고, "
        "그 결과로 이용자가 규칙을 다시 정할 때 오래 유지돼요.\n"
        "- **학교운영위원회 규정 제15조**: 학생이 안건을 낼 때 설문 결과를 함께 내야 해요. "
        "이 화면의 기록도 규칙 변경을 건의할 근거 자료가 돼요."
    )

state = load()
rows = usage_table(state["reservations"], state.get("unmet", []), state["config"])

if len(rows) < 3:
    st.info("신청한 학생이 3명 이상이어야 계산할 수 있어요.")
    st.stop()

# 열람 기간 중에는 아직 차례가 오지 않은 학생이 0분으로 들어가 값이 커 보일 수 있어서 기본은 뺀다.
with_waiting = st.toggle("아직 이용 전인 학생도 포함", value=False,
                         help="열람 기간이 끝난 뒤에는 켜도 돼요. 기간 중에는 끄고 보는 게 정확해요.")
counted = rows if with_waiting else [r for r in rows if r["상태"] != "이용 전"]
values = [r["열람 시간(분)"] for r in counted]

used = sum(values) > 0
g = gini(values)
missed = sum(1 for r in rows if r["상태"] == "이용 못 함")

a, b = st.columns(2)
a.metric("지니계수", f"{g:.2f}" if used else "–", help="실제 입실 기록 기준")
b.metric("상위 20%가 쓴 열람 시간", f"{top_share(values):.0%}" if used else "–")
c, d = st.columns(2)
c.metric("신청한 학생", len(rows))
d.metric("이용하지 못한 학생", missed, help="노쇼했거나, 마감으로 예약하지 못한 학생")

if not used:
    st.info("아직 입실 기록이 없어요. 입실 확인이 쌓이면 계산돼요.")
    st.stop()

pts = pd.DataFrame(lorenz_points(values), columns=["학생 누적 비율", "열람 시간 누적 비율"])
line = alt.Chart(pts).mark_line(color="#2563eb", strokeWidth=3).encode(
    x=alt.X("학생 누적 비율", axis=alt.Axis(format="%")), y=alt.Y("열람 시간 누적 비율", axis=alt.Axis(format="%")))
diag = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(color="#aab1bd", strokeDash=[5, 4]).encode(x="x", y="y")
st.subheader("로렌츠 곡선")
st.altair_chart((diag + line).properties(height=300), use_container_width=True)
st.caption("점선(완전 평등)에서 멀수록 쏠림이 커요. 열람을 적게 한 학생부터 차례로 더한 그래프예요.")

st.subheader("규칙 점검")
threshold = st.slider("검토 기준 (팀이 정한 시범값)", 0.10, 0.60, 0.30, 0.05,
                      help="정답이 있는 값이 아니에요. 보고서에 왜 이 값으로 정했는지 적어 주세요.")
tips = rule_suggestions(g, rows, threshold)
if g >= threshold:
    st.warning(f"열람 시간이 일부 학생에게 몰려 있어요 (지니계수 {g:.2f} ≥ 기준 {threshold:.2f}).")
else:
    st.success(f"기준 안에서 고르게 나뉘고 있어요 (지니계수 {g:.2f} < 기준 {threshold:.2f}).")
if tips:
    st.markdown("**검토해 볼 규칙 조정안**\n" + "\n".join(f"- {t}" for t in tips))
    st.caption("조정안은 제안일 뿐이에요. 실제 변경은 대의원회와 학교운영위원회를 거쳐 정해요.")

with st.expander("규칙을 고치는 순서"):
    st.markdown(
        "1. **의견 모으기**: 공지 화면의 이용 만족도 조사와 익명 건의함\n"
        "2. **변경안 만들기**: 학생자치회·학급 대표가 의견과 이 화면의 지니계수를 함께 보고 정리\n"
        "3. **학교와 협의**: 바꿀 수 있는지 검토\n"
        "4. **다시 재기**: 규칙이 바뀐 뒤 다음 열람 기간에 지니계수와 만족도를 다시 비교"
    )

with st.expander("학생별 열람 현황"):
    st.dataframe(rows, hide_index=True, use_container_width=True)

st.caption("시연용 데이터예요. 실제 결과가 아니라 작동 방식을 보여 줘요.")
