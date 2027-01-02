// «🔁 Заменить аккаунт» в меню автопубликации: вопрос, ожидание нового аккаунта и запись его в хранилище бота.
// Удаление в Zernio, ссылку для входа и поиск нового аккаунта делает scripts/zernio_swap.py (воркфлоу tg-voice-post: там есть ключи Zernio).
import { store } from "./windrop.js";
import { startJob } from "./github.js";
import { PLAN, BACK, holdKey, okKey, ones, freed, flying } from "./auto.js";

const swapAsk = (p, user) => ({
  text: `🔁 ${p.name}: сейчас это @${user}\n\nЕсли подтвердишь, бот:\n1. Отключит @${user} и удалит его из Zernio. Сам аккаунт и ролики в TikTok останутся. В Zernio пропадут его посты и статистика.\n2. Пришлёт ссылку, по которой ты подключишь новый аккаунт.\n3. Поставит новый аккаунт на место старого. Очередь и расписание останутся.\n\nПубликации в этот канал на это время остановятся. У нового аккаунта будет отлёжка 4 дня. Вернуть старый после удаления можно, только если войти в него заново.\n\nУдалить @${user} из Zernio?`,
  reply_markup: { inline_keyboard: [[{ text: `🗑 Да, удалить @${user}`, callback_data: `au:rp2:${p.key}:${p.id.slice(0, 8)}` }], [{ text: "‹ Нет, назад", callback_data: "au:back" }]] },
});
const swapWait = (p) => ({
  text: `🔁 ${p.name}: жду новый аккаунт\n\nЕсли уже подключил его, нажми «Подключил». Если ссылки нет или она устарела, нажми «Новая ссылка».`,
  reply_markup: { inline_keyboard: [[{ text: "✅ Подключил", callback_data: `au:rp3:${p.key}` }], [{ text: "🔗 Новая ссылка", callback_data: `au:rp4:${p.key}` }], BACK] },
});
export async function swapButton(env, deps, p, act, b, now, { toast, edit, pm }) {
  const user = deps.acc.find((x) => x.key === p.key)?.user, h = await store(env, "get", holdKey(p.key));
  if (act === "rp1") { await toast(); return edit(h?.st === "swap" ? swapWait(p) : swapAsk(p, user)); }
  if (act === "rp2") {
    if (h?.st === "swap" || b !== p.id.slice(0, 8)) return toast("Это старое сообщение, открой «Заменить аккаунт» заново.", true);
    const slot = `auto:day:${p.key}`, cur = await store(env, "get", slot);
    if (flying(cur, now)) return toast("В этот канал сейчас выходит ролик. Подожди пару минут и нажми ещё раз.", true);
    await store(env, "put", holdKey(p.key), { st: "swap", since: now, was: h || null });
    if (cur?.st === "wait") {
      if (cur.one) await store(env, "put", `auto:one:${p.key}`, [...(await ones(env, p.key)), cur.at].sort((x, y) => x - y));
      await store(env, "put", slot, freed(cur));
    }
  } else if (h?.st !== "swap") return toast("Замена уже закончена.");
  const find = act === "rp3";
  await toast(find ? "Ищу" : "Принял");
  await edit({ text: find ? `⏳ ${p.name}: ищу новый аккаунт в Zernio. Обычно 1–2 минуты.` : `⏳ ${p.name}: ${act === "rp2" ? `отключаю @${user} и ` : ""}готовлю ссылку. Обычно 1–2 минуты.` });
  const gh = await startJob(env, "tg_voice_post", { zernio: find ? "find" : "swap", account: p.key, old: p.id, since: Math.floor(h?.since / 1000) || Math.floor(now / 1000), chat_id: pm.chat.id, ack_id: pm.message_id });
  if (!gh.ok) await edit({ ...swapWait(p), text: `❌ GitHub отказал в запуске (${gh.status}). Попробуй ещё раз.` });
}
// Ответ zernio_swap.py (/gate): swap — новый аккаунт на месте (или вернули прежний: id тот же), swapfail — до удаления не дошло
export async function swapDone(env, act, { acc: key, id, user, tag }) {
  const p = PLAN.find((x) => x.key === key), h = p && (await store(env, "get", holdKey(key)));
  if (!p) return false;
  const back = () => store(env, h?.was ? "put" : "del", holdKey(key), h?.was);
  if (act === "swapfail") { if (h?.st === "swap") await back(); return true; }
  if (!/^[0-9a-f]{24}$/.test(id || "") || !/^[\w.]{2,24}$/.test(user || "") || !/^[\p{L}\w.]{2,40}$/u.test(tag || "")) return false;
  if (id === p.id) { if (h?.st === "swap") await back(); return true; }
  await store(env, "put", "auto:acc", { ...(await store(env, "get", "auto:acc")), [key]: { id, user, tag } });
  await store(env, "del", holdKey(key)); await store(env, "del", okKey(key));
  return true;
}
