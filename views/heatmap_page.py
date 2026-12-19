# 담당: 시온 — 혼잡도 히트맵

import streamlit as st

from core.heatmap import FULL, LEVELS, build_grid, extremes, level_for
from core.ui import build_slots, date_label, heat_table, legend_html, load, setup, slot_label, subject_ids, subject_names

setup("혼잡도 히트맵")
state = load()
cfg, res = state["config"], state["reservations"]
slots = build_slots(cfg, res)
periods = list(cfg["periods"])

tab1, tab2 = st.tabs(["시간대별 혼잡도", "과목별 수요"])

with tab1:
    grid = build_grid(slots, cfg["dates"], periods)
    cells = []
    for row in grid:
        out = []
        for c in row:
            if c is None:
                out.append(None)
                continue
            lv = level_for(c["level"], c["full"])
            s = c["slot"]
            out.append((f"{s['used']}/{s['capacity']}", lv["color"], lv["text"]))
        cells.append(out)
    st.markdown(heat_table([date_label(d) for d in cfg["dates"]], periods, cells), unsafe_allow_html=True)
    st.markdown(legend_html(LEVELS, FULL), unsafe_allow_html=True)

    busiest, quietest = extremes(grid)
    if busiest and busiest["slot"]["used"] > 0:
        a, b = st.columns(2)
        a.metric("가장 붐비는 시간", slot_label(busiest["slot"]["date"], busiest["slot"]["period"]),
                 f"{busiest['level']:.0%}", delta_color="off")
        b.metric("가장 한산한 시간", slot_label(quietest["slot"]["date"], quietest["slot"]["period"]),
                 f"{quietest['level']:.0%}", delta_color="off")

with tab2:
    st.caption("과목별로 신청이 몰린 날을 봐요. 자리가 없어 못 한 신청도 포함해요.")
    names = subject_names(cfg)
    counts = {}
    for r in res:
        if r["status"] != "취소":
            for sid in subject_ids(r["subject"]):
                counts[(sid, r["date"])] = counts.get((sid, r["date"]), 0) + 1
    for u in state["unmet"]:
        counts[(u["subject"], u["date"])] = counts.get((u["subject"], u["date"]), 0) + 1
    top = max(counts.values(), default=0)
    if top == 0:
        st.caption("아직 신청이 없어요.")
    else:
        cells = []
        for s in cfg["subjects"]:
            row = []
            for d in cfg["dates"]:
                n = counts.get((s["id"], d), 0)
                lv = level_for(n / top)
                row.append((str(n) if n else "", lv["color"], lv["text"]))
            cells.append(row)
        st.markdown(heat_table([s["name"] for s in cfg["subjects"]], [date_label(d) for d in cfg["dates"]], cells),
                    unsafe_allow_html=True)
        st.markdown(legend_html(LEVELS, FULL).replace('<span><i style="background:#4a4a4a"></i>마감</span>', ""),
                    unsafe_allow_html=True)
