(function () {
  const MPH_TO_FPS = 1.4667;
  const G = 32.174;
  const PATH = 90;
  const M = window.MODEL || { K: {}, real_safe_rate: 0.95 };
  const K = M.K;

  const BASES = {
    home: { x: 0, y: 0 },
    first: { x: 63.64, y: 63.64 },
    second: { x: 0, y: 127.28 },
    third: { x: -63.64, y: 63.64 },
  };
  const OF_START = { LF: { x: -150, y: 255 }, CF: { x: 0, y: 320 }, RF: { x: 150, y: 255 } };

  const sigmoid = (z) => 1 / (1 + Math.exp(-z));
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

  function hangTime(ball) {
    const ev = ball.ev > 0 ? ball.ev : K.fallbackEv;
    const la = ball.la == null ? K.fallbackLa : ball.la;
    const vy = ev * MPH_TO_FPS * Math.sin((la * Math.PI) / 180);
    return clamp(((2 * vy) / G) * K.hangScale, 1.5, 7.0);
  }

  function gameChance(p) {
    const r = M.real_safe_rate;
    const odds = (p / (1 - p)) * ((1 - r) / r);
    return odds / (1 + odds);
  }

  function race(play) {
    const speed = play.runner.sprint_speed * K.speedFactor;
    const tHome = K.react + K.accel + PATH / speed;
    const throwDist = Math.hypot(play.ball.x, play.ball.y);
    const tThrow = throwDist / (play.fielder.arm_mph * MPH_TO_FPS * K.throwCarry);
    const tBall = K.transfer + tThrow + K.tagTime;
    const margin = tBall - tHome;
    const pSafe = sigmoid(K.calibIntercept + K.calibSlope * margin);
    const hang = hangTime(play.ball);

    let arriveShown = K.transfer + tThrow;
    if (play.result === "out") arriveShown = Math.min(arriveShown, tHome - 0.3);
    if (play.result === "safe") arriveShown = Math.max(arriveShown, tHome + 0.1);
    arriveShown = Math.max(arriveShown, K.transfer + 0.9);

    return {
      speed, tHome, throwDist, tThrow, tBall, margin, pSafe, hang, arriveShown,
      release: K.transfer, pGame: gameChance(pSafe),
      fielderStart: OF_START[play.fielder.pos] || OF_START.CF,
    };
  }

  window.WM = { BASES, OF_START, K, MODEL: M, race, hangTime, gameChance, G };
})();
