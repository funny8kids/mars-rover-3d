## ④ m12 plan conflicts & R7 placeholder avoidance (m15)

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

