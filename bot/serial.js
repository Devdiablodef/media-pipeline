// Сериалы целиком в Telegram-канал SHM PROJECT: пост собирает scripts/serial_post.py (папки serials/), здесь — кнопка «Выложить» и поиск канала.
// Канал бот узнаёт, когда его туда добавляют (my_chat_member), по любому новому посту или по посту, пересланному ему в личку. Дважды один сериал не выкладывает.
import { store, caller } from "./windrop.js";
import { startJob } from "./github.js";
import { allowed, notify } from "./auto.js";

const OURS = /shm/i;                                                       // сериалы идут только в канал SHM, а не в любой, где бот админ
export async function seeChannel(env, chat) {
  await store(env, "put", `chan:${chat.id}`, { title: chat.title, user: chat.username || null, at: Date.now() });
  if (await store(env, "once", `chan-told:${chat.id}`)) {
    for (const chat_id of notify(env)) await caller(env)("sendMessage", { chat_id, text: `📺 Вижу канал «${chat.title}»${chat.username ? ` (@${chat.username})` : ""}.` });
  }
}
// Пост из канала, пересланный боту в личку
export async function forwardChat(m, env) {
  const chat = m.forward_origin?.type === "channel" && m.forward_origin.chat;
  if (!chat || !OURS.test(chat.title || "") || !allowed(m.chat, m.from, env)) return false;
  const bot = Number(String(env.TG_BOT_TOKEN).split(":")[0]), r = (await caller(env)("getChatMember", { chat_id: chat.id, user_id: bot }))?.result;
  if (r?.status !== "administrator" || r.can_post_messages === false) {
    await caller(env)("sendMessage", { chat_id: m.chat.id, text: `«${chat.title}»: публиковать туда не могу. Добавь меня в администраторы канала с правом «Публикация сообщений» и перешли пост ещё раз.` });
    return true;
  }
  await store(env, "put", `chan:${chat.id}`, { title: chat.title, user: chat.username || null, at: Date.now() });
  await caller(env)("sendMessage", { chat_id: m.chat.id, text: `📺 Вижу канал «${chat.title}», публиковать могу. Теперь нажми «Выложить в канал» под сериалом.` });
  return true;
}
const channels = async (env) => Object.entries((await store(env, "list", "chan:")) || {}).filter(([, v]) => OURS.test(v.title || "")).map(([k, v]) => [k.slice(5), v]);
// Раз в час днём (10:00–00:00 МСК): сериалы из папки «Сериалы в канал» на Диске, scripts/serial_auto.py. Канал неизвестен или их несколько — ждём.
export async function serialTick(env, now) {
  const h = (new Date(now).getUTCHours() + 3) % 24, list = await channels(env);
  if ((h && h < 10) || list.length !== 1) return;
  await startJob(env, "tg_serial", { auto: 1, channel: list[0][0], chats: notify(env).join(",") }, { keep: false });
}
export async function serialButton(cq, env) {
  const tg = caller(env), pm = cq.message, [, name = "", v = "1"] = String(cq.data).split(":");
  const toast = (text) => tg("answerCallbackQuery", { callback_query_id: cq.id, ...(text ? { text, show_alert: true } : {}) });
  if (!allowed(pm?.chat, cq.from, env) || !/^\w{2,30}$/.test(name) || !/^\d{1,3}$/.test(v)) return toast();
  const list = await channels(env);
  if (!list.length) return toast("Канал SHM пока не вижу. Перешли мне сюда любой пост из него и нажми ещё раз.");
  if (list.length > 1) return toast(`Вижу несколько каналов SHM: ${list.map(([, v]) => v.title).join(", ")}. Напиши Claude, в какой выкладывать.`);
  const [channel, ch] = list[0];
  const once = `serial:${name}:${v}:${channel}`;                            // v — версия поста (post.json): исправленный можно выложить заново
  if (!(await store(env, "once", once))) return toast("Этот пост в канал уже отправлял.");
  const r = await startJob(env, "tg_serial", { name, channel, chats: notify(env).join(",") }, { keep: false });
  if (!r.ok) { await store(env, "del", `once:${once}`); return toast("GitHub не ответил, нажми ещё раз через минуту."); }
  await toast();
  return tg("editMessageText", { chat_id: pm.chat.id, message_id: pm.message_id, text: `⏳ Выкладываю в «${ch.title}», 1–2 минуты.` });
}
