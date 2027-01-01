# Founders · Village simulations

This is a new edition of Twin Islands for macOS and Windows. Use the Founders folder on its own. Leave earlier projects and their runs untouched. The initial pair is Pip and Bea on both islands. Red and blue are factions within each island. Local experiments use SmolLM2 360M or Qwen3 14B. Paid experiments use GPT-6 Luna through the OpenAI API.

## Mac quick start

On an M5, run `bash Start.command` in the project folder or double-click **Start.command**. See [Mac setup and capacity tests](MAC.md). Use `bash Start.command --check` for offline checks.

## Choose a village, then enter days

Enter **1** for local SmolLM2, **2** for paid GPT, **3** for the larger paid GPT village or **4** for local Qwen3 14B. Enter the **total number of days**. Every launch starts a fresh village on day 1. Entering 10 twice produces two separate ten-day experiments. Extinction ends a run immediately. Press Enter without a number to go back.

The launcher reserves the first unused seed for that mode starting at 42. Earlier villages, including interrupted runs, stay in their own folders. Replays are in `runs/<seed>/<mode>/replay.html`. For a fresh local experiment from Terminal use `python3 -B run.py local --days 10`. The manual `--until` commands below target a specific seed and can resume its saved progress.

## Separate experiments

- **1** runs SmolLM2 locally. Each villager, including each child, gets its own Ollama server and independent copy of the pretrained weights on first use. These files stay in `runs/<seed>/local/models/agent-<id>/` across restarts. Allow about 726 MB per villager ever activated, plus space for the initial download. All copies start with identical values. Gameplay updates individual memories without training the weights.
- **2** uses GPT with two founders and the same observations and population limit as local play. For a comparison run `python3 run.py compare --seed 42` with a seed both experiments finished. Scoring uses the first 100 days or extinction.
- **3** uses GPT with 20 starting adults for a fresh village, up to 500 living villagers including pending births, seven days of personal memory and a village census. Its saves and API attempt counter live in `runs/<seed>/cloud-large/`.
- **4** runs Qwen3 14B locally. Select it and enter the total days or run `python3 -B run.py qwen --days 2`. Each villager has a private 9.3 GB copy, with one loaded at a time. Budget 18.6 GB per new two-founder experiment plus space for births. See [Qwen on Mac](MAC.md#qwen3-14b-on-a-16-gb-m5). The comparison command still scores SmolLM2 against GPT.

GPT sends one paid OpenAI request per living villager per day. The launcher shows an upper bound and requires typing PAID. It stops at 10,000 cumulative attempts per experiment and seed. Review usage before continuing. Use the command line for a custom starting count or a smaller attempt limit.

For the larger experiment from Terminal, this paid pilot allows 20 attempts. Review usage before increasing the limit. The limit counts requests including failed attempts and does not cap dollars.

```bash
python3 -B run.py cloud-large --founders 20 --days 1 --max-calls 20 --paid
```

## Windows quick start

Read [WINDOWS.txt](WINDOWS.txt) for every step. Extract All first, then double-click **Setup-Windows.cmd** for any missing prerequisites. Double-click **Start-Windows.cmd** and choose the experiment and number of days. Open `examples/Founders-Pilot.html` to watch the included recording.

- [Ollama Windows requirements](https://docs.ollama.com/windows) include Windows 10 22H2 or newer. Python 3.12 x64 is recommended. There are no pip dependencies. The optional GitHub workflow includes macOS, Windows and Linux test jobs.
- [VIDEO.md](VIDEO.md) contains narration and filming instructions. [AI-HANDOFF.md](AI-HANDOFF.md) is for continuing in Codex or another IDE assistant.
- Start-Windows.cmd requests that Windows stay awake while running simulations. Keep the computer powered on.

## Manual commands on Windows

If you prefer the menu, skip these commands. In File Explorer open the folder containing run.py. Type cmd in the address bar and press Enter. Replace py -3 with python if only python is installed. Run one command at a time. The cloud pilot sends gameplay text to OpenAI and incurs API charges. Keep your key off camera. Use the hidden input prompt. A subscription to ChatGPT does not pay API charges.

```bat
py -3 -B launcher.py --check
py -3 run.py demo
py -3 run.py local --until 10
```

Check the pilot via runs/42/local/replay.html. Check [billing](https://platform.openai.com/settings/organization/billing/overview), [model access](https://developers.openai.com/api/docs/models/gpt-6-luna) and [API keys](https://platform.openai.com/api-keys) before the paid pilot.

```bat
py -3 run.py cloud --paid --until 1 --max-calls 2
```

Check [usage](https://platform.openai.com/usage) before continuing. Finish the local run and run the next cloud checkpoint.

```bat
py -3 run.py local
py -3 run.py cloud --paid --until 10 --max-calls 100
```

Review usage again. The final limit is cumulative requests for this seed, not a dollar cap.

```bat
py -3 run.py cloud --paid --max-calls 10000
py -3 run.py compare
start "" "runs\42\comparison.html"
```

A fresh seed needs --seed 43 on both experiment commands and compare. Open runs/43 instead. Each seed has its own counter. If memory pressure is high try py -3 run.py local --threads 2. Windows retains up to four servers by default and unloads each private model after its response. The embedded example used a Linux CPU and records 31 decisions, two births, and four survivors. A real Windows run might differ.

## Troubleshooting

- If Windows hides file extensions, use View > Show > File name extensions or look for the Windows Command Script file type. Reopen the launcher after installing prerequisites. Opening the ZIP in Explorer is not extraction.
- If the launcher closes, open Command Prompt in the folder and type Start-Windows.cmd. If you see a missing DLL or unsupported OS error, verify the installer and Windows version. Use the official installers from WINDOWS.txt. No change to execution policy is needed.
- If local inference fails, check ollama --version, launch Ollama and run ollama pull smollm2:360m. Inspect logs/agent-01.log. Never shut down all Ollama processes just to stop the experiment. Use Ctrl+C and allow cleanup.
- If a run is locked, close any other instance running the same island. Use a short writable local path outside synced folders. Keep all saved decisions together. Do not delete the attempts counter.
- HTTP 401 suggests an API key issue, 403 or 404 suggests account or model availability, 429 suggests rate limits or billing. To retry a failed pilot after checking usage use py -3 run.py cloud --paid --until 1 --max-calls 4. Never disable certificate verification.
- Rebuild an existing replay without further calls after at least one full day with py -3 run.py local --until 1 or py -3 run.py cloud --until 1. See runs/42 for the output.

## Compare and record

This requires both real runs to finish or go extinct. The population chart starts with two founders per island. The winner has the most living villagers at the end. Ties use total villager-days alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the day slider to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last day. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Game rules for the two-founder comparison

- Both islands begin with two adults aged ten and nine meals each. Every living villager receives one decision request per dawn with the same rules, their trait, two recent memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- Adults can farm, build, give or steal when available. Group raids need two eligible allies on the tenth day. Farms produce two meals except during drought on days 4–9 of each ten-day season without a working well. Construction needs 1.5 times the season's initial population rounded up. Irrigation starts next day. Wells reset after the season.
- Eligible adults have at least three meals each and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. Three days later a child joins with those two meals if either parent survives. The last vote before scoring is day 97. Voting resumes on day 101 if you continue. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. A day-four child makes its first decision on day four. Children can wait or ask for help. When out of food, asking draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at ten. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each evening. Two consecutive missed meals cause death. Villagers die at age 60. The original founders reach that age after 50 days. The safety limit is 100 living villagers including reserved birth slots. Growth depends on choices. No child is guaranteed.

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
