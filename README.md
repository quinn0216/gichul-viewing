# 기출 열람 예약 시스템 (나침반 프로젝트)

구조: **Streamlit(화면, 분석) ↔ 앱스크립트 웹 앱(검증, 잠금, 저장) ↔ 구글 시트**

## 담당
| 파일 | 담당 | 내용 |
|---|---|---|
| `core/analysis.py`, `views/access.py`, `views/simulator.py` | 시온 | 접근성 점수, 시나리오 시뮬레이터 |
| `core/heatmap.py`, `views/heatmap_page.py` | 시온 | 혼잡도 히트맵 |
| `core/equity.py`, `views/equity_page.py` | 수인 | 지니계수 (형평성) |
| `views/notice.py`, `views/reserve.py`, `views/checkin.py` | 수인 | 공지, 예약, 입실 확인 |
| `core/config.py`의 `NOTICES` | 수인 | 공지 문구 |

## 배포 순서
1. 구글 시트 + `apps_script/Code.gs` 배포 (웹 앱, 실행: 나, 액세스: 모든 사용자). `API_KEY`를 직접 정한 값으로 바꾼다.
2. 이 폴더를 GitHub 저장소에 올린다. **`.streamlit/secrets.toml`, `API_KEY`, 웹 앱 URL은 올리지 않는다.**
3. https://share.streamlit.io 에서 저장소를 연결하고 `app.py`를 선택한다.
4. 앱 설정의 **Secrets**에 아래 두 줄을 넣는다.
   ```
   APPS_SCRIPT_URL = "웹 앱 URL"
   API_KEY = "Code.gs의 API_KEY와 같은 값"
   ```

## 내 컴퓨터에서 시험
```
pip install -r requirements.txt
streamlit run app.py      # Secrets가 없으면 data/local_state.json에 저장
python -m pytest tests    # (PYTHONPATH=. 필요) 계산·화면·저장소 테스트
node tests/test_codegs.mjs  # Code.gs 테스트 (가짜 시트에서 실행)
```

## 바꿀 때 주의
- 과목, 날짜, 정원은 `apps_script/Code.gs` 맨 위 `CONFIG`가 기준이다. 고친 뒤 **새 버전으로 다시 배포**한다.
- 로컬 시험용 값은 `core/config.py`. Code.gs와 같게 맞춘다.
- Streamlit 앱은 12시간 동안 접속이 없으면 잠든다. 테스트 전에 한 번 열어 깨운다. 데이터는 구글 시트에 있어서 사라지지 않는다.
