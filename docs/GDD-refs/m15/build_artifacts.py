#!/usr/bin/env python3
"""Emit the CSV/JSON artifacts referenced by report.md (m15/d16). Stdlib only."""
import csv, json, io
from pathlib import Path

HERE = Path(__file__).resolve().parent

def write_csv(name, header, rows):
    with (HERE / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows: w.writerow(r)

# ---------------- telemetry event catalog ----------------
telemetry_header = ['event','category','trigger','properties','sampling','derived_metric','target_band_or_rule','slice_minimum']
telemetry = [
 ['session_start','session','boot completes, menu shown','lang,quality,version,device_class','1/session','session count by locale/quality; boot_ms companion','descriptive','yes'],
 ['session_end','session','return to title or quit','reason,elapsed_s,act,day','1/session','session length p50/p90','slice p50 12-20 min; full game p50 18-35 min','yes'],
 ['campaign_start','funnel','click Start/Continue','new,act,day,vehicle','100%','funnel base','>=95% of session_start reach it','yes'],
 ['beat_start','story','day-card beat begins','beat_id,act,day,kind','100%','beat reach rate; order violations','0 order violations','yes'],
 ['beat_complete','story','beat condition met','beat_id,act,day,kind,elapsed_s,retries','100%','beat duration vs estimate; retries','p50 duration within ±25% of est; retries p90 <=2','yes'],
 ['first_input','onboarding','first drive input','method,elapsed_s','1/session','time to first control','p50 <=20 s from HUD visible','no'],
 ['first_link','progression','first grid link','elapsed_s,day,vehicle,perfect','1/session','time to first link','p50 <=150 s, p90 <=300 s','yes'],
 ['grid_progress','progression','every grid link','online,of,elapsed_s,vehicle','100%','grid pacing','median gap 45-150 s','yes'],
 ['valve_fix','progression','valve sealed','index,attempts,hold_ms','100%','repair friction','attempts p90 <=2','no'],
 ['sample_collect','progression','crystal collected','site_id,count,elapsed_s','100%','collect pacing','descriptive','no'],
 ['launch_start','funnel','viewing deck launch','elapsed_s,perfect_links,credits','100%','reach launch','>=70% of campaign_start in full game','no'],
 ['launch_complete','funnel','launch film ends/skip','elapsed_s,skipped,watch_ratio','100%','finish rate; skip rate','finish >=50%; skip <=40%','no'],
 ['contract_board_view','contracts','contract board opened','sol,offers,credits','100%','board engagement','descriptive','no'],
 ['contract_accept','contracts','accept an offer','contract_id,template,reward,sol,day','100%','accept rate by template','55-90%','yes'],
 ['contract_progress','contracts','one target reached','contract_id,target_index,total,elapsed_s','100%','target pacing','descriptive','no'],
 ['contract_complete','contracts','last target complete','contract_id,template,reward,elapsed_s,retries','100%','completion rate per template; reward/hour','per template 55-85%; flag <40% or >95%','yes'],
 ['contract_abandon','contracts','abandon active contract','contract_id,template,elapsed_s,progress','100%','abandon rate','<=25%','no'],
 ['trial_start','challenges','time trial start','track_id,vehicle,weather','100%','attempt base','descriptive','no'],
 ['trial_complete','challenges','time trial finish','track_id,vehicle,elapsed_s,medal,integrity','100%','medal distribution','gold 20-40%, silver 25-35%, bronze 20-30%','no'],
 ['freight_complete','challenges','freight run ends','run_id,elapsed_s,integrity,score,ok','100%','freight pass rate','ok >=60%','no'],
 ['order_accept','dispatch','night-shift order accepted','kind,distance,limit,chain','100%','order choice by kind','descriptive','no'],
 ['order_complete','dispatch','night-shift order delivered','earned,payout,chain,elapsed_s','100%','earned rate; payout/order','earned >=70%','no'],
 ['shift_end','dispatch','night shift ends','score,orders,tour,elapsed_s','100%','score distribution','descriptive','no'],
 ['rescue_step','rescue','drone repaired or escorted','phase,count,elapsed_s,health','100%','rescue completion','>=50% of started runs reach 4/4','no'],
 ['pulse_critical','city','a City Pulse meter enters critical','meter,value,district,day','state change','crisis frequency per meter','<=1 crisis/day p95 (tune with d4)','no'],
 ['pulse_recover','city','a meter returns above safe','meter,value,elapsed_s','state change','recovery time','p90 <=180 s','no'],
 ['storm_warning','storm','forecast/radio warning fired','lead_s,day,intensity','100%','warning lead time','p50 >=60 s before front','yes'],
 ['storm_enter','storm','player enters storm cell','day,elapsed_s,intensity,shield','1/front','storm exposure; fail rate','<=35% of storm entries end in failure','no'],
 ['impact_damage','vehicle','impact above threshold','speed,impact,integrity,zone','1 event / 2 s max','crash rate per 10 min','descriptive','no'],
 ['letter_found','narrative','letter picked up','index,elapsed_s,after_launch','100%','letter discovery','>=40% find >=3 letters','no'],
 ['ui_error','quality','window error / unhandled rejection','source,code_hash,count','100%','errors per session','0','yes'],
 ['stuck_probe','quality','speed<0.5 m/s with drive input for 30 s','scene_id,elapsed_s','>=30 s once','stuck rate sessions','<=2%','yes'],
 ['perf_sample','quality','every 60 s while driving','fps_p50,fps_p05,quality,draw_calls,boot_ms','1/60 s','frame-time distribution','std 1080p p05 >=45 fps; boot p90 <=15 s','yes'],
 ['settings_change','ux','settings changed','key,enum_value,lang','100%','feature adoption','descriptive','no'],
]
write_csv('telemetry_events.csv', telemetry_header, telemetry)

# ---------------- QA matrix ----------------
qa_header = ['suite','tier','command','covers','runtime_budget','pass_gate','existing_asset','status']
qa = [
 ['F01','fast','node tools/qa/validate.mjs --all','day cards, beats, templates, refs, budgets, similarity, telemetry whitelist','<5 s','0 errors; injected-fault selftest 16/16','new','slice P0'],
 ['F02','fast','node tools/qa/i18n.mjs','tr()/t() literal coverage, EN map, duplicates, placeholders, CJK in EN','<5 s','new missing=0; legacy allowlist never grows (start 20 missing / 4 dup)','src/i18n.js + new parser','slice P0'],
 ['F03','fast','node tools/qa/snapshot.mjs','contracts makeOffers 21 sols x 3 seeds, dispatch offers, freight score','<5 s','golden hash equal; Node vs Chromium hash equal','src/contracts.js export + tools/sol/orders.mjs pattern','slice P0'],
 ['F04','fast','node tools/sol/orders.mjs && node tools/sol/flight.mjs','dispatch 28-order rules, lap/ghost isolation, launch timeline 15-144 fps','<3 s','PASS lines; exit 0','existing','reuse'],
 ['F05','fast','node tools/qa/save.mjs','14 save keys registry, v1/v2 fixtures -> v3, corrupt payload rejection','<2 s','migrate idempotent; bad payload rejected with code','new (src/persistence.js)','slice P0 / stretch'],
 ['F06','fast','node tools/anchor-hash.mjs --selftest && node tools/code-digest.mjs src/main.js','comment-invariant evidence anchors','<2 s','ANCHOR_MATCH / selftest exit 0','existing','reuse'],
 ['F07','release','node tools/primitive_census.mjs --check && node tools/audit_double_sided.mjs --check && python3 tools/build_fonts.py --check','source-level gates already wired to sync_dist.sh','<30 s','exit 0','existing','reuse'],
 ['F08','release','python3 tools/glb-orphan-scan.py && python3 tools/glb-owner-census.py','GLB orphan list / writer ownership','<30 s','ratchet: allowlist may only shrink; reuse d13 art_baseline.txt/loaded_files.txt (142 GLB, 51 root / 86.79 MB; 41 loaded; 10 root unloaded)','existing','needs baseline allowlist'],
 ['E01','e2e','node tools/sol/drive.mjs','full campaign, both vehicles, deterministic 1/30 stepping','3-6 min','mission=4, landed, separated, 0 stall, 0 page errors','existing','nightly / release'],
 ['E02','e2e','node tools/sol/drive.mjs <0..7>','3 trials x 2 vehicles, 3 freight, night shift, rescue (track 7); circuit (track 8) entered via windows.mjs:83-92 until drive.mjs gains track 8','1-4 min each','per-track asserts in drive.mjs:85-101','existing','nightly'],
 ['E03','e2e','node tools/sol/motor.mjs','garage switch, shift borrow/return, cancel restores vehicle','~1 min','PASS motor','existing','nightly'],
 ['E04','e2e','node tools/sol/pit.mjs','4 stamps, aurora, 960x600 menu, EN, 6-pocket x 2 vehicles x 8 headings','~2 min','PASS stamp, reward, small layout, pocket exits','existing','nightly'],
 ['E05','e2e','node tools/sol/extras.mjs','freight timeout/retry, 6 letters, inbox, paint, resume save','~2 min','PASS extras','existing','nightly'],
 ['E06','e2e','node tools/sol/windows.mjs','packaged Electron: 3 boots, offline reload, flight stereo, no __RSB','~3 min','PASS offline & reload; !window.__RSB','existing','release only (Windows)'],
 ['E07','e2e','node tools/sound/check.mjs <url> [game]','audio worklet bus levels, mute, pause','~1 min','PASS thresholds in script','existing','release'],
 ['E08','e2e','node tools/qa/slice_smoke.mjs','15-min slice beat sheet, telemetry export, zh/en, zero errors','<=5 min wall','all beat_complete + 13 slice events + save roundtrip','new (reuses tools/sol/browser.mjs)','slice P0'],
 ['E09','e2e','node tools/qa/e2e.mjs --matrix','zh/en x 1920x1080/1280x720/960x600 x std/hi subset','<=30 min','100% pass; summary.json artifacts','new orchestrator','alpha P1'],
 ['P01','perf','node tools/qa/perf.mjs (wraps tools/cdp-frame-cost.mjs)','pinned-camera fps / draws / boot_ms','2-5 min','within 10% of baseline JSON; std 1080p median >=55 fps','existing probe + new baseline','alpha P1'],
 ['P02','perf','node tools/cdp-tour-audit.mjs <url> 9334 300 10','300 s continuous drive, fps min, stuck, penetration','5+ min','fps min >=55, stuck=0, penetration=0 (see docs/VERIFICATION.md)','existing','nightly'],
 ['R01','release','python3 tools/sol/check_store.py','10 screenshots + 10 capsule image dimensions/decode','<30 s','PASS lines','existing','release'],
 ['R02','release','python3 tools/sol/check_trailer.py','1080 frames, cuts, no adjacent repeats','<60 s','PASS 36 s at 30 fps','existing','release'],
 ['R03','release','python3 tools/sol/pack.py RedStarbase-Win64 Steam','zip re-read SHA-256 for every member','<2 min','PASS + SHA256SUMS.txt','existing','release'],
 ['T01','manual','blind test script from d5 (8 questions, 8-12 players)','comprehension, fantasy, fun, would-continue','45 min/player','thresholds per d5; telemetry export cross-check','new','slice P0'],
 ['T02','manual','content review: 7-day sample, 10 contracts, l10n spot check','canned-feel, tone, factual consistency','2 h/review','reviewer score >=4/5; no duplicate briefs','new','alpha/beta'],
]
write_csv('qa_matrix.csv', qa_header, qa)

# ---------------- backlog ----------------
backlog_header = ['id','phase','module','task','files','size','person_days','depends_on','definition_of_done','test']
backlog = [
 ['Q01','P0 slice (w2)','content-schema','Schema v1 + static validator (ids, refs, bilingual, budget, similarity, telemetry whitelist)','tools/qa/schema.mjs; tools/qa/validate.mjs; src/content/budget.js; src/content/acts/slice.js','M','2.0','-','0 errors on slice pack; 16/16 injected faults rejected with expected code','node tools/qa/validate.mjs --selftest'],
 ['Q02','P0 slice (w2)','i18n','i18n gate: parse tr()/t() literals vs EN map, duplicates, placeholders, CJK-in-EN; resolve 20 missing keys and 4 dup keys (19 missing live in orphan src/ui/tutorial.js:5)','tools/qa/i18n.mjs; src/i18n.js; src/ui/tutorial.js (wire or delete)','M','1.5','-','missing=0, dup=0; gate fails on injected unknown key; legacy allowlist file committed','node tools/qa/i18n.mjs --check'],
 ['Q03','P0 slice (w2)','determinism','Export makeOffers/TEMPLATES/solAt; replace sort(()=>rnd()-.5) with Fisher-Yates (src/contracts.js:69); golden snapshots 21 sols x 3 seeds','src/contracts.js; tools/qa/snapshot.mjs; src/content/snapshots/*.json','M','1.5','Q01','Node and Chromium produce identical contract snapshots; changing reward moves hash','node tools/qa/snapshot.mjs && browser probe'],
 ['Q04','P0 slice (w2)','telemetry','Local-first telemetry core: ring buffer 512, aggregate flush 30 s, opt-in toggle, export/clear, 13 slice events wired','src/analytics.js; src/content/telemetry/events.js; src/ui/shell.js (settings page); src/main.js hooks','M','2.0','Q01','default off; <=200 KB; zero network requests; exported JSON validates; 13 events fire in slice run','unit test + tools/qa/slice_smoke.mjs'],
 ['Q05','P0 slice (w2)','gate-runner','qa:fast orchestrator + npm scripts + pre-commit hook installer; JSON summary artifact','tools/qa/run.mjs; package.json scripts; tools/qa/install-hooks.sh','S','0.5','Q01-Q04','npm run qa:fast <=60 s exit 0; an injected schema fault exits 1','npm run qa:fast'],
 ['Q06','P0 slice (w2)','slice-e2e','15-min slice E2E smoke reusing tools/sol/browser.mjs; deterministic __RSB.frame(1/30); asserts beats, telemetry, save, zh/en','tools/qa/slice_smoke.mjs; src/main.js dev-only __RSB hooks (line 2891 guard)','M','1.5','Q04,Q05,d5 beat script','<=5 min wall; all slice beats complete; 13 events exported; zero page/console errors','node tools/qa/slice_smoke.mjs'],
 ['Q07','P0 slice stretch','save','Save registry + migration test fixtures for 14 keys; version-mismatch migrates instead of reset (src/contracts.js:82)','src/persistence.js (or extend src/expedition.js); tools/qa/save.mjs; fixtures','S','1.0','-','14 keys registered with version+validate+migrate; v2 fixtures load; corrupt payload rejected','node tools/qa/save.mjs'],
 ['Q08','P1 six weeks','content-extract','Extract 1.4 data tables to src/content/ with stable ids: contracts templates, deliveries, dispatch depots/perks, courses, letters, liveries, upgrades','src/content/*.js; src/contracts.js; src/deliveries.js; src/dispatch.js; src/expedition.js; src/ui/letters.js; src/vehicle/livery.js','M','2.5','Q01,Q03','all E01-E05 pass unchanged; validator green; grep shows single source for each table','existing E2E suite'],
 ['Q09','P1 six weeks','contract-gen','Contract generator v2: 12 templates x pools x 8 modifiers x story tags (input from d3); cadence + anti-canned rules','src/content/contracts/templates.js; src/contracts.js makeOffers; tools/qa/cadence.mjs','M','3.0','Q03,Q08','21 sols x 20 seeds >=240 unique blueprints; no template >40% of 7-day offers; repeated target set within 3 sols = 0','node tools/qa/cadence.mjs --prove'],
 ['Q10','P1 six weeks','content-pack','21-day pack (3 acts x 7 days) + budget report (minutes, handwritten share, reading time, text length)','src/content/acts/*.js; src/content/budget.js; tools/qa/content_report.mjs','M','3.0','Q01,Q09','validator green; mainline 480-600 min (d8 525); mainline handwritten 43±5%; total handwritten 19.1±4%; report committed as JSON/CSV','node tools/qa/content_report.mjs'],
 ['Q11','P1 six weeks','i18n-scale','Keyed catalog for all new content; loader tk(); legacy tr()/t() allowlist frozen and shrink-only','src/content/locales/*.js; src/i18n.js; tools/qa/i18n.mjs','M','3.0','Q02,Q08','new content 100% keyed; legacy allowlist size never increases; zh/en E2E switch clean','i18n gate + E05 in both locales'],
 ['Q12','P1 six weeks','save-v3','Save v3 envelope + migration chain (rsb.sol.v3, rsb.contracts.v3); single owner for contract state; generalize expedition.js:22-28 validation','src/persistence.js; src/expedition.js; src/main.js:524-570; src/contracts.js:80-88','M','2.5','Q07','v2 save plays on v3 build; roundtrip stable; corrupt payloads rejected; no reset on old version','node tools/qa/save.mjs --chain'],
 ['Q13','P1 six weeks','e2e-matrix','Orchestrator for E01-E07 + locale/viewport matrix; machine-readable summary + logs; flaky quarantine list (max 7 days)','tools/qa/e2e.mjs; tools/qa/flaky.json','M','2.0','Q05,Q06','100% pass in <=30 min; summary.json written per run; quarantined test fails release gate','npm run qa:e2e'],
 ['Q14','P1 six weeks','telemetry-report','Offline telemetry export summary: quantiles, funnel, histograms, threshold checks; no network','tools/qa/telemetry_report.mjs; src/content/telemetry/thresholds.js','M','2.0','Q04','reads export JSON; prints markdown + JSON; synthetic cohort unit tests','node tools/qa/telemetry_report.mjs fixture.json'],
 ['Q15','P1 six weeks','reference-lint','Reference/dead-code linter: orphan modules (baseline 4: plume/staging/radar/tutorial), GLB/audio refs, unused EN keys, dangling ids; allowlist ratchet','tools/qa/refs.mjs; tools/glb-orphan-scan.py; tools/glb-owner-census.py','M','1.5','-','baseline allowlist committed; any new orphan fails; report shows counts','node tools/qa/refs.mjs'],
 ['Q16','P1 six weeks','perf-gate','Perf baseline + threshold gate wrapping cdp-frame-cost; boot_ms and fps percentiles','tools/qa/perf.mjs; tools/qa/perf_baseline.json','M','1.5','F04? existing probe','baseline on 2 machines; >10% regression fails; JSON artifact','node tools/qa/perf.mjs --check'],
 ['Q17','P1 six weeks','docs','Pipeline doc + writer workflow (schema, snapshot update PR rule, allowlist policy)','docs/CONTENT-PIPELINE.md','S','1.0','Q01-Q13','a new writer can add a day card and run qa:fast using only this doc','walkthrough with one new beat'],
 ['Q18','P2 twelve weeks','content-qa','Full 21-shift + 5 bookends / 54,292-char / 240-blueprint / 21-letter pack QA and pacing review (d8 ledger)','src/content/**; tools/qa/content_report.mjs','M','3.0','Q10,Q09','all gates green; manual review >=4/5; no duplicate briefs','qa:fast + T02'],
 ['Q19','P2 twelve weeks','l10n-qa','Second-locale QA pipeline: pseudo-locale test, string length overflow DOM audit, translator kit, placeholder linter','tools/qa/l10n.mjs; tools/qa/pseudo_locale.mjs','M','2.5','Q11','pseudo-locale run shows 0 clipping in hud-audit probe; missing=0; placeholder parity 0 errors','node tools/qa/l10n.mjs + existing hud probe'],
 ['Q20','P2 twelve weeks','tuning-loop','Two telemetry/blind-test rounds: collect, summarize, convert to tuning tickets; lock target bands','tools/qa/telemetry_report.mjs; src/content/telemetry/thresholds.js; docs/qa/*','M','4.0','Q14,Q18','each metric in threshold table either in band or ticketed; decisions recorded','telemetry_report + review'],
 ['Q21','P2 twelve weeks','release-gate','One-command release gate: fast + e2e + perf + windows + pack + store + trailer; write .qa-release.json (commit, hashes) checked by pack.py','tools/qa/release.mjs; tools/sol/pack.py; npm run qa:release','M','2.5','Q13,Q16','release fails if any gate red or marker missing/stale; marker includes anchor hashes','npm run qa:release'],
 ['Q22','P2 twelve weeks','automation','Scheduled runner: nightly e2e + weekly full matrix; cross-platform browser path handling (CHROME/RSB_URL env)','tools/qa/nightly.sh; .github/workflows/qa.yml (optional)','M','2.5','Q13','nightly artifact published; fails notify; Windows packaging job separate','dry run 3 nights'],
 ['Q23','P2 twelve weeks','a11y-ux-qa','Integrate existing DOM/typography/motion/audio probes into the suite and baseline their outputs','tools/qa/ux.mjs; tools/hud-audit-probe.js; tools/motion-landing-probe.js; tools/sound/check.mjs','M','2.0','Q13','existing probe outputs archived; thresholds encoded; regressions fail','node tools/qa/ux.mjs'],
 ['Q24','P2 twelve weeks','privacy','Telemetry privacy review + store content survey mapping + one-click clear verification','docs/PRIVACY-TELEMETRY.md; src/analytics.js','S','1.5','Q04,Q14','no PII fields in catalog (validator E008); no network; disclosure text reviewed','privacy checklist + request log test'],
 ['Q25','P2 twelve weeks','authoring-ux','Writer preview: render day cards/contracts in a dev page with validator errors inline; optional hot reload','tools/qa/preview.mjs; qa_boot.html?view=content','M','2.5','Q01,Q08','writer edits src/content/*.js and sees errors + rendered card without full game boot','manual demo + unit'],
 ['Q26','P2 twelve weeks','evidence','Final acceptance audit: refresh EVIDENCE_LEDGER/VERIFICATION anchors and capture one green qa:release log','tools/logs/qa/<run>/; anchor-hash anchors','S','2.0','Q21','all anchors match; ledger points at stored summary.json; reviewer sign-off','anchor-hash --check + qa:release'],
]
write_csv('backlog.csv', backlog_header, backlog)

# ---------------- save registry ----------------
save_header = ['key','version','writer_file_lines','reader_file_lines','shape','validation_today','migration_plan']
saves = [
 ['rsb.sol.v2','v2','src/main.js:524-534 (storeRun -> saveGame); src/expedition.js:29','src/expedition.js:22-28; src/main.js:536-570 (restoreRun)','{version:2,time,pose[3],power,day,rigs[],stats,fieldPin,leak,complete,pinned,samples[][3],film[],dust,contracts,weather{15 fields}}','version===2, arrays, finite time/power/day, pose len 3, |pose|<=RIM.face+1 (expedition.js:24-26); nested contracts/weather unchecked','v3 envelope; split nested contracts to single owner; weather sub-schema; golden v2 fixture'],
 ['rsb.contracts.v2','v2','src/contracts.js:88 (saveContracts)','src/contracts.js:80-86 (loadContracts), 82 version check','{version:2,sol,offers[3],active,credits,completed}','version===2 and offers is array; else resets to fresh board (data loss on version bump)','v3 + migrate v2 offers; export makeOffers for snapshot tests'],
 ['rsb.cargo.0..4','none','src/deliveries.js:45','src/deliveries.js:25','number (best score)','none','wrap as {v:1,score} via keyed registry; read old number as v0'],
 ['rsb.lap.0..2','none','src/expedition.js:60-63','src/expedition.js:58','{time,trace[][3],splits[]}','time>0 && Array.isArray(trace) (expedition.js:58)','v1 envelope; trace length cap (3600) validated'],
 ['rsb.lap.t8.0..2','none','src/expedition.js:57-63','src/expedition.js:58','same as rsb.lap.*','same as above','same as above'],
 ['rsb.nightshift.v1','v1','src/dispatch.js:68 (finishShift)','src/dispatch.js:13 (shiftBest)','number (best score)','Number() || 0','keep; add v2 envelope if score breakdown needed'],
 ['rsb.frontier.v1','v1','src/frontier.js:18-21,86-101','src/frontier.js:12-14','{sites: bitmask, score: number}','Number(records().sites)&15','v2 with rescue history'],
 ['rsb.landmarks.v1','none','src/frontier.js:23 (scanLandmark)','src/frontier.js:15-16 (landmarkMask)','number bitmask (3 landmarks)','mask & ((1<<len)-1)','wrap into rsb.frontier.v2'],
 ['rsb.passport','none','src/world/bays.js:6-15','src/world/bays.js:8-10','number bitmask (4 depots)','mask & 15','wrap into rsb.progress.v1'],
 ['rsb.hangar','none','src/ui/garage.js:8-18,88','src/ui/garage.js:8-14 (getAwards/isTruck/equipped)','{paint?:int, truck?:bool, 0..7?:bool}','equipped() guards LIVERIES[a.paint] && a[a.paint]','v1 envelope; explicit unlock map keyed by livery id'],
 ['rsb.mail','none','src/ui/letters.js:21-23 (and letter open flow)','src/ui/letters.js:22-24','number bitmask (6 letters)','mask & 63','v1 with read timestamps'],
 ['rsb.settings','none','src/ui/shell.js:163,167,172','src/ui/shell.js:13-18','{music,effects,assist,motion,fps,quality}','number() clamps 0..1; quality whitelist','v1 envelope; add telemetry opt-in flag'],
 ['rsb_lang','none','src/i18n.js:323','src/i18n.js:266','"zh" | "en"','exact match to "en" else zh','none (keep raw for backwards compat)'],
 ['rsb_muted','none','src/audio/audio.js:529; src/main.js:2789','src/audio/audio.js:61','"0" | "1"','=== "1"','none (keep raw)'],
 ['rsb.telemetry.v1 (new)','v1','src/analytics.js (new)','src/analytics.js (new)','{v:1,enabled,installId?,ring:[{e,t,p}],summary:{counters},bytes}','opt-in default off; ring<=512; bytes<=200KB; prop whitelist','new in slice P0'],
]
write_csv('save_registry.csv', save_header, saves)

# ---------------- budget model (aligned with d8/m5 accepted ledger) ----------------
shift_blocks = [
  ('R', 'radio', True, 1.00), ('B', 'systemic', False, 1.00), ('H', 'mission', True, 5.00),
  ('P', 'systemic', False, 3.00), ('W', 'systemic', False, 2.50), ('C', 'systemic', False, 3.50),
  ('X', 'systemic', False, 1.00), ('T', 'systemic', False, 2.50), ('L', 'systemic', False, 0.75),
  ('M', 'letter', True, 0.75),
]
assert abs(sum(b[3] for b in shift_blocks) - 21.0) < 1e-9
assert abs(sum(b[3] for b in shift_blocks if b[2]) - 6.75) < 1e-9
bookends = {'pro': 12.0, 'fin1': 20.0, 'fin2': 20.0, 'fin3': 20.0, 'epi': 12.0}
shift_total_min = 21 * 21.0
bookend_total_min = sum(bookends.values())
mainline_min = shift_total_min + bookend_total_min
hw_shift = 21 * 6.75
hw_main = hw_shift + bookend_total_min
side_min = 967.8
side_hw = 60.0
total_min = mainline_min + side_min
total_hw = hw_main + side_hw
model = {
 'schema': 'rsb.budget-model.v2',
 'source': 'd8/m5 content_ledger.json (accepted)',
 'assumptions': {
   'acts': 3, 'shifts_per_act': 7, 'shifts': 21, 'shift_minutes': 21.0,
   'sol_seconds': 1200, 'sol_clock_scale': 4,
   'shift_blocks_minutes': {b[0]: {'kind': b[1], 'handwritten': b[2], 'minutes': b[3]} for b in shift_blocks},
   'bookends_minutes': bookends,
   'side_units_minutes': {'contracts_150': 375.0, 'trials_15': 75.0, 'freight_shift_92': 71.8, 'rescue_16': 40.0,
                          'landmarks_24': 36.0, 'rig_lab': 90.0, 'collection': 70.0, 'city_pulse': 100.0,
                          'character_lines_6': 60.0, 'sandbox': 50.0, 'total': side_min},
   'handwritten_total_minutes': {'mainline': hw_main, 'side': side_hw, 'all': total_hw},
   'zh_chars_total': 54292, 'zh_chars_per_authored_minute': 190,
 },
 'totals': {
   'shift_minutes': shift_total_min, 'bookend_minutes': bookend_total_min,
   'mainline_minutes': mainline_min, 'mainline_hours': round(mainline_min/60, 2),
   'total_minutes': total_min, 'total_hours': round(total_min/60, 2),
   'handwritten_mainline_minutes': hw_main, 'handwritten_share_mainline': round(hw_main/mainline_min, 4),
   'handwritten_total_minutes': total_hw, 'handwritten_share_total': round(total_hw/total_min, 4),
   'dilution': round(total_min/mainline_min, 2),
 },
 'formulas': {
   'shift_budget': 'sum(beat.est_seconds) == 21*60 (±5%)',
   'mainline_minutes': '21*21.0 + 84 = 525',
   'handwritten_share_mainline': '(21*6.75 + 84) / 525 = 0.430',
   'handwritten_share_total': '(225.75 + 60.0) / 1492.8 = 0.1914',
   'reading_time_min': 'cjk_chars/300 + en_words/200',
   'contract_universe': 'sum_t P(|pool_t|, k_t) * |modifiers_t| * |tags_t| ; require deduped >= 200 (target 240)',
   'telemetry_bytes': 'ring 512 * ~180 B = 92 KB; cap 200 KB; flush summary counters every 30 s',
 },
 'contract_universe_example': {'templates': 12, 'modifiers': 8, 'story_tags': 5, 'raw_combinations': 102240, 'require_deduped_min': 200, 'target_deduped': 240},
}
(HERE/'budget_model.json').write_text(json.dumps(model, ensure_ascii=False, indent=2), encoding='utf-8')
print('wrote telemetry_events.csv (%d), qa_matrix.csv (%d), backlog.csv (%d), save_registry.csv (%d), budget_model.json' % (len(telemetry),len(qa),len(backlog),len(saves)))
print(json.dumps(model['totals'], indent=2))
