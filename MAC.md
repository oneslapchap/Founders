# Founders on Mac

## Quick start on an M5

1. Open Terminal in the Founders folder. For this checkout, run `cd ~/Projects/Founders`. For another location, type `cd `, drag the folder from Finder into Terminal and press Return.
2. Check `python3 --version`. Install [Python 3.9 or newer](https://www.python.org/downloads/macos/) if needed. No pip packages are required. For cloud play with python.org Python, also run Install Certificates.command in its Applications folder.
3. For local AI, install [Ollama](https://ollama.com/download/mac) in Applications and open it once. Accept the command-line link if prompted. [Ollama supports Apple silicon GPU acceleration on macOS Sonoma 14 and newer](https://docs.ollama.com/macos). A native Homebrew install also works.
4. Double-click **Start.command** or run `bash Start.command`. For offline setup checks use `bash Start.command --check`.
5. Select **1** for local Qwen3 32B, **2** for paid GPT or **3** for paid GPT with longer memory. Every village starts with Pip and Bea. Enter the **total number of years**. Each selection starts a fresh village in year 1. Entering 10 twice gives two separate experiments. Only paid runs ask you to confirm with PAID.

Extinction ends the run immediately. The launcher picks the first unused seed for that mode starting at 42 and keeps all previous results. Replays are in `runs/<seed>/<mode>/replay.html`. Press Enter at the year prompt to go back or at experiment selection to quit.

Keep the lid open. The launcher keeps the Mac awake during a run. Control+C stops it. To start fresh from Terminal use `python3 -B run.py qwen --years 10`. The manual `--until` commands below can resume a specific seed. They default to seed 42 unless you supply `--seed`.

## Local model

Option **1** uses the [Unsloth UD-IQ2_M build of Qwen3 32B](https://huggingface.co/unsloth/Qwen3-32B-GGUF/tree/main). This lower-precision version reduces memory use and can affect decision quality. On a 16 GB Mac, close other memory-heavy apps before starting. The base download and two independent founder copies need about 35 GB of free disk space in total.

## Long experiments

One turn advances the calendar by a year. Pip and Bea start at 20. A child arrives one year after two yes votes, begins working at 18 and usually lives to about 80. Each turn still has one action and dinner, with 12 seconds of animation at normal speed. The [settlement guide](MECHANICS.md) explains how houses, workshops and other buildings grow into cities.

For a fresh 1,000-year experiment, choose **1** and type **1000**, or use `python3 -B run.py qwen --years 1000`. Extinction stops the run. Every local villager who acts gets a separate 11.6 GB weight copy. Copies persist after death, so 100 villagers across all generations need roughly 1.16 TB. Start with a short test and monitor free disk space. Paid experiments retain their request limit.

Run Qwen3 8B with `python3 -B run.py qwen8 --years 3` or Qwen3 4B with `python3 -B run.py qwen4 --years 3`. Qwen3 14B remains available from Terminal with `python3 -B run.py qwen14 --years 3`. Its private copies use about 9.3 GB each. Older saves resume with their original model and calendar. Use `--years` for fresh experiments and `--until` only with the intended seed.

## Qwen3 32B on a 16 GB M5

Choose **1**, then enter the total years. Try **2** first. The launcher opens the replay automatically. For a fresh two-year experiment from Terminal use

```bash
caffeinate -i python3 -B run.py qwen --years 2
```

Qwen runs locally without an API key. Founders uses the installed `hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M` model or downloads it on first use. Each villager gets separate files and a private Ollama process. Founders loads one copy at a time and disables Qwen thinking for short JSON replies.

Allow **11.6 GB of additional disk space per villager** who takes a turn, starting at **23.2 GB per experiment** for Pip and Bea. Previous runs keep their copies under `runs/<seed>/qwen/models/`. Watch free disk space as the village grows. The standalone `runs/<seed>/qwen/replay.html` works without those files.

## GPT with longer memory

Choose **3** after checking the API setup in section 4. Pip and Bea start alone. Enter 1 for one year with up to two paid requests. Review the displayed upper bound before confirming with PAID. The launcher stops at 10,000 cumulative attempts per seed and experiment. The replay is in `runs/<seed>/cloud-large/replay.html`.

Villagers use one GPT model with separate prompts, seven years of personal memory and a village census. Up to 500 living villagers and reserved birth slots are allowed in total. A full village can use 500 paid requests in a year. [See the command-line example](README.md#separate-experiments). The filming steps below use the original matched pair of experiments.

## 1 · Order for filming day

| When | Task | Check before continuing |
|---|---|---|
| First 15–30 minutes | Unzip, install, rehearse | Tests pass and the browser plays the demo |
| Next | Local 10-year pilot | Memory pressure is green, decisions are visible |
| Then | Cloud one-year pilot | Exactly two GPT decisions, check API usage |
| After both pilots | Finish local and cloud to year 100 or extinction | Check the completed year and surviving population |
| After both finish | Compare, pick story beats, record OBS | Keep the two replays and scorecard together |
| Last | Edit, narrate, back up and optionally push the source to Git | No API key, account details or private logs on camera |

The time for full runs depends on births, deaths and hardware. Do not book a fixed duration. You can prepare the intro during simulation. Start recording gameplay after inference finishes. Playback is animated and deterministic from the saved decisions.

## 2 · Rehearse for free

```bash
python3 run.py demo && open runs/42/demo/replay.html
```

This tests the simulation and viewer with random choices. The yellow DEMO label identifies it. Do not use it as AI footage. Try Next year to advance, Space or A to play or pause, Family to see the parents and generations, and the slider to jump to a year. Click a person to see their history. F switches to film mode. Escape exits film mode.

## 3 · Start local with ten years

Connect to power and Internet for the initial download. Use Activity Monitor → Memory to watch memory pressure. The launcher obtains hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M automatically, about 11.6 GB. Do not start a separate ollama run session. The caffeinate command keeps macOS from idle sleep for this job. Do not manually put the computer to sleep or close its Terminal window.

```bash
caffeinate -i python3 run.py qwen --until 10 && open runs/42/qwen/replay.html
```

An early extinction is a valid result. Otherwise watch the first ten years and check a villager's prompts and replies. The included Linux pilot had 31 decisions, two births, four survivors and one remaining meal. Your results may differ.

## 4 · Start cloud with one paid year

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
caffeinate -i python3 run.py qwen && open runs/42/qwen/replay.html
```

For cloud, a checkpoint at year ten lets you verify spending again. Both commands below run in the same project folder. Check the first result before running the second.

```bash
caffeinate -i python3 run.py cloud --paid --until 10 --max-calls 100 && open runs/42/cloud/replay.html
```

```bash
caffeinate -i python3 run.py cloud --paid --max-calls 10000 && open runs/42/cloud/replay.html
```

If you want a smaller request allowance, use --max-calls 500 first and increase only after reviewing usage. An upper bound of 100 living agents times 100 years is 10,000 successful requests, usually far fewer. Failed attempts also consume the allowance. An interrupted or timed-out request may have incurred a charge.

## 6 · Compare and record

```bash
python3 run.py compare && open runs/42/comparison.html
```

This requires both real runs to finish or go extinct. The population chart starts with two founders per island. The winner has the most living villagers at the end. Ties use total villager-years alive at dawn. Otherwise a tie stands. The table shows births, peak population, generations, food, theft, deaths, raids and inequality. Gini is calculated among living villagers, with zero meaning equality. No remaining food gives N/A.

Open both linked replays in separate tabs. Use the timeline to align the cuts. In OBS set the output to 1920 × 1080 at 30 fps, capture the browser window, make a short test and check for cropping. Record the opening, the first two family votes, drought, first birth or refusal, first death and last year. Use the Family button for parentage. Check for dropped frames before recording everything. Show the comparison last. Label the footage as replays of model decisions. See VIDEO.md for the script.

Back up the entire runs/42 folder to keep report links working. Each replay.html also plays on its own without Python or Ollama. On your editing computer open the HTML file in a browser. Do not upload private logs to a public repo.

## Manual checkpoint recovery and errors

- Use Control+C, wait for the command prompt, then repeat the command. The runner saves each validated response immediately and world.json after each completed year. An in-flight request may be repeated. A terminal opened later needs the cd command again.
- To regenerate playback without more model calls after at least one complete year, run `python3 run.py qwen --until 1` or `python3 run.py cloud --until 1`. Open the corresponding HTML again. Refresh a tab if it still shows the earlier pilot.
- If the cloud pilot fails after one or two attempts, review usage, fix the error and use --max-calls 4 for the same year. HTTP 401 suggests a key problem, 403 or 404 suggests access or model availability, 429 suggests rate limits or billing. For TLS errors use the Python certificate installer. Never disable verification.
- If the lock is busy, check for a second runner with the same mode and seed. Never copy old Twin Islands checkpoints into this edition. Leave attempt counters and year files intact.
- A new trial needs a new seed. Append --seed 43 to each local, cloud and compare invocation, then open runs/43. Each seed has its own cloud allowance. Report all attempts if you show multiple trials. Matching seeds fix game randomness, not cloud output.
- If you prefer to use your M5 for GPT, copy the folder there before the GPT pilot and bring the entire runs/42/cloud directory back beside runs/42/local before comparing. Keep only one active copy of each run.

## Game rules

- Both islands begin with two adults aged 20 and nine meals each. Every living villager receives one decision request per turn with the same rules, their trait, two recent memories, public conditions and one neighbor. The game selects targets. The AI selects from legal actions.
- [Settlement rules and camera controls](MECHANICS.md) cover woodcutting, combat, specialist jobs, markets, territory, diplomacy, weather, granaries, cattle, research, elections and migration. Click a settlement flag in the replay for its current resources and agreements.
- Farms normally yield two meals. Bad weather in years 4–9 of each ten-year season stops farming unless a well, irrigation or a bridge protects the crop. The shared well needs 1.5 times the season's initial population in work, rounded up. It takes effect the next year and resets each season.
- Eligible adults have at least three meals each and no pending child. They are paired by a seeded shuffle. Each can vote yes or no separately from the work decision. Two yes votes cost one meal each. One year later a child joins with those two meals if either parent survives. There is no immigration. This is an abstract population game with no ancestry exclusions.
- The birth appears in the preceding evening recap. The first child can act in year two. Children can wait or ask for help. When out of food, asking draws a spare meal from a surviving parent after the parent's dinner if available. Children become adults at 18. They inherit one trait with a 20% chance of mutation. Traits influence the prompt only.
- Everyone eats one meal each turn. Two consecutive missed meals cause death. Natural lifespans range from 72 to 88 years and average about 80. The limit including reserved births is 100 for Qwen and standard GPT or 500 for large GPT. Growth depends on choices. No child is guaranteed.
