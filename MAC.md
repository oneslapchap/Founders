# Founders on Mac

## Quick start on an M5

1. Open Terminal in the Founders folder. For this checkout, run `cd ~/Projects/Founders`. For another location, type `cd `, drag the folder from Finder into Terminal and press Return.
2. Check `python3 --version`. Install [Python 3.9 or newer](https://www.python.org/downloads/macos/) if needed. No pip packages are required. For cloud play with python.org Python, also run Install Certificates.command in its Applications folder.
3. For local AI, install [Ollama](https://ollama.com/download/mac) in Applications and open it once. Accept the command-line link if prompted. [Ollama supports Apple silicon GPU acceleration on macOS Sonoma 14 and newer](https://docs.ollama.com/macos). A native Homebrew install also works.
4. Double-click **Start.command** or run `bash Start.command`. For offline setup checks use `bash Start.command --check`.
5. Select **1** for local SmolLM2, **2** for paid GPT, **3** for the larger paid GPT village or **4** for local Qwen3 14B. Enter the **total number of days**. Each selection starts a fresh village on day 1. Entering 10 twice gives two separate experiments. Only paid runs ask you to confirm with PAID.

Extinction ends the run immediately. The launcher picks the first unused seed for that mode starting at 42 and keeps all previous results. Replays are in `runs/<seed>/<mode>/replay.html`. Press Enter at the day prompt to go back or at experiment selection to quit.

Keep the lid open. The launcher keeps the Mac awake during a run. Control+C stops it. To start fresh from Terminal use `python3 -B run.py local --days 10`. The manual `--until` commands below can resume a specific seed. They default to seed 42 unless you supply `--seed`.

## Qwen3 14B on a 16 GB M5

Choose **4**, then enter the total days. Try **2** first. The launcher opens the replay automatically. For a fresh two-day experiment from Terminal use

```bash
caffeinate -i python3 -B run.py qwen --days 2
```

Qwen runs locally without an API key. Founders uses the installed `qwen3:14b` model or downloads it on first use. Each villager gets separate files and a private Ollama process. Founders loads one copy at a time and disables Qwen thinking for short JSON replies. Qwen ignores `--resident` and uses one server even if you request more.

Allow **9.3 GB of additional disk space per villager** who takes a turn, starting at **18.6 GB per experiment** for Pip and Bea. Previous runs keep their copies under `runs/<seed>/qwen/models/`. Watch free disk space as the village grows. The standalone `runs/<seed>/qwen/replay.html` works without those files.

## How many SmolLM2 villagers fit on a 16 GB M5?

The island starts with two founders and allows **100 living villagers including reserved birth slots**. Each local villager runs a private Ollama server with its own [SmolLM2 360M](https://ollama.com/library/smollm2:360m) weight files. Each starts with the same pretrained values. Only their individual game memories change during play. Allow about 726 MB of disk space for every villager that has taken a turn, including those who have since died, plus the base download. Ten villagers use about 7.3 GB of disk. Each run keeps its own files in `runs/<seed>/local/models/`. Disk use adds up across experiments.

Decisions run one at a time. More villagers than server slots means more time spent restarting servers.

The Mac menu keeps up to **four** instances loaded between decisions. For a larger village on a 16 GB M5, try **six to eight**. From the project folder run

```bash
caffeinate -i python3 -B run.py local --resident --servers 8 --days 10
```

This changes how many servers stay available, leaving the starting population and save intact. Change 10 to the duration you want. With `--resident`, idle weights can stay loaded for up to 30 minutes while the run is active. The command line defaults to four servers and unloads weights after each decision unless you pass `--resident`.

On a 16 GB M5 with Ollama 0.40.25 and 1,024-token contexts, ten private weight copies each answered two sequential requests. At ten, Ollama reported about 7.86 GB combined and macOS memory pressure rose above normal. The test stopped there. Eight stayed within normal pressure during this short test. Other apps can reduce headroom.

Watch Activity Monitor → Memory. If pressure turns yellow or red, start a smaller run with `python3 -B run.py local --servers 2 --days 10`. For startup errors check `logs/agent-01.log`.

## Large GPT village

Choose **3** after checking the API setup in section 4. A new village starts with 20 adults. Enter 1 for a day with up to 20 paid requests. Review the displayed upper bound before confirming with PAID. The launcher stops at 10,000 cumulative attempts per seed and experiment. The replay is in `runs/<seed>/cloud-large/replay.html`.

Villagers use one GPT model with separate prompts, seven days of personal memory and a village census. Up to 500 living villagers and reserved birth slots are allowed in total. A full village can use 500 paid requests in a day. [See the command-line example](README.md#separate-experiments). The filming steps below use the original matched pair of experiments.

## 1 · Order for filming day

| When | Task | Check before continuing |
|---|---|---|
| First 15–30 minutes | Unzip, install, rehearse | Tests pass and the browser plays the demo |
| Next | Local 10-day pilot | Memory pressure is green, decisions are visible |
| Then | Cloud one-day pilot | Exactly two GPT decisions, check API usage |
| After both pilots | Finish local and cloud to day 100 or extinction | Both world.json files have over set to true |
| After both finish | Compare, pick story beats, record OBS | Keep the two replays and scorecard together |
| Last | Edit, narrate, back up and optionally push the source to Git | No API key, account details or private logs on camera |

The time for full runs depends on births, deaths and hardware. Do not book a fixed duration. You can prepare the intro during simulation. Start recording gameplay after inference finishes. Playback is animated and deterministic from the saved decisions.

## 2 · Rehearse for free

```bash
python3 run.py demo && open runs/42/demo/replay.html
```

This tests the simulation and viewer with random choices. The yellow DEMO label identifies it. Do not use it as AI footage. Try Next day to advance, Space or A to play or pause, Family to see the parents and generations, and the slider to jump to a day. Click a person to see their history. F switches to film mode. Escape exits film mode.

## 3 · Start local with ten days

Connect to power and Internet for the initial download. Use Activity Monitor → Memory to watch memory pressure. The launcher obtains smollm2:360m automatically, about 725 MB. Do not start a separate ollama run session. The caffeinate command keeps macOS from idle sleep for this job. Do not manually put the computer to sleep or close its Terminal window.

```bash
caffeinate -i python3 run.py local --resident --until 10 && open runs/42/local/replay.html
```

If both founders die early, that is a valid result. Otherwise watch the first ten days and check a villager's prompts and replies. The included Linux pilot had 31 decisions, two births, four survivors and one remaining meal. Your results may differ.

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
caffeinate -i python3 run.py local --resident && open runs/42/local/replay.html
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

## Manual checkpoint recovery and errors

- Use Control+C, wait for the command prompt, then repeat the command. The runner saves each validated response immediately and world.json after each completed day. An in-flight request may be repeated. A terminal opened later needs the cd command again.
- To regenerate playback without more model calls after at least one complete day, run `python3 run.py local --resident --until 1` or `python3 run.py cloud --until 1`. Open the corresponding HTML again. Refresh a tab if it still shows the earlier pilot.
- If the cloud pilot fails after one or two attempts, review usage, fix the error and use --max-calls 4 for the same day. HTTP 401 suggests a key problem, 403 or 404 suggests access or model availability, 429 suggests rate limits or billing. For TLS errors use the Python certificate installer. Never disable verification.
- If the lock is busy, check for a second runner with the same mode and seed. Never copy old Twin Islands checkpoints into this edition. Leave attempt counters and day files intact.
- A new trial needs a new seed. Append --seed 43 to each local, cloud and compare invocation, then open runs/43. Each seed has its own cloud allowance. Report all attempts if you show multiple trials. Matching seeds fix game randomness, not cloud output.
- If you prefer to use your M5 for GPT, copy the folder there before the GPT pilot and bring the entire runs/42/cloud directory back beside runs/42/local before comparing. Keep only one active copy of each run.

## Game rules

- Both islands begin with two adults aged ten and nine meals each. Every living villager receives one decision request per dawn with the same rules, their trait, two recent memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- Adults can farm, build, give or steal when available. Group raids need two eligible allies on the tenth day. Farms produce two meals except during drought on days 4–9 of each ten-day season without a working well. Construction needs 1.5 times the season's initial population rounded up. Irrigation starts next day. Wells reset after the season.
- Eligible adults have at least three meals each and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. Three days later a child joins with those two meals if either parent survives. The last vote before scoring is day 97. Voting resumes on day 101 if you continue. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. A day-four child makes its first decision on day four. Children can wait or ask for help. When out of food, asking draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at ten. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each evening. Two consecutive missed meals cause death. Villagers die at age 60. The original founders reach that age after 50 days. The safety limit is 100 living villagers including reserved birth slots. Growth depends on choices. No child is guaranteed.
