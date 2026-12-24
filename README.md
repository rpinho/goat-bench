# GOAT-BENCH: Match-Action Football Biomechanics Arena

Can frontier AI models identify the football GOAT purely from real match-action pose kinematics, without knowing the players' names?

## Headline Findings (v5 Balanced Protocol)

- **Setup:** 8 all-time football legends (**Ronaldinho, Lionel Messi, Zinedine Zidane, Lamine Yamal, Neymar Jr, Ronaldo Nazário (R9), Cristiano Ronaldo, Kylian Mbappé**) x **2 visually verified high-resolution match-action clips each** (`118-193 px` median torso height, zero celebrations/defenders/intro graphics).
- **Confounder Controls:** Every track is resampled onto a **uniform 25 Hz time grid** (identical 280 ms Savitzky-Golay filter, eliminating 60 fps vs 25 fps derivative bias), **equal per-clip weighted**, **swap-invariant** (`unwrap(2*theta)/2`), **2D side-profile conditioned** (`hip_width >= 0.20 * torso_len`), normalized by each player's torso length, and paired with **height-independent knee crouch (`Knee P25 deg`)**.
- **Blind Frontier Vote (`Player A-H`, no names, no frame counts):** **Ronaldinho won 12/12 unanimously** across 7 frontier labs (Anthropic, OpenAI, Google, xAI, Meta, Zhipu, Moonshot).
- **Unblinded Frontier Vote (exact same table + player names):** **11/12 stuck with Ronaldinho**. The **only model that flipped to Lionel Messi** once the names appeared was China's **GLM-5.4** (Zhipu AI).

![Blind vs Unblinded 12-Model Vote](figures/goat_v5_chart_1_votes.png)

## Measured Biomechanical Superpowers

| Legend | Med Torso | Hip Feint Med | Hip Snap P90 | Torso Twist | CoG Height | Knee Crouch (height-free) | Forward Lean | Stride Envelope | Foot Burst P85 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Ronaldinho** | 142 px | 74.1 deg/s | **243.9 deg/s** | 8.0 deg | 1.23 | 113.8 deg | 17.7 deg | **1.60** | **19.1** |
| **Lionel Messi** | 163 px | **83.7 deg/s** | 165.8 deg/s | 6.1 deg | **1.18** | 127.8 deg | 17.1 deg | 1.15 | 17.4 |
| **Lamine Yamal** | 167 px | 20.2 deg/s | 140.0 deg/s | **14.4 deg** | 1.26 | **105.9 deg** | 19.7 deg | 0.52 | 8.4 |
| **Zinedine Zidane** | 193 px | 74.7 deg/s | 186.3 deg/s | 6.4 deg | 1.31 | 113.7 deg | **28.1 deg** | 1.54 | 18.9 |
| **Neymar Jr** | 118 px | 53.9 deg/s | 151.5 deg/s | 6.8 deg | 1.45 | 128.7 deg | 20.8 deg | 1.21 | 18.8 |
| **Ronaldo (R9)** | 175 px | 36.6 deg/s | 99.4 deg/s | 4.6 deg | 1.64 | 140.9 deg | 14.1 deg | 1.58 | 16.6 |
| **Cristiano Ronaldo** | 145 px | 42.8 deg/s | 134.5 deg/s | 4.8 deg | 1.37 | 126.8 deg | 14.5 deg | 1.25 | 14.3 |
| **Kylian Mbappé** | 144 px | 23.6 deg/s | 50.1 deg/s | 7.3 deg | 1.62 | 157.7 deg | 9.7 deg | 1.27 | 17.2 |

![Biomechanical Superpowers](figures/goat_v5_chart_2_superpowers.png)

## Reproducibility & Caveats
- Raw broadcast videos are not redistributed; all derived uniform-25 Hz kinematic tables and 12-model raw JSON verdicts are committed under `results/`.
- 2D broadcast monocular pose estimation measures projected kinematics rather than 3D optical motion capture; camera angle and play-type mix (1v1 dribble vs open-field sprint) remain real-world broadcast constraints mitigated by torso normalization, 2D hip-width conditioning, and multi-clip equal weighting.

*AI assistance disclosure: Pose extraction, confounder audits, chart generation, and benchmark orchestration were conducted with AI coding and analysis assistants under human supervision and frame-by-frame visual QC.*
