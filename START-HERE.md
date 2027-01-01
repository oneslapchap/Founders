**On a Mac?** Follow the [Mac quick start](MAC.md). Run `bash Start.command` in the project folder.

FOUNDERS | WINDOWS QUICK START
Intel Mac mini running Windows | Two founders per experiment

1. Extract the entire Founders-Windows.zip using Extract All in File Explorer.
   Use a new writable local folder, for example C:\Games\Founders-Windows.
   Do not run scripts inside the ZIP or copy in old 20-person checkpoints.
   Use winver to check Windows. Ollama requires Windows 10 22H2 or newer.
   For an instant preview, open examples\Founders-Pilot.html. No install needed.

2. Double-click Setup-Windows.cmd if you need prerequisites.
   Choose Y for each missing program. It uses winget and prompts before installing.
   If a command fails or winget is missing, use the official installers instead.
   Python 3.12 x64 recommended, enable Add Python to PATH if offered.
   https://www.python.org/downloads/windows/
   https://ollama.com/download/windows
   https://git-scm.com/download/win
   Python runs the program. Ollama is only needed for local AI. Git is optional.
   No pip packages, Visual Studio, WSL, Bash or PowerShell policy changes needed.
   Allow 6 GB for setup plus 726 MB per SmolLM2 villager or 9.3 GB per Qwen villager.
   Open Ollama once after installation. Close and reopen the launcher after installs.

3. Double-click Start-Windows.cmd and choose an experiment.
   1  Local SmolLM2 with private weights per villager
   2  Paid GPT with two founders
   3  Paid GPT large village with 20 founders
   4  Local Qwen3 14B, 9.3 GB of disk per villager, one loaded at a time
   Enter the total number of days. Each run starts a fresh village on day 1
   using the first unused seed for that experiment. Extinction ends the run.
   Earlier saves and replays remain available in their own folders.
   Press Enter on an empty prompt to go back or quit.
   For offline checks run Start-Windows.cmd --check in Command Prompt.

4. Paid GPT setup, for options 2 and 3
   Set up separate OpenAI API billing, confirm access to gpt-6-luna and create a key.
   https://platform.openai.com/settings/organization/billing/overview
   https://platform.openai.com/api-keys
   https://platform.openai.com/usage
   Capture no video while pasting your key. Type PAID only if ready to incur charges.
   Paste the key only at the hidden API key prompt, then press Enter. Per-run prompts
   are normal. OPENAI_API_KEY is used automatically if present. Never save a key in Git.
   The launcher limits each experiment to 10,000 attempts per seed. No dollar cap.
   A failed request may count or incur a charge. Review usage after each pilot.
   ChatGPT subscription credits do not cover the API.

5. Results and recovery
   The launcher requests that Windows stay awake while working. Keep the computer on.
   You can stop with Ctrl+C. Let the process close, then reopen Start-Windows.cmd.
   The launcher always starts a new village, even after an interrupted run.
   A request in flight might be repeated. Completed days persist in world.json.
   Replays are under runs\<seed>\local, qwen, cloud or cloud-large in replay.html.
   Run py -3 run.py compare --seed 42 to score the first 100 days for seed 42. Back up runs separately from Git.
   The app runs inference first and opens the animated replay at the end of each stage.
   For troubleshooting, commands, filming and GitHub instructions see README.md.

6. Filming
   Open replay.html and press Space to play or pause. Next day plays one day.
   Drag the timeline to pause anywhere. Use [ and ] for speed, C for camera,
   H for labels and F for film mode. Escape returns to the controls.
   Capture the replay in OBS after the run. See VIDEO.md for details.
