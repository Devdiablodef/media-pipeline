// Автопубликация: предупреждение за 15 минут, выход по времени, отмена, защита от двойного выхода
import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { autoTick, PLAN, stateFor } from "../bot/auto.js";
import worker from "../bot/worker.js";
import { KEY } from "../bot/windrop.js";
import { cardReader } from "../bot/github.js";
import { makeEnv, net as base, say, press, cron } from "./fake.mjs";

const at = (s) => Date.parse(`2026-12-${s}:00+03:00`);
const all = Object.fromEntries(PLAN.flatMap((p) => p.queue.map(([id, mid, title]) => [mid, { id, title, has_banner: false }])));
// GitHub с карточками поверх общей подмены сети
function net(cards = all, { gh = 204, down = false } = {}) {
  const n = base(), inner = globalThis.fetch;
  globalThis.fetch = async (url, opt) => {
    url = String(url);
    const mid = url.match(/voice-staging\/msg_(\d+)\.json$/)?.[1];
    if (down && /github\.com/.test(url)) { if (down === "cut") throw new TypeError("связь"); return new Response("", { status: 502 }); }
    if (url.includes("/releases/tags/voice-staging")) return Response.json({ id: 1, assets: Object.keys(cards).map((m) => ({ name: `msg_${m}.json`, id: +m })) });
    if (mid) return cards[mid] ? Response.json(cards[mid]) : new Response("", { status: 404 });
    const r = await inner(url, opt);
    return url.endsWith("/dispatches") && gh !== 204 ? new Response("", { status: gh }) : r;
  };
  return n;
}
// Таймер с подставным запуском: что и когда ушло бы в публикацию
const run = async (env, when) => {
  const jobs = [];
  await autoTick(at(when), env, {
    acc: [{ key: "main", ai: "1" }, { key: "town", ai: "0" }, { key: "bit8", ai: "0" }, { key: "surv", ai: "1" }, { key: "shad", ai: "1" }], words: (st) => st, cards: cardReader,
    launch: async (e, j) => { jobs.push(j); if (!env.fail) env.STORE.m.set("gate:-100:900", { v: "go:1", at: 0 }); return env.fail ? { ok: false, status: "GitHub ответил 401", ack: 900 } : { ok: true, ack: 900 }; },
  });
  return jobs;
};
// То же настоящим воркером: вся минута cron вместе с очередью заданий и обновлением меню
const minute = (env, when) => cron(worker, env, at(when));
const at0 = async (when, f) => { const RealNow = Date.now; Date.now = () => at(when); try { return await f(); } finally { Date.now = RealNow; } };
const on = async (over = {}) => { const env = Object.assign(makeEnv(), over); net(); await press(worker, env, "au:on:1"); return env; };

test("по умолчанию выключена: ничего не пишет и не публикует", async () => {
  const env = makeEnv(), n = net();
  assert.deepEqual([...(await run(env, "26T10:15")), ...(await run(env, "26T10:30"))], []);
  assert.equal(n.calls.length, 0);
});
test("за 15 минут предупреждает, в срок выкладывает один раз, завтра — следующую", async () => {
  const env = await on(); let n = net();
  assert.deepEqual(await run(env, "26T10:14"), []); assert.equal(n.said().length, 0);
  await run(env, "26T10:15"); await run(env, "26T10:16");
  assert.equal(n.said().length, 1); assert.match(n.said()[0].text, /В 10:30 выложу в SHM_PROJECT: «Свидетель 9/); assert.equal(n.said()[0].chat_id, "42");
  assert.deepEqual(await run(env, "26T10:29"), []);
  const j = await run(env, "26T10:30"); assert.deepEqual(j.map((x) => [x.mid, x.st]), [[205, "52011"]]);
  assert.deepEqual(await run(env, "26T10:31"), []);
  const cards = structuredClone(all); cards[205].posted = true; n = net(cards);
  await run(env, "27T10:15"); assert.match(n.said()[0].text, /Свидетель 10/);
  assert.deepEqual((await run(env, "27T10:30")).map((x) => x.mid), [207]);
});
test("«Не публиковать сегодня»: не выходит, завтра предлагает ту же серию", async () => {
  const env = await on(); const n = net(); await run(env, "26T10:15");
  const RealNow = Date.now; Date.now = () => at("26T10:20");
  try { await press(worker, env, n.said()[0].reply_markup.inline_keyboard[0][0].callback_data); } finally { Date.now = RealNow; }
  assert.match(n.tg("editMessageText").at(-1).text, /в этот раз не выйдет/);
  assert.deepEqual(await run(env, "26T10:30"), []);
  const m = net(); await run(env, "27T10:15"); assert.match(m.said()[0].text, /Свидетель 9/);
});
test("включили поздно: сначала те же 15 минут, после окна — только завтра", async () => {
  const env = await on(); let n = net();
  await run(env, "26T12:00"); assert.ok(n.said().some((x) => /В 12:15 выложу/.test(x.text))); assert.deepEqual((await run(env, "26T12:15")).map((x) => x.mid), [205]); assert.deepEqual(await run(env, "26T13:14"), []); assert.deepEqual((await run(env, "26T13:15")).map((x) => x.mid), [167]);
  const e2 = await on(); n = net(); await run(e2, "26T20:00"); assert.ok(!n.said().some((x) => /выложу/.test(x.text)));
});
test("выключили после предупреждения — не выходит, даже если включить снова", async () => {
  const env = await on(); net(); await run(env, "26T10:15"); await press(worker, env, "au:on:0"); assert.deepEqual(await run(env, "26T10:30"), []);
  await press(worker, env, "au:on:1"); assert.deepEqual(await run(env, "26T10:31"), []);
});
test("серия запущена, но не вышла: второй раз сама не выкладывается, ждёт решения", async () => {
  const env = await on(); net(); await run(env, "26T10:15"); await run(env, "26T10:30");
  const n = net(); await run(env, "27T10:15"); assert.match(n.said()[0].text, /не отмечена как вышедшая/); assert.deepEqual(await run(env, "27T10:30"), []);
  const [[re], [sk]] = n.said()[0].reply_markup.inline_keyboard;
  await press(worker, env, sk.callback_data); const m = net(); await run(env, "27T10:40"); assert.match(m.said()[0].text, /В 10:55 .*Свидетель 10/);
  assert.match(re.callback_data, /^au:re:main:svid_09$/);
});
test("выложил руками сегодня — бот второй раз в этот аккаунт не публикует", async () => {
  const env = await on(); net(); await run(env, "26T10:15");
  await env.STORE.get().fetch("https://s/", { method: "POST", body: JSON.stringify({ op: "put", key: "auto:man:main", value: { d: "2026-12-26" } }) });
  assert.deepEqual(await run(env, "26T10:30"), []);
});
test("GitHub молчит при выборе — молча повторяет через минуту; пропавшую карточку проверяет дважды, потом берёт следующую", async () => {
  const env = await on(); let n = net(all, { down: true }); await run(env, "26T10:15"); assert.equal(n.said().length, 0);
  n = net(); await run(env, "26T10:16"); assert.match(n.said()[0].text, /В 10:31 .*Свидетель 9/);
  const cards = structuredClone(all); delete cards[205]; const e2 = await on(); n = net(cards);
  await run(e2, "26T10:15"); await run(e2, "26T10:16"); assert.equal(n.said().length, 0); await run(e2, "26T10:18"); assert.match(n.said()[0].text, /Свидетель 10/);
  const e3 = await on(); net(cards); await run(e3, "26T10:15"); n = net(); await run(e3, "26T10:16"); assert.match(n.said()[0].text, /Свидетель 9/);      // файл просто обновляли
});
test("GitHub лёг в момент выхода — серия всё равно запускается по тому, что узнали заранее", async () => {
  const env = await on(); net(); await run(env, "26T10:15"); const n = net(all, { down: "cut" });
  assert.deepEqual((await run(env, "26T10:30")).map((x) => [x.mid, x.st]), [[205, "52011"]]); assert.equal(n.said().filter((x) => /SHM/.test(x.text)).length, 0);
  const e2 = await on(); net(); await run(e2, "26T10:15"); const cards = structuredClone(all); delete cards[205]; const m = net(cards);
  assert.deepEqual(await run(e2, "26T10:30"), []); assert.deepEqual(await run(e2, "26T10:31"), []); assert.match(m.said().at(-1).text, /карточку удалили/);
});
test("запуск не приняли — пробует раз в минуту в том же сообщении; через час говорит, завтра снова", async () => {
  const env = await on({ fail: true }); const n = net(); await run(env, "26T10:15");
  assert.deepEqual((await run(env, "26T10:30")).map((x) => x.ack), [undefined]); assert.deepEqual((await run(env, "26T10:31")).map((x) => x.ack), [900]);
  env.fail = false; assert.equal((await run(env, "26T10:32")).length, 1); assert.deepEqual(await run(env, "26T10:33"), []); assert.equal(n.said().filter((x) => /SHM/.test(x.text)).length, 1);
  const e2 = await on({ fail: true }); const m = net(); await run(e2, "26T10:15"); await run(e2, "26T10:30"); await run(e2, "26T11:31"); assert.ok(m.said().some((x) => /SHM_PROJECT.*за час так и не запустилась \(GitHub ответил 401\)/.test(x.text)));
  assert.deepEqual(await run(e2, "26T11:40"), []); const k = net(); await run(e2, "27T10:15"); assert.ok(k.said().some((x) => /выложу в SHM_PROJECT: «Свидетель 9/.test(x.text)));
});
test("настоящий воркер: GitHub лежит в 10:30 — задание уходит само, когда он ожил, и только один раз", async () => {
  const env = await on(); net(); await minute(env, "26T10:15"); let n = net(all, { down: true });
  await minute(env, "26T10:30"); assert.equal(n.said().filter((x) => /^⏳ Публикую/.test(x.text)).length, 1);
  await minute(env, "26T10:31"); await minute(env, "26T10:34"); await minute(env, "26T10:35"); assert.equal(n.said().filter((x) => /запущу сам/.test(x.text)).length, 1);
  n = net(); await minute(env, "26T10:36"); await minute(env, "26T10:37"); const j = n.jobs().filter((x) => x.event_type === "tg_voice_post");
  assert.equal(j.length, 1); assert.equal(j[0].client_payload.reply_to_id, 205); assert.equal(n.said().filter((x) => /Публикую/.test(x.text)).length, 0);
});
test("сорвалось до отправки ролика — таймер повторяет через 15 минут, не больше трёх попыток; чужое сообщение не трогает", async () => {
  const env = await on(); net(); await run(env, "26T10:15"); await run(env, "26T10:30");
  const fail = (when, key = "-100:900", secret = "s") => at0(when, async () => { const r = await worker.fetch(new Request("https://x/gate", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": secret }, body: JSON.stringify({ key, act: "fail" }) }), env, {}); return r.ok ? (await r.json()).again : r.status; });
  assert.equal(await fail("26T10:33", "-100:901"), null); assert.equal(await fail("26T10:33", "-100:900", "x"), 403);
  assert.equal(await fail("26T10:33"), "10:48"); assert.equal(await fail("26T10:34"), null); assert.deepEqual(await run(env, "26T10:47"), []);
  assert.deepEqual((await run(env, "26T10:48")).map((x) => [x.mid, x.ack]), [[205, null]]); assert.equal(await fail("26T10:50"), "11:05");
  assert.equal((await run(env, "26T11:05")).filter((x) => x.mid === 205).length, 1); assert.equal(await fail("26T11:07"), null);
});
test("меню: «Обновить» есть, GitHub лежит — вместо ошибки последние данные, и бот обновит их сам", async () => {
  const env = await on(); let n = net(all, { down: true }); await say(worker, env, KEY.auto); let [m] = n.said();
  assert.ok(!/не ответил/.test(m.text)); assert.match(m.text, /Свидетель 9[\s\S]*Как наушники[\s\S]*Соседний робот[\s\S]*Обновлю сам/); assert.ok(m.reply_markup.inline_keyboard.flat().some((x) => x.callback_data === "au:ref"));
  n = net(all, { down: true }); await minute(env, "26T06:20"); assert.equal(n.tg("editMessageText").length, 0);
  n = net(); await minute(env, "26T06:21"); assert.match(n.tg("editMessageText")[0].text, /Проверено в 06:2/); n = net(); await minute(env, "26T06:22"); assert.equal(n.tg("editMessageText").length, 0);
  n = net(all, { down: true }); await press(worker, env, "au:ref"); assert.match(n.tg("answerCallbackQuery")[0].text, /Обновлю сам/);
  n = net(); await press(worker, env, "au:set"); await minute(env, "26T06:30"); assert.equal(n.tg("editMessageText").length, 1);      // ушёл в настройки — меню поверх них не вылезет
  n = net(); await press(worker, env, "au:ref"); assert.match(n.tg("answerCallbackQuery")[0].text, /^Обновил$/); assert.ok(!n.tg("editMessageText")[0].old);
});
test("Mogg City молчит до 30.12", async () => {
  const env = await on(); let n = net(); await run(env, "29T12:15"); assert.ok(!n.said().some((x) => /Mogg/.test(x.text)));
  n = net(); await run(env, "30T12:15"); assert.ok(n.said().some((x) => /Mogg City: «Соседний робот»/.test(x.text)));
});
test("меню только у владельца; баннер выключается, и реклама вместе с ним", async () => {
  const env = makeEnv(); let n = net(); await say(worker, env, KEY.auto, { id: 7 }); assert.ok(!n.said().some((x) => /Автопубликация:/.test(x.text)));
  n = net(); await press(worker, env, "au:on:1", { id: 7 }); assert.equal(n.tg("editMessageText").length, 0);
  n = net(); await say(worker, env, KEY.auto); assert.match(n.said()[0].text, /ВЫКЛ 🔴[\s\S]*SHM_PROJECT: 10:30 МСК/);
  const acc = [{ key: "main", ai: "1" }], p = PLAN[0], c = { has_banner: false };
  assert.equal(stateFor(p, c, { ban: { main: true } }, acc), "52011"); assert.equal(stateFor(p, c, { ban: { main: false } }, acc), "02010");
});
test("настоящий запуск из worker: сообщение с «Отменить» и не больше 10 полей", async () => {
  const env = await on(); const n = net();
  for (const t of ["26T10:15", "26T10:30"]) await minute(env, t);
  const [job] = n.jobs().filter((j) => j.event_type === "tg_voice_post");
  assert.equal(job.client_payload.reply_to_id, 205); assert.equal(job.client_payload.banner, "v2"); assert.equal(job.client_payload.ad_label, true);
  assert.ok(Object.keys(job.client_payload).length <= 10);
  const ack = n.said().find((x) => /^⏳ Публикую/.test(x.text)); assert.equal(ack.reply_markup.inline_keyboard[0][0].callback_data, "cx"); assert.equal(ack.chat_id, -100);
});
test("аккаунты и номера карточек в очереди без повторов", () => {
  const cfg = JSON.parse(readFileSync(new URL("../config/tiktok-accounts.json", import.meta.url), "utf8")), ids = PLAN.flatMap((p) => p.queue.map((q) => q[0]));
  assert.equal(new Set(ids).size, ids.length); for (const p of PLAN) assert.deepEqual([cfg[p.key].name, cfg[p.key].id, p.key === "main" ? "Вася/Свидетель" : cfg[p.key].folder, cfg[p.key].rested], [p.name, p.id, p.folder, p.rested]);
  assert.deepEqual(Object.keys(cfg).filter((k) => cfg[k].username).sort(), PLAN.map((p) => p.key).sort());      // без строки в PLAN аккаунт закрыт
});
test("рабочий аккаунт из AUTO_IDS: инструменты фермы без меню канала, предупреждения только ему, решение одно на двоих", async () => {
  const env = await on({ AUTO_IDS: "77" }); let n = net();
  await say(worker, env, "/start", { id: 77 }); assert.deepEqual(n.said()[0].reply_markup.keyboard, [[{ text: KEY.sh }, { text: KEY.uq }], [{ text: KEY.auto }, { text: KEY.tt }]]);
  n = net(); await say(worker, env, KEY.auto, { id: 77 }); assert.match(n.said()[0].text, /Автопубликация: ВКЛ/);
  n = net(); await say(worker, env, KEY.pay, { id: 77 }); await say(worker, env, KEY.on, { id: 77 }); assert.equal(n.said().length, 0); assert.equal(n.puts().length, 0);
  n = net(); await press(worker, env, "lim:real:10", { id: 77 }); assert.equal(n.tg("editMessageText").length, 0);
  n = net(); await run(env, "26T10:15"); assert.deepEqual(n.said().map((x) => x.chat_id), ["77"]);
  await run(env, "26T10:30"); n = net(); await run(env, "27T10:15"); const [[re]] = n.said()[0].reply_markup.inline_keyboard;
  n = net(); await press(worker, env, re.callback_data, { id: 77 }); assert.match(n.tg("editMessageText")[0].text, /ещё раз/);
  n = net(); await press(worker, env, re.callback_data); assert.match(n.tg("answerCallbackQuery")[0].text, /уже решили/);
});
const rows = (n) => n.tg("editMessageText").at(-1).reply_markup.inline_keyboard.flat();
const set = async (env, ...acts) => { let n; for (const a of acts) { n = net(); await press(worker, env, `au:${a}`); } return n; };
test("предупреждения: время и количество, делят срок поровну", async () => {
  const env = await on(); await set(env, "lead:60", "times:3"); const n = net();
  for (const t of ["26T09:29", "26T09:30", "26T09:31", "26T09:50", "26T10:10", "26T10:20"]) await run(env, t);
  assert.equal(n.said().filter((x) => /SHM_PROJECT/.test(x.text)).length, 3);
  assert.ok(n.said().every((x) => /В (10:30|11:30) выложу/.test(x.text)));
  assert.equal((await run(env, "26T10:30")).length, 1);
});
test("предупреждения выключены: выходит вовремя и молча", async () => {
  const env = await on(); await set(env, "warn:0"); const n = net(); await run(env, "26T10:15"); const j = await run(env, "26T10:30");
  assert.equal(n.said().length, 0); assert.deepEqual(j.map((x) => x.mid), [205]);
});
test("полная автоматизация: ни вопросов, ни кнопок; зависшую серию не повторяет, берёт следующую", async () => {
  const env = await on(); await set(env, "full:1"); let n = net(); await run(env, "26T10:15"); await run(env, "26T10:30"); assert.equal(n.said().length, 0);
  n = net(); await run(env, "27T10:15"); assert.equal(n.said().length, 1); assert.ok(!n.said()[0].reply_markup); assert.match(n.said()[0].text, /беру следующую/);
  assert.deepEqual((await run(env, "27T10:30")).map((x) => x.mid), [207]);
});
test("баннер по каналам; у Mogg City переключателя нет; прежний выбор сохраняется", async () => {
  const env = await on(); const n = await set(env, "set"); const b = rows(n).map((x) => x.text).filter((x) => /Баннер/.test(x));
  assert.deepEqual(b, ["🟩 Баннер V2, SHM_PROJECT: ВКЛ", "⬜️ Баннер V2, 8BitAnim: ВЫКЛ", "⬜️ Баннер V2, AliveTommorow: ВЫКЛ"]);
  await set(env, "ban:main:0", "ban:bit8:1", "ban:town:1"); net(); await run(env, "26T10:15"); const st = [...(await run(env, "26T10:30")), ...(await run(env, "26T11:15")), ...(await run(env, "26T11:30"))].map((x) => x.st); assert.deepEqual(st, ["02010", "52201"]);
  const old = makeEnv(); old.STORE.m.set("auto:cfg", { on: true, banner: false }); assert.ok(rows(await set(old, "set")).some((x) => /SHM_PROJECT: ВЫКЛ/.test(x.text)));
});
test("лишние строки настроек прячутся, данные кнопок влезают в 64 байта", async () => {
  const env = await on(); assert.equal(rows(await set(env, "set")).length, 25); assert.equal(rows(await set(env, "warn:0")).length, 17); assert.equal(rows(await set(env, "full:1")).length, 16);
  assert.ok(rows(await set(env, "full:0", "warn:1")).every((x) => Buffer.byteLength(x.callback_data) <= 64));
  assert.match((await set(env, "back")).tg("editMessageText")[0].text, /Автопубликация: ВКЛ/);
  assert.equal((await set(env, "lead:7")).tg("editMessageText").length, 0);
});
test("статистика кнопкой: ответ в эту же личку, чужим недоступна", async () => {
  const env = makeEnv(); env.AUTO_IDS = "77"; let n = net(); await say(worker, env, KEY.tt, { id: 77 });
  assert.deepEqual(n.jobs(), [{ event_type: "tg_statvideo", client_payload: { chat_id: 77, ack_id: 1, private: true } }]);
  n = net(); await say(worker, env, KEY.tt, { id: 5 }); assert.equal(n.jobs().length, 0);
});
test("запуск завис на GitHub и до ролика не дошёл — бот сам запускает ещё раз; ушедший и отменённый не повторяет", async () => {
  const launched = async () => { const env = await on(); net(); await minute(env, "26T10:15"); const n = net(); await minute(env, "26T10:30"); return [env, n.jobs().filter((j) => j.event_type === "tg_voice_post")[0].client_payload.ack_id]; };
  const pub = async (env, when) => { const n = net(); await minute(env, when); return n.jobs().filter((j) => j.event_type === "tg_voice_post" && j.client_payload.reply_to_id === 205); };
  let [env] = await launched(); assert.equal((await pub(env, "26T10:45")).length, 0); assert.equal((await pub(env, "26T10:51")).length, 0);
  assert.equal(env.STORE.m.get("gate:-100:1").v, "cancel"); assert.equal((await pub(env, "26T10:52")).length, 1);
  for (const v of ["go:7", "cancel"]) { const [e2, ack] = await launched(); e2.STORE.m.set(`gate:-100:${ack}`, { v, at: 0 }); await pub(e2, "26T10:51"); assert.equal((await pub(e2, "26T10:52")).length, 0); }
});
test("пометка ИИ по каналам: сначала как у аккаунта, выбор уходит в публикацию", async () => {
  const env = await on(), marks = (n) => rows(n).map((x) => x.text).filter((x) => /Пометка ИИ/.test(x));
  assert.deepEqual(marks(await set(env, "set")), ["🤖 Пометка ИИ, SHM_PROJECT: ВКЛ", "⬜️ Пометка ИИ, 8BitAnim: ВЫКЛ", "⬜️ Пометка ИИ, Mogg City: ВЫКЛ", "🤖 Пометка ИИ, AliveTommorow: ВКЛ", "🤖 Пометка ИИ, ShadowCube: ВКЛ"]);
  assert.deepEqual(marks(await set(env, "ai:main:0", "ai:bit8:1")).slice(0, 2), ["⬜️ Пометка ИИ, SHM_PROJECT: ВЫКЛ", "🤖 Пометка ИИ, 8BitAnim: ВКЛ"]);
  net(); await run(env, "26T10:15"); const st = [...(await run(env, "26T10:30")), ...(await run(env, "26T11:15")), ...(await run(env, "26T11:30"))].map((x) => x.st); assert.deepEqual(st, ["52001", "02210"]);
});
// ---------- расписание ----------
const pressAt = (env, t, d) => at0(t, async () => { const n = net(); await press(worker, env, d); return n; });
const sayAt = (env, t, text) => at0(t, async () => { const n = net(); await say(worker, env, text); return n; });
// Прогнать отрезок по минутам: каждый запуск сразу «выходит» через две минуты
async function live(env, from, to, cards = structuredClone(all)) {
  const { autoDone } = await import("../bot/auto.js"), out = []; let ack = 1000, due = [];
  const n = net(cards);
  for (let t = at(from); t <= at(to); t += 60e3) {
    for (const d of due.filter((x) => t >= x.t)) { cards[d.mid].posted = true; await autoDone(env, d.ack, d.acc, t); out.push([d.mid, d.acc, new Date(t + 3 * 3600e3).toISOString().slice(8, 16), t]); }
    due = due.filter((x) => t < x.t);
    await autoTick(t, env, { acc: [{ key: "main", ai: "1" }, { key: "town", ai: "0" }, { key: "bit8", ai: "0" }, { key: "surv", ai: "1" }, { key: "shad", ai: "1" }], words: (s) => s, cards: cardReader,
      launch: async (e, j) => { ack++; due.push({ t: t + 120e3, mid: j.mid, ack, acc: ["main", "town", "bit8", "surv", "shad"][j.st[2]] }); return { ok: true, ack }; } });
  }
  return { out, n };
}
test("сколько роликов и промежуток: 3 в день через 4 часа, серии подряд, между каналами не меньше часа", async () => {
  const env = await on(); await set(env, "full:1"); await pressAt(env, "26T06:00", "au:n:main:3"); const n = await pressAt(env, "26T06:00", "au:n:bit8:2");
  assert.match(n.tg("editMessageText")[0].text, /Выходы: 11:30, 15:30/);
  const { out } = await live(env, "26T09:00", "27T11:00");
  assert.deepEqual(out.filter((x) => x[1] !== "surv").map((x) => [x[0], x[2]]), [[205, "26T10:32"], [167, "26T11:34"], [207, "26T14:32"], [169, "26T15:34"], [209, "26T18:32"], [211, "27T10:32"]]);
  for (let i = 1; i < out.length; i++) assert.ok(out[i][3] - out[i - 1][3] >= 3600e3);
});
test("час между каналами держится при любых настройках", async () => {
  const env = await on(); await set(env, "full:1"); let seed = 7; const rnd = (k) => (seed = (seed * 1103515245 + 12345) % 2147483648) % k, { menu } = await import("../bot/auto.js");
  for (let i = 0; i < 80; i++) {
    const key = ["main", "bit8", "town", "surv", "shad"][rnd(5)]; await pressAt(env, "26T01:00", [`au:n:${key}:${1 + rnd(4)}`, `au:gap:${key}:${[3, 4, 6, 8][rnd(4)]}`, `au:mv:${key}:${[-60, -15, 15, 60][rnd(4)]}`][rnd(3)]);
    net(); const t = (await menu(env, { cards: cardReader, acc: [] }, at("26T01:00"))).text, ch = [...t.matchAll(/: ((?:\d\d:\d\d(?:, )?)+) МСК/g)].map((m) => m[1].split(", ").map((x) => +x.slice(0, 2) * 60 + +x.slice(3))); assert.equal(ch.length, 5);
    ch.forEach((a, x) => ch.forEach((b, y) => { if (y > x) for (const p of a) for (const q of b) { const d = Math.abs(p - q); assert.ok(Math.min(d, 1440 - d) >= 60, t); } }));
  }
});
test("время словами: одно — начало, несколько — каждый выход; близкое к другому каналу сдвигается", async () => {
  const env = await on(); await pressAt(env, "26T06:00", "au:tm:main"); let n = await sayAt(env, "26T06:01", "11:00"); assert.match(n.said()[0].text, /Выходы: 10:30 МСК|Выходы: 13:30 МСК/); assert.match(n.said()[0].text, /Сдвинул начало/);
  await pressAt(env, "26T06:00", "au:tm:main"); n = await sayAt(env, "26T06:01", "8:00 15.30 21:00"); assert.match(n.said()[0].text, /Выходы: 08:00, 15:30, 21:00/);
  await pressAt(env, "26T06:00", "au:tm:main"); n = await sayAt(env, "26T06:01", "08:00 11:45"); assert.match(n.said()[0].text, /Ближе часа к 8BitAnim/);
  n = await sayAt(env, "26T06:01", "абв"); assert.match(n.said()[0].text, /Не понял/); n = await sayAt(env, "26T06:20", "9400"); assert.ok(!/Не понял время/.test(n.said()[0].text));      // через 10 минут снова калькулятор
});
test("сменили расписание вечером — прошедшие сегодня выходы не догоняет", async () => {
  const env = await on(); await set(env, "full:1"); await pressAt(env, "26T20:00", "au:n:main:3"); const { out } = await live(env, "26T20:00", "26T23:59"); assert.deepEqual(out.map((x) => [x[1], x[2]]), [["surv", "26T23:02"]]);      // свой час у AliveTommorow
});
test("разовый таймер: срабатывает и при выключенной автопубликации, один раз; занятое время предлагает сдвинуть; можно убрать", async () => {
  const env = makeEnv(); await pressAt(env, "26T20:55", "au:o1:main"); let n = await sayAt(env, "26T20:55", "21:30"); assert.match(n.said()[0].text, /поставил на 26\.12 в 21:30[\s\S]*всё равно сработает/);
  await pressAt(env, "26T20:56", "au:o1:bit8"); n = await sayAt(env, "26T20:56", "22:00"); assert.match(n.said()[0].text, /рядом SHM_PROJECT в 21:30[\s\S]*свободное: 26\.12 в 22:30/);
  await pressAt(env, "26T20:57", n.said()[0].reply_markup.inline_keyboard[0][0].callback_data);
  let r = await live(env, "26T20:58", "27T12:00"); assert.deepEqual(r.out.map((x) => [x[0], x[2]]), [[205, "26T21:32"], [167, "26T22:34"]]);
  const e2 = makeEnv(); await pressAt(e2, "26T20:55", "au:o1:main"); n = await sayAt(e2, "26T20:55", "21:30"); const x = n.said()[0].reply_markup.inline_keyboard[0][0].callback_data;
  await live(e2, "26T21:10", "26T21:20"); n = await pressAt(e2, "26T21:21", x); assert.match(n.tg("editMessageText")[0].text, /убран/); assert.deepEqual((await live(e2, "26T21:21", "26T23:00")).out, []);
});
test("разовый не отменяет выход по расписанию; ручная публикация заменяет один выход из нескольких", async () => {
  const env = await on(); await set(env, "full:1"); await pressAt(env, "26T06:00", "au:o1:main"); await sayAt(env, "26T06:00", "8:00");
  assert.deepEqual((await live(env, "26T07:00", "26T11:00")).out.map((x) => x[2]), ["26T08:02", "26T10:32"]);
  const { manualPost } = await import("../bot/auto.js"), e2 = await on(); await set(e2, "full:1"); await pressAt(e2, "26T06:00", "au:n:main:2"); await manualPost(e2, "main", at("26T08:00"));
  assert.deepEqual((await live(e2, "26T09:00", "26T16:00")).out.filter((x) => x[1] === "main").map((x) => x[2]), ["26T14:32"]);
});
test("случайные расписания, таймеры и сбои: между любыми выходами не меньше часа, ни одна серия не выходит дважды", async () => {
  let seed = 11; const rnd = (k) => (seed = (seed * 1103515245 + 12345) % 2147483648) % k;
  for (let i = 0; i < 12; i++) {
    const env = await on(); await set(env, "full:1");
    for (const k of ["main", "bit8", "town"]) { await pressAt(env, "29T01:00", `au:gap:${k}:${[3, 4, 6, 8][rnd(4)]}`); await pressAt(env, "29T01:00", `au:n:${k}:${1 + rnd(3)}`); }
    for (let j = 0; j < 3; j++) { await pressAt(env, "29T01:00", `au:o1:${["main", "bit8", "town"][rnd(3)]}`); await sayAt(env, "29T01:00", `30.12 ${8 + rnd(15)}:${10 + rnd(49)}`); }
    const { out } = await live(env, "29T01:01", "30T23:59");
    assert.ok(out.length > 3); assert.equal(new Set(out.map((x) => x[0])).size, out.length);
    for (let k = 1; k < out.length; k++) assert.ok(out[k][3] - out[k - 1][3] >= 3600e3, JSON.stringify(out));
  }
});
// ---------- защита Mogg City от тени ----------
const shadeAt = (env, when, dark, t, acc = "town", secret = "s") => at0(when, async () => { const n = net(); const r = await worker.fetch(new Request("https://x/gate", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": secret }, body: JSON.stringify({ key: "0:0", act: "shade", acc, dark, at: at(t) / 1000 }) }), env, {}); return [n, r.status]; });
const mogg = (r) => r.out.filter((x) => x[1] === "town").map((x) => [x[0], x[2]]);
test("Mogg City: ролик без тени — завтра следующая; в тени — канал стоит, серии остаются, «Продолжить» запускает снова", async () => {
  const env = await on(), cards = structuredClone(all); await set(env, "full:1");
  assert.deepEqual(mogg(await live(env, "30T09:00", "30T13:00", cards)), [[119, "30T12:36"]]);
  await shadeAt(env, "30T13:32", false, "30T12:31"); assert.deepEqual(mogg(await live(env, "31T09:00", "31T13:00", cards)), [[123, "31T12:36"]]);
  assert.equal((await shadeAt(env, "31T13:32", true, "31T12:31", "town", "x"))[1], 403);
  let [n] = await shadeAt(env, "31T13:32", true, "31T12:31"); assert.match(n.said()[0].text, /Mogg City: последний ролик в тени, публикации в этот канал остановил[\s\S]*остались в очереди/);
  [n] = await shadeAt(env, "31T16:32", true, "31T12:31"); assert.equal(n.said().length, 0);
  const next = async (f) => { const b = at("31T09:00") + 24 * 3600e3, jobs = []; for (let t = b; t <= b + 4 * 3600e3; t += 60e3) await autoTick(t, env, { acc: [{ key: "main" }, { key: "town" }, { key: "bit8" }, { key: "surv" }], words: (s) => s, cards: cardReader, launch: async (e, j) => { if (j.st[2] === "1") jobs.push(j.mid); return { ok: true, ack: 5 }; } }); return jobs; };
  net(cards); assert.deepEqual(await next(), []);
  n = net(cards); await at0("31T20:00", () => say(worker, env, KEY.auto)); assert.match(n.said()[0].text, /⛔️ остановлен, последний ролик в тени\nв очереди: 15/);
  const go = n.said()[0].reply_markup.inline_keyboard.flat().find((x) => /Продолжить Mogg City/.test(x.text));
  net(cards); await at0("31T20:00", () => press(worker, env, go.callback_data)); net(cards); assert.deepEqual(await next(), [121]);
});
test("Mogg City: про тень ничего не известно — не выкладывает, переспрашивает один раз и предупреждает; ответ пришёл — выкладывает", async () => {
  const env = await on(), cards = structuredClone(all); await set(env, "full:1"); await live(env, "30T09:00", "30T13:00", cards);
  const { out, n } = await live(env, "31T09:00", "31T13:10", cards); assert.deepEqual(out.filter((x) => x[1] === "town"), []);
  assert.equal(n.jobs().filter((j) => j.event_type === "tg_shadow").length, 1); assert.equal(n.said().filter((x) => /не могу проверить/.test(x.text)).length, 1);
  await shadeAt(env, "31T13:11", false, "30T12:31"); assert.equal(mogg(await live(env, "31T13:12", "31T14:00", cards)).length, 1);
});
test("тень останавливает любой канал, даже если бот ничего о ролике не помнит; ответ про ролик старше прошлого не слушаем", async () => {
  const env = await on(); let [n] = await shadeAt(env, "29T00:01", true, "24T20:36"); assert.equal(env.STORE.m.get("auto:hold:town").st, "dark");      // так 02.01 вышел Mogg City: записи не было, и ответ пропал
  const kb = n.said()[0].reply_markup.inline_keyboard.flat().map((x) => x.callback_data); assert.deepEqual(kb, ["au:go:town", "au:hoff:town", "au:rp1:town"]);
  assert.deepEqual(mogg(await live(env, "30T09:00", "30T12:40")), []);
  await at0("30T12:41", () => press(worker, env, "au:go:town")); [n] = await shadeAt(env, "30T12:42", true, "24T20:36"); assert.equal(n.said().length, 0); assert.equal(env.STORE.m.get("auto:hold:town"), undefined);      // решил выкладывать: про тот же ролик больше не останавливаем
  assert.equal(mogg(await live(env, "30T12:43", "30T13:40")).length, 1); await shadeAt(env, "30T13:41", true, "24T20:36"); assert.equal(env.STORE.m.get("auto:hold:town").st, "check");
  [n] = await shadeAt(env, "30T13:41", true, "30T12:31", "main"); assert.equal(env.STORE.m.get("auto:hold:main").st, "dark");
  [n] = await shadeAt(env, "30T14:41", false, "30T12:31", "main"); assert.match(n.said()[0].text, /больше нет[\s\S]*решай сам/); assert.equal(env.STORE.m.get("auto:hold:main").st, "dark");      // сам не продолжает
  [n] = await shadeAt(env, "30T15:41", false, "30T12:31", "main"); assert.equal(n.said().length, 0);
  await at0("30T16:00", () => press(worker, env, "au:hoff:main")); assert.equal(env.STORE.m.get("auto:cfg").off.main, true);
});
// ---------- замена аккаунта ----------
test("замена аккаунта: спрашивает, останавливает канал, новый встаёт на место с той же очередью и отлёжкой 4 дня", async () => {
  const { restUntil } = await import("../bot/auto.js"), env = await on(), jobs = (n) => n.jobs().filter((j) => j.event_type === "tg_voice_post").map((j) => j.client_payload);
  const go = async (data, t = "30T10:00") => { const n = net(); await at0(t, () => press(worker, env, data)); return n; };
  let n = await go("au:rp"); assert.ok(n.tg("editMessageText")[0].reply_markup.inline_keyboard.flat().some((x) => x.text === "Mogg City: @mogglox"));
  n = await go("au:rp1:town"); assert.match(n.tg("editMessageText")[0].text, /Удалить @mogglox из Zernio\?$/); assert.equal(jobs(n).length, 0);
  const yes = n.tg("editMessageText")[0].reply_markup.inline_keyboard[0][0].callback_data; assert.equal(yes, "au:rp2:town:6b281db5");
  n = await go("au:rp2:town:ffffffff"); assert.equal(jobs(n).length, 0);
  n = net(); await at0("30T10:00", () => press(worker, env, yes, { id: 7 })); assert.equal(jobs(n).length, 0);
  n = await go(yes); assert.deepEqual([jobs(n)[0].zernio, jobs(n)[0].account, jobs(n)[0].old], ["swap", "town", "6b281db513d4a69a9d26d46c"]); assert.ok(Object.keys(jobs(n)[0]).length <= 10);
  n = await go(yes); assert.equal(jobs(n).length, 0);                       // второй раз не удаляет
  assert.deepEqual(mogg(await live(env, "30T12:00", "30T13:30")), []);
  await shadeAt(env, "30T13:31", true, "30T13:00"); assert.equal(env.STORE.m.get("auto:hold:town").st, "swap");
  n = await go("au:go:town"); assert.equal(env.STORE.m.get("auto:hold:town").st, "swap");
  n = await go("au:rp3:town"); assert.equal(jobs(n)[0].zernio, "find");
  const id = (Date.parse("2027-01-02T15:00:00Z") / 1000).toString(16) + "13d4a69a9d26d46c";
  assert.equal((await gateAt(env, "30T14:00", { act: "swap", acc: "town", id, user: "newnick", tag: "newnick" }, "x")).status, 403);
  assert.equal((await (await gateAt(env, "30T14:00", { act: "swap", acc: "town", id: "zz", user: "newnick", tag: "newnick" })).json()).v, "no");
  assert.equal((await (await gateAt(env, "30T14:00", { act: "swap", acc: "town", id, user: "newnick", tag: "newnick" })).json()).v, "ok");
  n = await go("au:rp"); assert.ok(n.tg("editMessageText")[0].reply_markup.inline_keyboard.flat().some((x) => x.text === "Mogg City: @newnick"));
  const p = PLAN.find((x) => x.key === "town"); assert.deepEqual([p.id, p.guard, p.queue.length], [id, "newnick", 17]); assert.equal(restUntil("town"), Date.parse("2027-01-06T15:00:00Z")); assert.equal(env.STORE.m.get("auto:hold:town"), undefined);
  await press(worker, makeEnv(), "au:ref"); assert.equal(p.id, "6b281db513d4a69a9d26d46c");      // другой бот, другое хранилище: чужая замена не протекает
});
test("замена не удалась до удаления или вернули прежний аккаунт: канал как был, остановка из-за тени остаётся", async () => {
  const env = await on(); await shadeAt(env, "30T09:00", true, "30T08:00"); net();
  for (const end of [{ act: "swapfail", acc: "town" }, { act: "swap", acc: "town", id: "6b281db513d4a69a9d26d46c", user: "mogglox", tag: "mogglox" }]) {
    await at0("30T10:00", () => press(worker, env, "au:rp2:town:6b281db5")); assert.equal(env.STORE.m.get("auto:hold:town").st, "swap");
    await gateAt(env, "30T10:05", end); assert.equal(env.STORE.m.get("auto:hold:town").st, "dark"); assert.equal(env.STORE.m.get("auto:acc"), undefined);
  }
});
test("«Свидетель»: новые серии встают в очередь по номерам; серию из плана заменили на Диске — место прежнее", async () => {
  const env = await on(); await set(env, "full:1"); for (const q of PLAN[0].queue.slice(0, 5)) env.STORE.m.set(`auto:skip:${q[0]}`, { at: 1 });
  await add(env, "gd_h_21", 521, "Свидетель — серия 21, «Б»", "main"); await add(env, "gd_h_20", 520, "Свидетель — серия 20, «А»", "main"); await add(env, "gd_h_2fe5a11c14c6", 514, "Свидетель — серия 14, «Четыре пуговицы»", "main");
  const cards = structuredClone(all); delete cards[350]; for (const k of [514, 520, 521]) cards[k] = { id: "x", title: "т", has_banner: false };
  const got = []; for (const d of [1, 2, 3, 4, 5, 6, 7, 8]) { net(cards); const t = Date.parse("2027-02-01T10:15:00+03:00") + d * 86400e3; for (const k of [0, 15]) await autoTick(t + k * 60e3, env, { acc: [{ key: "main", ai: "1" }, ...["town", "bit8", "surv", "shad"].map((key) => ({ key }))], words: (x) => x, cards: cardReader, launch: async (e, j) => { if (j.st[2] === "0") { got.push(j.mid); cards[j.mid].posted = true; } return { ok: true, ack: 900 }; } }); }
  assert.deepEqual(got, [514, 352, 354, 356, 358, 360, 520, 521]);
});
test("кнопки «её там нет» и «она вышла» работают и для серий с Диска", async () => {
  const env = await on(); await add(env, "gd_a", 901, "Серия 1"); env.STORE.m.set("auto:day:shad", { d: "2026-12-30", st: "ask", last: 0, prev: 0 });
  const n = net(); await press(worker, env, "au:sk:shad:gd_a"); assert.match(n.tg("editMessageText")[0].text, /пропускаю, дальше следующая/); assert.ok(env.STORE.m.get("auto:skip:gd_a"));
});
// ---------- отлёжка, папки на Диске, запас ----------
const gateAt = (env, when, body, secret = "s") => at0(when, () => worker.fetch(new Request("https://x/gate", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": secret }, body: JSON.stringify({ key: "0:0", ...body }) }), env, {}));
const add = (env, id, mid, title, acc = "shad") => gateAt(env, "27T09:00", { act: "queue", acc, id, mid, title });
test("отлёжка: двое суток после подключения не выходит ничего — ни по расписанию, ни таймером, ни с панели", async () => {
  const { restUntil, resting } = await import("../bot/auto.js");
  assert.equal(restUntil("shad"), 0x6b3085bb * 1000 + 48 * 3600e3); assert.equal(restUntil("surv"), 0); assert.equal(restUntil("нет такого"), Infinity);
  assert.match(resting("shad", at("29T06:27")), /29\.12 в 06:27/); assert.equal(resting("shad", at("29T06:28")), "");
  const env = await on(), cards = structuredClone(all); cards[901] = { id: "gd_a", title: "а", has_banner: false }; await set(env, "full:1"); await add(env, "gd_a", 901, "Серия 1");
  await pressAt(env, "27T09:00", "au:o1:shad"); let n = await sayAt(env, "27T09:01", "28.12 15:00"); assert.match(n.said()[0].text, /на отлёжке до 29\.12 в 06:27/); assert.equal(env.STORE.m.get("auto:one:shad"), undefined);
  await pressAt(env, "27T09:00", "au:tm:shad"); await sayAt(env, "27T09:01", "05:00");      // даже если поставить самое раннее время
  const r = await live(env, "27T09:02", "30T12:00", cards); assert.deepEqual(r.out.filter((x) => x[1] === "shad").map((x) => [x[0], x[2]]), [[901, "30T05:02"]]);
  const go = (t) => at0(t, async () => { const m = net(); await worker.fetch(new Request("https://x/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": "s" }, body: JSON.stringify({ callback_query: { id: "q", from: { id: 42 }, data: "pn:go:901:02410", message: { message_id: 16, chat: { id: -100, type: "supergroup" }, text: "🎬 а" } } }) }), env, {}); return m; });
  n = await go("28T12:00"); assert.equal(n.jobs().length, 0); assert.match(n.tg("answerCallbackQuery")[0].text, /на отлёжке до 29\.12/);
  n = await go("29T12:00"); assert.equal(n.jobs().length, 1);
});
test("ролик из папки встаёт в очередь сам; замена файла место не меняет; чужим и другим каналам нельзя", async () => {
  const env = await on(); await set(env, "full:1");
  assert.equal((await gateAt(env, "27T09:00", { act: "queue", acc: "shad", id: "gd_a", mid: 5, title: "а" }, "x")).status, 403);
  assert.equal((await (await add(env, "gd_a", 901, "а", "town")).json()).v, "no"); assert.equal((await (await add(env, "gd_a", "x", "а")).json()).v, "no");
  await add(env, "gd_a", 901, "Серия 1"); await add(env, "gd_b", 903, "Серия 2"); await add(env, "gd_a", 905, "Серия 1 v2");
  const cards = structuredClone(all); for (const k of [901, 903, 905]) cards[k] = { id: "gd_" + k, title: "т" + k, has_banner: false };
  const n = net(cards); await at0("27T09:00", () => say(worker, env, KEY.auto)); assert.match(n.said()[0].text, /ShadowCube: 20:00 МСК\n29\.12 в 20:00: Серия 1 v2\nв очереди: 2 ⚠️ нужно 6\n🛌 отлёжка до 29\.12 в 06:27/);
  assert.deepEqual((await live(env, "29T09:00", "29T22:00", cards)).out.filter((x) => x[1] === "shad").map((x) => x[0]), [905]);
});
test("запас меньше шести — одно сообщение в день, в полдень", async () => {
  const env = await on(); await set(env, "full:1"); for (const q of PLAN[0].queue.slice(0, 6)) env.STORE.m.set(`auto:skip:${q[0]}`, { at: 1 }); for (let i = 0; i < 6; i++) await add(env, "gd_" + i, 900 + i, "с" + i);
  const low = async (t) => { const n = net(); await minute(env, t); return n.said().filter((x) => /Запас меньше 6/.test(x.text)); };
  assert.equal((await low("26T11:59")).length, 0); const [m] = await low("26T12:00"); assert.match(m.text, /SHM_PROJECT: 5, нужно ещё 1/); assert.ok(!/ShadowCube|Mogg City|8BitAnim/.test(m.text));
  assert.equal((await low("26T12:01")).length, 0); assert.equal((await low("27T12:00")).length, 1);
});
test("канал выключен отдельно: молчит только он, остальные выходят; разовый таймер на нём работает; включили — выходит снова", async () => {
  const env = await on(); let n = net();
  await at0("26T09:00", () => press(worker, env, "au:ch:main:0"));
  const kb = () => n.tg("editMessageText").at(-1).reply_markup.inline_keyboard.flat().map((x) => x.text);
  assert.ok(kb().includes("🔴 Автопубликация, SHM_PROJECT: ВЫКЛ")); assert.ok(kb().includes("🟢 Автопубликация, 8BitAnim: ВКЛ"));
  n = net(); await run(env, "26T10:15"); assert.deepEqual(await run(env, "26T10:30"), []); assert.ok(!n.said().some((x) => /выложу в SHM_PROJECT/.test(x.text)));
  await run(env, "26T11:15"); assert.deepEqual((await run(env, "26T11:30")).map((x) => x.mid), [167]);
  await env.STORE.get().fetch("https://s/", { method: "POST", body: JSON.stringify({ op: "put", key: "auto:one:main", value: [at("26T14:00")] }) });
  await run(env, "26T13:45"); assert.deepEqual((await run(env, "26T14:00")).map((x) => x.mid), [205]);
  const cards = structuredClone(all); cards[205].posted = true; net(cards);
  await at0("27T09:00", () => press(worker, env, "au:ch:main:1")); await run(env, "27T10:15"); assert.deepEqual((await run(env, "27T10:30")).map((x) => x.mid), [207]);
});
test("канал выключили после предупреждения — серия не выходит; чужой ключ канала не принимается; меню показывает, что канал выключен", async () => {
  const env = await on(); let n = net(); await run(env, "26T10:15"); await at0("26T10:20", () => press(worker, env, "au:ch:main:0"));
  assert.deepEqual(await run(env, "26T10:30"), []);
  n = net(); await at0("26T10:40", () => press(worker, env, "au:ref")); assert.match(n.tg("editMessageText").at(-1).text, /SHM_PROJECT: 10:30 МСК\n🔴 автопубликация канала выключена/);
  n = net(); await at0("26T10:41", () => press(worker, env, "au:ch:nope:0")); assert.equal(n.tg("editMessageText").length, 0);
});
