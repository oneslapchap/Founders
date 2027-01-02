**On a Mac?** Follow the [Mac quick start](MAC.md). Run `bash Start.command` in the project folder.

FOUNDERS | WINDOWS QUICK START
Intel Mac mini running Windows | Six founders per experiment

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
   Allow 92 MB for the base model plus 92 MB per SmolLM villager, starting at 552 MB for six.
   Open Ollama once after installation. Close and reopen the launcher after installs.

3. Double-click Start-Windows.cmd and choose an experiment.
   1  Local SmolLM 135M, up to eight private models in parallel
   2  GPT via Codex
   3  GPT via Codex with longer memory and room to grow to 340 villagers
   4  Saved experiments (watch or continue)
   5  Storage (inspect and clear idle private model copies)
   Options 1-3 start with two villagers each in Red, Blue and Gold.
   Enter the total number of years. There are 12 monthly turns per year. Each run starts a fresh village in year 1
   using the first unused seed for that experiment. Extinction ends the run.
   Earlier saves and replays remain available in their own folders.
   Press Enter on an empty prompt to go back or quit.
   For offline checks run Start-Windows.cmd --check in Command Prompt.

4. GPT setup for options 2 and 3
   Install the Codex CLI from https://developers.openai.com/codex/cli/
   Run codex login with ChatGPT and check codex login status.
   Set your default Codex model or set FOUNDERS_MODEL to its model ID.
   Each living villager uses one Codex session per month. Plan limits apply.
   Start with one year. No API key is needed. See README.md for details.

5. Results and recovery
   The launcher requests that Windows stay awake while working. Keep the computer on.
   You can stop with Ctrl+C. Use option 4 to resume.
   Select 4, pick your village, then W to watch or C to continue to a target year.
   See CONTINUING.md for details on partial months and reasoning effort.
   A request in flight might be repeated. Completed months persist in world.json.
   Replays are under runs\<seed>\smol, codex or codex-large in replay.html.
   Run py -3 run.py compare --seed 42 to score matched runs for seed 42. Back up runs separately from Git.
   The app runs inference first and opens the animated replay at the end of each stage.
   For troubleshooting, commands, filming and GitHub instructions see README.md.

6. Filming
   Open replay.html and press Space to play or pause. Next month plays one month.
   Drag the timeline to pause anywhere. Use [ and ] for speed, C for camera,
   H for labels and F for film mode. Escape returns to the controls.
   Capture the replay in OBS after the run. See VIDEO.md for details.
