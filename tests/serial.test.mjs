import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import worker from "../bot/worker.js";
import { makeEnv, net, say, press, update } from "./fake.mjs";
const setup = () => { const env = makeEnv(); env.AUTO_IDS = "77"; return env; };
const chat = { id: -1009, type: "channel", title: "SHM_PROJECT🚸" };
const jobs = (n) => n.jobs().filter((j) => j.event_type === "tg_serial").map((j) => j.client_payload);
test("сериал уходит в канал только по кнопке, один раз и только в канал SHM", async () => {
  const env = setup(); let n = net(); await press(worker, env, "sr:svidetel", { id: 77 }); assert.equal(jobs(n).length, 0); assert.match(n.tg("answerCallbackQuery")[0].text, /не вижу/);
  await update(worker, env, { my_chat_member: { chat: { id: -1, type: "channel", title: "WinDrop" }, new_chat_member: { status: "administrator" } } });
  n = net(); await press(worker, env, "sr:svidetel", { id: 77 }); assert.equal(jobs(n).length, 0);
  await update(worker, env, { channel_post: { message_id: 1, chat, text: "x" } });
  n = net(); await press(worker, env, "sr:svidetel", { id: 5 }); assert.equal(jobs(n).length, 0);
  n = net(); await press(worker, env, "sr:svidetel", { id: 77 }); assert.deepEqual(jobs(n), [{ name: "svidetel", channel: "-1009", chats: "77" }]);
  n = net(); await press(worker, env, "sr:svidetel", { id: 77 }); assert.equal(jobs(n).length, 0); assert.match(n.tg("answerCallbackQuery")[0].text, /уже отправлял/);
  n = net(); await press(worker, env, "sr:svidetel:2", { id: 77 }); assert.equal(jobs(n).length, 1);      // исправленная версия
});
test("пересланный пост: нет прав — просит добавить, есть — запоминает канал; чужие пересылки идут своим путём", async () => {
  const env = setup(), fwd = (c) => say(worker, env, "пост", { id: 77, forward_origin: { type: "channel", chat: c } }), as = (result) => { const n = net(), f = globalThis.fetch; globalThis.fetch = async (u, o) => String(u).endsWith("/getChatMember") ? new Response(JSON.stringify({ ok: true, result })) : f(u, o); return n; };
  let n = as({ status: "administrator", can_post_messages: false }); await fwd(chat); assert.match(n.said()[0].text, /Публикация сообщений/); assert.equal(env.STORE.m.get("chan:-1009"), undefined);
  n = as({ status: "administrator", can_post_messages: true }); await fwd(chat); assert.match(n.said()[0].text, /публиковать могу/); assert.ok(env.STORE.m.get("chan:-1009"));
  n = as({ status: "administrator" }); await fwd({ id: -5, type: "channel", title: "Чужой" }); assert.equal(env.STORE.m.get("chan:-5"), undefined);
});
test("у «Свидетеля» есть все файлы и обложки", () => {
  const d = new URL("../serials/svidetel/", import.meta.url), s = JSON.parse(readFileSync(new URL("post.json", d), "utf8")); assert.equal(Object.keys(s.files).length, 13);
  for (const k of Object.keys(s.files)) assert.ok(existsSync(new URL(`${k.padStart(2, "0")}.jpg`, d)));
});
test("раз в час днём запускает автомат, если канал SHM один", async () => {
  const { serialTick } = await import("../bot/serial.js"), env = setup(), at = (h) => Date.parse(`2026-12-27T${h}:00:00+03:00`), run = async (h) => { const n = net(); await serialTick(env, at(h)); return jobs(n); };
  assert.deepEqual(await run("12"), []); env.STORE.m.set("chan:-1009", { title: "SHM_PROJECT" }); env.STORE.m.set("chan:-1", { title: "WinDrop" });
  assert.deepEqual(await run("12"), [{ auto: 1, channel: "-1009", chats: "77" }]); assert.equal((await run("09")).length, 0); assert.equal((await run("10")).length, 1); assert.equal((await run("00")).length, 1);
});
