# Founders · Two islands, two founders each, 100 days

This is a new edition of Twin Islands for the 2018 Intel Mac mini. Use the Founders folder on its own. Leave earlier projects and their runs untouched. The initial pair is Pip and Bea on both islands. Red and blue are factions within each island. One experiment uses local SmolLM2 360M, the other uses GPT-6 Luna through the OpenAI API.

For the menu launcher see [START-HERE.md](START-HERE.md). Run `bash Start.command` inside the project folder.

## Order for filming day

| When | Task | Check before continuing |
|---|---|---|
| First 15–30 minutes | Unzip, install, rehearse | Tests pass and the browser plays the demo |
| Next | Local 10-day pilot | Memory pressure is green, decisions are visible |
| Then | Cloud one-day pilot | Exactly two GPT decisions, check API usage |
| After both pilots | Finish local and cloud to day 100 or extinction | Both world.json files have over set to true |
| After both finish | Compare, pick story beats, record OBS | Keep the two replays and scorecard together |
| Last | Edit, narrate, back up and optionally push the source to Git | No API key, account details or private logs on camera |

The time for full runs depends on births, deaths and hardware. Do not book a fixed duration. You can prepare the intro during simulation. Start recording gameplay after inference finishes. Playback is animated and deterministic from the saved decisions.

## 1 · Unzip and install

Download Founders-Windows.zip to Downloads and double-click once in Finder. Open Terminal with Command + Space, type Terminal and press Return. Run the commands in order, waiting for the prompt to return before the next block. Omit the triple backticks.

```bash
cd ~/Downloads/Founders-Windows
ls
sw_vers -productVersion
python3 --version
```

Look for run.py, island.py and README.md. If the folder is elsewhere, type cd followed by a space, drag the extracted folder into Terminal and press Return. Repeat this cd step in every new Terminal window.

Use [Python 3.9 or later](https://www.python.org/downloads/macos/). No pip, Node or virtual environment is needed. If installing Python from python.org, run Install Certificates.command in its Applications folder. [Ollama on macOS](https://docs.ollama.com/macos) requires Sonoma 14 or newer and runs on the CPU on Intel. If the Mac mini is on an older OS, use a supported Mac for local inference. The cloud experiment and replays do not require Ollama.

Download [Ollama](https://ollama.com/download/mac), drag it into Applications, open it once and allow the CLI link if asked. Reopen Terminal in the project folder. Use the normal login account without sudo.

```bash
cd ~/Downloads/Founders-Windows
ollama --version
python3 -B -m unittest discover -s tests
```

Expect 17 passing tests. Open examples/Founders-Pilot.html in your browser for the real Linux pilot. It is separate from your own results.

## 2 · Rehearse for free

```bash
python3 run.py demo && open runs/42/demo/replay.html
```

This tests the simulation and viewer with random choices. The yellow DEMO label identifies it. Do not use it as AI footage. Try Next day to advance, Space or A to play or pause, Family to see the parents and generations, and the slider to jump to a day. Click a person to see their history. F switches to film mode. Escape exits film mode.

## 3 · Start local with ten days

Connect to power and Internet for the initial download. Use Activity Monitor → Memory to watch memory pressure. The launcher obtains smollm2:360m automatically, about 725 MB. Do not start a separate ollama run session. The caffeinate command keeps macOS from idle sleep for this job. Do not manually put the computer to sleep or close its Terminal window.

```bash
caffeinate -i python3 run.py local --until 10 && open runs/42/local/replay.html
```

If both founders die early, that is a valid result. Otherwise watch the first ten days and check a villager's prompts and replies. The included Linux pilot had 31 decisions, two births, four survivors and one remaining meal. Your results may differ. The exact mini has not been benchmarked.

Each villager gets their own local inference server while active. To conserve memory, only four dedicated servers are kept at once. Older servers are closed and recreated for the same villager when needed. The default unloads weights after each response. This may get slower with a larger population. All use identical weights, individual prompts and game-managed memories. Avoid --resident on the mini. If memory pressure rises, pause with Control+C, quit other heavy apps and resume with --threads 2. Wait for shutdown to finish. Check logs/agent-01.log etc. if Ollama fails.

## 4 · Start cloud with one paid day

Use [OpenAI API billing](https://platform.openai.com/settings/organization/billing/overview), verify access to [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) and [create an API project key](https://platform.openai.com/api-keys). ChatGPT or Codex subscriptions do not pay these API charges. The cloud provider receives each villager's simulation messages. Requests use store=false. Keep screen capture off during setup. Do not type your key as a command, put it in a file or paste it into chat.

```bash
caffeinate -i python3 run.py cloud --paid --until 1 --max-calls 2 && open runs/42/cloud/replay.html
```

Paste the key at the hidden prompt and press Return. Nothing appears while pasting. If OPENAI_API_KEY already exists in your Terminal environment it will be used automatically. A fresh key prompt on a later invocation is normal. After the pilot inspect both replies, then [check usage](https://platform.openai.com/usage). The dashboard may lag. To inspect reported token counts immediately run

```bash
cat runs/42/cloud/stats.json
cat runs/42/cloud/attempts.json
```

The counter counts all attempts for this seed, including failures and earlier pilots. It is not a dollar cap. At standard rates of $0.10 per million input and $0.50 per million output tokens, 1,000 decisions averaging 500 input and 80 output tokens would cost about $0.09. 10,000 at that size would be about $0.90. These are sample calculations, not a quoted bill. Check [current rates](https://developers.openai.com/api/docs/pricing/) and any billing minimums. Each response is capped at 80 completion tokens.

## 5 · Finish the two runs

Run sequentially for the easiest troubleshooting. Starting from a clean seed, leave both on default seed 42. A pilot is part of the full run. The same command never repeats a validated saved choice.

```bash
caffeinate -i python3 run.py local && open runs/42/local/replay.html
```

For cloud, a checkpoint at day ten lets you verify spending again. Both commands below run in the same project folder. Check the first result before running the second.

```bash
caffeinate -i python3 run.py cloud --paid --until 10 --max-calls 100 && open runs/42/cloud/replay.html
```

```bash
caffeinate -i python3 run.py cloud --paid --max-calls 10000 && open runs/42/cloud/replay.html
```

If you want a smaller request allowance, use --max-calls 500 first and increase only after reviewing usage. An upper bound of 100 living agents times 100 days is 10,000 successful requests, usually far fewer. Failed attempts also consume the allowance. An interrupted or timed-out request may have incurred a charge.

## 6 · Compare and record

```bash
python3 run.py compare && open runs/42/comparison.html
```

This requires both real runs to finish or go extinct. The population chart starts with two founders per island. The winner has the most living villagers at the end. Ties use total villager-days alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the day slider to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last day. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Pause, resume and errors

- Use Control+C, wait for the command prompt, then repeat the command. The runner saves each validated response immediately and world.json after each completed day. An in-flight request may be repeated. A terminal opened later needs the cd command again.
- To regenerate playback without more model calls after at least one complete day, run `python3 run.py local --until 1` or `python3 run.py cloud --until 1`. Open the corresponding HTML again. Refresh a tab if it still shows the earlier pilot.
- If the cloud pilot fails after one or two attempts, review usage, fix the error and use --max-calls 4 for the same day. HTTP 401 suggests a key problem, 403 or 404 suggests access or model availability, 429 suggests rate limits or billing. For TLS errors use the Python certificate installer. Never disable verification.
- If the lock is busy, check for a second runner with the same mode and seed. Never copy old Twin Islands checkpoints into this edition. Leave attempt counters and day files intact.
- A new trial needs a new seed. Append --seed 43 to each local, cloud and compare invocation, then open runs/43. Each seed has its own cloud allowance. Report all attempts if you show multiple trials. Matching seeds fix game randomness, not cloud output.
- If you prefer to use your M5 for GPT, copy the folder there before the GPT pilot and bring the entire runs/42/cloud directory back beside runs/42/local before comparing. Keep only one active copy of each run.

## Game rules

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

If Git reports no repository because the extraction tool stripped hidden files, re-extract the original archive with `unzip Founders-Windows.zip` in a fresh directory. If you already have a clone with origin configured, check its destination and skip adding origin. Otherwise replace YOUR-USERNAME below with your GitHub username.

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
