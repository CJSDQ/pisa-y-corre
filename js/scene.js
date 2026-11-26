(function () {
  const C = {
    sky: 0x1d2b35,
    grass: 0x2b4436,
    infieldGrass: 0x30503d,
    dirt: 0x6e5440,
    chalk: 0xe9ece6,
    wall: 0x0b1216,
    fielder: 0x8fa39a,
    runner: 0xe9ece6,
    shadow: 0x000000,
  };
  const COACH = { x: -98, y: 52, h: 11 };
  const FOV = { brief: 42, flight: 40, decide: 30, race: 56 };
  const v3 = (x, y, h) => new THREE.Vector3(x, h || 0, -y);
  const lerp = (a, b, f) => a + (b - a) * f;
  const clamp01 = (f) => Math.min(1, Math.max(0, f));

  let renderer, scene, camera, host;
  let ball, ballShadow, runner, fielder, catcher, catchRing, trail, trailPts = [];
  let look = v3(0, 200, 8);
  let play = null, race = null;

  function mat(color, opts) {
    return new THREE.MeshLambertMaterial(Object.assign({ color }, opts || {}));
  }

  function flat(geo, color, y, opts) {
    const m = new THREE.Mesh(geo, opts && opts.basic ? new THREE.MeshBasicMaterial({ color, transparent: true, opacity: opts.opacity }) : mat(color));
    m.rotation.x = -Math.PI / 2;
    m.position.y = y;
    scene.add(m);
    return m;
  }

  function wallDist(theta) {
    return 330 + 70 * Math.cos(2 * theta);
  }

  function buildField() {
    flat(new THREE.CircleGeometry(900, 64), C.grass, 0);

    const dirt = new THREE.Shape();
    dirt.moveTo(0, 0);
    for (let i = 0; i <= 40; i++) {
      const th = -Math.PI / 4 + (i / 40) * (Math.PI / 2);
      dirt.lineTo(155 * Math.sin(th), 155 * Math.cos(th));
    }
    dirt.lineTo(0, 0);
    flat(new THREE.ShapeGeometry(dirt), C.dirt, 0.02);

    const grass = new THREE.Shape();
    const g = 58;
    grass.moveTo(0, 63.64 - g);
    grass.lineTo(g, 63.64);
    grass.lineTo(0, 63.64 + g);
    grass.lineTo(-g, 63.64);
    flat(new THREE.ShapeGeometry(grass), C.infieldGrass, 0.04);

    flat(new THREE.CircleGeometry(13, 32), C.dirt, 0.05);
    const mound = flat(new THREE.CircleGeometry(9, 32), C.dirt, 0.06);
    mound.position.z = -60.5;

    for (const sign of [-1, 1]) {
      const line = flat(new THREE.PlaneGeometry(0.5, 330), C.chalk, 0.08);
      line.rotation.z = -sign * Math.PI / 4;
      line.position.set(sign * 330 / Math.SQRT2 / 2, 0.08, -330 / Math.SQRT2 / 2);
    }

    for (const b of ["first", "second", "third"]) {
      const p = WM.BASES[b];
      const m = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.3, 1.5), mat(C.chalk));
      m.position.copy(v3(p.x, p.y, 0.15));
      m.rotation.y = Math.PI / 4;
      scene.add(m);
    }
    const plate = new THREE.Mesh(new THREE.BoxGeometry(1.4, 0.1, 1.4), mat(C.chalk));
    plate.position.copy(v3(0, 0, 0.1));
    plate.rotation.y = Math.PI / 4;
    scene.add(plate);

    const segs = 60;
    for (let i = 0; i < segs; i++) {
      const a = -Math.PI / 4 + (i / segs) * (Math.PI / 2);
      const b = -Math.PI / 4 + ((i + 1) / segs) * (Math.PI / 2);
      const pa = { x: wallDist(a) * Math.sin(a), y: wallDist(a) * Math.cos(a) };
      const pb = { x: wallDist(b) * Math.sin(b), y: wallDist(b) * Math.cos(b) };
      const len = Math.hypot(pb.x - pa.x, pb.y - pa.y);
      const w = new THREE.Mesh(new THREE.BoxGeometry(len + 0.6, 9, 2), mat(C.wall));
      w.position.copy(v3((pa.x + pb.x) / 2, (pa.y + pb.y) / 2, 4.5));
      w.rotation.y = Math.atan2(pb.y - pa.y, pb.x - pa.x);
      scene.add(w);
    }
    for (const sign of [-1, 1]) {
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 60, 8), mat(C.chalk));
      pole.position.copy(v3(sign * 330 / Math.SQRT2, 330 / Math.SQRT2, 30));
      scene.add(pole);
    }
  }

  function figure(color) {
    const g = new THREE.Group();
    const body = new THREE.Mesh(new THREE.CylinderGeometry(0.8, 0.9, 4.6, 12), mat(color));
    body.position.y = 2.3;
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.65, 12, 10), mat(color));
    head.position.y = 5.3;
    const sh = new THREE.Mesh(new THREE.CircleGeometry(1.4, 16), new THREE.MeshBasicMaterial({ color: C.shadow, transparent: true, opacity: 0.35 }));
    sh.rotation.x = -Math.PI / 2;
    sh.position.y = 0.09;
    g.add(body, head, sh);
    scene.add(g);
    return g;
  }

  function init(el) {
    host = el;
    renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    host.appendChild(renderer.domElement);
    scene = new THREE.Scene();
    scene.background = new THREE.Color(C.sky);
    scene.fog = new THREE.Fog(C.sky, 380, 900);
    camera = new THREE.PerspectiveCamera(55, 1, 0.5, 2000);
    camera.position.copy(v3(COACH.x, COACH.y, COACH.h));
    scene.add(new THREE.HemisphereLight(0xdfe8ef, 0x1b2a22, 0.85));
    const sun = new THREE.DirectionalLight(0xffffff, 0.55);
    sun.position.set(-200, 400, 150);
    scene.add(sun);

    buildField();

    ball = new THREE.Mesh(new THREE.SphereGeometry(1.3, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }));
    scene.add(ball);
    ballShadow = new THREE.Mesh(new THREE.CircleGeometry(1.6, 16), new THREE.MeshBasicMaterial({ color: C.shadow, transparent: true, opacity: 0.45 }));
    ballShadow.rotation.x = -Math.PI / 2;
    ballShadow.position.y = 0.1;
    scene.add(ballShadow);
    trail = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.35 }));
    scene.add(trail);
    catchRing = new THREE.Mesh(new THREE.RingGeometry(4, 5, 32), new THREE.MeshBasicMaterial({ color: C.chalk, transparent: true, opacity: 0.55 }));
    catchRing.rotation.x = -Math.PI / 2;
    catchRing.position.y = 0.12;
    catchRing.visible = false;
    scene.add(catchRing);

    runner = figure(C.runner);
    fielder = figure(C.fielder);
    fielder.scale.setScalar(2);
    catcher = figure(C.fielder);
    catcher.position.copy(v3(0, -4, 0));

    new ResizeObserver(resize).observe(host);
    resize();
  }

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.userData.portrait = w / h < 1;
    camera.updateProjectionMatrix();
  }

  function setPlay(p, r) {
    play = p;
    race = r;
    trailPts = [];
    catchRing.visible = false;
    catchRing.position.x = p.ball.x;
    catchRing.position.z = -p.ball.y;
    look = v3(0, 200, 8);
  }

  function ballInFlight(t) {
    const T = race.hang;
    const f = clamp01(t / T);
    const x = lerp(0, play.ball.x, f), y = lerp(3, play.ball.y, f);
    const tt = Math.min(t, T);
    const vy0 = (3 + (WM.G * T * T) / 2) / T;
    const h = Math.max(0.9, 3 + vy0 * tt - (WM.G * tt * tt) / 2);
    return { x, y, h };
  }

  function runnerDist(s) {
    const v = race.speed, a = WM.K.accel, sp = s - WM.K.react;
    if (sp <= 0) return 0;
    if (sp < 2 * a) return (v * sp * sp) / (4 * a);
    return Math.min(90, v * (sp - a));
  }

  function place(obj, p) {
    obj.position.set(p.x, 0, -p.y);
  }

  function frame(st) {
    if (!play) return renderer && renderer.render(scene, camera);
    const B = WM.BASES, start = race.fielderStart, spot = { x: play.ball.x, y: play.ball.y };
    let target;

    if (st.phase === "brief") {
      place(fielder, start);
      place(runner, { x: B.third.x + 1, y: B.third.y + 1 });
      ball.visible = false;
      ballShadow.visible = false;
      trail.visible = false;
      target = v3(lerp(start.x, 0, 0.3), lerp(start.y, 60, 0.3), 10);
    } else if (st.phase === "flight") {
      const b = ballInFlight(st.t);
      const fr = clamp01(st.t / Math.max(0.5, race.hang - 0.2));
      place(fielder, { x: lerp(start.x, spot.x, fr), y: lerp(start.y, spot.y, fr) });
      place(runner, { x: B.third.x + 1, y: B.third.y + 1 });
      ball.visible = ballShadow.visible = trail.visible = true;
      ball.position.copy(v3(b.x, b.y, b.h));
      ballShadow.position.x = b.x;
      ballShadow.position.z = -b.y;
      trailPts.push(ball.position.clone());
      if (trailPts.length > 40) trailPts.shift();
      trail.geometry.setFromPoints(trailPts);
      target = v3(lerp(b.x, spot.x, 0.35), lerp(b.y, spot.y, 0.35), b.h * 0.6 + 4);
    } else {
      const s = st.s || 0;
      place(fielder, spot);
      catchRing.visible = true;
      trail.visible = false;
      const go = st.phase === "race" && st.call === "send";
      const d = go ? runnerDist(s) : Math.min(6, runnerDist(s)) * Math.max(0, 1 - Math.max(0, s - 0.9) / 0.9);
      const f = d / 90;
      place(runner, { x: lerp(B.third.x, 0, f), y: lerp(B.third.y, 0, f) });

      if (st.phase === "race" && s > race.release) {
        const fT = clamp01((s - race.release) / (race.arriveShown - race.release));
        const bump = 0.05 * race.throwDist;
        ball.position.copy(v3(lerp(spot.x, 0, fT), lerp(spot.y, 0, fT), lerp(6, 3, fT) + bump * Math.sin(Math.PI * fT)));
        ballShadow.position.x = ball.position.x;
        ballShadow.position.z = ball.position.z;
        target = v3(lerp(spot.x, -10, 0.55 + 0.45 * fT), lerp(spot.y, 15, 0.55 + 0.45 * fT), 6);
      } else {
        ball.position.copy(v3(spot.x, spot.y, 6));
        ballShadow.position.x = spot.x;
        ballShadow.position.z = -spot.y;
        target = st.phase === "race" ? v3(lerp(spot.x, -10, 0.4), lerp(spot.y, 15, 0.4), 7) : v3(spot.x * 0.85, spot.y * 0.8, 8);
      }
    }

    look.lerp(target, st.snap ? 1 : 0.08);
    const fov = (FOV[st.phase] || 50) * (camera.userData.portrait ? 1.45 : 1);
    camera.fov += (fov - camera.fov) * 0.06;
    camera.updateProjectionMatrix();
    camera.lookAt(look);
    renderer.render(scene, camera);
  }

  window.Scene = { init, setPlay, frame, resize };
})();
