# Founders · Village simulations

This is a new edition of Twin Islands for macOS and Windows. Use the Founders folder on its own. Leave earlier projects and their runs untouched. The initial pair is Pip and Bea on both islands. Red and blue are factions within each island. Local experiments use Qwen3 32B. Paid experiments use GPT-6 Luna through the OpenAI API.

## Mac quick start

On an M5, run `bash Start.command` in the project folder or double-click **Start.command**. See [Mac setup and capacity tests](MAC.md). Use `bash Start.command --check` for offline checks.

## Choose a village, then enter years

Enter **1** for local Qwen3 32B, **2** for paid GPT or **3** for paid GPT with longer memory. Every village starts with Pip and Bea. Enter the **total number of years**. Every launch starts a fresh village in year 1. Entering 10 twice produces two separate ten-year experiments. Extinction ends a run immediately. Press Enter without a number to go back.

The launcher reserves the first unused seed for that mode starting at 42. Earlier villages, including interrupted runs, stay in their own folders. Replays are in `runs/<seed>/<mode>/replay.html`. For a fresh local experiment from Terminal use `python3 -B run.py qwen --years 10`. The manual `--until` commands below target a specific seed and can resume its saved progress.

## Local model

Option **1** uses the [Unsloth UD-IQ2_M build of Qwen3 32B](https://huggingface.co/unsloth/Qwen3-32B-GGUF/tree/main). This lower-precision version reduces memory use and can affect decision quality. On a 16 GB Mac, close other memory-heavy apps before starting. The base download and two independent founder copies need about 35 GB of free disk space in total.

## Long experiments

One turn advances the calendar by a year. Pip and Bea start at 20. A child arrives one year after two yes votes, begins working at 18 and usually lives to about 80. Each turn still has one action and dinner, with 12 seconds of animation at normal speed. The [settlement guide](MECHANICS.md) explains how houses, workshops and other buildings grow into cities.

For a fresh 1,000-year experiment, choose **1** and type **1000**, or use `python3 -B run.py qwen --years 1000`. Extinction stops the run. Every local villager who acts gets a separate 11.6 GB weight copy. Copies persist after death, so 100 villagers across all generations need roughly 1.16 TB. Start with a short test and monitor free disk space. Paid experiments retain their request limit.

Run Qwen3 8B with `python3 -B run.py qwen8 --years 3` or Qwen3 4B with `python3 -B run.py qwen4 --years 3`. Qwen3 14B remains available from Terminal with `python3 -B run.py qwen14 --years 3`. Its private copies use about 9.3 GB each. Older saves resume with their original model and calendar. Use `--years` for fresh experiments and `--until` only with the intended seed.

## Separate experiments

- **1** runs Qwen3 32B locally. Each villager gets private weights. Budget about 11.6 GB of disk per villager, starting at 23.2 GB for the pair. Only one model is loaded at a time. See [Qwen on Mac](MAC.md#qwen3-32b-on-a-16-gb-m5).
- **2** uses GPT with the same observations and population limit as Qwen. Compare the two with `python3 run.py compare --seed 42` once both have finished the same seed. Use the same duration for both runs. Scoring counts all completed years through the target or extinction.
- **3** uses GPT with seven years of personal memory and a village census. The two founders can grow their village through births to a maximum of 500 including pending births. Saves and API attempts are in `runs/<seed>/cloud-large/`.

GPT sends one paid OpenAI request per living villager per year. The launcher shows an upper bound and requires typing PAID. It stops at 10,000 cumulative attempts per experiment and seed. Review usage before continuing. Use the command line for a smaller attempt limit.

For the larger experiment from Terminal, this one-year pilot allows two paid attempts. Review usage before increasing the limit. The limit counts requests including failed attempts and does not cap dollars.

```bash
python3 -B run.py cloud-large --years 1 --max-calls 2 --paid
```

## Windows quick start

Read [WINDOWS.txt](WINDOWS.txt) for every step. Extract All first, then double-click **Setup-Windows.cmd** for any missing prerequisites. Double-click **Start-Windows.cmd** and choose the experiment and number of years. Open `examples/Founders-Pilot.html` to watch the included recording.

- [Ollama Windows requirements](https://docs.ollama.com/windows) include Windows 10 22H2 or newer. Python 3.12 x64 is recommended. There are no pip dependencies. The optional GitHub workflow includes macOS, Windows and Linux test jobs.
- [VIDEO.md](VIDEO.md) contains narration and filming instructions. [AI-HANDOFF.md](AI-HANDOFF.md) is for continuing in Codex or another IDE assistant.
- Start-Windows.cmd requests that Windows stay awake while running simulations. Keep the computer powered on.

## Manual commands on Windows

If you prefer the menu, skip these commands. In File Explorer open the folder containing run.py. Type cmd in the address bar and press Enter. Replace py -3 with python if only python is installed. Run one command at a time. The cloud pilot sends gameplay text to OpenAI and incurs API charges. Keep your key off camera. Use the hidden input prompt. A subscription to ChatGPT does not pay API charges.

```bat
py -3 -B launcher.py --check
py -3 run.py demo
py -3 run.py qwen --until 10
```

Check the pilot via runs/42/qwen/replay.html. Check [billing](https://platform.openai.com/settings/organization/billing/overview), [model access](https://developers.openai.com/api/docs/models/gpt-6-luna) and [API keys](https://platform.openai.com/api-keys) before the paid pilot.

```bat
py -3 run.py cloud --paid --until 1 --max-calls 2
```

Check [usage](https://platform.openai.com/usage) before continuing. Finish the local run and run the next cloud checkpoint.

```bat
py -3 run.py qwen
py -3 run.py cloud --paid --until 10 --max-calls 100
```

Review usage again. The final limit is cumulative requests for this seed, not a dollar cap.

```bat
py -3 run.py cloud --paid --max-calls 10000
py -3 run.py compare
start "" "runs\42\comparison.html"
```

A fresh seed needs --seed 43 on both experiment commands and compare. Open runs/43 instead. Each seed has its own counter. If memory pressure is high try py -3 run.py qwen --threads 2. Qwen loads only one private model at a time. The embedded example used a Linux CPU and records 31 decisions, two births, and four survivors. A real Windows run might differ.

## Troubleshooting

- If Windows hides file extensions, use View > Show > File name extensions or look for the Windows Command Script file type. Reopen the launcher after installing prerequisites. Opening the ZIP in Explorer is not extraction.
- If the launcher closes, open Command Prompt in the folder and type Start-Windows.cmd. If you see a missing DLL or unsupported OS error, verify the installer and Windows version. Use the official installers from WINDOWS.txt. No change to execution policy is needed.
- If local inference fails, check ollama --version, launch Ollama and run ollama pull hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M. Inspect logs/agent-01.log. Never shut down all Ollama processes just to stop the experiment. Use Ctrl+C and allow cleanup.
- If a run is locked, close any other instance running the same island. Use a short writable local path outside synced folders. Keep all saved decisions together. Do not delete the attempts counter.
- HTTP 401 suggests an API key issue, 403 or 404 suggests account or model availability, 429 suggests rate limits or billing. To retry a failed pilot after checking usage use py -3 run.py cloud --paid --until 1 --max-calls 4. Never disable certificate verification.
- Rebuild an existing replay without further calls after at least one full year with py -3 run.py qwen --until 1 or py -3 run.py cloud --until 1. See runs/42 for the output.

## Compare and record

This requires both real runs to finish or go extinct. The population chart starts with two founders per island. The winner has the most living villagers at the end. Ties use total villager-years alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the timeline to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last year. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Game rules for the two-founder comparison

- Both islands begin with two adults aged 20 and nine meals each. Every living villager receives one decision request per turn with the same rules, their trait, two recent memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- [Settlement rules and camera controls](MECHANICS.md) cover woodcutting, combat, specialist jobs, markets, territory, diplomacy, weather, granaries, cattle, research, elections and migration. Click a settlement flag in the replay for its current resources and agreements.
- Farms normally yield two meals. Bad weather in years 4–9 of each ten-year season stops farming unless a well, irrigation or a bridge protects the crop. The shared well needs 1.5 times the season's initial population in work, rounded up. It takes effect the next year and resets each season.
- Eligible adults have at least three meals each and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. One year later a child joins with those two meals if either parent survives. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. The first child can act in year two. Children can wait or ask for help. When out of food, asking draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at 18. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each turn. Two consecutive missed meals cause death. Natural lifespans range from 72 to 88 years and average about 80. The limit including reserved births is 100 for Qwen and standard GPT or 500 for large GPT. Growth depends on choices. No child is guaranteed.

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
