# Founders on Mac

**Try the 3D view immediately** by opening **Watch-3D.command** on Mac, or run `python3 showcase.py` (`py -3 showcase.py` on Windows). This scripted demo needs no Ollama or Codex account. Press **B** to jump to a battle, click a villager to follow, scroll to zoom and press **Q / E** to rotate. [See the controls, dialogue and army rules](MECHANICS.md#watching-the-island).

**Watch the story** with **Chapters → Play highlights**. The director follows the action and narrates from the recorded history. **N** skips to the next scene. **Read aloud** uses an installed English voice at 1× or slower. Thought bubbles appear occasionally in director mode or close up. Music and effects have separate switches. Use **Newspaper** and **Historic map** to browse the recorded years. **Home** returns to the director.

Use the normal launcher for new AI experiments. Existing HTML recordings are standalone snapshots. To rebuild an old replay with the new viewer, target an already completed year, for example `python3 run.py smol --seed 42 --until 1` for an existing SmolLM seed 42 with at least one completed year. This preserves the recorded rules and choices.

## Parallel Codex decisions

Options 2 and 3 start up to 12 separate Codex calls immediately, including when you resume. Each villager gets their own prompt and memory from the same start of the month. Replies can arrive in any order. Founders saves each valid reply immediately and resolves the turn in the original villager order once everyone has answered.

Parallel calls can use your allowance faster. Each villager still needs one decision per month. If you press **Control+C**, allow active calls to finish or time out before reopening the village. Resuming skips every saved reply, even if an earlier villager hasn't answered yet.

## Overnight play and recovery

For a fresh long-memory experiment, select **3** and enter **1000**. Check the model in the replay header. Each living villager uses one Codex decision per month. A 1,000-year run has up to 12,000 turns. A thousand years is the target, and usage limits or extinction can end the run sooner.

After the first complete month, open `runs/latest.html` in your browser or run `open runs/latest.html` on Mac. This shortcut points to the most recently started or resumed local or Codex experiment with a completed month. Refresh the replay tab to see new months. No web server is required.

Press **Control+C** once to stop. If Codex fails or hits a usage limit, the same checkpoint remains available. Each completed month replaces the world and the standalone replay. Decisions from the unfinished month stay on disk for resuming and are excluded from playback. If the run stops before month one finishes there is no new replay yet.

Choose **4 → Saved experiments**, pick the seed and mode, then **W** to watch or **C** to continue. Enter the year to reach. For example, enter **150** after year 100 to generate 50 more years. [Full instructions for saving, watching and continuing](CONTINUING.md).

## Quick start on an M5

1. Open Terminal in the Founders folder. For this checkout, run `cd ~/Projects/Founders`. For another location, type `cd `, drag the folder from Finder into Terminal and press Return.
2. Check `python3 --version`. Install [Python 3.9 or newer](https://www.python.org/downloads/macos/) if needed. No pip packages are required.
3. For local AI, install [Ollama](https://ollama.com/download/mac) in Applications and open it once. Accept the command-line link if prompted. [Ollama supports Apple silicon GPU acceleration on macOS Sonoma 14 and newer](https://docs.ollama.com/macos). A native Homebrew install also works.
4. Double-click **Start.command** or run `bash Start.command`. For offline setup checks use `bash Start.command --check`.
5. Select **1** for local SmolLM 135M, **2** for GPT via Codex or **3** for GPT via Codex with longer memory. Every village starts with two villagers each in Red, Blue and Gold. Enter the **total number of years**. Each of options 1–3 starts a fresh village in year 1. Entering 10 twice gives two separate experiments.

Extinction ends the run immediately. The launcher picks the first unused seed for that mode starting at 42 and keeps all previous results. Replays are in `runs/<seed>/<mode>/replay.html`. Press Enter at the year prompt to go back or at experiment selection to quit.

Keep the lid open. The launcher keeps the Mac awake during a run. Control+C stops it. To start fresh from Terminal use `python3 -B run.py smol --years 10`. The manual `--until` commands below can resume a specific seed. They default to seed 42 unless you supply `--seed`.

## Local model

Option **1** uses `smollm:135m`. The base download and six independent founder copies need about 644 MB of disk space in total.

## Storage

Local runs remove private model copies when villagers die and when the simulation finishes or stops normally, including Control+C. On resume, Founders recreates each private copy from the installed model or downloads it again if needed. Your saved decisions and replays stay available.

Choose **5 · Storage** to see how much space each experiment uses for private models. Type **CLEAN** to remove remaining copies from idle experiments after a crash or an older run. Press Enter to leave without deleting anything. This keeps the installed Ollama models and all saved games.

## Long experiments

Keep entering the duration in years. Each year runs from January through December, with one decision per villager each month. The replay shows both the year and month. Older annual saves keep their original clock. All six founders start at 20. A child arrives one year after two yes votes, begins working at 18 and usually lives to about 80. Each turn still has one action and dinner, with 12 seconds of animation at normal speed. The [settlement guide](MECHANICS.md) explains how houses, workshops and other buildings grow into cities.

For a fresh 1,000-year experiment, choose **1** and type **1000**, or use `python3 -B run.py smol --years 1000`. Extinction stops the run. Every local villager who acts gets a separate 92 MB weight copy. Copies are removed when villagers die, so 100 living villagers need roughly 9.2 GB. Start with a short test and monitor free disk space.

Other local experiments include `qwen` (Qwen3 0.6B), `qwen4`, `qwen8`, `qwen14` and `qwen32`. For example, run `python3 -B run.py qwen14 --years 3`. Older saves retain their original model and rules.

## SmolLM 135M on a 16 GB M5

Choose **1**, then enter the total years. Try **2** first. The launcher opens the replay automatically. For a fresh two-year experiment from Terminal use

```bash
caffeinate -i python3 -B run.py smol --years 2
```

SmolLM runs locally without an API key. Founders uses the installed `smollm:135m` model or downloads it on first use. Each villager gets separate files and a private Ollama process. Founders runs up to eight villagers in parallel with one inference thread each. On a 16 GB Mac, automatic mode keeps up to 16 private models ready for the next turn. The eight concurrent requests share the GPU. Keeping extra models warm avoids reloads as the village grows. The model budget leaves room for macOS, the simulation and light work in other apps. Memory use varies with the size of your history.

When macOS signals memory pressure, Founders reduces the pool. At critical pressure it finishes or releases outstanding work, closes the private models and waits. It resumes automatically with one worker and gradually restores capacity as pressure clears. Valid replies are saved individually, so resuming the month only requests missing replies. If the pressure signal is unavailable, the pool stays at four models or fewer.

Leave the worker setting unset for automatic mode. A number in `runs/smol-workers.txt` or `--workers` limits both concurrent requests and warm models. To reduce load, use `python3 -B run.py smol --years 2 --workers 2 --threads 2`. Set `--workers 1` for sequential decisions. You can change both settings when resuming.

Allow **92 MB of additional disk space per villager** who takes a turn, starting at **552 MB per experiment** for the six founders. During a run the copies live under `runs/<seed>/smol/models/`. Watch free disk space as the village grows. The standalone `runs/<seed>/smol/replay.html` works without those files.

## GPT with ChatGPT sign-in

Install the [Codex CLI](https://developers.openai.com/codex/cli/) and run `codex login` with ChatGPT. Check `codex login status`. Options **2** and **3** require ChatGPT sign-in and never fall back to API billing. Each living villager sends a separate game prompt to [Codex](https://developers.openai.com/codex/noninteractive/) each month. [Plan limits](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) apply. Start with one year and check usage, especially if extra credits are enabled.

Founders saves the top-level `model` and `model_reasoning_effort` from `~/.codex/config.toml` when starting a village. A chat-only model change has no effect. Override these with `FOUNDERS_MODEL` and `FOUNDERS_EFFORT` for new runs. Resuming reuses the saved model and any explicit effort. Older saves used the CLI default and have no recorded effort. If the selected model is unavailable, the run stops.

Press **Ctrl+C** to stop. Choose option 4 and select the experiment to resume. A decision interrupted before saving may consume usage and run again. Options 1–3 start fresh. Option 4 opens saved experiments.

Option **2** uses two personal memories per turn. Option **3** includes seven months of personal memory and a village census, with up to 340 villagers including reserved births. At capacity that can mean 340 Codex sessions per month.

## 1 · Order for filming day

| When | Task | Check before continuing |
|---|---|---|
| First 15–30 minutes | Unzip, install, rehearse | Tests pass and the browser plays the demo |
| Next | Local 10-year pilot | Memory pressure is green, decisions are visible |
| Then | Codex one-year pilot | Up to 24 GPT decisions, check Codex usage |
| After both pilots | Finish local and Codex to year 100 or extinction | Check the completed year and surviving population |
| After both finish | Compare, pick story beats, record OBS | Keep the two replays and scorecard together |
| Last | Edit, narrate, back up and optionally push the source to Git | No API key, account details or private logs on camera |

The time for full runs depends on births, deaths and hardware. Do not book a fixed duration. You can prepare the intro during simulation. Start recording gameplay after inference finishes. Playback is animated and deterministic from the saved decisions.

## 2 · Rehearse for free

```bash
python3 run.py demo && open runs/42/demo/replay.html
```

This tests the simulation and viewer with random choices. The yellow DEMO label identifies it. Do not use it as AI footage. Try Next month to advance, Space or A to play or pause, Family to see the parents and generations, and the slider to jump to a year. Click a person to see their history. F switches to film mode. Escape exits film mode.

## 3 · Start local with ten years

Connect to power and Internet for the initial download. Use Activity Monitor → Memory to watch memory pressure. The launcher obtains smollm:135m automatically, about 92 MB. Do not start a separate ollama run session. The caffeinate command keeps macOS from idle sleep for this job. Do not manually put the computer to sleep or close its Terminal window.

```bash
caffeinate -i python3 run.py smol --until 10 && open runs/42/smol/replay.html
```

An early extinction is a valid result. Otherwise watch the first ten years and check a villager's prompts and replies. The included Linux pilot had 31 decisions, two births, four survivors and one remaining meal. Your results may differ.

## 4 · Try one year with Codex

```bash
caffeinate -i python3 run.py codex --until 1 && open runs/42/codex/replay.html
```

## 5 · Finish the two runs

Check disk space and Codex usage before continuing. Use matching seeds and targets.

```bash
caffeinate -i python3 run.py smol --until 100
caffeinate -i python3 run.py codex --until 100
```

## 6 · Compare and record

```bash
python3 run.py compare && open runs/42/comparison.html
```

This requires both real runs to finish or go extinct. The population chart starts with six founders per island. The winner has the most living villagers at the end. Ties use total villager-months alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the timeline to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last year. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Manual checkpoint recovery

For example, resume option 3 on seed 42 through year 100 with `python3 run.py codex-large --resume --seed 42 --until 100`. Use the seed and mode printed for your run. Keep saved decisions and world.json together. Only one process can work on a village at a time. Using a target at or below the last completed year rebuilds the replay without new decisions.

## Game rules

- Both islands begin with two adults aged 20 and nine meals each. Every living villager receives one decision request per turn with the same rules, their trait, personal memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- In monthly SmolLM runs, each villager sees the last four personal summaries and up to three older events. Founders looks for interactions with the current neighbor or partner, hunger or help with food, expected children and other social events. Resuming finishes a partially saved month with its original memory rules. Legacy annual runs retain two recent summaries.
- [Settlement rules and camera controls](MECHANICS.md) cover woodcutting, combat, specialist jobs, markets, territory, diplomacy, weather, granaries, cattle, research, elections and migration. Click a settlement flag in the replay for its current resources and agreements.
- Farms normally yield two meals. Bad weather in years 4–9 of each ten-year well cycle stops ordinary crops unless a well, irrigation or a bridge protects the crop. Parents with two or fewer meals and adults who missed dinner prioritize farming and foraging when able. See [food rules](MECHANICS.md). The shared well needs 1.5 times the cycle's initial population in work, rounded up. It takes effect the next turn and resets each cycle.
- Eligible adults have at least four meals each, fewer than three dependent children and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. One year later a child joins with those two meals if either parent survives. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. The first child can act in year two. Children can wait or ask for help. When out of food, either choice draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at 18. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each turn. Two consecutive missed meals cause death. Natural lifespans range from 72 to 88 years and average about 80. The island has room for 309 residents including pending births in year 300, with a final limit of 340. Growth depends on choices. No child is guaranteed.
