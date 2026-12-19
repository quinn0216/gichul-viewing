# 화면 공통 도구: 스타일, 날짜 표기, 현황 계산, 표 그리기

from datetime import date as _date

import streamlit as st

from core.rules import ACTIVE
from core.store import get_state

WEEK = "월화수목금토일"

CSS = """
<style>
  .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 880px;}
  h1 {font-size: 1.7rem !important; font-weight: 700 !important; letter-spacing: -0.02em;}
  h2, h3 {letter-spacing: -0.01em;}
  div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 14px; border-color: #e6e9ef; background: #fff;}
  div[data-testid="stMetric"] {background: #fff; border: 1px solid #e6e9ef; border-radius: 14px; padding: 14px 16px;}
  div[data-testid="stMetricValue"] {font-weight: 700;}
  .stButton > button {border-radius: 10px; font-weight: 600;}
  section[data-testid="stSidebar"] {background: #ffffff; border-right: 1px solid #e6e9ef;}
  .heat {border-collapse: separate; border-spacing: 6px; width: 100%; table-layout: fixed;}
  .heat th {font-weight: 600; font-size: 0.85rem; color: #5b6575; text-align: center; padding: 4px;}
  .heat td {border-radius: 10px; text-align: center; padding: 14px 4px; font-weight: 600; font-size: 0.95rem;}
  .heat td.empty {background: #f0f2f5; color: #aab1bd;}
  .legend {display: flex; gap: 10px; flex-wrap: wrap; font-size: 0.8rem; color: #5b6575; margin-top: 8px;}
  .legend i {display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 4px; vertical-align: -1px;}
</style>
"""


def setup(title, icon=""):
    st.markdown(CSS, unsafe_allow_html=True)
    st.title(f"{icon} {title}".strip())


def date_label(d):
    y, m, dd = map(int, d.split("-"))
    return f"{m}/{dd}({WEEK[_date(y, m, dd).weekday()]})"


def slot_label(d, p):
    return f"{date_label(d)} {p}"


def load():
    """현황을 불러온다. 연결이 안 되면 화면에 오류를 보이고 멈춘다."""
    state = get_state()
    if not state.get("ok"):
        st.error(state.get("error", "현황을 불러오지 못했습니다."))
        st.stop()
    return state


def build_slots(config, reservations):
    slots = []
    for d in config["dates"]:
        for p, info in config["periods"].items():
            used = sum(1 for r in reservations if r["date"] == d and r["period"] == p and r["status"] in ACTIVE)
            slots.append({"id": f"{d}_{p}", "date": d, "period": p, "capacity": info["seats"],
                          "used": used, "remaining": info["seats"] - used})
    return slots


def subject_names(config):
    return {s["id"]: s["name"] for s in config["subjects"]}


def subject_ids(cell):
    """시트의 subject 칸("kor,eng")을 과목 id 목록으로."""
    return [x for x in str(cell).split(",") if x]


def subject_label(cell, names):
    return ", ".join(names.get(i, i) for i in subject_ids(cell))


def need_nickname():
    nick = st.session_state.get("nick", "").strip()
    if not nick:
        st.info("왼쪽 메뉴에서 닉네임을 먼저 입력하세요. 실명은 쓰지 마세요.")
        st.stop()
    return nick


def heat_table(row_labels, col_labels, cells):
    """cells[r][c] = (글자, 배경색, 글자색) 또는 None"""
    head = "".join(f"<th>{c}</th>" for c in col_labels)
    body = ""
    for label, row in zip(row_labels, cells):
        tds = "".join(
            '<td class="empty">–</td>' if c is None else f'<td style="background:{c[1]};color:{c[2]}">{c[0]}</td>' for c in row
        )
        body += f"<tr><th>{label}</th>{tds}</tr>"
    return f'<table class="heat"><tr><th></th>{head}</tr>{body}</table>'


def legend_html(levels, full):
    items = [f'<span><i style="background:{lv["color"]};border:1px solid #cfd8e3"></i>{lv["label"]}</span>' for lv in levels]
    items.append(f'<span><i style="background:{full["color"]}"></i>{full["label"]}</span>')
    return '<div class="legend">' + "".join(items) + "</div>"
