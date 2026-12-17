# 저장소 연결.
# Secrets에 APPS_SCRIPT_URL과 API_KEY가 있으면 구글 시트(앱스크립트)에 저장하고,
# 없으면 data/local_state.json에 저장한다(내 컴퓨터에서 시험할 때).

import json
import os

import requests
import streamlit as st

from core import rules
from core.config import DEFAULT_CONFIG

LOCAL_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "local_state.json")


class LocalStore:
    mode = "local"

    def _load(self):
        if os.path.exists(LOCAL_FILE):
            with open(LOCAL_FILE, encoding="utf-8") as f:
                return json.load(f)
        return rules.empty_state()

    def call(self, action, **body):
        state = self._load()
        if action == "state":
            return {"ok": True, "config": DEFAULT_CONFIG, **state}
        result = rules.apply(state, DEFAULT_CONFIG, action, body)
        os.makedirs(os.path.dirname(LOCAL_FILE), exist_ok=True)
        with open(LOCAL_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        return result


class SheetStore:
    mode = "sheet"

    def __init__(self, url, key):
        self.url, self.key = url, key

    def call(self, action, **body):
        payload = json.dumps({"key": self.key, "action": action, **body})
        try:
            # text/plain으로 보내면 앱스크립트가 그대로 받는다. 응답은 302를 따라가야 읽힌다.
            resp = requests.post(self.url, data=payload.encode("utf-8"),
                                 headers={"Content-Type": "text/plain; charset=utf-8"},
                                 timeout=30, allow_redirects=True)
            return resp.json()
        except requests.RequestException:
            return {"ok": False, "error": "저장소에 연결하지 못했습니다. 잠시 후 다시 시도하세요."}
        except ValueError:
            return {"ok": False, "error": "저장소 응답을 읽지 못했습니다. 앱스크립트 배포 설정(액세스: 모든 사용자)을 확인하세요."}


@st.cache_resource
def get_store():
    try:
        url, key = st.secrets["APPS_SCRIPT_URL"], st.secrets["API_KEY"]
    except Exception:
        return LocalStore()
    return SheetStore(url, key)


@st.cache_data(ttl=5, show_spinner=False)
def _cached_state(mode):
    return get_store().call("state")


def get_state():
    """예약 현황. 5초 동안은 저장된 값을 재사용해 화면이 느려지지 않게 한다."""
    return _cached_state(get_store().mode)


def act(action, **body):
    """저장소에 변경 요청을 보내고, 성공하면 현황 캐시를 비운다."""
    result = get_store().call(action, **body)
    _cached_state.clear()
    return result
