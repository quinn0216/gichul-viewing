// Code.gs를 가짜 구글 시트(SpreadsheetApp 등)에 올려서 실제로 돌려 보는 테스트
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const sheets = {};
function makeSheet() {
  const rows = [];
  return {
    rows,
    appendRow: (r) => rows.push([...r]),
    getDataRange: () => ({ getValues: () => rows.map((r) => [...r]) }),
    getLastRow: () => rows.length,
    deleteRows: (start, n) => rows.splice(start - 1, n),
    getRange: (a, b) =>
      typeof a === "string"
        ? { setNumberFormat() {} }
        : { setValue: (v) => { while (rows[a - 1].length < b) rows[a - 1].push(""); rows[a - 1][b - 1] = v; } },
  };
}
let uuid = 0;
const ctx = {
  SpreadsheetApp: {
    getActiveSpreadsheet: () => ({
      getSheetByName: (n) => sheets[n] ?? null,
      insertSheet: (n) => (sheets[n] = makeSheet()),
    }),
  },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) },
  Utilities: {
    formatDate: (d, tz, f) => (f === "yyyy-MM-dd" ? "2026-12-21" : "2026-12-17 10:30:00"),
    getUuid: () => `id${++uuid}000000000`,
  },
  ContentService: {
    MimeType: { JSON: "json" },
    createTextOutput: (s) => ({ s, setMimeType() { return this; } }),
  },
  Date,
};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(new URL("../apps_script/Code.gs", import.meta.url), "utf8"), ctx);

const KEY = vm.runInContext("API_KEY", ctx);
const call = (body) => JSON.parse(vm.runInContext("doPost", ctx)({ postData: { contents: JSON.stringify({ key: KEY, ...body }) } }).s);

const R = (o) => ({ action: "reserve", nickname: "a", date: "2026-12-21", period: "점심", subject: "kor", ...o });

// 인증
assert.equal(JSON.parse(vm.runInContext("doPost", ctx)({ postData: { contents: JSON.stringify({ key: "x", action: "state" }) } }).s).ok, false);
// 빈 상태
assert.equal(call({ action: "state" }).reservations.length, 0);
// 정상 예약
const r1 = call(R({}));
assert.equal(r1.ok, true);
// 같은 시간대 중복
assert.equal(call(R({ subject: "eng" })).ok, false);
// 닉네임 검증
assert.equal(call(R({ nickname: "" })).ok, false);
assert.equal(call(R({ nickname: "x".repeat(21) })).ok, false);
// 없는 슬롯/과목
assert.equal(call(R({ nickname: "b", date: "2027-01-01" })).ok, false);
assert.equal(call(R({ nickname: "b", subject: "zzz" })).ok, false);
// 공개 기간 밖 (테스트용으로 비철을 12-22부터로 바꿔서 확인) → 기록됨
vm.runInContext('CONFIG.subjects.find((s) => s.id === "phil").openFrom = "2026-12-22"', ctx);
const closed = call(R({ nickname: "b", subject: "phil" }));
assert.equal(closed.ok, false);
// 정원: 점심 20석 중 1석 사용 중 → 19명 더 가능, 21번째 실패
for (let i = 0; i < 19; i++) assert.equal(call(R({ nickname: "u" + i })).ok, true);
const full = call(R({ nickname: "late" }));
assert.equal(full.ok, false);
assert.equal(full.full, true);
// 상태 확인
let st = call({ action: "state" });
assert.equal(st.reservations.length, 20);
assert.deepEqual(st.unmet.map((u) => u.reason), ["공개기간 아님", "마감"]);
// 취소는 본인만, 취소하면 자리가 난다
assert.equal(call({ action: "cancel", id: r1.id, nickname: "남" }).ok, false);
assert.equal(call({ action: "cancel", id: r1.id, nickname: "a" }).ok, true);
assert.equal(call(R({ nickname: "late" })).ok, true);
// 입실 → 퇴실, 순서 위반 불가
const id = st.reservations[1].id;
assert.equal(call({ action: "checkout", id }).ok, false);
assert.equal(call({ action: "checkin", id }).ok, true);
assert.equal(call({ action: "checkin", id }).ok, false);
assert.equal(call({ action: "checkout", id }).ok, true);
// 노쇼 처리하면 자리가 난다
const id2 = st.reservations[2].id;
assert.equal(call({ action: "noshow", id: id2 }).ok, true);
// 초기화
assert.equal(call({ action: "reset", confirm: "x" }).ok, false);
assert.equal(call({ action: "reset", confirm: "초기화" }).ok, true);
st = call({ action: "state" });
assert.equal(st.reservations.length + st.unmet.length, 0);
// 한 칸에 여러 과목 (자리는 1개)
const m = call(R({ nickname: "multi", date: "2026-12-22", subjects: ["kor", "eng", "phil"] }));
assert.equal(m.ok, true);
st = call({ action: "state" });
assert.equal(st.reservations.find((r) => r.id === m.id).subject, "kor,eng,phil");
assert.equal(st.reservations.filter((r) => r.date === "2026-12-22" && r.period === "점심").length, 1);
assert.equal(call(R({ nickname: "m2", date: "2026-12-22", subjects: ["kor", "eng", "phil", "econ", "math"] })).ok, true); // 상한 없음
assert.equal(call(R({ nickname: "m3", date: "2026-12-21", subjects: ["kor", "phil"] })).ok, false); // 비철은 12/21 미공개
assert.equal(call(R({ nickname: "m4", date: "2026-12-22", subjects: [] })).ok, false);
// 하루 2칸 상한
assert.equal(call(R({ nickname: "multi", date: "2026-12-22", period: "자습1", subjects: ["kor"] })).ok, true);
assert.equal(call(R({ nickname: "multi", date: "2026-12-22", period: "자습2", subjects: ["kor"] })).ok, false);
console.log("Code.gs 테스트 통과");
