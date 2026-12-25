# GRANDEUR-SCORECARD — RED STARBASE R7 → R8 (m15)

Metric model: eye height 3.0 m; in view = silhouette centre azimuth within ±60° of the view heading; **angular silhouette area** = Σ over in-view counted megastructures of `width_deg × top_deg` [deg²]; **max elevation** = max `top_deg`; **layer bands** = how many of the five height bands 250–350 / 400–470 / 500–720 / 780–950 / 1100+ hold an in-view structure top; **elev≥15°** = in-view structures with `top_deg ≥ 15°`.

Rows: the 6 canonical viewpoints (START, hub, SITE_N/E/S/W) + the 4 cardinal hub directions (hub_N/E/S/W from (0,0)). `hub` = best of 12 overlapping 120° sectors (30° step) by maximum angular area. Counted megastructures only (R7 hero+mega silhouettes; R8 ring/giants; R7 props, airships and escorts excluded, same as the R7 plan's `counted` flag).

R8 source: `.ultramath/smy2ic203/m12/out/round8_plan.json`

## R7 baseline — `docs/g0a-refs/round7/out/megacity_plan.json`

| view | fwd° | in-view | area deg² | max elev° | bands | elev≥15° | occupied bands |
|---|---:|---:|---:|---:|---:|---:|---|
| START | 180 | 11 | 1874.2 | 31.9 | 2 | 11 | 250-350,500-720 |
| hub | 30 | 14 | 4477.7 | 33.3 | 3 | 9 | 250-350,400-470,500-720 |
| SITE_N | -90 | 9 | 3172.8 | 76.9 | 3 | 9 | 250-350,400-470,1100+ |
| SITE_E | 0 | 10 | 6282.3 | 39.4 | 3 | 8 | 250-350,400-470,500-720 |
| SITE_S | 90 | 9 | 2401.2 | 33.2 | 2 | 8 | 250-350,400-470 |
| SITE_W | 180 | 9 | 2430.5 | 36.5 | 2 | 9 | 250-350,500-720 |
| hub_N | -90 | 11 | 2607.8 | 73.7 | 3 | 11 | 250-350,400-470,1100+ |
| hub_E | 0 | 12 | 3947.2 | 33.3 | 3 | 8 | 250-350,400-470,500-720 |
| hub_S | 90 | 13 | 2252.4 | 32.1 | 3 | 9 | 250-350,400-470,500-720 |
| hub_W | 180 | 13 | 2378.3 | 32.1 | 3 | 13 | 250-350,400-470,500-720 |
| **mean (10 rows)** | | | **3182.4** | | | | |
| **mean (6 canonical)** | | | **3439.8** | | | | |

R7 summary: mean10 **3182.4 deg²**, mean6 **3439.8 deg²**, max elevation **76.9°** (SITE_N), max bands **3** (hub).

## R8 — `.ultramath/smy2ic203/m12/out/round8_plan.json`

Silhouettes: 64 counted of 66 (arch×1; arcology_a×2; arcology_b×1; flagship×4; gate×1; holotower×1; megablocks×10; pyramid×1; refinery×1; rimwall×6; skyring×18; spire×1; stadium×1).
droppedSkyline (13): sky_tower_00, sky_tower_01, sky_tower_02, sky_tower_04, sky_tower_05, sky_tower_08, sky_tower_10, sky_tower_11, sky_tower_16, sky_tower_17, sky_tower_19, sky_tower_20, sky_tower_21

| view | fwd° | in-view | area deg² | Δ vs R7 | max elev° | bands | elev≥15° | occupied bands |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| START | 180 | 21 | 28044.2 | ×14.96 | 73.0 | 3 | 21 | 250-350,400-470,500-720 |
| hub | 210 | 23 | 28703.9 | ×6.41 | 73.7 | 4 | 23 | 250-350,400-470,500-720,1100+ |
| SITE_N | -90 | 15 | 26861.2 | ×8.47 | 76.9 | 4 | 15 | 250-350,400-470,500-720,1100+ |
| SITE_E | 0 | 11 | 13339.8 | ×2.12 | 46.4 | 2 | 9 | 250-350,500-720 |
| SITE_S | 90 | 14 | 15404.1 | ×6.42 | 61.1 | 3 | 13 | 250-350,400-470,780-950 |
| SITE_W | 180 | 14 | 16214.1 | ×6.67 | 55.3 | 3 | 14 | 250-350,400-470,500-720 |
| hub_N | -90 | 20 | 14736.9 | ×5.65 | 73.7 | 4 | 20 | 250-350,400-470,500-720,1100+ |
| hub_E | 0 | 21 | 8884.5 | ×2.25 | 36.3 | 3 | 17 | 250-350,400-470,500-720 |
| hub_S | 90 | 23 | 9749.6 | ×4.33 | 52.9 | 4 | 21 | 250-350,400-470,500-720,780-950 |
| hub_W | 180 | 24 | 26734.4 | ×11.24 | 72.6 | 3 | 24 | 250-350,400-470,500-720 |
| **mean (10 rows)** | | | **18867.3** | **×5.93** | | | | |
| **mean (6 canonical)** | | | **21427.9** | **×6.23** | | | | |

## Acceptance targets (R8)

| target | R7 | R8 | requirement | verdict |
|---|---:|---:|---|---|
| T1 mean angular area (10 rows) | 3182.4 | 18867.3 | ≥ 1.8×R7 = 5728.3 | PASS |
| T2 max elevation | 76.9° | 76.9° (SITE_N) | ≥ 45° | PASS |
| T3 layer bands (best view) | 3 (hub) | 4 (hub) | ≥ 4 | PASS |

Overall: **PASS**

Stretch checklist (informational):

| view | area×R7 | max elev ≥45° | bands ≥3 |
|---|---:|---|---|
| START | ×14.96 | yes (73.0°) | yes (3) |
| hub | ×6.41 | yes (73.7°) | yes (4) |
| SITE_N | ×8.47 | yes (76.9°) | yes (4) |
| SITE_E | ×2.12 | yes (46.4°) | no (2) |
| SITE_S | ×6.42 | yes (61.1°) | yes (3) |
| SITE_W | ×6.67 | yes (55.3°) | yes (3) |
| hub_N | ×5.65 | yes (73.7°) | yes (4) |
| hub_E | ×2.25 | no (36.3°) | yes (3) |
| hub_S | ×4.33 | yes (52.9°) | yes (4) |
| hub_W | ×11.24 | yes (72.6°) | yes (3) |

## m12 plan conflicts

### A. New rings vs R7 placeholder table (brief-level, independent of the plan)

Rimwall ring r=440, 12 chord segments az=15°+30k (chord 228 m tangential, 48 m deep, buttress towers +8 m inward → radial band 408–464 m); skyring r=264 y=96 (band 256–272 m, 6 piers r=14 m).
R7 placeholders: 9 giant circles + 20 preserved skyline towers + holo-ad props (billboard_c moved 455→392, light_pylon outer 480→492 as in the R8 brief).

| ring | seg / az | other | kind | overlap m |
|---|---|---|---|---:|
| rimwall | 0 (az 15) | refinery | giant | 135.3 |
| rimwall | 1 (az 45) | refinery | giant | 73.4 |
| rimwall | 2 (az 75) | gate | giant | 22.7 |
| rimwall | 11 (az 345) | refinery | giant | 39.9 |

- **rimwall segments in conflict** (az): 15, 45, 75, 345
- **rimwall segments clear** (az): 105, 135, 165, 195, 225, 255, 285, 315 (8 / 12)
- skyring band / piers conflict rows: 0

### B. m12 round8_plan.json decisions

- instances: **140**; droppedSkyline: **13** → sky_tower_00, sky_tower_01, sky_tower_02, sky_tower_04, sky_tower_05, sky_tower_08, sky_tower_10, sky_tower_11, sky_tower_16, sky_tower_17, sky_tower_19, sky_tower_20, sky_tower_21
- rimwall instances: 6 at az 105.0, 135.0, 165.0, 255.0, 285.0, 315.0
- ring instances: mega_rimwall#*=6, mega_skyring#skyring_pier=6, mega_skyring#skyring_span=12

| consistency check | verdict | detail |
|---|---|---|
| mega_rimwall#* radius 425.0/440.0 | PASS | r in [425.0, 425.0] over 6 instances |
| mega_rimwall#* y=0 | PASS | y in [0.0, 0.0] |
| mega_rimwall axis ry=-theta-pi/2 | PASS | max |d ry| = 0.0000 rad over 6 |
| mega_skyring#skyring_span radius 255.0/264.0 | PASS | r in [255.0, 255.0] over 12 instances |
| mega_skyring#skyring_span y=96 | PASS | y in [96.0, 96.0] |
| mega_skyring axis ry=-theta-pi/2 | PASS | max |d ry| = 0.0000 rad over 12 |
| mega_skyring#skyring_pier radius 255.0/264.0 | PASS | r in [255.0, 255.0] over 6 instances |
| mega_skyring#skyring_pier y=0 | PASS | y in [0.0, 0.0] |
| mega_skyring axis ry=-theta-pi/2 | PASS | max |d ry| = 0.0000 rad over 6 |
| residual 3D overlaps | FAIL | 3 height-overlapping bbox overlaps (>0.05 m; >0.5 m for props); 18 ground-projection only (vertically clear) |

**Residual height-overlapping bbox overlaps in the m12 plan** (3) — measured node-local bbox proxies:

| a | b | kind | overlap m | y span a | y span b |
|---|---|---|---:|---|---|
| stadium[mega_stadium] | light_pylon_07[prop] | r8-r7prop | 22.3 | -45–401 | 0–51 |
| holotower[mega_holotower] | light_pylon_05[prop] | r8-r7prop | 12.5 | -45–430 | 0–48 |
| pyramid[mega_pyramid] | light_pylon_03[prop] | r8-r7prop | 9.8 | -55–840 | 0–59 |

<details><summary>Ground-projection-only bbox overlaps (vertically clear, informational): 18</summary>

| a | b | kind | overlap m | y span a | y span b |
|---|---|---|---:|---|---|
| rimwall_10[mega_rimwall] | mothership_a_1[mega_flagship] | r8-r8 | 47.8 | -50–188 | 302–458 |
| rimwall_09[mega_rimwall] | mothership_a_1[mega_flagship] | r8-r8 | 43.7 | -50–184 | 302–458 |
| rimwall_08[mega_rimwall] | mothership_a_1[mega_flagship] | r8-r8 | 32.7 | -50–188 | 302–458 |
| skyring_span_04[mega_skyring] | mothership_a_2[mega_flagship] | r8-r8 | 16.0 | 96–105 | 392–548 |
| skyring_span_05[mega_skyring] | mothership_a_2[mega_flagship] | r8-r8 | 16.0 | 96–105 | 392–548 |
| skyring_span_09[mega_skyring] | mothership_a_1[mega_flagship] | r8-r8 | 13.6 | 96–105 | 302–458 |
| skyring_span_10[mega_skyring] | mothership_a_1[mega_flagship] | r8-r8 | 13.3 | 96–105 | 302–458 |
| mothership_a_1[mega_flagship] | neon_arch_03[prop] | r8-r7prop | 10.4 | 302–458 | 0–59 |
| skyring_span_00[mega_skyring] | skyring_pier_00[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| skyring_span_02[mega_skyring] | skyring_pier_02[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| skyring_span_04[mega_skyring] | skyring_pier_04[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| skyring_span_06[mega_skyring] | skyring_pier_06[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| skyring_span_08[mega_skyring] | skyring_pier_08[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| skyring_span_10[mega_skyring] | skyring_pier_10[mega_skyring] | r8-r8 | 10.2 | 96–105 | -45–96 |
| mothership_a_1[mega_flagship] | billboard_c_01[prop] | r8-r7prop | 8.7 | 302–458 | 0–75 |
| mothership_a_2[mega_flagship] | billboard_a_03[prop] | r8-r7prop | 8.5 | 392–548 | 0–73 |
| mothership_a_1[mega_flagship] | billboard_a_05[prop] | r8-r7prop | 7.4 | 302–458 | 0–63 |
| mothership_a_1[mega_flagship] | billboard_b_03[prop] | r8-r7prop | 7.0 | 302–458 | 0–97 |

</details>

