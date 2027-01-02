# Founders handoff

Open the extracted project in Codex or another coding assistant and paste the following.

> Read WINDOWS.txt, README.md and VIDEO.md. The Intel Mac mini is running Windows natively. Use Start-Windows.cmd or Windows Python. Preserve my paired two-founder yearly simulation. Run py -3 -B -m unittest discover -s tests first. Verify Windows, Python and Ollama. Check runs for existing checkpoints before starting local inference. Use the same seed for both islands. Keep the two separate family votes and one inference per living agent per year. Preserve saved decisions and the historical pilot. Do not send API requests, change model providers or publish to Git without my direction. Never store my key in project files. Show what you actually tested.

run.py handles CLI, API request validation, checkpoints and locking. engines.py wraps local Ollama. SmolLM 135M runs up to eight private models concurrently with one thread each. Each experiment starts with two villagers each in Red, Blue and Gold. island.py owns decisions, parent matching, aging and resolution. report.py builds offline replay HTML and the comparison. src/controller.js and src/duo.js control playback and the island. examples/pilot.json is the historical ten-day local example. Build new replays from a saved world with report.render(world, output_folder). Checkpoints from the 20-founder edition are incompatible. Changing rules during a trial invalidates historical comparisons.

Verified on a Linux CPU with real SmolLM2 360M through day ten, 31 decisions and two births. Chromium replay, timeline, family view and detail cards checked. GPT endpoint tested using mock data only. No live paid run or Intel Mac benchmark. If a cloud model is changed later, update provider schema, price notes, UI labels and tests together and use a new seed.

Windows support uses msvcrt locks, private Ollama process cleanup through taskkill /T, and explicit UTF-8 reads. Windows CI is configured. Native Windows and paid API execution still need verification. Use launcher.py for the menu and Setup-Windows.cmd for optional prerequisites.
