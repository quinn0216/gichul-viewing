# 담당: 수인 — 예약
# 흐름: 날짜·시간대 고르기 → 남은 자리 확인 → 그날 열린 과목 고르기 → 예약
#       마감이면 같은 날 다른 시간대나 다른 날을 바로 알려 준다.

import streamlit as st

from core.store import act
from core.ui import build_slots, date_label, load, need_nickname, setup, subject_names

setup("예약")
nick = need_nickname()

# 예약 직후 다시 그린 화면에서 결과를 보여 준다 (남은 자리 숫자가 바로 바뀌게)
flash = st.session_state.pop("r_flash", None)
if flash:
    getattr(st, flash[0])(flash[1])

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


def other_slots():
    """마감일 때 보여 줄 다른 시간: 같은 날 먼저, 그다음 다른 날. 남은 자리가 많은 순."""
    same = [s for s in slots.values() if s["date"] == date and s["remaining"] > 0]
    rest = [s for s in slots.values() if s["date"] != date and s["remaining"] > 0]
    pick = sorted(same, key=lambda s: -s["remaining"]) + sorted(rest, key=lambda s: (s["date"], -s["remaining"]))
    return pick[:3]


def show_others():
    others = other_slots()
    if others:
        st.markdown("**지금 예약할 수 있는 시간**\n" + "\n".join(
            f"- {date_label(s['date'])} {s['period']} · {s['remaining']}석 남음" for s in others))
    else:
        st.caption("열람 기간 안에 남은 자리가 없어요.")


if slot["remaining"] <= 0:
    st.warning("이 시간은 자리가 다 찼어요. 다른 시간을 골라 주세요.")
    show_others()
    st.stop()

open_subjects = [s for s in cfg["subjects"] if s["openFrom"] <= date <= s["openUntil"]]
if not open_subjects:
    st.warning("이 날짜에는 열람할 수 있는 과목이 없어요. 다른 날짜를 골라 주세요.")
    st.stop()

from core.rules import DAILY_LIMIT, MAX_SUBJECTS_PER_SLOT

subject_ids_picked = st.multiselect(
    "볼 과목", [s["id"] for s in open_subjects], default=[open_subjects[0]["id"]],
    format_func=lambda i: names[i], max_selections=MAX_SUBJECTS_PER_SLOT,
)
st.caption(f"한 시간대에 자리 하나로 {MAX_SUBJECTS_PER_SLOT}과목까지 볼 수 있어요. 하루 {DAILY_LIMIT}칸까지 예약돼요. 예약한 시간에 입실 확인을 해야 자리가 확정돼요.")

if st.button("예약하기", type="primary", use_container_width=True):
    result = act("reserve", nickname=nick, date=date, period=period, subjects=subject_ids_picked)
    if result.get("ok"):
        picked = ", ".join(names[i] for i in subject_ids_picked)
        st.session_state["r_flash"] = ("success", f"{date_label(date)} {period} {picked} 예약 완료")
        st.rerun()
    elif result.get("full"):
        st.error("방금 자리가 다 찼어요. 다른 시간을 골라 주세요.")
        show_others()
    else:
        st.error(result.get("error", "예약하지 못했어요. 잠시 후 다시 시도해 주세요."))
