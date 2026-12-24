// src/core/format.js — pure HUD text formatters extracted from main.js.
// `weatherLabel` takes the storm outlook, the array-film percentage and the i18n function as
// arguments (the caller reads live state), so this module owns text only and no scene bindings.

export const mmss = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

// The top bar used to pick one of three words, which meant a storm could never be *seen coming*:
// the wall sits on the horizon for forty seconds before a single mote reaches you, and the HUD said
// 晴朗 through all of it. It now carries the field's own countdown, and after the front has gone it
// carries the bill — the deposited film is the part of a storm that is still costing the base.
export function weatherLabel(st, o, film, t) {
  const sky = st.stormF > 0.5 ? t('沙尘暴') : st.nightF > 0.5 ? t('夜晚') : t('晴朗');
  const cost = film > 3 ? ` · ${t('阵列积尘')} ${film}%` : '';
  // The veto comes first: a countdown is a promise about the future, and dust already falling on your
  // head outranks any promise. It fires for a point near the upwind rim that is under the wall while
  // the field still calls the event `watch`, and for the seconds after a truthful `front in 0:0X` has
  // run out — the front has arrived, so say that instead of holding a clock at zero.
  if (o.on && (o.phase === 'watch' || o.phase === 'front' || o.phase === 'calm')) return `◈ ${t('沙暴过境')}${cost}`;
  // Two words because the slot promises two different things, and the field knows which one it is on:
  // the build-up counts to the launch, the launch counts to the wall's own leading face.
  if (o.phase === 'watch') return `⚠ ${t('沙暴逼近')} ${mmss(o.in)}${cost}`;
  if (o.phase === 'front') return `⚠ ${t('沙暴前沿')} ${mmss(o.in)}${cost}`;
  if (o.phase === 'peak' || o.phase === 'clearing') return `◈ ${t('沙暴过境')}${cost}`;
  if (o.phase === 'aftermath') return `${t('暴后降尘')}${cost}`;
  // In the calm gap the same slot counts down to the next alarm, so weather is something you plan a
  // drive around instead of something that happens to you mid-mission. The chain's own storms are
  // counted down from the moment they are announced — a player told 「165 秒后过境」 by the objective
  // line must be able to watch that promise, not only the last 70 s of it. `holdSky` holds `Infinity`,
  // which is the honest answer of "nothing scheduled" and must not be formatted as a clock.
  if (o.phase === 'calm' && Number.isFinite(o.in) && (o.scheduled || o.in < 70)) return `${sky} · ${t('下一场沙暴')} ${mmss(o.in)}`;
  return sky + cost;
}
