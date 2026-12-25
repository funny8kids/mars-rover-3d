(() => {
  const R = window.__RSB;
  R.nightShow.trigger();
  for (let i = 0; i < 690; i++) R.frame(1/30);
  const s = R.nightShow.state;
  return { active: s.active, t: +s.t.toFixed(2), phase: s.phase, level: +s.level.toFixed(3) };
})()
