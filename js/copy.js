window.COPY = {
  streak: "{n}",
  best: "Mejor: {n}",

  modeAll: "Todas",
  modeHome: "Quisqueya",
  modeHomeEmpty: "No hay jugadas con dominicanos en el pool.",

  clock0: "Sin reloj",
  clockN: "{n} s",

  briefTitle: "La situación",
  inningTop: "Alta del {n}",
  inningBottom: "Baja del {n}",
  outs0: "Sin outs",
  outs1: "1 out",
  postseason: "{round}",

  runnerLabel: "Corredor en tercera",
  fielderLabel: "{pos}",
  posLF: "Jardinero izquierdo",
  posCF: "Jardinero central",
  posRF: "Jardinero derecho",
  speedUnit: "pies/s",
  armUnit: "mph",
  distUnit: "pies",
  speedElite: "Vuela. De los más rápidos de la liga.",
  speedPlus: "Corre bien.",
  speedAverage: "Velocidad promedio.",
  speedBelow: "Algo lento.",
  speedSlow: "Lento. Base por base.",
  armCannon: "Machete de brazo. Nadie le corre.",
  armPlus: "Buen brazo.",
  armAverage: "Brazo promedio.",
  armBelow: "Brazo flojo.",
  armWeak: "Brazo débil. Hay que retarlo.",
  noStatcast: "Sin lectura de Statcast: promedio de la liga.",
  homeFlag: "RD",
  trailing: "Corredores detrás: {list}",
  trailingNone: "Nadie más en base",
  onFirst: "primera",
  onSecond: "segunda",
  startPlay: "Que batee",

  flightNote: "Elevado al {pos}",
  depthLabel: "Lo atrapa a",
  depthDeep: "Profundo. Hay tiempo.",
  depthMid: "Media profundidad.",
  depthShallow: "Corto. Peligroso.",

  send: "Mándalo",
  hold: "Aguántalo",
  tlFlight: "En el aire",
  tlDecide: "Decide",
  tlNoClock: "Sin reloj",
  tlRace: "Carrera",
  tlSeconds: "{s} s",

  verdictRight: "Buena decisión.",
  verdictWrong: "Mala decisión.",
  verdictTimeout: "Se te fue el tiempo.",
  streakNow: "Racha: {n}",
  streakOver: "Se acabó la racha en {n}.",
  realSafe: "En la vida real: lo mandaron y anotó.",
  realOut: "En la vida real: lo mandaron y fue out en el plato.",
  modelChance: "Modelo: {p} de que anote",
  modelSays: "Por los números, el modelo {verb}.",
  modelSend: "lo mandaba",
  modelHold: "lo aguantaba",
  raceLine: "Corredor al plato: {runner} s. Bola al plato: {ball} s.",
  recreation: "Recreación con datos de la jugada. El video es lo que pasó.",
  watchSavant: "Verlo en Baseball Savant",
  noClip: "Sin video para esta jugada.",
  next: "Próxima jugada",

  demoBanner: "Datos de demostración con nombres inventados. El pipeline los reemplaza con jugadas reales.",
  noPlays: "No hay jugadas cargadas.",

  aboutPool: "El pool tiene {plays} jugadas reales de {seasons}: {outs} outs en el plato y {safes} carreras anotadas.",
  aboutFit: "El modelo se calibró con {n} pisa y corre reales. Con jugadas que no vio, ordena bien al corredor que fue out {auc} de las veces.",
  aboutDemo: "Ahora mismo son datos de demostración.",
};

window.say = function (key, slots) {
  let s = window.COPY[key];
  if (s == null) return key;
  for (const k in slots || {}) s = s.split("{" + k + "}").join(slots[k]);
  return s;
};
