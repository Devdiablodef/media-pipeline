// «🎟 Розыгрыши»: условия, ссылки пачкой, пересланные сообщения, решения владельца, хранилище заявок
import test from "node:test";
import assert from "node:assert/strict";
import worker from "../bot/worker.js";
import { KEY, store } from "../bot/windrop.js";
import { parseContest, contestLinks, contestTick } from "../bot/contest.js";
import { makeEnv, net, say, press } from "./fake.mjs";

const V = (u, n) => `https://www.tiktok.com/@${u}/video/77229430278403556${n}`, now = Date.parse("2026-12-27T12:00:00+03:00");
const jobs = (n) => n.jobs().filter((j) => j.event_type === "contest").map((j) => j.client_payload);
const route = (env, body, s = "s") => worker.fetch(new Request("https://x/contest", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": s }, body: JSON.stringify(body) }), env, {});

test("условия одной строкой: год через Новый год, час, минимум с пробелом", () => {
  const c = parseContest("#забегWinDrop 27.12 04.01 20:00 1 000", now);
  assert.deepEqual(c, { tag: "забегWinDrop", from: Date.parse("2026-12-27T00:00+03:00") / 1000, to: Date.parse("2027-01-04T20:00+03:00") / 1000, min: 1000 });
  assert.equal(parseContest("#х_2 10.01 20.01", now).to, Date.parse("2027-01-20T23:59+03:00") / 1000); assert.equal(parseContest("#забег 10.01.2027 20.01.2027 500", now).min, 500);
  for (const bad of ["27.12 04.01 1000", "#забег 27.12", "#забег 04.01 27.12", "#забег 40.12 04.01", "привет"]) assert.equal(parseContest(bad, now), null, bad);
});
test("ссылки: короткие, без https, с ником, без повторов и без чужих сайтов", () => {
  const l = contestLinks({ text: `@vasya_k ${V("a", 21)}?lang=ru\nvm.tiktok.com/ZMabc/ и ${V("a", 21)}\nhttps://youtube.com/x https://eviltiktok.com/@a/video/1 https://www.tiktok.com/@a` });
  assert.deepEqual(l, [{ url: V("a", 21), nick: "@vasya_k" }, { url: "https://vm.tiktok.com/ZMabc/" }]);
  assert.equal(contestLinks({ text: `@admin глянь ${V("b", 22)}`, forward_origin: { sender_user: { username: "petya" } } })[0].nick, "@petya");
});
test("пачка ссылок уходит на проверку частями по 20; без кнопки одна ссылка — по-прежнему уникализация", async () => {
  const env = makeEnv(); let n = net(); await say(worker, env, Array.from({ length: 23 }, (_, i) => V("a", 10 + i)).join("\n"));
  assert.deepEqual(jobs(n).map((j) => j.links.length), [20, 3]); assert.equal(jobs(n)[0].cfg.cid, "забегwindrop"); assert.equal(jobs(n)[0].act, "check");
  const e2 = makeEnv(); n = net(); await say(worker, e2, V("someone", 23)); assert.equal(jobs(n).length, 0); assert.match(n.said()[0].text, /только ролики своих/);
  net(); await press(worker, e2, "con:add"); n = net(); await say(worker, e2, V("someone", 23)); assert.equal(jobs(n)[0].links[0].url, V("someone", 23));
  n = net(); await say(worker, e2, `${V("a", 1)}\n${V("a", 2)}`, { id: 77 }); assert.equal(jobs(n).length, 0);
});
test("пересланные по одному собираются в одну проверку", async () => {
  const env = makeEnv(); net(); await press(worker, env, "con:add"); const n = net();
  for (const [u, k] of [["petya", 31], ["olya", 32]]) await say(worker, env, V(u, k), { forward_origin: { type: "user", sender_user: { username: u } } });
  assert.equal(jobs(n).length, 0); await contestTick(env); assert.equal(jobs(n).length, 0);
  await contestTick(env, Date.now() + 30e3); assert.deepEqual(jobs(n)[0].links.map((x) => x.nick), ["@petya", "@olya"]); await contestTick(env, Date.now() + 90e3); assert.equal(jobs(n).length, 1);
});
test("хранилище: номер заявки постоянный, решение владельца переживает повторную проверку, чужой без секрета не войдёт", async () => {
  const env = makeEnv(), cid = "забегwindrop"; net(); assert.equal((await route(env, { act: "all", cid }, "bad")).status, 403);
  await route(env, { act: "add", cid, items: [{ id: "1", v: 5, nick: "@a_a_a" }, { id: "2", v: 6 }] });
  let n = net(); await say(worker, env, "да 1, 9"); assert.match(n.said()[0].text, /Зачёл: 1[\s\S]*номером 9 нет/);
  const { all } = await (await route(env, { act: "add", cid, items: [{ id: "1", v: 50 }, { id: "2", gone: "x", retry: true }, { id: "3", v: 7 }] })).json();
  assert.deepEqual(all.map((x) => [x.id, x.n, x.v, x.man]), [["1", 1, 50, 1], ["2", 2, 6, undefined], ["3", 3, 7, undefined]]); assert.equal(all[0].nick, "@a_a_a");
  n = net(); await press(worker, env, "con:table"); assert.equal(jobs(n)[0].act, "table"); n = net(); await say(worker, env, KEY.con); assert.match(n.said()[0].text, /Заявок: 3/);
  net(); await press(worker, env, "con:cfg"); n = net(); await say(worker, env, "#новый 10.01 20.01 2000"); assert.match(n.said()[0].text, /#новый[\s\S]*2 000[\s\S]*Заявок: 0/); assert.equal((await store(env, "get", "con:cfg")).min, 2000);
  n = net(); await press(worker, env, "con:table"); assert.equal(jobs(n).length, 0);
});
test("новый баннер: после кнопки файл уходит в работу, без кнопки — нет, больше 20 МБ не берём", async () => {
  const env = makeEnv(), document = { file_id: "F", file_unique_id: "U", file_name: "WinDrop_tiktok_banner_one.mp4", mime_type: "video/mp4", file_size: 2e6 };
  let n = net(); await say(worker, env, null, { document }); assert.equal(jobs(n).length, 0);
  net(); await press(worker, env, "con:ref"); n = net(); await say(worker, env, null, { document }); await say(worker, env, null, { document });
  assert.equal(jobs(n).length, 2); assert.deepEqual([jobs(n)[0].act, jobs(n)[0].file_id, jobs(n)[0].name], ["ref", "F", "WinDrop_tiktok_banner_one.mp4"]);
  n = net(); await say(worker, env, null, { document: { ...document, file_size: 3e7 } }); assert.equal(jobs(n).length, 0); assert.match(n.said()[0].text, /20 МБ/);
});
test("кнопка «🎁 Розыгрыш» из старого меню: приходит новое меню и розыгрыши, а не пост о розыгрыше сайта", async () => {
  const env = makeEnv(), n = net(); await say(worker, env, "🎁 Розыгрыш"); const [a, b] = n.said();
  assert.ok(a.reply_markup.keyboard.flat().some((x) => x.text === KEY.con)); assert.match(b.text, /забегWinDrop/); assert.equal(n.jobs().length, 0);
});
