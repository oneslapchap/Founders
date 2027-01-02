# Founders · Village simulations

**Try the 3D view immediately** by opening **Watch-3D.command** on Mac, or run `python3 showcase.py` (`py -3 showcase.py` on Windows). This scripted demo needs no Ollama or Codex account. Press **B** to jump to a battle, click a villager to follow, scroll to zoom and press **Q / E** to rotate. [See the controls, dialogue and army rules](MECHANICS.md#watching-the-island).

**Watch the story** with **Chapters → Play highlights**. The director follows the action and narrates from the recorded history. **N** skips to the next scene. **Read aloud** uses an installed English voice at 1× or slower. Thought bubbles appear occasionally in director mode or close up. Music and effects have separate switches. Use **Newspaper** and **Historic map** to browse the recorded years. **Home** returns to the director.

Use the normal launcher for new AI experiments. Existing HTML recordings are standalone snapshots. To rebuild an old replay with the new viewer, target an already completed year, for example `python3 run.py smol --seed 42 --until 1` for an existing SmolLM seed 42 with at least one completed year. This preserves the recorded rules and choices.

This is a new edition of Twin Islands for macOS and Windows. Use the Founders folder on its own. Leave earlier projects and their runs untouched. The island has five times its previous area. Red, Blue and Gold each start with two villagers. Local experiments use SmolLM 135M. GPT experiments use Codex with ChatGPT sign-in.

## GPU server civilization

[Prepare a Runpod GPU, benchmark 50–300 villagers and run overnight](SERVER.md). Launcher option **6** uses a running local vLLM service with Qwen3 8B. The supervised command in the guide adds a timer and optional Pod stop. Server saves and offline replay chapters live under `runs/<seed>/server/`.

## Parallel Codex decisions

Options 2 and 3 start up to 12 separate Codex calls immediately, including when you resume. Each villager gets their own prompt and memory from the same start of the month. Replies can arrive in any order. Founders saves each valid reply immediately and resolves the turn in the original villager order once everyone has answered.

Parallel calls can use your allowance faster. Each villager still needs one decision per month. If you press **Control+C**, allow active calls to finish or time out before reopening the village. Resuming skips every saved reply, even if an earlier villager hasn't answered yet.

## Overnight play and recovery

For a fresh long-memory experiment, select **3** and enter **1000**. Check the model in the replay header. Each living villager uses one Codex decision per month. A 1,000-year run has up to 12,000 turns. A thousand years is the target, and usage limits or extinction can end the run sooner.

After the first complete month, open `runs/latest.html` in your browser or run `open runs/latest.html` on Mac. This shortcut points to the most recently started or resumed local or Codex experiment with a completed month. Refresh the replay tab to see new months. No web server is required.

Press **Control+C** once to stop. If Codex fails or hits a usage limit, the same checkpoint remains available. Each completed month replaces the world and the standalone replay. Decisions from the unfinished month stay on disk for resuming and are excluded from playback. If the run stops before month one finishes there is no new replay yet.

Choose **4 → Saved experiments**, pick the seed and mode, then **W** to watch or **C** to continue. Enter the year to reach. For example, enter **150** after year 100 to generate 50 more years. [Full instructions for saving, watching and continuing](CONTINUING.md).

## Mac quick start

On an M5, run `bash Start.command` in the project folder or double-click **Start.command**. See [Mac setup and capacity tests](MAC.md). Use `bash Start.command --check` for offline checks.

## Choose a village, then enter years

Enter **1** for local SmolLM 135M, **2** for GPT via Codex or **3** for GPT via Codex with longer memory. Every village starts with two villagers each in Red, Blue and Gold. Enter the **total number of years**. Each of options 1–3 starts a fresh village in year 1. Entering 10 twice produces two separate ten-year experiments. Extinction ends a run immediately. Press Enter without a number to go back.

The launcher reserves the first unused seed for that mode starting at 42. Earlier villages, including interrupted runs, stay in their own folders. Replays are in `runs/<seed>/<mode>/replay.html`. For a fresh local experiment from Terminal use `python3 -B run.py smol --years 10`. The manual `--until` commands below target a specific seed and can resume its saved progress.

## Local model

Option **1** uses `smollm:135m`. The base download and six independent founder copies need about 644 MB of disk space in total.

## Storage

Local runs remove private model copies when villagers die and when the simulation finishes or stops normally, including Control+C. On resume, Founders recreates each private copy from the installed model or downloads it again if needed. Your saved decisions and replays stay available.

Choose **5 · Storage** to see how much space each experiment uses for private models. Type **CLEAN** to remove remaining copies from idle experiments after a crash or an older run. Press Enter to leave without deleting anything. This keeps the installed Ollama models and all saved games.

## Long experiments

Keep entering the duration in years. Each year runs from January through December, with one decision per villager each month. The replay shows both the year and month. Older annual saves keep their original clock. All six founders start at 20. A child arrives one year after two yes votes, begins working at 18 and usually lives to about 80. Each turn still has one action and dinner, with 12 seconds of animation at normal speed. The [settlement guide](MECHANICS.md) explains how houses, workshops and other buildings grow into cities.

For a fresh 1,000-year experiment, choose **1** and type **1000**, or use `python3 -B run.py smol --years 1000`. Extinction stops the run. Every local villager who acts gets a separate 92 MB weight copy. Copies are removed when villagers die, so 100 living villagers need roughly 9.2 GB. Start with a short test and monitor free disk space.

Other local experiments include `qwen` (Qwen3 0.6B), `qwen4`, `qwen8`, `qwen14` and `qwen32`. For example, run `python3 -B run.py qwen14 --years 3`. Older saves retain their original model and rules.

## Separate experiments

- **1** runs SmolLM 135M locally. Each villager gets private weights. Budget about 92 MB of disk per villager, starting at 552 MB for the six founders. The default is eight parallel decisions with one inference thread each. On a 16 GB Mac, automatic mode keeps up to 16 models warm and backs off under memory pressure. Set a limit of 1 to 16 in `runs/smol-workers.txt` or override it with `--workers`. See [Windows storage and parallel settings](WINDOWS.txt) or [SmolLM on Mac](MAC.md#smollm-135m-on-a-16-gb-m5).
- **2** uses GPT with the same observations and population limit as SmolLM. Compare the two with `python3 run.py compare --seed 42` once both have finished the same seed. Use the same duration for both runs. Scoring counts all completed months through the target or extinction.
- **3** uses GPT with seven months of personal memory and a village census. The population limit grows by one each year from 10 to 340, including pending births. Saves are in `runs/<seed>/codex-large/`.

## ChatGPT sign-in

Install the [Codex CLI](https://developers.openai.com/codex/cli/) and run `codex login` with ChatGPT. Check `codex login status`. Options **2** and **3** require ChatGPT sign-in and never fall back to API billing. Each living villager sends a separate game prompt to [Codex](https://developers.openai.com/codex/noninteractive/) each month. [Plan limits](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) apply. Start with one year and check usage, especially if extra credits are enabled.

Founders saves the top-level `model` and `model_reasoning_effort` from `~/.codex/config.toml` when starting a village. A chat-only model change has no effect. Override these with `FOUNDERS_MODEL` and `FOUNDERS_EFFORT` for new runs. Resuming reuses the saved model and any explicit effort. Older saves used the CLI default and have no recorded effort. If the selected model is unavailable, the run stops.

Press **Ctrl+C** to stop. Choose option 4 and select the experiment to resume. A decision interrupted before saving may consume usage and run again. Options 1–3 start fresh. Option 4 opens saved experiments.

For a fresh one-year pilot run `python3 -B run.py codex-large --years 1`. The legacy `cloud` and `cloud-large` commands still require explicit `--paid`, an API key and separate billing. They are outside the launcher.

## Windows quick start

Read [WINDOWS.txt](WINDOWS.txt) for every step. Extract All first, then double-click **Setup-Windows.cmd** for any missing prerequisites. Double-click **Start-Windows.cmd** and choose the experiment and number of years. Open `examples/Founders-Pilot.html` to watch the included recording.

- [Ollama Windows requirements](https://docs.ollama.com/windows) include Windows 10 22H2 or newer. Python 3.12 x64 is recommended. There are no pip dependencies. The optional GitHub workflow includes macOS, Windows and Linux test jobs.
- [VIDEO.md](VIDEO.md) contains narration and filming instructions. [AI-HANDOFF.md](AI-HANDOFF.md) is for continuing in Codex or another IDE assistant.
- Start-Windows.cmd requests that Windows stay awake while running simulations. Keep the computer powered on.

## Manual commands on Windows

Run these in Command Prompt from the extracted folder for a matched one-year test. Choose an unused seed for both modes to avoid resuming a previous experiment.

```bat
py -3 run.py smol --seed 42 --until 1
py -3 run.py codex --seed 42 --until 1
py -3 run.py compare --seed 42
```

Open `runs/42/comparison.html`. Increase both targets to continue.

## Troubleshooting

- If Windows hides file extensions, use View > Show > File name extensions or look for the Windows Command Script file type. Reopen the launcher after installing prerequisites. Opening the ZIP in Explorer is not extraction.
- If the launcher closes, open Command Prompt in the folder and type Start-Windows.cmd. If you see a missing DLL or unsupported OS error, verify the installer and Windows version. Use the official installers from WINDOWS.txt. No change to execution policy is needed.
- If local inference fails, check ollama --version, launch Ollama and run ollama pull smollm:135m. Inspect logs/agent-01.log. Never shut down all Ollama processes just to stop the experiment. Use Ctrl+C and allow cleanup.
- If a run is locked, close any other instance running the same island. Use a short writable local path outside synced folders. Keep all saved decisions together. Do not delete the attempts counter.
- Check Codex sign-in, model availability and plan limits if a GPT run stops.

- Rebuild an existing replay without further calls after at least one full year with py -3 run.py smol --until 1 or py -3 run.py codex --until 1. See runs/42 for the output.

## Compare and record

This requires both real runs to finish or go extinct. The population chart starts with six founders per island. The winner has the most living villagers at the end. Ties use total villager-months alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the timeline to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last year. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Game rules for the two-founder comparison

- Both islands begin with two adults aged 20 and nine meals each. Every living villager receives one decision request per turn with the same rules, their trait, personal memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- In monthly SmolLM runs, each villager sees the last four personal summaries and up to three older events. Founders looks for interactions with the current neighbor or partner, hunger or help with food, expected children and other social events. Resuming finishes a partially saved month with its original memory rules. Legacy annual runs retain two recent summaries.
- [Settlement rules and camera controls](MECHANICS.md) cover woodcutting, combat, specialist jobs, markets, territory, diplomacy, weather, granaries, cattle, research, elections and migration. Click a settlement flag in the replay for its current resources and agreements.
- Farms normally yield two meals. Bad weather in years 4–9 of each ten-year well cycle stops ordinary crops unless a well, irrigation or a bridge protects the crop. Parents with two or fewer meals and adults who missed dinner prioritize farming and foraging when able. See [food rules](MECHANICS.md). The shared well needs 1.5 times the cycle's initial population in work, rounded up. It takes effect the next turn and resets each cycle.
- Eligible adults have at least four meals each, fewer than three dependent children and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. One year later a child joins with those two meals if either parent survives. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. The first child can act in year two. Children can wait or ask for help. When out of food, either choice draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at 18. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each turn. Two consecutive missed meals cause death. Natural lifespans range from 72 to 88 years and average about 80. The island has room for 309 residents including pending births in year 300, with a final limit of 340. Growth depends on choices. No child is guaranteed.

## Optional Git upload

The distribution ZIP includes a local Git repository on main. In GitHub create an empty repository named Founders, preferably private. Leave README, license and .gitignore initialization unchecked. In the extracted folder check the history and remote list.

```bash
git status
git log -2 --oneline
git remote -v
```

If Git reports no repository because the extraction tool stripped hidden files, use Extract All on Founders-Windows.zip in a fresh directory. If you already have a clone with origin configured, check its destination and skip adding origin. Otherwise replace YOUR-USERNAME below with your GitHub username.

```bash
git remote add origin https://github.com/YOUR-USERNAME/Founders.git
git push -u origin main
```

Sign in through your Git credential manager if asked. Never put tokens in the remote URL. For later edits stage only intended paths and check the diff. For example after editing VIDEO.md run

```bash
git add VIDEO.md
git diff --cached
git commit -m "Update filming script"
git push
```

The .gitignore excludes runs, logs, weights, recordings and .env files. Keep separate backups of results. The example pilot is intentional. DM Sans is bundled with its font license. No API credentials are required for tests or CI. The source has no open-source license assigned. Choose one before granting public reuse rights.
