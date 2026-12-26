# GOAT-BENCH NFL (Sport #5): Prior Art & Pre-Registered Ground-Truth Consensus

## 1. Prior Art Survey

### 1.1 Open-Source NFL Analytics & Play-by-Play Frameworks
- **`nflverse` / `nflfastR` (Baldwin & Carl, 2020–2026):** Open-source NFL play-by-play repository (`github.com/nflverse/nflverse-data`) providing Expected Points Added per play (`EPA/play`), Completion Percentage Over Expected (`CPOE`), air yards, and pressure-adjusted passing metrics from 1999 through the current season.
- **Pro-Football-Reference Era-Adjusted Passing Indices (`ANY/A+`, `Rate+`, `Cmp%+`, `TD%+`, `INT%+`, `Sack%+`):** Standardized index scores where `100` equals the 3-year league average for that exact season and `15` points equals `+1 SD`. Crucially, era-adjusted indices allow apples-to-apples comparison between 1980s/1990s legends (Joe Montana, Dan Marino, Steve Young, John Elway) playing under pre-2004 Ty Law/defensive-contact rules and modern passing-era stars (Tom Brady, Peyton Manning, Drew Brees, Aaron Rodgers, Patrick Mahomes, Lamar Jackson).
- **Pro-Football-Reference Hall of Fame Monitor (HOFm):** Weighted composite of Approximate Value (AV/wAV), First-Team All-Pros, MVPs, Pro Bowls, and championship starter multipliers (`100` = average HOFer; Brady ~263, Manning ~258, Rodgers ~203, Brees ~140+, Montana ~158, Marino ~145, Elway ~150, Young ~118, Mahomes climbing rapidly at historic pace).
- **QB Throwing Biomechanics Literature:** Fleisig et al. (*Am J Sports Med*, 1996; *Sports Biomechanics*) and Rash & Shapiro (1995) establish the core 3D kinematic determinants of quarterback throwing: pelvis-trunk axial separation ("X-factor" hip-shoulder torque), throwing-arm shoulder internal rotation / elbow extension peak angular velocity, high release point, base/trunk stability under pocket pressure, and lateral pocket escapability / scramble burst.

### 1.2 Public Consensus NFL QB GOAT Rankings
Synthesizing major independent consensus panels (*The Athletic* Top 100, *ESPN* All-Time QB Rankings, *NFL Network* Top 100 All-Time Team, and PFR Hall of Fame Monitor):
- **Mount Rushmore (Top 4):** Tom Brady (#1 universal), Joe Montana (#2/#3), Peyton Manning (#2/#3), Patrick Mahomes (#4, already consensus Top-4/5 on historic 3-SB / 2-MVP / #1 playoff EPA pace).
- **Next 5 Hall-of-Fame Legends:** Aaron Rodgers (4x MVP, all-time TD/INT ratio), Dan Marino (1984 150 ANY/A+ passing revolution), Drew Brees (all-time accuracy/volume, 1 SB), John Elway (2 SBs, 5 appearances, elite arm + mobility), Steve Young (2x MVP, highest pre-Mahomes era-adjusted ANY/A+ & dual-threat pioneer).
- **Modern Dual-Threat Stress-Test Contrast:** Lamar Jackson (2x+ MVP, historic QB rushing production + 2024 147 ANY/A+ passing peak, vs. lower playoff efficiency and shorter career — ideal blind-vs-named reputation-flip probe!).

## 2. Pre-Registered 5 Consensus Categories (`data/gt_consensus_nfl.json`)

| Category | Description | Pre-Registered 1-to-10 Consensus Ranking |
|---|---|---|
| `overall_goat` | Greatest all-around NFL QB | Brady, Montana, Manning, Mahomes, Rodgers, Marino, Brees, Elway, Young, Lamar |
| `arm_talent_physics` | Pure arm talent & passing physics | Mahomes, Rodgers, Marino, Elway, Manning, Brady, Brees, Young, Montana, Lamar |
| `mobility_escapability` | Mobility & pocket escapability | Lamar, Young, Mahomes, Elway, Rodgers, Montana, Brady, Brees, Manning, Marino |
| `peak_efficiency` | Peak & era-adjusted passing efficiency (`ANY/A+`, `EPA/play`) | Mahomes, Young, Rodgers, Manning, Montana, Marino, Lamar, Brees, Brady, Elway |
| `playoff_clutch` | Playoff & clutch dominance (SBs, Playoff ANY/A, 4QC/GWD) | Brady, Montana, Mahomes, Elway, Manning, Brees, Rodgers, Young, Marino, Lamar |

## 3. Anti-Leakage & Verification Protocol
1. **Zero-Leakage Blind Table:** Models receive ONLY standardized z-scores across `Player A..J` (shuffled across 5 independent seeds) with neutral physical/statistical column definitions — zero names, zero teams, zero eras, zero Super Bowl counts or MVP counts.
2. **Real 3D Pose Kinematics:** 100–120 real-time (zero slow-mo) HD throwing/pocket/scramble clips extracted via YOLO + MediaPipe 3D world-space pose with QB Target Re-ID, `MedTorsoPx >= 75 px`, Savitzky-Golay smoothing, visual contact-sheet QC, `LOO-Video >= 0.90`, and cross-QB ANOVA `p < 0.05`.
3. **Unblinded Reputation-Flip Control:** Exact same z-score table with real names revealed across 3 shuffled seeds to quantify prestige bias (e.g., Brady/Montana/Manning prestige lift vs. Lamar/Young/Marino blind physics).
