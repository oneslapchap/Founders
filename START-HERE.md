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
   Allow 6 GB for setup plus 726 MB per local villager ever activated.
   Open Ollama once after installation. Close and reopen the launcher after installs.

3. Double-click Start-Windows.cmd. Enter a menu number and press Enter.
   1  Check Python, run offline tests and check for Ollama and Git.
   2  Rehearse with a random demo. This is not AI footage.
   3  Start the local AI pilot through day ten. First use downloads smollm2:360m
      through Ollama (about 725 MB). Keep the PC online for this download.
      Check Task Manager > Performance > Memory. Do not start your own model chat.
   5  Optional paid GPT one-day pilot. Read the API notes below before running.
   4  Resume local and finish through day 100 or extinction.
   6  Continue paid GPT through day ten. Check usage before continuing.
   7  Finish paid GPT through day 100 or extinction.
   8  Compare after BOTH finish. View population, survivor counts and other outcomes.
   9  Open the included real Linux pilot from examples.
   B  Separate paid GPT village with 2–100 starting adults. See README.md.
   L  Open your local replay. G opens your GPT replay. F opens the results folder.
   Q  Quit when back at the menu.

4. Paid GPT setup, for options 5, 6, 7 and B
   Set up separate OpenAI API billing, confirm access to gpt-6-luna and create a key.
   https://platform.openai.com/settings/organization/billing/overview
   https://platform.openai.com/api-keys
   https://platform.openai.com/usage
   Capture no video while pasting your key. Type PAID only if ready to incur charges.
   Paste the key only at the hidden API key prompt, then press Enter. Per-run prompts
   are normal. OPENAI_API_KEY is used automatically if present. Never save a key in Git.
   The 2 / 100 / 10000 caps count cumulative attempts for seed 42, not dollars.
   A failed request may count or incur a charge. Review usage after each pilot.
   ChatGPT subscription credits do not cover the API.

5. Results and recovery
   The launcher requests that Windows stay awake while working. Keep the computer on.
   You can stop with Ctrl+C. Let the process close, then reopen Start-Windows.cmd.
   Pick the same option to resume from saved decisions or a higher stage to continue.
   A request in flight might be repeated. Completed days persist in world.json.
   Results are under runs\42\local and runs\42\cloud, each with a replay.html.
   runs\42\comparison.html links to both replays. Back up runs separately from Git.
   The app runs inference first and opens the animated replay at the end of each stage.
   For troubleshooting, commands, filming and GitHub instructions see README.md.

6. Filming
   Open replay.html and press Space to play or pause. Next day plays one day.
   Drag the timeline to pause anywhere. Use [ and ] for speed, C for camera,
   H for labels and F for film mode. Escape returns to the controls.
   Capture the replay in OBS after the run. See VIDEO.md for details.
