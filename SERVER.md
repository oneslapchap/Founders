# GPU civilization on Runpod

For a fresh experiment, use one NVIDIA GPU with Qwen3 8B. Each living villager gets a separate monthly prompt with seven memories, a census and original dialogue. vLLM batches concurrent requests. The simulation still resolves decisions in villager order. This mode has separate seeds and saves from Codex. Changing models changes the experiment.

## Prepare a Pod

1. Choose a dedicated on-demand Linux Pod, for example an RTX 5090 with 32 GB VRAM. Use a current Runpod PyTorch image with Python, SSH over exposed TCP and a CUDA 12.8 or newer compatible driver. Check the actual hourly rate. Allow space for wheels, model weights and history. Start with a 100 GB **volume disk** mounted at `/workspace` and monitor free space. Keep port 8000 private. Use a Pod that supports Stop.
2. On the Mac, in Founders, replace the connection details with the direct TCP SSH host and port shown by Runpod. The transfer includes committed project files only. Use a new directory on the first upload.

```bash
export HOST=root@YOUR_POD_IP PORT=YOUR_SSH_PORT
git archive HEAD | ssh -p "$PORT" "$HOST" 'mkdir /workspace/Founders && tar -x -C /workspace/Founders'
ssh -p "$PORT" "$HOST"
```

3. In the Pod terminal, verify GPU access and install [vLLM](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/index.html). Use a fresh environment. Setup time is billable and outside the job timer.

```bash
cd /workspace/Founders
nvidia-smi
df -h /workspace
python3 -m pip install uv
uv venv --python 3.12
uv pip install vllm --torch-backend=auto
.venv/bin/vllm --version
```

## Ubuntu launcher

After setup, double-click **Founders GPU** (`Founders GPU.desktop`) in the Founders folder. The shortcut ships with the repository. If prompted, allow launching. If executable permissions were lost, run `bash Start-Linux.sh --install` in that folder. You can also run `bash Start-Linux.sh` directly.

Before replacing a checkout, back up `runs/`. Git excludes saves, the Python environment and the model cache. A fresh clone needs the setup steps above.

Choose **1** and enter the number of years for a new Qwen3 8B simulation. The launcher reserves the first unused server seed starting at 42, skipping partial folders too. Choose **4** to select a saved GPU simulation, press **C**, then enter the total year to reach. Resuming keeps the saved seed and model. Both paths default to 64 simultaneous decisions, with a 48-hour limit and archive-only saving. Each living villager makes one decision per month. If throughput drops or GPU memory runs low, try `FOUNDERS_CONCURRENCY=32 bash Start-Linux.sh` from the project directory. Allow the previous launcher’s vLLM server to unload after 10 idle minutes before comparing limits. New launcher-managed vLLM servers target 85% GPU memory utilization. A reused server keeps its original settings. If the simulation fails because its engine dies or runs out of GPU memory, the supervisor waits 10 seconds and retries the same seed from its checkpoint up to twice, halving concurrency each time (normally 64 → 32 → 16). Retries share the original time limit. Startup failures and benchmarks do not trigger recovery. **M** opens the regular menu and **Q** exits. The USD 1.39 hourly rate is an example for estimates only. The launcher never stops the rented machine.

You can close the terminal after startup. Double-click again during the run to follow the current log under `runs/overnight-<seed>-*`. Startup details go to `runs/vllm.log`. Copy `runs/<seed>/server/` to your Mac and rebuild the replay as described below.

## Benchmark first

Enter the actual compute rate in USD in place of 1.39. This foreground test loads [Qwen3 8B](https://huggingface.co/Qwen/Qwen3-8B) and runs one synthetic June at each of 50, 100, 200 and 300 villagers. Stay connected. The test stops vLLM on exit. **The Pod keeps billing** until you stop it or start a job that successfully stops it.

```bash
.venv/bin/python overnight.py --benchmark --until 300 --hours 1 --hourly 1.39
cat runs/benchmark-results.json
```

The 300-year goal allows 16 seconds per month on average. The growth estimate interpolates the measured month times at the population cap (year plus nine, up to 340), using the nearest sample outside 50–300. It includes decisions, resolution and checkpointing. Startup, chapter exports, changing prompt lengths, population fluctuations and real diplomacy can change the outcome. Leave headroom. If the estimate is too slow, try `--model Qwen/Qwen3-4B` for both commands, or benchmark a larger GPU. A 14B or 32B model may require more VRAM. Use `--concurrency 32` if memory is tight.

## Storage for long runs

Use `--until 1000` on the benchmark to project 12,000 months. Each sample in `runs/benchmark-results.json` reports compressed monthly archives (`archive_gb`) and offline chapters (`replay_gb`) in decimal GB at that constant population. The model is shared. The current cap reaches 340 living villagers and reserved births, even if thousands of different villagers live over the centuries.

On one H100 80 GB with Qwen3 8B and concurrency 64, a synthetic month at 300 villagers took 8.50 seconds. Repeating that month for 1,000 years would use about 1.2 GB for archives and 16.2 GB for HTML. The model cache and Python environment used about 25 GiB together. Allow extra space for installer caches, logs, temporary files and growing history, especially ancestors and buildings. Check `df -h .` and `du -sh runs/*/server` periodically.

For the smallest transfer, add `--archive-only` to the simulation command with either `overnight.py` or `run.py server`. This keeps the monthly archives and resume state and skips all HTML generation. Existing chapters stay unchanged. Copy the server directory to your Mac and use the replay command below to generate the HTML there without a GPU.

## Start a detached overnight job

Use a dedicated Pod. The following command **requests a stop of the whole Pod** on completion, extinction, error or timeout. It uses the [Pod's own environment variables](https://docs.runpod.io/pods/templates/environment-variables). Never paste a personal API key into the project. Verify that both variables exist and the path is on the persistent volume before starting.

```bash
cd /workspace/Founders
test -n "$RUNPOD_POD_ID" && test -n "$RUNPOD_API_KEY" && echo "Pod variables present"
nohup .venv/bin/python -u overnight.py --seed 42 --until 300 --hours 16 --hourly 1.39 --stop-pod > overnight.log 2>&1 < /dev/null &
tail -f overnight.log
```

Check for actual month progress before disconnecting. Use Ctrl+C to exit `tail`. The time limit includes model startup. Shorten it to include previous setup and benchmark time in your budget. The stop request can take extra time or fail if the Pod loses connectivity or the supervisor dies. **Verify the stopped state in the console** and set a separate spending limit where available. [Stopping releases the GPU](https://docs.runpod.io/pods/manage-pods) and retains the volume disk with storage charges. Terminating deletes that disk.

- `runs/vllm.log` records model startup. `runs/42/server/progress.json` reports the last 12 months' pace and estimated GPU costs since simulation start. It excludes setup, storage, earlier sessions and taxes.
- Repeat the same command to resume. Valid pending answers are reused. Only one supervisor should run per Pod. Use another seed for a new experiment. Use `--until 500` or `--until 1000` for longer runs. Extinction ends a run.
- For an existing loopback vLLM service with Qwen3 8B, use launcher option 6 or `python3 run.py server --seed 42 --until 300`. This path has no timer or Pod control. The default [structured output](https://docs.vllm.ai/en/stable/features/structured_outputs/) schema enforces legal decisions. Thinking is disabled. No Codex or paid API fallback is used.

## Download and watch

- **Watch on a Mac** by copying `runs/42/server/watch/` with its index and all chapter files. Open `index.html` in a browser. For a single chapter, just take its `year-*.html` file. No model files or Python are needed for these HTML files.
- **Rebuild or continue** by copying the whole `runs/42/server/` directory, including `world.json`, all numbered `.json.gz` files starting with `000000.json.gz`, and any pending decisions. Use this option for archive-only runs. Replace 42 with your seed.

A 1,000-year run produces 20 chapters. Each 50-year chapter is offline HTML with its own ledger, memories and playback controls. A normal finish includes the final partial chapter. After a timeout, resume or rebuild the last partial chapter from the monthly archives without inference. Keep the **entire** server directory for recovery, including compressed monthly files and any pending decisions.

After a Pod stop, restart it to retrieve files, check the new SSH host and port, then run on the Mac from Founders. Restarting may incur compute charges. Use an empty destination to avoid mixing experiments.

```bash
export HOST=root@YOUR_POD_IP PORT=YOUR_SSH_PORT
mkdir -p runs/42
test ! -e runs/42/server && scp -P "$PORT" -r "$HOST:/workspace/Founders/runs/42/server" runs/42/
python3 run.py server --seed 42 --replay-only
open runs/42/server/watch/index.html
```

For playback alone, copy just the remote `watch` folder and open its `index.html`. Check the recording and backup before deleting the Pod. Saved experiments in launcher option 4 can rebuild the chapter index with **R**. Continuing a server village requires its original vLLM model.
