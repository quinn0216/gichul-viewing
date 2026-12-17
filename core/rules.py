# 로컬 테스트용 저장소의 규칙. 앱스크립트(Code.gs)와 같은 규칙을 파이썬으로 옮긴 것이다.
# 실제 서비스(구글 시트 연결)에서는 이 파일이 아니라 Code.gs가 검증한다.

import uuid
from datetime import datetime, timedelta, timezone

ACTIVE = ("예약", "입실")  # 자리를 차지하는 상태
KST = timezone(timedelta(hours=9))


def now():
    return datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S")


def empty_state():
    return {"reservations": [], "unmet": []}


def _unmet(state, rec, reason):
    state["unmet"].append({"time": now(), **{k: rec[k] for k in ("nickname", "date", "period", "subject")}, "reason": reason})


def reserve(state, config, b):
    nickname = str(b.get("nickname", "")).strip()
    if not 1 <= len(nickname) <= 20:
        return {"ok": False, "error": "닉네임은 1~20자로 입력하세요."}
    date, period = b.get("date"), b.get("period")
    if date not in config["dates"] or period not in config["periods"]:
        return {"ok": False, "error": "없는 시간대입니다."}
    subject = next((s for s in config["subjects"] if s["id"] == b.get("subject")), None)
    if subject is None:
        return {"ok": False, "error": "없는 과목입니다."}

    rec = {"nickname": nickname, "date": date, "period": period, "subject": subject["id"]}
    if date < subject["openFrom"] or date > subject["openUntil"]:
        _unmet(state, rec, "공개기간 아님")
        return {"ok": False, "error": f"{subject['name']} 기출은 {subject['openFrom']}~{subject['openUntil']}에만 볼 수 있습니다."}

    active = [r for r in state["reservations"] if r["date"] == date and r["period"] == period and r["status"] in ACTIVE]
        if any(r["nickname"] == nickname for r in active):
        return {"ok": False, "error": "같은 시간대에 이미 예약이 있습니다."}
    # ↓ 여기에 붙여 넣기
    # 1인 하루 예약 상한 (팀이 정한 값)
    DAILY_LIMIT = 2
    my_day = [r for r in state["reservations"] if r["date"] == date and r["nickname"] == nickname and r["status"] in ACTIVE]
    if len(my_day) >= DAILY_LIMIT:
        return {"ok": False, "error": f"하루에 {DAILY_LIMIT}칸까지만 예약할 수 있어요."}
    if len(active) >= config["periods"][period]["seats"]:
        _unmet(state, rec, "마감")
        return {"ok": False, "error": "마감되었습니다.", "full": True}

    rid = uuid.uuid4().hex[:8]
    state["reservations"].append(
        {"id": rid, "createdAt": now(), "nickname": nickname, "date": date, "period": period,
         "subject": subject["id"], "status": "예약", "checkinAt": "", "checkoutAt": ""}
    )
    return {"ok": True, "id": rid}


def change_status(state, b, frm, to, need_owner):
    for r in state["reservations"]:
        if r["id"] != str(b.get("id")):
            continue
        if need_owner and r["nickname"] != str(b.get("nickname", "")).strip():
            return {"ok": False, "error": "본인 예약만 취소할 수 있습니다."}
        if r["status"] != frm:
            return {"ok": False, "error": f"현재 상태({r['status']})에서는 처리할 수 없습니다."}
        r["status"] = to
        if to == "입실":
            r["checkinAt"] = now()
        if to == "퇴실":
            r["checkoutAt"] = now()
        return {"ok": True}
    return {"ok": False, "error": "예약을 찾을 수 없습니다."}


def reset(state, b):
    if b.get("confirm") != "초기화":
        return {"ok": False, "error": "확인 문구가 다릅니다."}
    state["reservations"].clear()
    state["unmet"].clear()
    return {"ok": True}


def apply(state, config, action, b):
    if action == "reserve":
        return reserve(state, config, b)
    if action == "cancel":
        return change_status(state, b, "예약", "취소", True)
    if action == "checkin":
        return change_status(state, b, "예약", "입실", False)
    if action == "checkout":
        return change_status(state, b, "입실", "퇴실", False)
    if action == "noshow":
        return change_status(state, b, "예약", "노쇼", False)
    if action == "reset":
        return reset(state, b)
    return {"ok": False, "error": "알 수 없는 요청"}
