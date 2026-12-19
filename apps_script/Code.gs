// 기출 열람 예약 저장소 (구글 시트 + 앱스크립트)
// Streamlit 앱이 이 웹 앱으로 요청을 보내면, 여기서 검증하고 시트에 저장한다.
// 정원 초과를 막기 위해 요청 하나씩 순서대로 처리한다(LockService).

// ★ 1) 직접 정한 비밀 문자열로 바꾼다. Streamlit Secrets의 API_KEY와 똑같이 맞춘다.
const API_KEY = "여기를-직접-정한-긴-문자열로-바꾸세요";

const TZ = "Asia/Seoul";

// ★ 2) 열람 일정. 값은 모두 가정(더미)이다. 인터뷰 결과로 바꾼다.
//    바꾸면 "새 버전"으로 다시 배포해야 반영된다.
const CONFIG = {
  dates: ["2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"],
  periods: {
    "점심": { seats: 20, minutes: 40 },
    "자습1": { seats: 15, minutes: 50 },
    "자습2": { seats: 15, minutes: 50 },
  },
  subjects: [
    { id: "kor", name: "국어", openFrom: "2026-12-21", openUntil: "2026-12-25" },
    { id: "eng", name: "영어", openFrom: "2026-12-21", openUntil: "2026-12-25" },
    { id: "math", name: "수학", openFrom: "2026-12-21", openUntil: "2026-12-24" },
    { id: "phil", name: "비철", openFrom: "2026-12-22", openUntil: "2026-12-25" },
    { id: "econ", name: "경제", openFrom: "2026-12-22", openUntil: "2026-12-25" },
    { id: "modern", name: "현세", openFrom: "2026-12-21", openUntil: "2026-12-23" },
    { id: "justice", name: "공정", openFrom: "2026-12-23", openUntil: "2026-12-25" },
    { id: "intlaw", name: "국제법", openFrom: "2026-12-21", openUntil: "2026-12-23" },
    { id: "spanish", name: "스페인어", openFrom: "2026-12-22", openUntil: "2026-12-24" },
  ],
};

const RES_SHEET = "reservations";
const UNMET_SHEET = "unmet";
const RES_HEADERS = ["id", "createdAt", "nickname", "date", "period", "subject", "status", "checkinAt", "checkoutAt"];
const UNMET_HEADERS = ["time", "nickname", "date", "period", "subject", "reason"];
const ACTIVE = ["예약", "입실"]; // 자리를 차지하는 상태

// ------------------------------------------------------------------
// 진입점: Streamlit은 모두 POST로 보낸다. (비밀 키가 주소에 남지 않게)
// ------------------------------------------------------------------
function doPost(e) {
  let body;
  try {
    body = JSON.parse(e.postData.contents);
  } catch (err) {
    return out({ ok: false, error: "요청 형식이 올바르지 않습니다." });
  }
  if (body.key !== API_KEY) return out({ ok: false, error: "인증 실패" });

  const lock = LockService.getScriptLock();
  try {
    lock.waitLock(15000);
  } catch (err) {
    return out({ ok: false, error: "요청이 몰려 있습니다. 잠시 후 다시 시도하세요." });
  }
  try {
    switch (body.action) {
      case "state": return out(stateOf());
      case "reserve": return out(reserve(body));
      case "cancel": return out(changeStatus(body, "예약", "취소", true));
      case "checkin": return out(changeStatus(body, "예약", "입실", false));
      case "checkout": return out(changeStatus(body, "입실", "퇴실", false));
      case "noshow": return out(changeStatus(body, "예약", "노쇼", false));
      case "reset": return out(resetAll(body));
      default: return out({ ok: false, error: "알 수 없는 요청" });
    }
  } finally {
    lock.releaseLock();
  }
}

function out(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// ------------------------------------------------------------------
// 시트 읽기/쓰기
// ------------------------------------------------------------------
function sheetOf(name, headers) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(headers);
    // 날짜 문자열이 구글 시트에서 날짜로 바뀌지 않게 전체를 텍스트로 지정
    sh.getRange("A:Z").setNumberFormat("@");
  }
  return sh;
}

function text(v) {
  if (v instanceof Date) return Utilities.formatDate(v, TZ, "yyyy-MM-dd");
  return v === null || v === undefined ? "" : String(v);
}

function readRows(name, headers) {
  const values = sheetOf(name, headers).getDataRange().getValues();
  const rows = [];
  for (let i = 1; i < values.length; i++) {
    const obj = {};
    headers.forEach((h, j) => (obj[h] = text(values[i][j])));
    rows.push(obj);
  }
  return rows;
}

function now() {
  return Utilities.formatDate(new Date(), TZ, "yyyy-MM-dd HH:mm:ss");
}

function stateOf() {
  return {
    ok: true,
    config: CONFIG,
    reservations: readRows(RES_SHEET, RES_HEADERS),
    unmet: readRows(UNMET_SHEET, UNMET_HEADERS),
  };
}

function logUnmet(b, reason) {
  sheetOf(UNMET_SHEET, UNMET_HEADERS).appendRow([now(), b.nickname, b.date, b.period, b.subject, reason]);
}

// ------------------------------------------------------------------
// 예약: 한 시간대에 한 칸(자리 1개)을 잡고, 그 안에서 볼 과목을 여러 개 고를 수 있다.
// 과목은 시트의 subject 칸에 "kor,eng"처럼 쉼표로 이어 저장한다.
// ------------------------------------------------------------------
const MAX_SUBJECTS_PER_SLOT = 3; // 한 칸에서 고를 수 있는 과목 수 (팀이 정한 값)
const DAILY_LIMIT = 2; // 1인 하루 예약 칸 수 상한 (팀이 정한 값)

function reserve(b) {
  const nickname = String(b.nickname || "").trim();
  if (nickname.length < 1 || nickname.length > 20) return { ok: false, error: "닉네임은 1~20자로 입력하세요." };

  if (!CONFIG.dates.includes(b.date) || !CONFIG.periods[b.period]) return { ok: false, error: "없는 시간대입니다." };

  // 과목 목록 (예전 방식처럼 subject 하나만 와도 받는다)
  let ids = Array.isArray(b.subjects) ? b.subjects : b.subject ? [b.subject] : [];
  ids = ids.map(String).filter((v, i, a) => v && a.indexOf(v) === i);
  if (ids.length < 1) return { ok: false, error: "과목을 하나 이상 고르세요." };
  if (ids.length > MAX_SUBJECTS_PER_SLOT) return { ok: false, error: "한 시간대에는 " + MAX_SUBJECTS_PER_SLOT + "과목까지 고를 수 있어요." };
  const subjects = ids.map((id) => CONFIG.subjects.find((s) => s.id === id));
  if (subjects.some((s) => !s)) return { ok: false, error: "없는 과목입니다." };

  const base = { nickname: nickname, date: b.date, period: b.period };

  // 공개 기간 (날짜 문자열은 형식이 같아 크기 비교가 된다)
  const closed = subjects.filter((s) => b.date < s.openFrom || b.date > s.openUntil);
  if (closed.length) {
    closed.forEach((s) => logUnmet(Object.assign({ subject: s.id }, base), "공개기간 아님"));
    return { ok: false, error: closed.map((s) => s.name + "(" + s.openFrom + "~" + s.openUntil + ")").join(", ") + " 기출은 이 날짜에 볼 수 없습니다." };
  }

  const rows = readRows(RES_SHEET, RES_HEADERS);
  const active = rows.filter((r) => r.date === b.date && r.period === b.period && ACTIVE.includes(r.status));

  // 같은 시간대 중복 예약 금지 (자리를 두 개 잡지 못하게)
  if (active.some((r) => r.nickname === nickname)) {
    return { ok: false, error: "같은 시간대에 이미 예약이 있습니다." };
  }
  // 1인 하루 예약 상한
  const myDay = rows.filter((r) => r.date === b.date && r.nickname === nickname && ACTIVE.includes(r.status));
  if (myDay.length >= DAILY_LIMIT) {
    return { ok: false, error: "하루에 " + DAILY_LIMIT + "칸까지만 예약할 수 있어요." };
  }
  // 잔여석 (잠금 안에서 다시 센다)
  if (active.length >= CONFIG.periods[b.period].seats) {
    subjects.forEach((s) => logUnmet(Object.assign({ subject: s.id }, base), "마감"));
    return { ok: false, error: "마감되었습니다.", full: true };
  }

  const id = Utilities.getUuid().substring(0, 8);
  sheetOf(RES_SHEET, RES_HEADERS).appendRow([id, now(), nickname, b.date, b.period, ids.join(","), "예약", "", ""]);
  return { ok: true, id: id };
}

// ------------------------------------------------------------------
// 상태 변경: 취소 / 입실 / 퇴실 / 노쇼
// ------------------------------------------------------------------
function changeStatus(b, from, to, needOwner) {
  const sh = sheetOf(RES_SHEET, RES_HEADERS);
  const values = sh.getDataRange().getValues();
  for (let i = 1; i < values.length; i++) {
    if (text(values[i][0]) !== String(b.id)) continue;
    if (needOwner && text(values[i][2]) !== String(b.nickname || "").trim()) {
      return { ok: false, error: "본인 예약만 취소할 수 있습니다." };
    }
    if (text(values[i][6]) !== from) return { ok: false, error: "현재 상태(" + text(values[i][6]) + ")에서는 처리할 수 없습니다." };
    sh.getRange(i + 1, 7).setValue(to);
    if (to === "입실") sh.getRange(i + 1, 8).setValue(now());
    if (to === "퇴실") sh.getRange(i + 1, 9).setValue(now());
    return { ok: true };
  }
  return { ok: false, error: "예약을 찾을 수 없습니다." };
}

// ------------------------------------------------------------------
// 전체 초기화 (테스트 데이터 지우기): confirm이 "초기화"일 때만
// ------------------------------------------------------------------
function resetAll(b) {
  if (b.confirm !== "초기화") return { ok: false, error: "확인 문구가 다릅니다." };
  [[RES_SHEET, RES_HEADERS], [UNMET_SHEET, UNMET_HEADERS]].forEach(function (p) {
    const sh = sheetOf(p[0], p[1]);
    const last = sh.getLastRow();
    if (last > 1) sh.deleteRows(2, last - 1);
  });
  return { ok: true };
}
