// «🎟 Розыгрыши» в личке владельца: пачка ссылок TikTok → воркфлоу contest (scripts/contest.py) проверяет каждый ролик → список и таблица билетов.
// Заявки лежат здесь, в хранилище (con:v:<розыгрыш>:<ролик>): репозиторий публичный, ники участников туда не кладём.
// Номер заявки n постоянный. Номера билетов считает таблица, для рандома берут последнюю.
import { store, caller, isOwner, KEY, KEYBOARD } from "./windrop.js";
import { startJob } from "./github.js";

const MIN = 60e3, MSK = 3 * 3600e3, WAIT = 60 * MIN, PART = 20;
export const CONTEST = { tag: "забегWinDrop", from: Date.UTC(2026, 11, 26, 21) / 1000, to: Date.UTC(2027, 0, 4, 17) / 1000, min: 1000 };
const low = (s) => String(s).toLowerCase().replace(/ё/g, "е");
const config = async (env) => { const c = (await store(env, "get", "con:cfg")) || CONTEST; return { ...c, cid: low(c.tag) }; };
const two = (n) => String(n).padStart(2, "0");
const when = (sec) => { const d = new Date(sec * 1000 + MSK); return `${two(d.getUTCDate())}.${two(d.getUTCMonth() + 1)} ${two(d.getUTCHours())}:${two(d.getUTCMinutes())}`; };

// Условия одной строкой: «#забегWinDrop 27.12 04.01 1000», час окончания можно добавить: «04.01 20:00». Год подбираем сами
export function parseContest(text, now = Date.now()) {
  const s = String(text).trim(), tag = s.match(/#([\p{L}\p{N}_]{2,60})/u)?.[1];
  const ds = [...s.matchAll(/(?<![\d.:])(\d{1,2})\.(\d{1,2})(?:\.\d{2,4})?(?:\s+(\d{1,2}):(\d{2}))?(?![\d.])/g)];
  if (!tag || ds.length !== 2) return null;
  const [from, to] = ds.map(([, d, m, hh, mm], i) => {
    if (m < 1 || m > 12 || d < 1 || d > 31 || (hh ?? 0) > 23 || (mm ?? 0) > 59) return NaN;
    const y = new Date(now + MSK).getUTCFullYear();
    const at = (year) => Date.UTC(year, m - 1, d, hh ?? (i ? 23 : 0), mm ?? (i ? 59 : 0)) - MSK;
    return [y - 1, y, y + 1].map(at).sort((a, b) => Math.abs(a - now) - Math.abs(b - now))[0] / 1000;
  });
  const rest = ds.reduce((x, d) => x.replace(d[0], " "), s.replace(/#[\p{L}\p{N}_]+/gu, " ")), min = rest.match(/\d[\d ]*/)?.[0].replace(/ /g, "");
  return from < to && to - from < 100 * 86400 ? { tag, from, to, min: min ? Number(min) : CONTEST.min } : null;
}

// Ссылки из сообщения: [{ url, nick }]. Ник Telegram — из той же строки («@vasya https://…») или автор пересланного сообщения
export function contestLinks(m) {
  const text = m.text || m.caption || "", out = [], seen = new Set();
  const sender = m.forward_origin?.sender_user?.username || m.forward_from?.username;
  const add = (raw, line = "") => {
    let u; try { u = new URL(/^https?:/i.test(raw) ? raw : `https://${raw}`); } catch { return; }
    if (!/(^|\.)tiktok\.com$/i.test(u.hostname)) return;
    const full = u.pathname.match(/^\/@[\w.]+\/(?:video|photo)\/\d+/)?.[0], short = /^(vm|vt)\./i.test(u.hostname) || /^\/t\//.test(u.pathname);
    if (!full && !(short && u.pathname.length > 3)) return;
    const url = full ? `https://www.tiktok.com${full}` : `https://${u.hostname}${u.pathname}`;
    if (seen.has(url)) return;
    seen.add(url);
    const nick = sender || line.replace(/\S*tiktok\.com\S*/gi, " ").match(/@([A-Za-z]\w{3,31})/)?.[1];
    out.push({ url, ...(nick ? { nick: `@${nick}` } : {}) });
  };
  for (const line of text.split("\n")) for (const raw of line.match(/(?<![\w.-])(?:https?:\/\/)?(?:[\w-]+\.)?tiktok\.com\/[^\s<>"'),;]+/gi) || []) add(raw, line);
  for (const e of m.entities || m.caption_entities || []) if (e.type === "text_link") add(e.url);
  return out;
}

async function menu(env) {
  const c = await config(env), n = Object.keys((await store(env, "conall", c.cid)) || {}).length;
  return {
    parse_mode: "HTML",
    text: [`🎟 <b>#${c.tag}</b>`, "", `Приём: ${when(c.from)} – ${when(c.to)} МСК`, `Билет: ролик от ${String(c.min).replace(/\B(?=(\d{3})+$)/g, " ")} просмотров, с автора один в день`, `Заявок: ${n}`, "",
      "Проверяю: хештег (регистр не важен), дату, просмотры, баннер по правилам, накрутку, копии и чужую рекламу на канале."].join("\n"),
    reply_markup: { inline_keyboard: [[{ text: "➕ Кинуть ссылки", callback_data: "con:add" }], [{ text: "📋 Таблица билетов", callback_data: "con:table" }], [{ text: "✏️ Условия или новый розыгрыш", callback_data: "con:cfg" }], [{ text: "🖼 Добавить баннер", callback_data: "con:ref" }]] },
  };
}

async function check(env, chat_id, links) {
  const tg = caller(env), cfg = await config(env);
  for (let i = 0; i < links.length; i += PART) {
    const part = links.slice(i, i + PART);
    const text = `⏳ Проверяю ${links.length > PART ? `${i + 1}–${i + part.length} из ${links.length}` : `ссылок: ${links.length}`}. Качаю каждый ролик, это ${part.length > 8 ? "5–10 минут" : "2–4 минуты"}.`;
    const ack_id = (await tg("sendMessage", { chat_id, text }))?.result?.message_id ?? null;
    const gh = await startJob(env, "contest", { act: "check", chat_id, ack_id, cfg, links: part });
    if (!gh.ok && ack_id) await tg("editMessageText", { chat_id, message_id: ack_id, text: `❌ GitHub отказал в запуске (${gh.status}). Кинь ссылки ещё раз.` });
  }
}

// true — сообщение обработано
export async function contestChat(m, text, env) {
  if (!isOwner(m.chat, m.from, env)) return false;
  const tg = caller(env), chat_id = m.chat.id, say = (t, more = {}) => tg("sendMessage", { chat_id, text: t, ...more });
  if (text === "🎁 Розыгрыш") await say("🆕 Меню обновил. Ролики участников и билеты теперь в «🎟 Розыгрыши», она ниже. Пост о розыгрыше сайта — «🎁 Пост: розыгрыш сайта».", { reply_markup: KEYBOARD });      // кнопка из старого меню
  if (text === "🎁 Розыгрыш" || text === KEY.con || /^\/contest(@\w+)?$/i.test(text || "")) { await say("", await menu(env)); return true; }
  if (Object.values(KEY).includes(text) || (text || "").startsWith("/")) { await store(env, "del", "con:await"); return false; }

  const vote = String(text || "").match(/^\s*(да|нет)\s+(\d{1,4}(?:[\s,]+\d{1,4})*)\s*$/i);
  if (vote) {
    const c = await config(env), man = /^да$/i.test(vote[1]) ? 1 : 0, ns = [...new Set(vote[2].split(/[\s,]+/).map(Number))];
    const done = (await store(env, "conman", c.cid, { ns, man })) || [], miss = ns.filter((n) => !done.includes(n));
    await say([done.length ? `${man ? "✅ Зачёл" : "❌ Снял"}: ${done.join(", ")}. В таблице будет после пересборки.` : "", miss.length ? `Заявок с номером ${miss.join(", ")} нет.` : ""].filter(Boolean).join("\n"),
      { reply_markup: { inline_keyboard: [[{ text: "📋 Таблица билетов", callback_data: "con:table" }]] } });
    return true;
  }

  const wait = await store(env, "get", "con:await"), waiting = wait && Date.now() - wait.at < WAIT ? wait.k : null;
  if (waiting === "cfg") {
    const c = parseContest(text);
    if (!c) { await say("Не разобрал. Нужны хештег, две даты и минимум просмотров:\n\n#забегWinDrop 27.12 04.01 20:00 1000"); return true; }
    await store(env, "put", "con:cfg", c);
    await store(env, "del", "con:await");
    await say("", await menu(env));
    return true;
  }
  const file = m.document || m.video || m.animation;
  if (waiting === "ref" && file) {
    if ((file.file_size || 0) > 20 * 1024 * 1024) { await say("Файл больше 20 МБ, такой Телеграм ботам не отдаёт. Пришли сжатый."); return true; }
    const ack_id = (await say("⏳ Добавляю баннер. Около двух минут."))?.result?.message_id ?? null;
    const gh = await startJob(env, "contest", { act: "ref", chat_id, ack_id, file_id: file.file_id, uid: file.file_unique_id || "", name: String(file.file_name || "").slice(0, 80) });
    if (!gh.ok && ack_id) await tg("editMessageText", { chat_id, message_id: ack_id, text: `❌ GitHub отказал в запуске (${gh.status}). Пришли файл ещё раз.` });
    return true;
  }
  const links = contestLinks(m);
  if (!links.length || (waiting !== "add" && links.length < 2)) return false;           // одна ссылка без кнопки — уникализация, как раньше
  await store(env, "put", "con:await", { k: "add", at: Date.now() });
  if (m.forward_origin || m.forward_from || m.forward_date) {                            // пересылают по одному сообщению: собираем, раз в минуту уходит пачкой
    await store(env, "conq", "con:q", { at: Date.now(), chat_id, links });
    await tg("setMessageReaction", { chat_id, message_id: m.message_id, reaction: [{ type: "emoji", emoji: "👌" }] });
    return true;
  }
  await check(env, chat_id, links);
  return true;
}

export async function contestButton(cq, env) {
  const tg = caller(env), pm = cq.message, act = String(cq.data).slice(4);
  await tg("answerCallbackQuery", { callback_query_id: cq.id });
  if (!isOwner(pm?.chat, cq.from, env)) return;
  const chat_id = pm.chat.id;
  if (act === "add" || act === "cfg") {
    await store(env, "put", "con:await", { k: act, at: Date.now() });
    await store(env, "del", `sh:await:${chat_id}`);
    const c = await config(env);
    return tg("sendMessage", { chat_id, text: act === "add"
      ? "➕ Кидай ссылки на ролики, хоть одним сообщением, по одной в строке. Рядом можно написать ник в Telegram:\n\n@vasya https://www.tiktok.com/@vasya/video/123\n\nИли просто перешли сюда сообщения из чата: ник возьму сам, если он не скрыт. Жду час."
      : `✏️ Пришли одной строкой хештег, начало, конец и минимум просмотров:\n\n#${c.tag} ${when(c.from).slice(0, 5)} ${when(c.to)} ${c.min}\n\nТот же хештег — поменяю условия, заявки останутся. Новый хештег — новый розыгрыш с нуля.` });
  }
  if (act === "ref") {
    await store(env, "put", "con:await", { k: "ref", at: Date.now() });
    return tg("sendMessage", { chat_id, text: "🖼 Пришли или перешли файл баннера: видео на зелёном фоне, до 20 МБ. Можно несколько подряд.\n\nПосле этого ролики с ним проходят проверку." });
  }
  if (act !== "table") return;
  const ack_id = (await tg("sendMessage", { chat_id, text: "⏳ Обновляю просмотры и собираю таблицу. Обычно 1–3 минуты." }))?.result?.message_id ?? null;
  const cfg = await config(env);
  if (!Object.keys((await store(env, "conall", cfg.cid)) || {}).length) return tg("editMessageText", { chat_id, message_id: ack_id, text: "Заявок ещё нет. Нажми «➕ Кинуть ссылки»." });
  const gh = await startJob(env, "contest", { act: "table", chat_id, ack_id, cfg });
  if (!gh.ok && ack_id) await tg("editMessageText", { chat_id, message_id: ack_id, text: `❌ GitHub отказал в запуске (${gh.status}). Нажми ещё раз.` });
}

// Раз в минуту: пересланные сообщения, если новых не было 20 секунд
export async function contestTick(env, now = Date.now()) {
  const q = await store(env, "get", "con:q");
  if (!q || now - q.at < 20e3) return;
  const got = await store(env, "take", "con:q");
  if (got) await check(env, got.chat_id, got.links);
}

// POST /contest от воркфлоу: act add — записать проверенные, all — отдать все заявки
export async function contestRoute(req, env) {
  if (req.method !== "POST" || req.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.TG_WEBHOOK_SECRET) return new Response("forbidden", { status: 403 });
  const { act, cid, items } = await req.json().catch(() => ({}));
  if (!cid || !["add", "all"].includes(act)) return new Response("bad request", { status: 400 });
  if (act === "add") await store(env, "conadd", cid, (items || []).filter((x) => x?.id));
  return Response.json({ all: Object.values((await store(env, "conall", cid)) || {}) });
}
