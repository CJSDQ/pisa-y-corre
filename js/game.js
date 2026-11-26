(function () {
  const $ = (id) => document.getElementById(id);
  const PLAYS = window.PLAYS || [];
  const META = window.PLAYS_META || {};
  const CLOCKS = [3, 5, 8, 0];
  const FINISH_SPEED = 1.15;
  const HOLD_SECONDS = 2.2;
  const RECENT = 40;

  const st = {
    phase: "brief", play: null, race: null, call: null, streak: 0,
    t0: 0, tCatch: 0, deadline: 0, umpShown: false, recent: [], video: null,
  };

  const pct = (p) => Math.round(p * 100) + "%";
  const fmt = (v, d = 1) => (v == null ? "n/d" : Number(v).toFixed(d));
  const isHome = (p) => [p.runner.country, p.fielder.country].includes(META.home_country);

  function tier(v, ref, keys) {
    const span = (ref.max - ref.min) / 4 || 1;
    const z = (v - ref.avg) / span;
    if (z > 1.1) return keys[0];
    if (z > 0.4) return keys[1];
    if (z > -0.4) return keys[2];
    if (z > -1.1) return keys[3];
    return keys[4];
  }

  function meter(v, ref) {
    const f = Math.min(1, Math.max(0.03, (v - ref.min) / (ref.max - ref.min)));
    return `<span class="meter"><i style="width:${(f * 100).toFixed(0)}%"></i></span>`;
  }

  function flag(country) {
    return country === META.home_country ? `<span class="flag">${say("homeFlag")}</span>` : "";
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }

  function statHTML(name, country, role, val, unit, meterHTML, line) {
    return `<span class="who">${esc(name)}${flag(country)}</span><span class="role">${esc(role)}</span>` +
      `<span class="val">${val}<small>${unit}</small></span>${meterHTML}<span class="line">${esc(line)}</span>`;
  }

  function pool() {
    if (Store.mode() === "home") {
      const h = PLAYS.filter(isHome);
      if (h.length) return h;
    }
    return PLAYS;
  }

  function pickPlay() {
    const list = pool();
    const want = Math.random() < 0.5 ? "safe" : "out";
    let cands = list.filter((p) => p.result === want && !st.recent.includes(p.id));
    if (!cands.length) cands = list.filter((p) => !st.recent.includes(p.id));
    if (!cands.length) cands = list;
    const p = cands[Math.floor(Math.random() * cands.length)];
    st.recent.push(p.id);
    if (st.recent.length > Math.min(RECENT, list.length - 1)) st.recent.shift();
    return p;
  }

  function renderBug(p) {
    $("batTeam").textContent = p.bat_team;
    $("fldTeam").textContent = p.fld_team;
    $("batScore").textContent = p.score.bat;
    $("fldScore").textContent = p.score.fld;
    const round = p.game_type !== "R" && META.game_types ? META.game_types[p.game_type] : "";
    $("inning").textContent = say(p.half === "top" ? "inningTop" : "inningBottom", { n: p.inning }) + (round ? " · " + round : "");
    $("outs").textContent = say("outs" + p.outs);
    const b = $("bases").children;
    b[0].className = p.bases.first ? "on" : "";
    b[1].className = p.bases.second ? "on" : "";
    b[2].className = "on";
  }

  function renderBrief(p, r) {
    const ref = META.ref;
    $("brief").querySelector("h2").textContent = say("briefTitle");
    const rs = $("runnerStat");
    rs.innerHTML = statHTML(p.runner.name, p.runner.country, say("runnerLabel"), fmt(p.runner.sprint_speed), say("speedUnit"),
      meter(p.runner.sprint_speed, ref.speed),
      p.runner.imputed ? say("noStatcast") : say(tier(p.runner.sprint_speed, ref.speed, ["speedElite", "speedPlus", "speedAverage", "speedBelow", "speedSlow"])));
    const fs = $("fielderStat");
    fs.innerHTML = statHTML(p.fielder.name, p.fielder.country, say("pos" + p.fielder.pos), fmt(p.fielder.arm_mph), say("armUnit"),
      meter(p.fielder.arm_mph, ref.arm),
      p.fielder.imputed ? say("noStatcast") : say(tier(p.fielder.arm_mph, ref.arm, ["armCannon", "armPlus", "armAverage", "armBelow", "armWeak"])));
    const ds = $("depthStat");
    const dist = r.throwDist;
    ds.innerHTML = statHTML(say("depthLabel"), null, say("flightNote", { pos: say("pos" + p.fielder.pos).toLowerCase() }), dist.toFixed(0), say("distUnit"),
      meter(dist, ref.dist), say(dist > ref.dist.avg + 25 ? "depthDeep" : dist < ref.dist.avg - 25 ? "depthShallow" : "depthMid"));
    ds.hidden = true;
    const trail = [p.bases.first && say("onFirst"), p.bases.second && say("onSecond")].filter(Boolean);
    $("facts").textContent = trail.length ? say("trailing", { list: trail.join(" y ") }) : say("trailingNone");
  }

  function bar(phase) {
    const go = phase === "brief" || phase === "reveal";
    $("goBtn").hidden = !go;
    $("sendBtn").hidden = go;
    $("holdBtn").hidden = go;
    $("sendBtn").disabled = $("holdBtn").disabled = phase !== "decide";
    $("goBtn").querySelector("span").textContent = say(phase === "brief" ? "startPlay" : "next");
  }

  function toTop() {
    if (window.matchMedia("(max-width: 980px)").matches) window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function deal() {
    clearClip();
    if (!PLAYS.length) {
      $("facts").textContent = say("noPlays");
      return;
    }
    const p = pickPlay();
    const r = WM.race(p);
    if (p.p_model != null && Math.abs(p.p_model - r.pSafe) > 0.002) {
      console.warn("Modelo JS y Python no coinciden", p.id, p.p_model, r.pSafe);
    }
    Object.assign(st, { phase: "brief", play: p, race: r, call: null, umpShown: false });
    Scene.setPlay(p, r);
    renderBug(p);
    renderBrief(p, r);
    $("brief").hidden = false;
    $("reveal").hidden = true;
    $("ump").hidden = true;
    $("timeline").hidden = true;
    $("note").hidden = true;
    $("depthTag").hidden = true;
    bar("brief");
    prepareClip(p);
  }

  function start() {
    if (st.phase !== "brief") return;
    st.phase = "flight";
    st.t0 = performance.now();
    bar("flight");
    toTop();
  }

  function caught(now) {
    st.phase = "decide";
    st.tCatch = now;
    $("depthStat").hidden = false;
    $("depthTag").textContent = say("depthLabel") + " " + st.race.throwDist.toFixed(0) + " " + say("distUnit");
    $("depthTag").hidden = false;
    bar("decide");
    const c = Store.clock();
    st.deadline = c ? now + c * 1000 : 0;
  }

  function decide(call) {
    if (st.phase !== "decide") return;
    st.call = call;
    st.phase = "race";
    st.tCatch = performance.now();
    bar("race");
    const p = st.play;
    const right = (call === "send" && p.result === "safe") || (call === "hold" && p.result === "out");
    st.right = right;
    const clock = Store.clock();
    if (right) {
      st.streak += 1;
      Store.recordStreak(clock, st.streak);
    } else {
      st.ended = st.streak;
      st.streak = 0;
    }
    renderStreak();
  }

  function showUmp() {
    const u = $("ump");
    const safe = st.play.result === "safe";
    u.textContent = safe ? "SAFE" : "OUT";
    u.className = "ump " + (safe ? "safe" : "out");
    u.hidden = false;
    st.umpShown = true;
  }

  function reveal() {
    st.phase = "reveal";
    const p = st.play, r = st.race;
    $("brief").hidden = true;
    $("reveal").hidden = false;
    const v = $("verdict");
    v.textContent = say(st.call === "timeout" ? "verdictTimeout" : st.right ? "verdictRight" : "verdictWrong");
    v.className = "verdict " + (st.right ? "right" : "wrong");
    $("streakLine").textContent = st.right ? say("streakNow", { n: st.streak }) : say("streakOver", { n: st.ended || 0 });
    $("realLine").textContent = say(p.result === "safe" ? "realSafe" : "realOut");
    $("modelLine").textContent = say("modelChance", { p: pct(r.pGame) });
    $("numbersLine").textContent = say("modelSays", { verb: say(r.pGame > 0.5 ? "modelSend" : "modelHold") });
    $("raceLine").textContent = say("raceLine", { runner: r.tHome.toFixed(2), ball: r.tBall.toFixed(2) });
    $("note").textContent = say("recreation");
    $("note").hidden = false;
    $("depthTag").hidden = true;
    $("timeline").hidden = true;
    bar("reveal");
    showClip(p);
    toTop();
    $("goBtn").focus({ preventScroll: true });
  }

  function savantLink(p) {
    return p.id && !String(p.id).startsWith("demo") ? `https://baseballsavant.mlb.com/sporty-videos?playId=${encodeURIComponent(p.id)}` : null;
  }

  function prepareClip(p) {
    st.video = null;
    if (!p.clip) return;
    const v = document.createElement("video");
    v.src = p.clip;
    v.preload = "auto";
    v.playsInline = true;
    v.controls = true;
    v.muted = !Store.sound();
    v.addEventListener("volumechange", () => Store.setSound(!v.muted));
    v.addEventListener("error", () => clipFallback(p));
    st.video = v;
  }

  function showClip(p) {
    const link = savantLink(p);
    $("clipLink").innerHTML = link ? `<a href="${link}" target="_blank" rel="noopener">${say("watchSavant")}</a>` : esc(say("noClip"));
    if (!st.video) return;
    const stage = $("clipStage");
    stage.innerHTML = "";
    stage.appendChild(st.video);
    stage.hidden = false;
    const pr = st.video.play();
    if (pr && pr.catch) pr.catch(() => {});
  }

  function clipFallback() {
    $("clipStage").hidden = true;
  }

  function clearClip() {
    const s = $("clipStage");
    if (st.video) st.video.pause();
    s.innerHTML = "";
    s.hidden = true;
  }

  function renderStreak() {
    $("streakNum").textContent = say("streak", { n: st.streak });
    $("bestNum").textContent = say("best", { n: Store.best(Store.clock()) });
  }

  function timeline(labelKey, seconds, frac, low) {
    const t = $("timeline");
    t.hidden = false;
    t.classList.toggle("low", !!low);
    $("tlLabel").textContent = say(labelKey);
    $("tlVal").textContent = say("tlSeconds", { s: Math.max(0, seconds).toFixed(1) });
    $("tlFill").style.width = (Math.min(1, Math.max(0, frac)) * 100).toFixed(1) + "%";
  }

  function loop(now) {
    const r = st.race;
    if (st.phase === "brief") Scene.frame({ phase: "brief" });
    else if (st.phase === "flight") {
      const t = (now - st.t0) / 1000;
      if (t >= r.hang) caught(now);
      timeline("tlFlight", Math.min(t, r.hang), t / r.hang);
      Scene.frame({ phase: "flight", t: Math.min(t, r.hang) });
    } else if (st.phase === "decide") {
      if (st.deadline) {
        const left = Math.max(0, (st.deadline - now) / 1000);
        timeline("tlDecide", left, left / Store.clock(), left < 1.5);
        if (left <= 0) decide("timeout");
      } else {
        timeline("tlNoClock", (now - st.tCatch) / 1000, 1);
      }
      Scene.frame({ phase: "decide", s: 0 });
    } else if (st.phase === "race") {
      const s = ((now - st.tCatch) / 1000) * FINISH_SPEED;
      Scene.frame({ phase: "race", s, call: st.call });
      const done = st.call === "send" ? Math.max(r.tHome, r.arriveShown) + 0.05 : HOLD_SECONDS;
      timeline("tlRace", Math.min(s, done), s / done);
      if (st.call === "send" && !st.umpShown && s >= done) showUmp();
      if (s >= done + 0.9) reveal();
    } else Scene.frame({ phase: "race", s: 99, call: st.call });
    requestAnimationFrame(loop);
  }

  function setupControls() {
    document.querySelectorAll("#modeSeg button").forEach((b) => {
      b.textContent = say(b.dataset.mode === "home" ? "modeHome" : "modeAll");
      b.setAttribute("aria-pressed", String(Store.mode() === b.dataset.mode));
      b.addEventListener("click", () => {
        Store.setMode(b.dataset.mode);
        document.querySelectorAll("#modeSeg button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
        if (st.phase === "brief" || st.phase === "reveal") deal();
      });
    });
    const sel = $("clockSel");
    CLOCKS.forEach((c) => {
      const o = document.createElement("option");
      o.value = c;
      o.textContent = c ? say("clockN", { n: c }) : say("clock0");
      sel.appendChild(o);
    });
    sel.value = String(CLOCKS.includes(Store.clock()) ? Store.clock() : 5);
    sel.addEventListener("change", () => {
      Store.setClock(Number(sel.value));
      st.streak = 0;
      renderStreak();
    });
    $("sendBtn").querySelector("span").textContent = say("send");
    $("holdBtn").querySelector("span").textContent = say("hold");
    $("sendBtn").addEventListener("click", () => decide("send"));
    $("holdBtn").addEventListener("click", () => decide("hold"));
    $("goBtn").addEventListener("click", () => (st.phase === "brief" ? start() : deal()));
    $("aboutBtn").addEventListener("click", () => $("about").showModal());
    document.addEventListener("keydown", (e) => {
      if (e.target.tagName === "SELECT" || $("about").open) return;
      const k = e.key.toLowerCase();
      if (k === "m" || k === "s") decide("send");
      else if (k === "a" || k === "h") decide("hold");
      else if (k === "enter" || k === " ") {
        if (st.phase === "brief") { e.preventDefault(); start(); }
        else if (st.phase === "reveal") { e.preventDefault(); deal(); }
      }
    });

    const fit = WM.MODEL;
    const about = [say("aboutPool", { plays: PLAYS.length, seasons: META.seasons, outs: META.n_out, safes: META.n_safe })];
    if (META.demo) about.push(say("aboutDemo"));
    else if (fit.metrics) about.push(say("aboutFit", { n: fit.n, auc: pct(fit.metrics.fitted_cv.auc) }));
    $("aboutData").textContent = about.join(" ");
    if (META.demo) {
      $("demoBanner").textContent = say("demoBanner");
      $("demoBanner").hidden = false;
    }
  }

  Scene.init($("field"));
  setupControls();
  renderStreak();
  deal();
  requestAnimationFrame(loop);
  window.Game = { st, deal, start, decide };
})();
