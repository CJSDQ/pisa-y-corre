(function () {
  const P = "plg.";

  function read(key, fallback) {
    try {
      const v = localStorage.getItem(P + key);
      return v == null ? fallback : JSON.parse(v);
    } catch (e) {
      return fallback;
    }
  }

  function write(key, value) {
    try {
      localStorage.setItem(P + key, JSON.stringify(value));
    } catch (e) {}
  }

  window.Store = {
    clock: () => read("clock", 5),
    setClock: (v) => write("clock", v),
    mode: () => read("mode", "all"),
    setMode: (v) => write("mode", v),
    sound: () => read("sound", false),
    setSound: (v) => write("sound", v),
    best: (clock) => read("best." + clock, 0),
    recordStreak(clock, n) {
      if (n > this.best(clock)) write("best." + clock, n);
    },
  };
})();
