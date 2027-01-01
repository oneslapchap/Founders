# Founders · Two islands, two founders each, 100 days

This is a new edition of Twin Islands for macOS and Windows. Use the Founders folder on its own. Leave earlier projects and their runs untouched. The initial pair is Pip and Bea on both islands. Red and blue are factions within each island. One experiment uses local SmolLM2 360M, the other uses GPT-6 Luna through the OpenAI API.

## Mac quick start

On an M5, open Terminal in this folder and run `bash Start.command` or double-click **Start.command**. Choose **1** to check Python and Ollama, **3** for the local ten-day pilot and **4** to finish. See [Mac setup and 16 GB M5 capacity tests](MAC.md) for installation, replay controls and how to keep more villager models loaded.

## Separate experiments

- **3 and 4** run SmolLM2 locally. Each villager, including each child, gets its own Ollama server and independent copy of the pretrained weights on first use. These files stay in `runs/<seed>/local/models/agent-<id>/` across restarts. Allow about 726 MB per villager ever activated, plus space for the initial download. All copies start with identical values. Gameplay updates individual memories without training the weights.
- **B** runs a larger paid GPT village. Choose 2–100 starting adults, the day to reach and a cumulative request limit. For a first test, enter **20**, **1**, **20**. Only type PAID if ready for API charges. Use B again to continue. Each living villager sends one request per day to the same GPT model with up to seven days of personal memories and village population counts. Growth is capped at 500 including pending births. The provider controls how the model is hosted.
- **5–7** preserve the original paid two-founder GPT experiment with the same observations and population limit as local play. **8** compares only that pair. The larger experiment has different rules and its own replay and request counter in `runs/<seed>/cloud-large/`.

For the larger experiment from Terminal, this paid pilot allows 20 attempts. Review usage before increasing the limit. The limit counts requests including failed attempts and does not cap dollars.

```bash
python3 -B run.py cloud-large --founders 20 --until 1 --max-calls 20 --paid
```

## Windows quick start

Read [WINDOWS.txt](WINDOWS.txt) for every step. Extract All first, then double-click **Setup-Windows.cmd** for any missing prerequisites. Double-click **Start-Windows.cmd** for the menu. Use 1, 2, 3, 5, 4, 6, 7 and 8 in that order. Options 5, 6, 7 and B make paid calls. Use 9 for an instant preview of the genuine ten-day local pilot.

- [Ollama Windows requirements](https://docs.ollama.com/windows) include Windows 10 22H2 or newer. Python 3.12 x64 is recommended. There are no pip dependencies. The optional GitHub workflow includes macOS, Windows and Linux test jobs.
- [VIDEO.md](VIDEO.md) contains narration and filming instructions. [AI-HANDOFF.md](AI-HANDOFF.md) is for continuing in Codex or another IDE assistant.
- Start-Windows.cmd requests that Windows stay awake while running simulations. Keep the computer powered on.

## Manual commands on Windows

If you prefer the menu, skip these commands. In File Explorer open the folder containing run.py. Type cmd in the address bar and press Enter. Replace py -3 with python if only python is installed. Run one command at a time. The cloud pilot sends gameplay text to OpenAI and incurs API charges. Keep your key off camera. Use the hidden input prompt. A subscription to ChatGPT does not pay API charges.

```bat
py -3 -B launcher.py 1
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
- Eligible adults have at least three meals each and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. Three days later a child joins with those two meals if either parent survives. The last possible vote is day 97. There is no immigration. This is an abstract population game with no ancestry exclusions.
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
