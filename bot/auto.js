// Автопубликация: бот сам выкладывает следующую серию из очереди по расписанию канала (сколько раз в день, во сколько, с каким промежутком)
// и по разовым таймерам. Между выходами на любых каналах — не меньше часа (GAP, требование владельца 26.12).
// Включается в личке, по умолчанию выключена. Каждый канал можно выключить отдельно (настройки, cfg.off). До выхода приходят предупреждения с кнопкой «Не публиковать»: сколько и за сколько минут, выбирают в настройках.
// «Полная автоматизация»: ни предупреждений, ни вопросов, бот пишет только о сбоях.
// Сама публикация — та же, что по кнопке «Опубликовать» на панели (launch в worker.js), с кнопкой «Отменить».
import { store, gate, isOwner, caller, KEY, FARM_KEYBOARD } from "./windrop.js";
import { startJob } from "./github.js";
import { SWAPPED } from "./swapped.js";
import { swapButton } from "./swap.js";

const MSK = 3 * 3600e3, MIN = 60e3, LATE = 180;      // LATE — на сколько минут можно опоздать, дальше ждём завтра
const GAP = 60;                                      // минут между публикациями, на всех каналах вместе
const GAPS = [3, 4, 6, 8], COUNTS = [1, 2, 3, 4];     // промежуток внутри канала, часы; роликов в день
const HUNG = 20;                                     // запуск молчит столько минут (предел воркфлоу — 12): считаем, что он завис
const AGAIN = 15, TRIES = 3;                         // сбой до отправки ролика: ещё раз через AGAIN минут, всего не больше TRIES попыток в день

// Очередь: [id серии, номер карточки в «Описании», название]. from — с какого дня (МСК); null — аккаунт ещё не подключён.
// at — первый выход, пока в боте не выбрали другое (cfg.sch). key — как в PANEL_ACC. banner — баннер V2 по умолчанию (true/false), переключается в настройках. Нет поля — баннер на этот канал не ставим:
// «В этом городе» сделан в стиле Roblox, его смотрят дети, рекламе кейсов там не место.
// Ролик в тени останавливает любой канал, пока человек не решит сам (решение владельца 02.01.2027).
// guard — ник: следующая серия выходит, только если прошлый ролик уже проверен (решение владельца 26.12). Остановленные серии ждут в очереди.
// id — аккаунт в Zernio, как в config/tiktok-accounts.json: по нему виден день подключения (restUntil). rested — владелец сам снял отлёжку.
// folder — папка канала на Диске: ролик, который туда положили, встаёт в конец очереди сам (enqueue). У main — только «Свидетель» с 14-й серии (queued в scripts/gdrive_sync.py).
// Серию, которую уже выложили руками или удалили, бот пропустит сам.
export const PLAN = [
  { key: "main", id: "6b24717f6b4c3442c4c836c6", folder: "Вася/Свидетель", name: "SHM_PROJECT", at: "10:30", from: "2026-12-26", banner: true, queue: [
    ["svid_09", 205, "Свидетель 9, «Диспетчер»"], ["svid_10", 207, "Свидетель 10, «Красный зонт»"], ["svid_11", 209, "Свидетель 11, «Пять теней»"],
    ["svid_12", 211, "Свидетель 12, «Крыша»"], ["svid_13", 213, "Свидетель 13, «Пуговица»"],
    ["gd_h_2fe5a11c14c6", 350, "Свидетель 14, «Четыре пуговицы»"], ["gd_h_5e23e3aa8e6d", 352, "Свидетель 15, «Два зелёных глаза»"], ["gd_h_5de089bd9f69", 354, "Свидетель 16, «Чужая сумка»"],
    ["gd_h_ea6c14b24b93", 356, "Свидетель 17, «Тридцать первое декабря»"], ["gd_h_dc7539a6534b", 358, "Свидетель 18, «Кто ходит сверху?»"], ["gd_h_e70d81412f55", 360, "Свидетель 19, «Минус первый»"]] },
  { key: "bit8", id: "6b2b0803442c6f9eb96f4718", folder: "8BitStories", name: "8BitAnim", at: "11:30", from: "2026-12-26", banner: false, queue: [
    ["bit8_px06", 167, "Как наушники глушат шум?"], ["bit8_px07", 169, "Почему Луна не падает?"], ["bit8_px08", 171, "Как микроволновка греет еду?"],
    ["bit8_px09", 173, "Почему кот падает на лапы?"], ["bit8_px10", 175, "Как экран чувствует палец?"], ["bit8_px11", 177, "Откуда берётся молния?"],
    ["bit8_px12", 179, "Как GPS находит тебя?"], ["bit8_px13", 181, "Почему в чипсах полпачки воздуха?"], ["bit8_px14", 183, "Как холодильник делает холод?"],
    ["bit8_px15", 185, "Что держит самолёт в небе?"]] },
  { key: "town", id: "6b281db513d4a69a9d26d46c", name: "Mogg City", at: "12:30", from: "2026-12-30", guard: "mogglox", queue: [
    ["town_e12", 119, "Соседний робот"], ["town_e14", 123, "Опять 31 декабря"], ["town_e13", 121, "Земля круглая"], ["town_e15", 129, "Соседи снизу"], ["town_e16", 131, "Тени"],
    ["town_e17", 133, "Живая очередь"], ["town_e18", 135, "Под кроватью"], ["town_e19", 152, "Не нажимай"], ["town_e20", 157, "Пол — это лава"], ["town_e21", 161, "Питомцы"],
    ["town_e22", 159, "До трёх"], ["town_e23", 163, "Прятки"], ["town_e24", 165, "Снеговик"], ["town_e25", 187, "Лифт"], ["town_e26", 189, "Море волнуется"],
    ["town_e27", 191, "Новенький"], ["town_e28", 193, "Доставка"]] },
  { key: "surv", id: "6b300c6c10d8a5024a4c137d", rested: true, folder: "Дожить до утра", name: "AliveTommorow", at: "23:00", from: "2026-12-26", guard: "alivetommorow", banner: false, queue: [      // аккаунт с отлёжкой, первый ролик 26.12 в 23:00 — решение владельца
    ["surv_08", 248, "Машина в метель"], ["surv_01", 234, "Дом на дереве"], ["surv_03", 238, "Снежный дом"], ["surv_07", 246, "Шалаш за час"], ["surv_09", 250, "Пещера в грозу"],
    ["surv_02", 236, "Землянка"], ["surv_04", 240, "Плот с домиком"], ["surv_05", 242, "Хижина на острове"], ["surv_06", 244, "Укрытие в пустыне"], ["surv_10", 252, "Дом на Луне"]] },
  { key: "shad", id: "6b3085bbbd4eb78dc459ecee", folder: "Тень в кубе", name: "ShadowCube", at: "20:00", from: "2026-12-29", guard: "shdcube", queue: [] },      // серии приходят из папки; графика в стиле Roblox, поэтому без переключателя баннера, как у Mogg City
];

// Замена аккаунта из бота: новые id и ник лежат в хранилище (сразу) и в swapped.js (на случай, если хранилище пропадёт).
// Читаем в начале каждого запроса: PLAN и PANEL_ACC общие на весь воркер.
const BASE = Object.fromEntries(PLAN.map((p) => [p.key, { id: p.id, rested: p.rested, guard: p.guard }])), accBase = new WeakMap();
export async function loadAccounts(env, acc) {
  let saved;
  try { saved = await store(env, "get", "auto:acc"); } catch { return; }      // хранилище не ответило: остаёмся при том, что прочитали раньше
  const over = { ...SWAPPED, ...saved };
  for (const p of PLAN) { const o = over[p.key], b = BASE[p.key]; Object.assign(p, b, o ? { id: o.id, rested: undefined, guard: b.guard && o.user } : {}); }
  for (const a of acc) {
    if (!accBase.has(a)) accBase.set(a, { user: a.user, tag: a.tag });
    const o = over[a.key]; Object.assign(a, accBase.get(a), o ? { user: o.user, tag: "#" + o.tag } : {});
  }
}

// Отлёжка (обязательное правило владельца, 27.12): двое суток, а для подключённых с 01.01.2027 четверо, после подключения аккаунта в Zernio публикаций нет никакой дорогой.
// Первые 8 знаков id в Zernio — время подключения. Аккаунта нет в PLAN или id непонятный — закрыт. Та же проверка перед самой отправкой: rest_until в scripts/tt_accounts.py.
const REST = 48 * 3600e3, REST_NEW = 96 * 3600e3, NEW_FROM = 1798750800e3;      // как в scripts/tt_accounts.py
export function restUntil(key) {
  const p = PLAN.find((x) => x.key === key);
  if (p?.rested) return 0;
  if (!/^[0-9a-f]{24}$/.test(p?.id || "")) return Infinity;
  const t = parseInt(p.id.slice(0, 8), 16) * 1000;
  return t + (t >= NEW_FROM ? REST_NEW : REST);
}
// «29.12 в 06:27» или "", если аккаунт уже можно публиковать
export function resting(key, now = Date.now()) {
  const t = restUntil(key);
  return now >= t ? "" : t === Infinity ? "времени, которое пока неизвестно: в PLAN нет его id из Zernio" : `${dayOf(t).split("-").reverse().slice(0, 2).join(".")} в ${clock(t)}`;
}
// Запас: на каждом канале должно оставаться не меньше STOCK невышедших роликов (требование владельца 27.12). Меньше — раз в день бот пишет.
const STOCK = 6, LOW_AT = "12:00";
const addKey = (key) => `auto:add:${key}`;
// Каналы с полной очередью: то, что записано в PLAN, и то, что пришло из папок на Диске
// Серию из PLAN заменили на Диске: берём новую карточку, место прежнее
const channelsNow = (env) => Promise.all(PLAN.map(async (p) => {
  const add = (p.folder && (await store(env, "get", addKey(p.key)))) || [];
  return { ...p, queue: [...p.queue.map((q) => add.find((x) => x[0] === q[0]) || q), ...add.filter((x) => !p.queue.some((q) => q[0] === x[0]))] };
}));
const serial = (x) => Number(/серия (\d+)/i.exec(x[2])?.[1] || 0);
// Новый ролик из папки канала (scripts/gdrive_sync.py → /gate, act: queue). Тот же файл заменили на Диске — меняем карточку, место в очереди прежнее.
export async function enqueue(env, key, id, mid, title) {
  const p = PLAN.find((x) => x.key === key && x.folder);
  if (!p || !/^[\w-]{3,40}$/.test(id || "") || !Number.isInteger(mid) || mid <= 0) return false;
  const list = (await store(env, "get", addKey(key))) || [], item = [id, mid, String(title || id).slice(0, 80)], i = list.findIndex((x) => x[0] === id);
  if (i >= 0) list[i] = item; else list.push(item);
  if (key === "main") list.sort((a, b) => serial(a) - serial(b));          // «Свидетель» идёт по номерам, в каком бы порядке файлы ни пришли
  await store(env, "put", addKey(key), list);
  return true;
}
// Сколько роликов ещё не вышло
async function stockOf(env, p) {
  const out = await Promise.all(p.queue.map((q) => store(env, "get", `auto:skip:${q[0]}`)));
  return out.filter((x) => !x).length;
}

const dayOf = (now) => new Date(now + MSK).toISOString().slice(0, 10);
const atMs = (day, hhmm) => Date.parse(`${day}T${hhmm}:00Z`) - MSK;
const clock = (ms) => new Date(ms + MSK).toISOString().slice(11, 16);
const LEAD = [5, 15, 30, 60, 120], TIMES = [1, 2, 3];                    // за сколько минут предупреждать и сколько раз
async function conf(env) {
  const { banner, ...c } = (await store(env, "get", "auto:cfg")) || {};     // banner — переключатель SHM_PROJECT до появления настроек по каналам
  const ban = Object.fromEntries(PLAN.filter((p) => "banner" in p).map((p) => [p.key, p.banner]));
  return { on: false, full: false, warn: true, lead: 15, times: 1, chk: true, ai: {}, ...c, ban: { ...ban, ...(banner === false ? { main: false } : {}), ...c.ban } };
}
// Выходит ли канал по расписанию: общий выключатель (cfg.on) и свой (cfg.off — каналы, которые выключили отдельно)
const live = (cfg, p) => cfg.on && !cfg.off?.[p.key];
const warns = (cfg) => cfg.warn && !cfg.full;
export const checksOn = async (env) => (await conf(env)).chk;             // проверять ли посты на тень (bot/shadow.js)
const mins = (n) => (n < 60 ? `${n} мин` : `${n / 60} ч`);
// Сколько предупреждений уже должно было уйти: они делят время до выхода поровну (15 минут, 3 раза → за 15, 10 и 5)
const dueWarns = (cfg, at, now) => Array.from({ length: cfg.times }, (_, i) => at - (cfg.lead * MIN * (cfg.times - i)) / cfg.times).filter((x) => now >= x).length;
// Автопубликацией управляют владелец и люди из AUTO_IDS (wrangler.toml); предупреждения приходят всем
export const people = (env) => [String(env.OWNER_ID || ""), ...String(env.AUTO_IDS || "").split(",").map((x) => x.trim())].filter(Boolean);
export const allowed = (chat, from, env) => chat?.type === "private" && people(env).includes(String(from?.id));
// Кому бот пишет сам: людям из AUTO_IDS (сейчас это рабочий аккаунт владельца, решение от 26.12), а если список пуст — OWNER_ID
export const notify = (env) => { const x = people(env).slice(1); return x.length ? x : people(env); };
const claimKey = (key, sid) => `auto:${key}:${sid}`;

// ---------- расписание ----------
const toMin = (s) => Number(s.slice(0, 2)) * 60 + Number(s.slice(3)), hm = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
// Расписание канала: at — первый выход, n роликов через gap часов; list — своё время для каждого ролика; set — когда меняли (прошедшие выходы не догоняем)
const sched = (p, cfg) => ({ at: p.at, n: 1, gap: 4, ...cfg.sch?.[p.key] });
const timesOf = (s) => s.list || Array.from({ length: s.n }, (_, i) => toMin(s.at) + i * s.gap * 60).filter((x) => x < 1440).map(hm);
const near = (a, b) => { const d = Math.abs(toMin(a) - toMin(b)); return Math.min(d, 1440 - d) < GAP; };
// Канал, с которым новое расписание ближе часа, или undefined
const clash = (key, times, cfg) => PLAN.find((q) => q.key !== key && timesOf(sched(q, cfg)).some((x) => times.some((y) => near(x, y))));
// Подобрать начало так, чтобы до других каналов был час: сдвигаем по 5 минут в сторону dir, потом в другую. null — не помещается
function fit(key, s, cfg, dir = 1) {
  for (const way of [dir, -dir]) for (let k = 0; k < 288; k++) {
    const m = toMin(s.at) + way * k * 5, t = { ...s, at: hm(Math.max(0, m)) };
    if (m < 0 || m + (s.n - 1) * s.gap * 60 > 1439) break;
    if (!clash(key, timesOf(t), cfg)) return t;
  }
  return null;
}
export const ones = async (env, key) => (await store(env, "get", `auto:one:${key}`)) || [];      // разовые таймеры, мс
const manual = async (env, key, day) => { const m = await store(env, "get", `auto:man:${key}`); return m?.d === day ? (m.c ?? 1) - (m.used || 0) : 0; };
// Последний занятый плановый выход: дальше берём только те, что позже
const lastOf = (cur, day) => cur?.last ?? (cur?.at && cur.d === day ? cur.at : 0);
export const freed = (cur) => ({ d: cur.d, st: "free", last: cur.prev ?? 0 });     // выход не состоялся и снова свободен
// Запуск ещё не ответил, вышел ли ролик: следующий выход канала подождёт
export const flying = (cur, now) => cur?.st === "gone" && cur.ack && !cur.done && !cur.seen && now < (cur.went || cur.at) + (HUNG + 10) * MIN;
// Ближайший выход канала: { t, one } или null. skip — сколько сегодняшних выходов уже заменили ручные публикации
function upcoming(p, cfg, cur, list, now, skip = 0) {
  const s = sched(p, cfg), day = dayOf(now), out = list.map((t) => ({ t, one: true }));
  if (live(cfg, p) && p.from) {
    const first = p.from > day ? atMs(p.from, "00:00") : now, last = lastOf(cur, day);
    const all = [0, 1, 2].flatMap((k) => timesOf(s).map((x) => atMs(dayOf(first + k * 86400e3), x))).filter((t) => t > last && t >= Math.max(s.set || 0, restUntil(p.key)));
    const k = Math.min(skip, all.filter((t) => dayOf(t) === day).length), rest = all.slice(k);
    const t = [...rest.filter((x) => x <= now && now < x + LATE * MIN).slice(-1), ...rest.filter((x) => x > now)][0];      // пропущенные догоняем только последний
    if (t) out.push({ t, over: all.slice(0, k) });
  }
  return out.sort((a, b) => a.t - b.t)[0] || null;
}
const pubs = async (env) => (await store(env, "get", "auto:pub")) || {};      // канал → когда последний раз публиковали
const mark = async (env, key, at) => store(env, "put", "auto:pub", { ...(await pubs(env)), [key]: at });
// ---------- остановка канала из-за тени ----------
// auto:hold:<канал> = { st: check — ролик вышел, ответа о тени ещё нет | dark — он в тени, канал стоит | swap — аккаунт меняют; since — когда вышел; asked, told — для какого выхода уже переспросили и предупредили }
// auto:ok:<канал> = { at } — человек велел выкладывать дальше: про ролики, вышедшие раньше, больше не останавливаем
export const holdKey = (key) => `auto:hold:${key}`, okKey = (key) => `auto:ok:${key}`;
export const guarded = (key) => Boolean(PLAN.find((p) => p.key === key)?.guard);
export const swapping = async (env, key) => (await store(env, "get", holdKey(key)).catch(() => null))?.st === "swap";
const tell = (env, text, reply_markup) => Promise.all(notify(env).map((chat_id) => caller(env)("sendMessage", { chat_id, text, ...(reply_markup ? { reply_markup } : {}) })));
const goOn = (p) => ({ inline_keyboard: [[{ text: `▶️ Продолжить ${p.name}`, callback_data: `au:go:${p.key}` }]] });
const decide = (p) => ({ inline_keyboard: [...goOn(p).inline_keyboard, [{ text: "🔴 Выключить канал", callback_data: `au:hoff:${p.key}` }], [{ text: "🔁 Заменить аккаунт", callback_data: `au:rp1:${p.key}` }]] });
// Ответ проверки (scripts/tt_shadow.py → /gate, act: shade). at — когда вышел проверенный ролик, секунды: про старые ролики не слушаем.
// Останавливаем и без записи hold: 30.12 при переезде бота хранилище обнулилось, ответы «тень» пропали, и 02.01 Mogg City опять вышел.
export async function shade(env, key, dark, at) {
  const p = PLAN.find((x) => x.key === key), t = at * 1000, h = p && (await store(env, "get", holdKey(key)));
  if (!p || h?.st === "swap" || (h && !(t >= h.since - 15 * MIN))) return;
  if (!dark) {
    if (h?.st === "check") await store(env, "del", holdKey(key));
    if (h?.st === "dark" && !h.clear) {
      await store(env, "put", holdKey(key), { ...h, clear: 1 });
      await tell(env, `💚 ${p.name}: тени на последнем ролике больше нет. Канал пока стоит, решай сам, выкладывать ли дальше.`, decide(p));
    }
  } else if (h?.st !== "dark") {
    if (!h && !(t > ((await store(env, "get", okKey(key)))?.at || 0))) return;
    await store(env, "put", holdKey(key), { ...(h || { since: t }), st: "dark" });
    await tell(env, `⛔️ ${p.name}: последний ролик в тени, публикации в этот канал остановил. Серии остались в очереди. Сам не продолжу, решай, что делать.`, decide(p));
  }
}
// Перед выходом ответа о тени всё ещё нет: переспрашиваем, через полчаса говорим
async function recheck(env, p, h, t, now) {
  const upd = { ...h };
  if (h.asked !== t) {
    upd.asked = t;
    await startJob(env, "tg_shadow", { auto: 1, who: p.guard, n: 2, since: Math.floor(h.since / 1000) - 900, chats: notify(env).join(",") });
  }
  if (now >= t + 30 * MIN && h.told !== t) {
    upd.told = t;
    await tell(env, `⚠️ ${p.name}: не могу проверить прошлый ролик на тень, поэтому следующую серию пока держу. Проверится, выложу сам.`, goOn(p));
  }
  if (upd.asked !== h.asked || upd.told !== h.told) await store(env, "put", holdKey(p.key), upd);
}
// Свободно ли время для разового таймера; иначе — рядом с чем
async function rival(env, cfg, t) {
  const at = await pubs(env);
  for (const q of PLAN) {
    const plan = live(cfg, q) && q.from ? [-1, 0, 1].map((k) => dayOf(t + k * 86400e3)).filter((d) => d >= q.from).flatMap((d) => timesOf(sched(q, cfg)).map((x) => atMs(d, x))) : [];
    const cur = await store(env, "get", `auto:day:${q.key}`);
    const hit = [...plan, ...(await ones(env, q.key)), cur?.st === "wait" ? cur.at : 0, at[q.key] || 0].find((x) => Math.abs(x - t) < GAP * MIN);
    if (hit) return { q, hit };
  }
  return null;
}

// Ручная публикация в этот аккаунт заменяет один сегодняшний выход по расписанию
export async function manualPost(env, key, now = Date.now()) {
  const m = await store(env, "get", `auto:man:${key}`), d = dayOf(now);
  await store(env, "put", `auto:man:${key}`, m?.d === d ? { ...m, c: (m.c ?? 1) + 1 } : { d, c: 1 });
  await mark(env, key, now);
}

// Следующая серия: { item, card }, { stuck: item }, { empty: true } или null, если узнать не вышло.
// strict — выбор для публикации: только свежие данные, а пропавшую карточку проверяем дважды, с перерывом в три минуты:
// когда карточку обновляют, её файл на секунду исчезает, и без этого серии вышли бы не по порядку.
async function pick(env, p, cards, strict = 0) {
  for (const item of p.queue) {
    const [id, mid] = item, gone = `auto:gone:${id}`;
    if (await store(env, "get", `auto:skip:${id}`)) continue;
    const card = await cards(mid);
    if (card === null || (strict && cards.old)) return null;
    if (card === undefined) {
      const g = strict && (await store(env, "get", gone));
      if (strict && !g) await store(env, "put", gone, { at: strict });
      if (strict && !(g && strict - g.at >= 3 * MIN)) return null;
      continue;
    }
    if (strict) await store(env, "del", gone);
    if (card.posted) { await store(env, "put", `auto:skip:${id}`, { at: Date.now() }); continue; }
    return (await store(env, "get", `auto:fired:${id}`)) ? { stuck: item } : { item, card };
  }
  return { empty: true };
}

// Пометка «создано ИИ» по каналам: выбор в настройках, а пока его нет — как у аккаунта на панели
const aiOf = (p, cfg, acc) => (cfg.ai?.[p.key] ?? acc.find((a) => a.key === p.key)?.ai === "1" ? "1" : "0");
// Состояние кнопок панели для этой серии: баннер, субтитры, аккаунт, ИИ, реклама
export function stateFor(p, card, cfg, acc) {
  const b = card.has_banner === true ? "2" : card.has_banner === false ? ("banner" in p && cfg.ban[p.key] ? "5" : "0") : "3";
  return b + (card.nosub_asset ? "1" : "2") + acc.findIndex((a) => a.key === p.key) + aiOf(p, cfg, acc) + (b === "0" ? "0" : "1");
}

// deps: cards(env) → функция «номер карточки → её данные | undefined (удалена) | null (узнать не вышло)» (cardReader в github.js), launch, words, acc
export async function autoTick(now, env, deps) {
  const cfg = await conf(env);
  const day = dayOf(now), tg = caller(env);
  const all = await channelsNow(env);
  let cards;
  await lowStock(env, all, now);
  for (const p of all) {
    const slot = `auto:day:${p.key}`, cur = await store(env, "get", slot), list = await ones(env, p.key);
    if (!live(cfg, p) && !list.length && !cur?.one) continue;              // выключена: работают только разовые таймеры
    const say = async (text, reply_markup) => {                            // хватит, если дошло хотя бы одному
      const got = await Promise.all(notify(env).map((chat_id) => tg("sendMessage", { chat_id, text, ...(reply_markup ? { reply_markup } : {}) })));
      return got.find((r) => r?.result);
    };
    const warn = (at, title, card, sid) => say(`⏰ В ${clock(at)} выложу в ${p.name}: «${title}», ${deps.words(stateFor(p, card, cfg, deps.acc))}.`,
      { inline_keyboard: [[{ text: "✖️ Не публиковать", callback_data: `au:no:${p.key}:${sid}` }]] });
    if (cur?.st === "gone" && cur.d === day) { await hung(env, p, cur, now, cfg, tg); if (flying(await store(env, "get", slot), now) || (await store(env, "get", slot))?.st === "wait") continue; }
    if (cur?.st === "ask" && cur.d === day) continue;
    const hold = await store(env, "get", holdKey(p.key));
    if (hold && cur?.st === "wait") {                                       // выход освобождаем, разовый таймер возвращаем в список
      if (cur.one) await store(env, "put", `auto:one:${p.key}`, [...list, cur.at].sort((a, b) => a - b));
      await store(env, "put", slot, freed(cur));
      continue;
    }
    if (hold && hold.st !== "check") continue;
    if (cur?.st === "wait" && (live(cfg, p) || cur.one)) {
      if (now < cur.at) {
        const k = warns(cfg) ? dueWarns(cfg, cur.at, now) : 0;
        if (k <= (cur.sent || 0)) continue;
        if ((await warn(cur.at, cur.title, cur.card || {}, cur.sid))?.result) await store(env, "put", slot, { ...cur, sent: k });
        continue;
      }
      const busy = Math.max(0, ...Object.values(await pubs(env))) + GAP * MIN;      // час после последней публикации на любом канале
      if (now < busy) {
        const move = dayOf(busy) === dayOf(cur.at);
        await store(env, "put", slot, move ? { ...cur, at: busy, sent: 99 } : { ...cur, st: "gone" });
        if (cur.one || warns(cfg) || !move) await say(move ? `🕐 ${p.name}: «${cur.title}» выйдет в ${clock(busy)}, чтобы между каналами был час.` : `⚠️ ${p.name}: «${cur.title}» сегодня не выйдет, час после другого канала не помещается до полуночи. Предложу её в следующий выход.`);
        continue;
      }
      await store(env, "put", slot, { ...cur, st: "gone", seen: 1 });      // сначала запись, потом публикация: лучше не выложить, чем выложить дважды
      if (now > cur.at + 60 * MIN) {
        await say(cur.err ? `❌ ${p.name}: «${cur.title}» не вышла, за час так и не запустилась (${cur.err}). Попробую её в следующий выход.` : `⚠️ ${p.name}: бот проспал ${clock(cur.at)}, этот выход пропускаю.`);
        continue;
      }
      if (!cur.one && (await manual(env, p.key, day)) > 0) { await useManual(env, p.key, 1); await say(`ℹ️ ${p.name}: ты уже выложил ролик сам, он заменил выход в ${clock(cur.at)}.`); continue; }
      cards ||= deps.cards(env);
      const fresh = await cards(cur.mid);
      if (fresh === undefined && !cur.miss) { await store(env, "put", slot, { ...cur, miss: 1 }); continue; }      // файл карточки могли обновлять: проверим через минуту
      if (fresh === undefined || fresh?.posted) { await say(`⚠️ ${p.name}: «${cur.title}» не выложил: ${fresh ? "она уже опубликована" : "карточку удалили"}.`); continue; }
      const card = fresh || cur.card || {};                                       // GitHub молчит: хватает того, что узнали заранее
      if ((await gate(env, claimKey(p.key, cur.sid || day), "go")) !== "go") continue;
      await store(env, "put", `auto:fired:${cur.id}`, { d: day });
      const r = await deps.launch(env, { mid: cur.mid, title: card.title || cur.title, st: stateFor(p, card, cfg, deps.acc), ack: cur.ack });
      if (r.ok) { await mark(env, p.key, now); await store(env, "put", slot, { ...cur, st: "gone", ack: r.ack, went: now }); continue; }
      await store(env, "del", `auto:fired:${cur.id}`);                      // точно не ушло: пробуем раз в минуту, пока не пройдёт час
      await store(env, "put", slot, { ...cur, ack: r.ack ?? cur.ack, err: r.status });
      continue;
    }
    for (const x of list.filter((x) => now >= x + LATE * MIN)) { await dropOne(env, p.key, x); await say(`⚠️ ${p.name}: разовый выход в ${clock(x)} пропущен.`); }
    if (resting(p.key, now)) continue;
    const plan = upcoming(p, cfg, cur, list.filter((x) => now < x + LATE * MIN), now, await manual(env, p.key, day));
    if (!plan || now < plan.t - Math.max(15, warns(cfg) ? cfg.lead : 0) * MIN) continue;
    if (hold) { await recheck(env, p, hold, plan.t, now); continue; }
    const { t, one } = plan, prev = plan.over?.length ? plan.over.at(-1) : lastOf(cur, day);
    const take = async (v) => { await store(env, "put", slot, v); if (plan.over?.length) await useManual(env, p.key, plan.over.length); };
    cards ||= deps.cards(env);
    let next = await pick(env, p, cards, now);
    if (next?.stuck && cfg.full) {                                          // спрашивать нельзя, выкладывать второй раз опасно: идём дальше
      const [id, , title] = next.stuck;
      await store(env, "put", `auto:skip:${id}`, { at: now });
      await say(`ℹ️ ${p.name}: «${title}» запускал, но она не отмечена как вышедшая. Повторять не стал, беру следующую. Если её нет в TikTok, выложи сам через 👍.`);
      next = await pick(env, p, cards, now);
    }
    if (!next) continue;                                                    // GitHub молчит: повтор через минуту
    if (next.empty) {
      if (await store(env, "once", `auto:empty:${p.key}:${p.queue.at(-1)?.[0]}`)) await say(`📭 ${p.name}: очередь автопубликации кончилась.`);
      if (one) await dropOne(env, p.key, t);
      await take({ d: day, st: "empty", last: one ? prev : t });
      continue;
    }
    if (next.stuck) {
      const [id, , title] = next.stuck;
      const m = await say(`⚠️ ${p.name}: «${title}» я уже запускал, но она не отмечена как вышедшая. Посмотри в TikTok. Пока не решишь, в этот аккаунт ничего не выкладываю.`,
        { inline_keyboard: [[{ text: "🔁 Её там нет, выложить", callback_data: `au:re:${p.key}:${id}` }], [{ text: "⏭ Она вышла, дальше", callback_data: `au:sk:${p.key}:${id}` }]] });
      if (m?.result) await take({ d: day, st: "ask", last: prev, prev });
      continue;
    }
    const [id, mid, title] = next.item, w = warns(cfg);
    const sid = `${dayOf(t)}-${clock(t).replace(":", "")}${one ? "t" : ""}`;
    const at = one ? Math.max(t, now) : w ? Math.max(t, now + Math.min(cfg.lead, 15) * MIN) : now > t ? now + 5 * MIN : t;      // включили поздно — всё равно есть время передумать
    if (w && !(await warn(at, title, next.card, sid))?.result) continue;
    const card = { title: next.card.title, has_banner: next.card.has_banner, nosub_asset: Boolean(next.card.nosub_asset) };
    if (one) await dropOne(env, p.key, t);
    await take({ d: dayOf(at), at, sid, one: one || undefined, last: one ? prev : t, prev, id, mid, title, card, st: "wait", sent: w ? dueWarns(cfg, at, now) : 0 });
  }
}

// Раз в день, в полдень: у каких каналов запас меньше STOCK
async function lowStock(env, all, now) {
  if (clock(now) < LOW_AT || (await store(env, "get", "auto:low"))?.d === dayOf(now)) return;
  await store(env, "put", "auto:low", { d: dayOf(now) });
  const low = [];
  for (const p of all) { const n = await stockOf(env, p); if (n < STOCK) low.push(`${p.name}: ${n}, нужно ещё ${STOCK - n}${p.folder ? ` (папка «${p.folder}»)` : ""}`); }
  if (low.length) await tell(env, `📦 Запас меньше ${STOCK} роликов:\n\n${low.join("\n")}\n\nРолик, который положишь в папку канала на Диске, сам встанет в очередь.`);
}

const dropOne = async (env, key, t) => { const x = (await ones(env, key)).filter((q) => q !== t); return x.length ? store(env, "put", `auto:one:${key}`, x) : store(env, "del", `auto:one:${key}`); };
const useManual = async (env, key, k) => { const m = await store(env, "get", `auto:man:${key}`); if (m) await store(env, "put", `auto:man:${key}`, { ...m, used: (m.used || 0) + k }); };

// Запуск ушёл, а до отправки ролика так и не дошёл (раннер завис, задание отменили). Занимаем место публикации первыми:
// опоздавший запуск увидит отмену и не выложит, поэтому повтор безопасен. Место уже занято — ролик ушёл или его отменил человек, не трогаем.
async function hung(env, p, cur, now, cfg, tg) {
  if (!(live(cfg, p) || cur.one) || !cur.ack || cur.seen || cur.done || now < (cur.went || cur.at) + HUNG * MIN) return;
  const slot = `auto:day:${p.key}`, chat_id = Number(env.TG_CHAT_ID), tries = cur.tries || 1;
  if ((await gate(env, `${chat_id}:${cur.ack}`, "peek")) || (await gate(env, `${chat_id}:${cur.ack}`, "cancel")) !== "cancel") return store(env, "put", slot, { ...cur, seen: 1 });
  const more = tries < TRIES && dayOf(now + MIN) === cur.d;
  await mark(env, p.key, 0);                                               // ролик не вышел: час от него не считаем
  await tg("editMessageText", { chat_id, message_id: cur.ack, text: `🔁 «${cur.title}»: запуск на GitHub завис, ролик не ушёл. ${more ? "Запускаю ещё раз сам." : "Попытки кончились, предложу её в следующий выход."}` });
  await store(env, "del", `auto:fired:${cur.id}`);
  await store(env, "put", slot, more ? { ...cur, st: "wait", at: now, ack: null, err: null, went: null, tries: tries + 1, sent: 99 } : { ...cur, seen: 1 });
}
// Ролик вышел: запоминаем сами, чтобы завтра не переспрашивать, если отметка в черновиках не сохранилась
export async function autoDone(env, ack, acc, now = Date.now()) {
  const h = await store(env, "get", holdKey(acc));
  if (h?.st === "dark") await store(env, "put", holdKey(acc), { st: "dark", since: now });      // выложили руками в остановленный канал: стоит дальше, пока человек не нажмёт «Продолжить»
  else if (guarded(acc) && h?.st !== "swap") await store(env, "put", holdKey(acc), { st: "check", since: now });
  if (PLAN.some((p) => p.key === acc)) await mark(env, acc, now);          // час до следующего канала считаем от настоящего выхода
  for (const p of PLAN) {
    const cur = await store(env, "get", `auto:day:${p.key}`);
    if (!ack || cur?.ack !== ack) continue;
    await store(env, "put", `auto:skip:${cur.id}`, { at: now });
    await store(env, "put", `auto:day:${p.key}`, { ...cur, done: 1 });
  }
}
// Публикация сорвалась до отправки ролика (scripts/voice_post.py → /gate, act: fail). Если её запускал таймер, ставим повтор.
// Ответ: «ЧЧ:ММ», когда повторим, или null
export async function autoFail(env, ack, now = Date.now()) {
  const day = dayOf(now);
  for (const p of PLAN) {
    const slot = `auto:day:${p.key}`, cur = await store(env, "get", slot);
    if (cur?.d !== day || cur.st !== "gone" || cur.ack !== ack || !ack) continue;
    await mark(env, p.key, 0);
    await store(env, "put", slot, { ...cur, seen: 1 });                    // ответ получен: повтора не будет — следующий выход не ждёт
    if (!(live(await conf(env), p) || cur.one) || (cur.tries || 1) >= TRIES || dayOf(now + AGAIN * MIN) !== day) return null;
    const at = now + AGAIN * MIN;
    await store(env, "del", `auto:fired:${cur.id}`);
    await store(env, "put", slot, { ...cur, st: "wait", at, ack: null, err: null, tries: (cur.tries || 1) + 1, sent: 99 });
    return clock(at);
  }
  return null;
}

const how = (cfg) => (cfg.full ? "Полная автоматизация: перед выходом ничего не спрашиваю и не пишу." : !cfg.warn ? "Предупреждения выключены."
  : `Предупрежу за ${mins(cfg.lead)}${cfg.times > 1 ? `, всего ${cfg.times} раза` : ""}, там же можно отменить.`);
function settings(cfg, acc) {
  const onoff = (v) => (v ? "ВКЛ" : "ВЫКЛ"), pick1 = (act, xs, cur, name) => xs.map((x) => ({ text: (x === cur ? "✅ " : "") + name(x), callback_data: `au:${act}:${x}` }));
  return {
    text: `⚙️ Настройки автопубликации\n\n${how(cfg)}\n\n` + (cfg.full ? "О сбоях всё равно напишу. Остановить ролик можно кнопкой «Отменить» в группе, пока он не ушёл."
      : cfg.warn ? "Первый ряд с галочкой: за сколько до выхода. Второй: сколько раз. Несколько предупреждений делят это время поровну." : "Ролики выходят по расписанию молча. Если серия не вышла, на другой день спрошу, что с ней делать.")
      + (cfg.chk ? "\n\n🩺 Каждый пост проверяю на тень через час и через четыре. Пишу, только если она есть." : "")
      + `\n\n🟢 Каждый канал включается отдельно. Разовые выходы и публикация кнопкой работают и на выключенном.${cfg.on ? "" : "\n🔴 Сейчас автопубликация выключена целиком: включи её в главном меню, иначе не выйдет ни один канал."}`,
    reply_markup: { inline_keyboard: [
      [{ text: `${cfg.full ? "🟢" : "⬜️"} Полная автоматизация: ${onoff(cfg.full)}`, callback_data: `au:full:${cfg.full ? 0 : 1}` }],
      ...(cfg.full ? [] : [[{ text: `${cfg.warn ? "🔔" : "🔕"} Предупреждения: ${onoff(cfg.warn)}`, callback_data: `au:warn:${cfg.warn ? 0 : 1}` }]]),
      ...(warns(cfg) ? [pick1("lead", LEAD, cfg.lead, mins), pick1("times", TIMES, cfg.times, (x) => (x === 1 ? "1 раз" : `${x} раза`))] : []),
      ...PLAN.map((p) => [p, !cfg.off?.[p.key]]).map(([p, on]) => [{ text: `${on ? "🟢" : "🔴"} Автопубликация, ${p.name}: ${onoff(on)}`, callback_data: `au:ch:${p.key}:${on ? 0 : 1}` }]),
      ...PLAN.filter((p) => "banner" in p).map((p) => [{ text: `${cfg.ban[p.key] ? "🟩" : "⬜️"} Баннер V2, ${p.name}: ${onoff(cfg.ban[p.key])}`, callback_data: `au:ban:${p.key}:${cfg.ban[p.key] ? 0 : 1}` }]),
      ...PLAN.map((p) => [p, aiOf(p, cfg, acc) === "1"]).map(([p, on]) => [{ text: `${on ? "🤖" : "⬜️"} Пометка ИИ, ${p.name}: ${onoff(on)}`, callback_data: `au:ai:${p.key}:${on ? 0 : 1}` }]),
      [{ text: `${cfg.chk ? "🩺" : "⬜️"} Проверка на тень: ${onoff(cfg.chk)}`, callback_data: `au:chk:${cfg.chk ? 0 : 1}` }],
      [{ text: "‹ Назад", callback_data: "au:back" }],
    ] },
  };
}

// old: true — GitHub не ответил и меню собрано по копиям; такое сообщение бот обновит сам (autoHeal)
export async function menu(env, deps, now = Date.now()) {
  const cfg = await conf(env), day = dayOf(now), cards = deps.cards(env), lines = [], stopped = [];
  const word = (t) => { const d = dayOf(t); return `${d === day ? "сегодня" : d === dayOf(now + 86400e3) ? "завтра" : d.split("-").reverse().slice(0, 2).join(".")} в ${clock(t)}`; };
  let old = false;
  for (const p of await channelsNow(env)) {
    let next = await pick(env, p, cards);
    if (!next || cards.old) old = true;
    if (!next) for (const q of p.queue) if (!next && !(await store(env, "get", `auto:skip:${q[0]}`))) next = { item: q };      // и копии нет: показываем по плану
    next ||= { empty: true };
    const cur = await store(env, "get", `auto:day:${p.key}`), list = await ones(env, p.key), wait = cur?.st === "wait" && (live(cfg, p) || cur.one) && now < cur.at + 60 * MIN;
    const plan = wait ? { t: cur.at, one: cur.one } : upcoming(p, cfg, cur, list, now, await manual(env, p.key, day));
    const fly = flying(cur, now), left = next.empty ? 0 : await stockOf(env, p), rest = resting(p.key, now);
    const few = left < STOCK ? ` ⚠️ нужно ${STOCK}` : "";
    const st = (await store(env, "get", holdKey(p.key)))?.st, dark = st === "dark";
    if (dark) stopped.push(p);
    lines.push(`${p.name}: ${timesOf(sched(p, cfg)).join(", ")} МСК\n` + (cfg.off?.[p.key] ? "🔴 автопубликация канала выключена\n" : "") + (st === "swap" ? `🔁 старый аккаунт отключаю, жду новый\nв очереди: ${left}${few}` : dark ? `⛔️ остановлен, последний ролик в тени\nв очереди: ${left}${few}` : fly ? `публикую сейчас: ${cur.title}` : next.empty ? `очередь пуста${few}` : next.stuck ? `ждёт решения: ${next.stuck[2]}`
      : plan ? `${plan.one ? "⏱ " : ""}${word(plan.t)}: ${next.item[2]}\nв очереди: ${left}${few}` : `следующая: ${next.item[2]}\nв очереди: ${left}${few}`)
      + (rest ? `\n🛌 отлёжка до ${rest}, раньше публиковать нельзя` : "") + list.filter((t) => t !== plan?.t).map((t) => `\n⏱ разово ${word(t)}`).join(""));
  }
  return {
    old,
    text: `🤖 Автопубликация: ${cfg.on ? "ВКЛ 🟢" : "ВЫКЛ 🔴"}\n\n${lines.join("\n\n")}\n\nМежду выходами на любых каналах не меньше часа. ${how(cfg)}\n\n`
      + (old ? `🔄 GitHub сейчас молчит, показываю последние данные. Обновлю сам, как ответит.` : `🔄 Проверено в ${clock(now)}`),
    reply_markup: { inline_keyboard: [
      [{ text: cfg.on ? "🔴 Выключить" : "🟢 Включить", callback_data: `au:on:${cfg.on ? 0 : 1}` }],
      ...stopped.flatMap((p) => goOn(p).inline_keyboard),
      [{ text: "🗓 Расписание", callback_data: "au:sc" }, { text: "⏱ Разовый выход", callback_data: "au:one" }],
      [{ text: "🔁 Заменить аккаунт", callback_data: "au:rp" }],
      [{ text: "⚙️ Настройки", callback_data: "au:set" }, { text: "🔄 Обновить", callback_data: "au:ref" }],
    ] },
  };
}
// ---------- экраны расписания ----------
const channels = (act) => PLAN.map((p) => [{ text: p.name, callback_data: `au:${act}:${p.key}` }]);
export const BACK = [{ text: "‹ Назад", callback_data: "au:back" }];
const schedMenu = (cfg) => ({
  text: `🗓 Расписание, МСК\n\n${PLAN.map((p) => `${p.name}: ${timesOf(sched(p, cfg)).join(", ")}`).join("\n")}\n\nВыбери канал. Если время окажется ближе часа к другому каналу, сдвину его сам.`,
  reply_markup: { inline_keyboard: [...channels("sch"), BACK] },
});
function schedOne(p, cfg, note = "") {
  const s = sched(p, cfg), tick = (on, t) => (on ? "✅ " : "") + t, b = (text, d) => ({ text, callback_data: `au:${d}` });
  return {
    text: `🗓 ${p.name}\n\nВыходы: ${timesOf(s).join(", ")} МСК${s.list ? "\nВремя задано вручную." : ""}${note ? `\n\n${note}` : ""}\n\nПервый ряд: роликов в день. Второй: промежуток между ними. Третий: сдвинуть первый выход.`,
    reply_markup: { inline_keyboard: [
      COUNTS.map((n) => b(tick(!s.list && s.n === n, `${n}`), `n:${p.key}:${n}`)),
      GAPS.map((g) => b(tick(!s.list && s.gap === g, `${g} ч`), `gap:${p.key}:${g}`)),
      [[-60, "−1 ч"], [-15, "−15 м"], [15, "+15 м"], [60, "+1 ч"]].map(([m, t]) => b(t, `mv:${p.key}:${m}`)),
      [b("⌨️ Ввести время", `tm:${p.key}`)], [b("‹ К каналам", "sc")],
    ] },
  };
}
const awaitKey = (chat) => `auto:await:${chat}`;
// Новое расписание канала: ждавший выход по старому освобождаем, прошедшие сегодня не догоняем
async function saveSched(env, p, cfg, s, now) {
  const next = { ...cfg, sch: { ...cfg.sch, [p.key]: { ...s, set: now } } }, slot = `auto:day:${p.key}`, cur = await store(env, "get", slot);
  await store(env, "put", "auto:cfg", next);
  if (cur?.st === "wait" && !cur.one && !cur.tries) await store(env, "put", slot, freed(cur));
  return next;
}
// «21:30», «завтра 18:00», «27.12 18:00» → мс или null
function when(text, now) {
  const m = text.trim().toLowerCase().match(/^(?:(сегодня|завтра|\d{1,2}\.\d{1,2})\s+(?:в\s+)?)?(\d{1,2})[:.](\d{2})$/);
  if (!m || m[2] > 23 || m[3] > 59) return null;
  const time = `${m[2].padStart(2, "0")}:${m[3]}`, day = dayOf(now);
  if (m[1]?.includes(".")) {
    const [d, mo] = m[1].split(".").map((x) => x.padStart(2, "0"));
    const t = [0, 1].map((y) => atMs(`${Number(day.slice(0, 4)) + y}-${mo}-${d}`, time)).find((x) => x > now);
    return t && dayOf(t).slice(5) === `${mo}-${d}` ? t : null;
  }
  const t = atMs(m[1] === "завтра" ? dayOf(now + 86400e3) : day, time);
  return t > now ? t : m[1] ? null : t + 86400e3;
}
// Поставить разовый таймер. Возвращает сообщение для чата
async function setOne(env, p, t, now) {
  if (await swapping(env, p.key)) return { text: `🔁 ${p.name}: сначала подключи новый аккаунт.`, reply_markup: { inline_keyboard: [BACK] } };
  if ((await store(env, "get", holdKey(p.key)))?.st === "dark") return { text: `⛔️ ${p.name} остановлен: последний ролик в тени. Сначала нажми «Продолжить».`, reply_markup: goOn(p) };
  const cfg = await conf(env), label = (x) => `${dayOf(x).split("-").reverse().slice(0, 2).join(".")} в ${clock(x)}`;
  if (t < now + 2 * MIN || t > now + 30 * 86400e3) return { text: "Это время уже прошло или дальше 30 дней. Напиши другое." };
  if (resting(p.key, t)) return { text: `🛌 ${p.name} на отлёжке до ${resting(p.key, t)}. Раньше ролик не выйдет, напиши время позже.`, reply_markup: { inline_keyboard: [BACK] } };
  const r = await rival(env, cfg, t);
  if (r) {
    let free = Math.ceil(t / (5 * MIN)) * 5 * MIN;
    for (let k = 0; k < 288 && (await rival(env, cfg, free)); k++) free += 5 * MIN;
    return { text: `⚠️ ${label(t)} не подходит: рядом ${r.q.name} в ${clock(r.hit)}, а между выходами нужен час.\n\nБлижайшее свободное: ${label(free)}.`,
      reply_markup: { inline_keyboard: [[{ text: `✅ Поставить на ${clock(free)}`, callback_data: `au:o2:${p.key}:${free / MIN}` }], BACK] } };
  }
  await store(env, "put", `auto:one:${p.key}`, [...(await ones(env, p.key)), t].sort((a, b) => a - b));
  const slot = `auto:day:${p.key}`, cur = await store(env, "get", slot);
  if (cur?.st === "wait" && !cur.one && !cur.tries && cur.at > t) await store(env, "put", slot, freed(cur));      // разовый раньше планового: сначала он
  return { text: `⏱ ${p.name}: поставил на ${label(t)} МСК. Выйдет следующая серия из очереди.${live(cfg, p) ? "" : "\n\nАвтопубликация выключена, но этот таймер всё равно сработает."}`,
    reply_markup: { inline_keyboard: [[{ text: "✖️ Убрать таймер", callback_data: `au:ox:${p.key}:${t / MIN}` }], [{ text: "🤖 К меню", callback_data: "au:back" }]] } };
}

const healKey = (chat, mid) => `heal:${chat}:${mid}`;
// Показать меню: новым сообщением или на месте прежнего. Собрано по копиям — запоминаем, где оно висит
async function showMenu(env, deps, now, chat_id, message_id) {
  const { old, ...body } = await menu(env, deps, now);
  const r = await caller(env)(message_id ? "editMessageText" : "sendMessage", { chat_id, ...(message_id ? { message_id } : {}), ...body });
  const mid = message_id || r?.result?.message_id;
  if (old && mid) await store(env, "put", healKey(chat_id, mid), { chat_id, mid, at: now });
  return old;
}
// Раз в минуту: GitHub ожил — обновить меню, которые показали по старым данным
export async function autoHeal(env, deps, now = Date.now()) {
  const list = Object.entries((await store(env, "list", "heal:")) || {});
  if (!list.length) return;
  const { old, ...body } = await menu(env, deps, now);
  for (const [key, v] of list) {
    if (old && now - v.at < 6 * 60 * MIN) continue;
    if (!old) await caller(env)("editMessageText", { chat_id: v.chat_id, message_id: v.mid, ...body });
    await store(env, "del", key);
  }
}

export async function autoChat(m, text, cmd, env, deps, now = Date.now()) {
  if (!allowed(m.chat, m.from, env)) return false;
  if (!isOwner(m.chat, m.from, env) && ["/start", "/help"].includes(cmd)) {
    await caller(env)("sendMessage", { chat_id: m.chat.id, text: `«${KEY.sh}»: проверка аккаунтов и роликов. «${KEY.uq}»: пришли ссылку на ролик. «${KEY.auto}»: расписание, выключатель и настройки. «${KEY.tt}»: таблица по каналам и роликам.`,
      reply_markup: FARM_KEYBOARD });
    return true;
  }
  if (text === KEY.tt) {
    const tg = caller(env), ack = (await tg("sendMessage", { chat_id: m.chat.id, text: "⏳ Собираю статистику, 1–2 минуты…" }))?.result?.message_id ?? null;
    const gh = await deps.stats(env, m.chat.id, ack).catch(() => ({ ok: false, status: "сеть" }));
    if (!gh.ok) await tg("sendMessage", { chat_id: m.chat.id, text: `❌ GitHub отказал в запуске (${gh.status}).` });
    return true;
  }
  const ask = text && (await store(env, "get", awaitKey(m.chat.id))), p = ask && PLAN.find((x) => x.key === ask.key);
  if (ask && (now - ask.at > 10 * MIN || text.startsWith("/") || Object.values(KEY).includes(text) || !p)) await store(env, "del", awaitKey(m.chat.id));
  else if (ask) {
    const say = (body) => caller(env)("sendMessage", { chat_id: m.chat.id, ...body });
    if (ask.what === "one") {
      const t = when(text, now);
      if (!t) return say({ text: "Не понял время. Напиши, например: 21:30, завтра 18:00 или 27.12 18:00." }), true;
      await store(env, "del", awaitKey(m.chat.id));
      await say(await setOne(env, p, t, now));
      return true;
    }
    const got = [...new Set(text.split(/[\s,;]+/).filter(Boolean).map((x) => x.match(/^(\d{1,2})[:.](\d{2})$/)).map((x) => (x && x[1] < 24 && x[2] < 60 ? `${x[1].padStart(2, "0")}:${x[2]}` : null)))].sort();
    if (!got.length || got.includes(null) || got.length > 6) return say({ text: "Не понял время. Напиши первый выход, например 10:00, или каждый выход через пробел: 10:00 15:30 21:00. До шести." }), true;
    const cfg = await conf(env), s = sched(p, cfg);
    const near2 = got.some((x, i) => got.some((y, k) => k > i && near(x, y))), foe = got.length > 1 && clash(p.key, got, cfg);
    if (near2 || foe) return say({ text: near2 ? "Между выходами нужен хотя бы час. Напиши другое время." : `Ближе часа к ${foe.name}: там ${timesOf(sched(foe, cfg)).join(", ")}. Напиши другое время.` }), true;
    let next = got.length > 1 ? { ...s, at: got[0], list: got } : { ...s, at: got[0], list: undefined }, note = "";
    if (got.length === 1) {
      while (next.n > 1 && toMin(next.at) + (next.n - 1) * next.gap * 60 > 1439) { next.n--; note = `До полуночи влезает роликов: ${next.n}.`; }
      const ok = fit(p.key, next, cfg);
      if (!ok) return say({ text: "Так не помещается: между каналами нужен час. Уменьши число роликов или выбери другое время." }), true;
      if (ok.at !== next.at) note += ` Сдвинул начало на ${ok.at}, чтобы между каналами был час.`;
      next = ok;
    }
    await store(env, "del", awaitKey(m.chat.id));
    await say(schedOne(p, await saveSched(env, p, cfg, next, now), note.trim()));
    return true;
  }
  if (text !== KEY.auto && cmd !== "/auto") return false;
  await showMenu(env, deps, now, m.chat.id);
  return true;
}

export async function autoButton(cq, env, deps, now = Date.now()) {
  const tg = caller(env), pm = cq.message, [, act, a, b] = String(cq.data).split(":");
  const toast = (text, show_alert = false) => tg("answerCallbackQuery", { callback_query_id: cq.id, ...(text ? { text, show_alert } : {}) });
  if (!allowed(pm?.chat, cq.from, env)) return toast();
  const edit = (body) => tg("editMessageText", { chat_id: pm.chat.id, message_id: pm.message_id, ...body });
  const show = () => showMenu(env, deps, now, pm.chat.id, pm.message_id);
  await store(env, "del", healKey(pm.chat.id, pm.message_id));              // сообщение сейчас сменится: старую пометку «обновить» убираем
  if (act === "set") { await toast(); return edit(settings(await conf(env), deps.acc)); }
  if (act === "back") { await toast(); return show(); }
  if (act === "ref") return toast((await show()) ? "GitHub пока молчит. Обновлю сам, как ответит." : "Обновил");
  if (["on", "full", "warn", "lead", "times", "ban", "chk", "ai", "ch"].includes(act)) {
    const cfg = await conf(env), n = Number(a);
    if (act === "ban" ? !(a in cfg.ban) : act === "ai" || act === "ch" ? !PLAN.some((p) => p.key === a) || !["0", "1"].includes(b) : act === "lead" ? !LEAD.includes(n) : act === "times" ? !TIMES.includes(n) : !["0", "1"].includes(a)) return toast("Это старое меню, открой заново.");
    const next = { ...cfg, ...(act === "ch" ? { off: { ...cfg.off, [a]: b === "0" } } : act === "ai" ? { ai: { ...cfg.ai, [a]: b === "1" } } : act === "ban" ? { ban: { ...cfg.ban, [a]: b === "1" } } : { [act]: act === "lead" || act === "times" ? n : a === "1" }) };
    await store(env, "put", "auto:cfg", next);
    if (act === "on" || act === "ch") for (const p of PLAN.filter((x) => !live(next, x))) { const c = await store(env, "get", `auto:day:${p.key}`); if (c?.st === "wait" && !c.one) await store(env, "put", `auto:day:${p.key}`, freed(c)); }
    await toast(act === "on" || act === "ch" ? ((act === "on" ? next.on : b === "1") ? "Включил" : "Выключил") : "Сохранил");
    return act === "on" ? show() : edit(settings(next, deps.acc));
  }
  await store(env, "del", awaitKey(pm.chat.id));
  if (act === "sc") { await toast(); return edit(schedMenu(await conf(env))); }
  if (act === "one") { await toast(); return edit({ text: "⏱ Разовый выход\n\nСледующая серия из очереди выйдет в то время, которое назовёшь. На расписание это не влияет.\n\nВыбери канал.", reply_markup: { inline_keyboard: [...channels("o1"), BACK] } }); }
  if (act === "rp") { await toast(); return edit({ text: "🔁 Заменить аккаунт\n\nСтарый аккаунт удалю из Zernio, новый встанет на его место с той же очередью и расписанием. Сначала покажу, что будет, и спрошу.\n\nВыбери канал.", reply_markup: { inline_keyboard: [...PLAN.map((p) => [{ text: `${p.name}: @${deps.acc.find((x) => x.key === p.key)?.user}`, callback_data: `au:rp1:${p.key}` }]), BACK] } }); }
  const p = PLAN.find((x) => x.key === a);
  if (!p) return toast();
  if (/^rp[1-4]$/.test(act)) return swapButton(env, deps, p, act, b, now, { toast, edit, pm });
  if (act === "hoff") {
    const cfg = await conf(env);
    await store(env, "put", "auto:cfg", { ...cfg, off: { ...cfg.off, [a]: true } });
    await toast("Выключил");
    return edit({ text: `🔴 ${p.name}: автопубликация выключена. Включить обратно можно в настройках автопубликации.`, reply_markup: { inline_keyboard: [[{ text: "🤖 К меню", callback_data: "au:back" }]] } });
  }
  if (act === "go") {
    if (await swapping(env, a)) return toast("Сначала подключи новый аккаунт.", true);
    await store(env, "del", holdKey(a));
    await store(env, "put", okKey(a), { at: now });
    await toast("Продолжаю");
    return show();
  }
  if (act === "sch") { await toast(); return edit(schedOne(p, await conf(env))); }
  if (act === "tm" || act === "o1") {
    await store(env, "put", awaitKey(pm.chat.id), { at: now, what: act === "tm" ? "tm" : "one", key: a });
    await toast();
    return edit({ text: act === "tm" ? `⌨️ ${p.name}\n\nНапиши время первого выхода, например 10:00. Или время каждого ролика через пробел: 10:00 15:30 21:00.`
      : `⏱ ${p.name}\n\nНапиши время по Москве: 21:30, завтра 18:00 или 27.12 18:00.`, reply_markup: { inline_keyboard: [[{ text: "‹ Назад", callback_data: act === "tm" ? `au:sch:${a}` : "au:one" }]] } });
  }
  if (act === "o2" || act === "ox") {
    const t = Number(b) * MIN;
    if (!Number.isInteger(t) || !t) return toast();
    if (act === "o2") { await toast(); return edit(await setOne(env, p, t, now)); }
    const cur = await store(env, "get", `auto:day:${a}`), live = cur?.one && cur.st === "wait" && cur.at >= t && cur.sid === `${dayOf(t)}-${clock(t).replace(":", "")}t`;
    if (!live && !(await ones(env, a)).includes(t)) return toast("Этот таймер уже сработал или убран.");
    await dropOne(env, a, t);
    if (live) await store(env, "put", `auto:day:${a}`, freed(cur));
    await toast("Убрал");
    return edit({ text: `✖️ ${p.name}: таймер на ${clock(t)} убран.` });
  }
  if (["n", "gap", "mv"].includes(act)) {
    const cfg = await conf(env), v = Number(b), s = { ...sched(p, cfg), list: undefined };
    if (act === "n" ? !COUNTS.includes(v) : act === "gap" ? !GAPS.includes(v) : ![-60, -15, 15, 60].includes(v)) return toast();
    if (act === "mv") { const m = toMin(s.at) + v; if (m < 0 || m > 1439) return toast("Дальше начинаются другие сутки."); s.at = hm(m); } else s[act] = v;
    let note = "";
    const room = () => toMin(s.at) + (s.n - 1) * s.gap * 60 <= 1439;
    if (act === "mv" && !room()) return toast("Последний ролик тогда уйдёт за полночь.", true);
    if (act === "n" && !room()) return toast(`С ${s.at} и промежутком ${s.gap} ч столько до полуночи не влезает. Начни раньше или уменьши промежуток.`, true);
    while (!room()) { s.n--; note = `До полуночи влезает роликов: ${s.n}.`; }
    const ok = fit(a, s, cfg, v < 0 ? -1 : 1);
    if (!ok) return toast("Так не помещается: между каналами нужен час. Уменьши число роликов или поменяй промежуток.", true);
    if (ok.at !== s.at) note += ` Начало теперь ${ok.at}: между каналами нужен час.`;
    await toast("Сохранил");
    return edit(schedOne(p, await saveSched(env, p, cfg, ok, now), note.trim()));
  }
  if (act === "no") {
    const slot = `auto:day:${a}`, cur = await store(env, "get", slot);
    if (!b || (cur?.sid || cur?.d) !== b) return toast("Это старое сообщение.");
    if ((await gate(env, claimKey(a, b), "cancel")) !== "cancel") return toast("Поздно, публикация уже запущена. Ещё можно успеть кнопкой «Отменить» в группе, под «Публикую…».", true);
    await store(env, "put", slot, { ...cur, st: "off" });
    await toast("Отменил");
    return edit({ text: `✖️ ${p.name}: «${cur.title}» в этот раз не выйдет. Предложу её в следующий выход.` });
  }
  const item = (await channelsNow(env)).find((x) => x.key === a).queue.find((q) => q[0] === b);
  if (!item || !["re", "sk"].includes(act)) return toast();
  if ((await store(env, "get", `auto:day:${a}`))?.st !== "ask") return toast("По этой серии уже решили.");
  if (act === "re") await store(env, "del", `auto:fired:${b}`);
  else await store(env, "put", `auto:skip:${b}`, { at: now });
  await store(env, "put", `auto:day:${a}`, freed(await store(env, "get", `auto:day:${a}`)));
  await toast("Принял");
  return edit({ text: act === "re" ? `🔁 ${p.name}: «${item[2]}» выложу ещё раз, в ближайший выход.` : `⏭ ${p.name}: «${item[2]}» пропускаю, дальше следующая.` });
}
