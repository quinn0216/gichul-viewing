import os
import pytest
from streamlit.testing.v1 import AppTest

from core import store

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["home", "notice", "reserve", "checkin", "access", "simulator", "heatmap_page", "equity_page"]


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "LOCAL_FILE", str(tmp_path / "s.json"))
    store._cached_state.clear()
    store.get_store.clear()


def page(name, nick="테스터"):
    at = AppTest.from_file(os.path.join(ROOT, "views", f"{name}.py"), default_timeout=60)
    at.session_state["nick"] = nick
    return at.run()


@pytest.mark.parametrize("name", PAGES)
def test_pages_run_empty(name):
    at = page(name)
    assert not at.exception, [e.value for e in at.exception]


def test_reserve_flow_and_dependents():
    for i in range(4):
        at = page("reserve", nick=f"학생{i}")
        at.button[0].click().run()
        assert not at.exception and at.success, [e.value for e in at.error]
        store._cached_state.clear()
    # 같은 학생이 같은 시간대 재예약 → 오류 문구
    at = page("reserve", nick="학생0")
    at.button[0].click().run()
    assert at.error and "이미" in at.error[0].value
    # 다른 화면에 반영
    for name in ["home", "checkin", "heatmap_page", "equity_page", "access"]:
        at = page(name, nick="학생0")
        assert not at.exception, (name, [e.value for e in at.exception])
    eq = page("equity_page")
    assert eq.metric[0].label == "지니계수"
    hm = page("heatmap_page")
    assert any("4/20" in m.value for m in hm.markdown)
    # 입실 확인에서 취소 → 현황 반영
    at = page("checkin", nick="학생0")
    cancel = [b for b in at.button if b.label == "취소"][0]
    cancel.click().run()
    assert not at.exception
    store._cached_state.clear()
    assert any("3/20" in m.value for m in page("heatmap_page").markdown)


def test_no_nickname_stops_cleanly():
    at = page("reserve", nick="")
    assert not at.exception and at.info


def test_admin_locked_and_unlocked():
    for i in range(2):
        at = page("reserve", nick=f"관리{i}")
        at.button[0].click().run()
        store._cached_state.clear()
    at = page("checkin", nick="관리0")
    labels = [b.label for b in at.button]
    assert "입실" not in labels and "전체 초기화" not in labels  # 비밀번호 없으면 잠김
    at = AppTest.from_file(os.path.join(ROOT, "views", "checkin.py"), default_timeout=60)
    at.secrets["ADMIN_PIN"] = "1234"
    at.session_state["nick"] = "관리0"
    at.session_state["admin_pin"] = "1234"
    at.run()
    assert not at.exception
    assert "입실" in [b.label for b in at.button]
