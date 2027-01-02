# Run one village across multiple sessions

## Start an overnight experiment

1. Open **Start.command** on Mac or **Start-Windows.cmd** on Windows. On Mac, keep the computer plugged in and the lid open. The launcher uses `caffeinate` to prevent idle sleep.
2. Choose **1** for local SmolLM, **2** for Codex or **3** for Codex with longer memory. These choices create new villages. To continue an existing village, go straight to option **4**.
3. Enter the year to reach. For a planned break after year 100, enter **100**. For an open-ended overnight session you can enter **1000** and stop early. Each year has 12 monthly turns. Each living villager makes one decision per turn.
4. Find the **mode and seed** in **4 · Saved experiments**. They identify the experiment together. For example, seed 44 in `codex-large` and seed 44 in `smol` are different experiments.
5. During generation the terminal shows one tick per villager. Open `runs/latest.html` to see the replay and Codex model settings. The launcher opens the replay when the target is reached or the village dies out.

## Stop, watch and continue

1. To stop early, press **Control+C** once in the Terminal window running Founders. Let it finish saving. The same saved progress is available after a Codex usage limit or connection failure. Wait until service is available before resuming.
2. Reopen the launcher if necessary. Choose **4 · Saved experiments**. The most recently modified saves appear first. Select the list number beside your mode and seed. List numbers can change.
3. Press **W** to watch the replay in a browser. Playback uses no model calls. The timeline includes all completed turns from the beginning. Drag it to revisit a specific month. Pausing or closing the browser only affects playback.
4. Return to Terminal. Press **C** and enter the **absolute target year**. You can repeat these steps as often as needed. If you closed Terminal, reopen the launcher and choose **4** again.
5. The next session uses the same folder and extends the same timeline. Refresh an open browser tab to see newly saved months. The previous replay file is replaced after each completed turn. Copy the HTML elsewhere before continuing if you want to keep a separate snapshot of a particular ending.

| Last completed turn | Enter | First new turn | Last planned turn | New turns |
| --- | ---: | --- | --- | ---: |
| December, year 100 | 150 | January, year 101 | December, year 150 | 600 |
| June, year 100 | 100 | July, year 100 | December, year 100 | 6 |
| December, year 150 | 200 | January, year 151 | December, year 200 | 600 |

The launcher shows the next turn and minimum target year. Extinction ends generation permanently. Older annual saves continue with one turn per year. Legacy day recordings are available for viewing from the launcher.

## Parallel Codex decisions

Options 2 and 3 start up to 12 separate Codex calls immediately, including when you resume. Each villager gets their own prompt and memory from the same start of the month. Replies can arrive in any order. Founders saves each valid reply immediately and resolves the turn in the original villager order once everyone has answered.

Parallel calls can use your allowance faster. Each villager still needs one decision per month. If you press **Control+C**, allow active calls to finish or time out before reopening the village. Resuming skips every saved reply, even if an earlier villager hasn't answered yet.

## If Codex stops responding

Founders retries a timeout, temporary CLI error or invalid reply after 5, 15, 45, 120 and 300 seconds. Only the outstanding villager is retried. A failed request may still consume usage. Press **Control+C** to stop waiting. Confirmed usage limits, sign-in failures and unsupported settings pause the run for manual recovery.

Look in `runs/<seed>/<mode>/recovery.log` for the time, villager, request number and failure category. After correcting the problem, choose **4**, select the same seed and mode, press **C** and enter the target year again. Saved decisions are reused. The simulator never fills in a missing Codex vote automatically.

When updating a partially completed monthly experiment, the first decision of the month determines which work rules apply to the rest of that month. New work assignments begin with the next full month. Previously recorded actions remain part of the replay.

## Replay locations and recovery

- On Mac, open `runs/latest.html` in Finder or use `open runs/latest.html` from the project directory. This shortcut can change when another experiment starts or resumes.
- The permanent replay for an experiment is `runs/<seed>/<mode>/replay.html`. The saved experiments menu shows its full local URL. You can open the file during generation after the first complete turn.
- **R** rebuilds the selected replay with the current viewer and opens it. Use this for an older viewer, a missing file or an interrupted write. Stop generation first so the experiment lock is available. If no turn has finished yet, use **C** to complete the first turn.
- The world checkpoint includes the population, pending births, histories and settlement state. Individual decision files let Founders reuse replies saved during an incomplete month. A request interrupted before its reply was saved may be sent again and consume usage. Only completed months appear in the replay.
- For a resumable backup, stop generation and copy the entire `runs/<seed>/<mode>/` folder, including `world.json` and the individual decisions. Founders automatically clears private model copies on exit and recreates them when needed. Option **5** clears leftover copies from idle runs. Keep the original folder layout when restoring. A standalone HTML copy is sufficient for watching. Only one process can generate a given experiment at a time.

## Model and reasoning effort

For a fresh Codex village, Founders reads the top-level `model` and `model_reasoning_effort` from `~/.codex/config.toml`, or from `config.toml` under `CODEX_HOME` if set. The launcher uses separate Codex CLI processes for decisions. A selection made only in a chat does not control those processes.

To request Luna Medium for a fresh village on Mac, launch from the project directory with the following command and choose **2** or **3**. The model and effort must be available to your account.

```bash
FOUNDERS_MODEL=gpt-6-luna FOUNDERS_EFFORT=medium bash Start.command
```

The two environment variables override the corresponding settings for new experiments. Founders records the selection before the first decision. Each Codex decision requests the saved model and explicit effort, including after resuming. Check the saved experiments menu, replay header or villager details for the selected settings.

**CLI default** means no explicit effort was configured. **CLI default (unrecorded)** means an older experiment did not save an effort. In either case the CLI chooses the level, which may change between versions. The display reports the requested setting. It cannot determine the actual effort used by earlier calls. If the saved model or effort is unavailable, the experiment stops with its progress preserved.

## Terminal commands on Mac

From the checkout, select the existing mode and seed. These examples use long-memory Codex seed 44. Replace both values with those shown for your own experiment.

```bash
cd ~/Projects/Founders
open runs/44/codex-large/replay.html
```

To continue to the end of year 150 and prevent idle sleep during generation, run

```bash
caffeinate -i python3 -B run.py codex-large --resume --seed 44 --until 150
```

To rebuild the replay without generating any decisions, run

```bash
python3 -B run.py codex-large --seed 44 --replay-only
open runs/44/codex-large/replay.html
```

On Windows use `py -3` in place of `python3`, omit `caffeinate -i` and open the HTML file from Explorer. The `--resume` flag requires an existing checkpoint. The `--years` flag starts a fresh experiment. The `--until` value always specifies the target year.
