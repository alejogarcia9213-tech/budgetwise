// X views from Pinfolio. Each post's views count on the day the post went out: Pinfolio has no views per calendar day.
const HANDLE = "AlejandroGeToro", TOOL = "search_creator_library", EVERY = 60, PAGE = 25, PAGES = 6, KEEP = 30;
const M = Modifier, { Normal, SemiBold, Bold } = FontWeight, middle = Alignment.CenterVertically;
const same = c => ColorProvider(c, c);
const K = { ground: same("#000000"), ink: same("#FFFFFF"), soft: same("#A3ABA6"), box: same("#0F1311"), line: same("#2A322D"), accent: same("#22C55E"), onAccent: same("#04210F"), bar: same("#1F7A3D"), track: same("#28332C") };

// DATES, from the tested set.
const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const sayDay = (day, locale, options = { weekday: "short", month: "short", day: "numeric" }) => formatOf(locale, { ...options, timeZone: "UTC" }).format(new Date(day * DAY));
const daysFrom = (first, n) => Array.from({ length: n }, (_, i) => first + i);
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });
const count = (n, one, many = one + "s") => n + " " + (+n === 1 ? one : many);

// DATA
const seen = r => { if (!r.text) return r.data; try { return JSON.parse(r.text); } catch { return r.data; } };
const read = async (ctx, offset, limit) => {
  const since = new Date((dayOf(ctx.now, ctx.timeZone) - KEEP) * DAY).toISOString().slice(0, 10);
  const r = await connector.call(TOOL, { platform: "x", sort: "recent", since, limit, offset });
  if (!r.text && r.data == null) return null;   // the phone's own check
  const d = seen(r);
  if (!d || !Array.isArray(d.posts)) throw new Error("The posts came in another shape");
  return { posts: d.posts, total: Number(d.total) || d.posts.length };
};
// days: { day: [views, posts still without a count, posts] }. from: the first day that is whole, null when all is read.
const keep = (ctx, posts, whole) => {
  const s = ctx.state, days = {}, latest = [];
  let oldest = Infinity;
  for (const p of posts) {
    const day = dayOf(p?.publishedAt, ctx.timeZone);
    if (isNaN(day)) continue;
    const views = p.metrics?.impressions, known = typeof views === "number", d = days[day] ??= [0, 0, 0];
    d[0] += known ? views : 0; d[1] += known ? 0 : 1; d[2]++;
    oldest = Math.min(oldest, day);
    if (latest.length < 8) latest.push({ id: String(p.postId ?? "").replace(/\D/g, ""), title: String(p.text ?? "").trim().split("\n")[0].slice(0, 120) || "Post", views: known ? views : null, day });
  }
  s.days = days; s.latest = latest; s.from = whole || oldest === Infinity ? null : oldest + 1; s.at = Date.now();
};

// VALUES
const short = (n, locale) => n < 1000 ? String(n) : new Intl.NumberFormat(locale, { notation: "compact", maximumSignificantDigits: 3 }).format(n);
const range = (ctx, first, last) => {
  let views = 0, wait = 0, posts = 0;
  for (const day of daysFrom(first, last - first + 1)) { const d = ctx.state.days[day]; if (d) { views += d[0]; wait += d[1]; posts += d[2]; } }
  const some = wait > 0 || ctx.state.from != null && first < ctx.state.from;
  return { views, wait, posts, text: !ctx.state.at ? "–" : short(views, ctx.locale) + (some ? "+" : "") };
};
const totals = ctx => { const t = dayOf(ctx.now, ctx.timeZone), monday = t - (partsOf(t).weekday + 6) % 7;
  return [["Yesterday", range(ctx, t - 1, t - 1)], ["Week", range(ctx, monday, t)], ["7d", range(ctx, t - 6, t)], ["30d", range(ctx, t - 29, t)]]; };
const todayOf = ctx => { const t = dayOf(ctx.now, ctx.timeZone); return range(ctx, t, t); };
const heroText = ctx => ctx.state.at ? (t => t.posts && t.wait === t.posts ? "Pending" : t.text)(todayOf(ctx)) : ctx.loadError ? "No views" : ctx.state.byTap ? "Not loaded" : "Loading";
const stamp = (ctx, full) => { const s = ctx.state, time = { hour: "numeric", minute: "2-digit", hour12: ctx.units?.hours === 12, timeZone: ctx.timeZone };
  return !s.at ? "Not updated yet" : (full ? "Updated " : "") + formatOf(ctx.locale, full === "long" ? { day: "numeric", month: "short", year: "numeric", ...time } : full && dayOf(s.at, ctx.timeZone) !== dayOf(ctx.now, ctx.timeZone) ? { day: "numeric", month: "short" } : time).format(new Date(s.at)); };

// PARTS
const say = (text, size, weight, color, m = M, more) => Text(String(text), m, { fontSize: size, fontWeight: weight, color, letterSpacing: 0, maxLines: 1, overflow: TextOverflow.Ellipsis, ...more });
const heroSize = (value, room, most) => [48, 34, 28].find(s => s <= most && [...value].reduce((w, c) => w + (/[a-z .,:]/.test(c) ? 0.55 : 0.62), 0) * s <= room * 0.92) ?? 20;
const again = ctx => {
  const armed = ctx.state.armed && ctx.state.armed.until > ctx.now;
  if (ctx.state.byTap || armed) return Button(M.height(32), { onClick: action("refresh"), shape: CircleShape, colors: ButtonDefaults.buttonColors({ containerColor: K.accent, contentColor: K.onAccent }), contentPadding: PaddingValues({ horizontal: 10 }) }, say(armed ? "Tap again" : "Load", 13, SemiBold, K.onAccent));
  return IconButton(M.size(20).requiredSize(32), { onClick: action("refresh") }, Icon("arrowClockwise", M.size(20), { tint: K.soft, contentDescription: "Refresh" }));
};
const bars = (ctx, m, labels) => {
  const t = dayOf(ctx.now, ctx.timeZone), week = daysFrom(t - 6, 7), views = week.map(d => ctx.state.days[d]?.[0] ?? 0), top = Math.max(1, ...views);
  const says = "Views by post day: " + week.map((d, i) => sayDay(d, ctx.locale, { weekday: "short" }) + " " + (ctx.state.days[d]?.[1] ? "pending" : views[i])).join(", ");
  return Column(m.semantics({ contentDescription: says }), { verticalArrangement: Arrangement.spacedBy(4) },
    Row(M.fillMaxWidth().weight(1), { horizontalArrangement: Arrangement.spacedBy(6), verticalAlignment: Alignment.Bottom },
      views.map((v, i) => Box(M.weight(1).heightIn({ min: 6 }).fillMaxHeight(Math.max(0.01, v / top)).background(i === 6 ? K.accent : v ? K.bar : K.track, RoundedCornerShape(4))))),
    labels ? Row(M.fillMaxWidth(), { horizontalArrangement: Arrangement.spacedBy(6) }, week.map((d, i) => say(sayDay(d, ctx.locale, { weekday: "narrow" }), 13, i === 6 ? SemiBold : Normal, i === 6 ? K.ink : K.soft, M.weight(1), { textAlign: TextAlign.Center }))) : null);
};
const tile = ([name, r]) => Column(M.weight(1).fillMaxHeight().background(K.box, RoundedCornerShape(16)).border(1, K.line, RoundedCornerShape(16)).padding({ horizontal: 8 }), { verticalArrangement: Arrangement.spacedBy(4, middle) },
  say(name, 13, Normal, K.soft), say(r.text, 15, Bold, K.ink));
const tiles = (ctx, m) => { const t = totals(ctx), pair = (a, b) => Row(M.fillMaxWidth().weight(1), { horizontalArrangement: Arrangement.spacedBy(8) }, tile(a), tile(b));
  return Column(m, { verticalArrangement: Arrangement.spacedBy(8) }, pair(t[0], t[1]), pair(t[2], t[3])); };
const rows = (ctx, m) => Column(m, { verticalArrangement: Arrangement.SpaceBetween }, totals(ctx).map(([name, r]) => Row(M.fillMaxWidth(), { verticalAlignment: middle }, say(name, 13, Normal, K.soft, M.weight(1)), say(r.text, 13, Bold, K.ink))));
const latest = (ctx, room) => { const list = ctx.state.latest, k = Math.min(list.length, Math.max(1, Math.floor(room / (48 * Math.min(ctx.fontScale, 1.25)))));
  return LazyColumn(M.fillMaxWidth().weight(1), itemsIndexed(list, { key: (i, p) => p.id || i }, (i, p) => Row(M.fillMaxWidth().fillParentMaxHeight(1 / k).clickable(p.id ? openUrl("https://x.com/" + HANDLE + "/status/" + p.id) : null), { verticalAlignment: middle, horizontalArrangement: Arrangement.spacedBy(12) },
    say(p.title, 13, Normal, K.ink, M.weight(1), { maxLines: 2, lineHeight: 17 }), say(p.views == null ? "Pending" : short(p.views, ctx.locale), 13, Bold, p.views == null ? K.soft : K.accent)))); };

widget = {
  initialState: { days: {}, latest: [], from: null, at: 0, byTap: false, twoTaps: false, armed: null },
  refreshMinutes: EVERY,
  async load(ctx) {
    if (ctx.state.byTap) return;
    const start = Date.now(), posts = [];
    let total = 1, page = 0;
    try {
      for (; page < PAGES && posts.length < total && Date.now() - start < 9000; page++) {
        const r = await read(ctx, page * PAGE, PAGE);
        if (!r) return;
        total = r.total;
        if (!r.posts.length) break;
        posts.push(...r.posts);
      }
    } catch (e) { if (!String(e.message).includes("changes things")) throw e; ctx.state.byTap = true; return; }
    keep(ctx, posts, posts.length >= total);
  },
  timeline(ctx) { const a = ctx.state.armed; return [...(a && a.until > ctx.now ? [{ at: a.until, state: { armed: null } }] : []), ...midnights(ctx.now)].sort((x, y) => x.at - y.at); },
  actions: {
    async refresh(ctx) {
      const s = ctx.state;
      if (!s.byTap) return widget.load(ctx);
      try {
        const r = await read(ctx, 0, 50);
        if (!r) return;
        keep(ctx, r.posts, r.posts.length >= r.total);
        if (s.twoTaps === TOOL && !s.armed) s.byTap = s.twoTaps = false;
        s.armed = null;
      } catch (e) { if (e.confirm) { s.twoTaps = TOOL; s.armed = { id: TOOL, until: ctx.now + 20000 }; } else if (!e.declined) throw e; }
    },
  },
  lockScreen: {
    circular: ctx => Box(M.fillMaxSize().padding(10).semantics({ contentDescription: "X views today, " + heroText(ctx) }), { contentAlignment: Alignment.Center },
      Column({ horizontalAlignment: Alignment.CenterHorizontally }, Icon("eye", M.size(16)), Text(todayOf(ctx).text, { autoSize: TextAutoSize.StepBased({ minFontSize: 11, maxFontSize: 16 }), fontWeight: 700, maxLines: 1 }))),
    rectangular: ctx => Column(M.fillMaxSize().padding({ horizontal: 18, vertical: 8 }), { verticalArrangement: Arrangement.Center }, Text("X views today", { fontSize: 12, maxLines: 1 }), Text(heroText(ctx), { fontSize: 18, fontWeight: 700, maxLines: 1 })),
  },
  render(ctx) {
    const W = ctx.width, H = ctx.height, E = W < 150 || H < 130 ? 16 : 20, inW = W - 2 * E, small = ctx.size === "small", side = W >= 250, flat = side && H < 160;
    const today = todayOf(ctx), value = heroText(ctx);
    const hero = (room, most = 34) => say(value, heroSize(value, room, most), Bold, K.accent);
    const meta = !ctx.state.at ? "From Pinfolio" : today.wait ? count(today.posts, "post") + ", counted after a day" : count(today.posts, "post") + " today";
    const root = child => MaterialTheme({ colorScheme: { primary: K.accent, onPrimary: K.onAccent } }, Surface({ color: K.ground, contentColor: K.ink }, child));
    if (flat) return root(Row(M.fillMaxSize().padding({ horizontal: E, vertical: 12 }), { horizontalArrangement: Arrangement.spacedBy(12), verticalAlignment: middle },
      Column(M.weight(1), say("X views today", 13, Normal, K.soft), hero((inW - 56) / 2, 28), say(stamp(ctx, inW > 330), 13, Normal, K.soft)), bars(ctx, M.weight(1).fillMaxHeight(), false), again(ctx)));
    const tap = !side && (ctx.state.byTap || !!ctx.state.armed), footer = H >= 190, gap = Arrangement.spacedBy(8);
    const head = Row(M.fillMaxWidth().heightIn({ min: 24 }), { verticalAlignment: middle, horizontalArrangement: gap }, say(inW < 108 ? "X today" : "X views today", inW < 130 ? 13 : 15, Normal, K.soft, M.weight(1)), !footer && side && ctx.state.at ? say(stamp(ctx), 13, Normal, K.soft) : null, tap ? null : again(ctx));
    const foot = tap ? again(ctx) : say(stamp(ctx, inW >= 210 * ctx.fontScale ? "long" : inW >= 110 * ctx.fontScale), 13, Normal, K.soft);
    const page = (...kids) => root(Column(M.fillMaxSize().padding(E), { verticalArrangement: gap }, head, ...kids));
    if (!side) return page(hero(inW), small ? null : say(meta, 13, Normal, K.soft, M, { maxLines: 2 }), bars(ctx, M.fillMaxWidth().weight(1), !small && H >= 330 && inW >= 126 * ctx.fontScale), small ? null : rows(ctx, M.fillMaxWidth().height(96 * ctx.fontScale)), small && !footer && !tap ? null : foot);
    const boxes = inW >= 300 && H >= 190, more = H >= 480 && ctx.state.latest.length > 0;
    const main = Row(M.fillMaxWidth().weight(1), { horizontalArrangement: Arrangement.spacedBy(12) },
      Column(M.weight(1).fillMaxHeight(), { verticalArrangement: Arrangement.spacedBy(6) }, hero((inW - 12) * (boxes ? 0.416 : 0.5), H >= 280 ? 48 : 34), H >= 260 ? say(meta, 13, Normal, K.soft, M, { maxLines: 2 }) : null, bars(ctx, M.fillMaxWidth().weight(1), H >= 280 && (inW - 12) * (boxes ? 0.416 : 0.5) >= 126 * ctx.fontScale)),
      boxes ? tiles(ctx, M.weight(1.4).fillMaxHeight()) : rows(ctx, M.weight(1).fillMaxHeight()));
    return page(main, more ? say("Latest posts", 15, SemiBold, K.ink) : null, more ? latest(ctx, (H - 2 * E - 110) / 2) : null, footer ? foot : null);
  },
};
