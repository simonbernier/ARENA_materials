# Vast.ai templates for the course (instructor notes)

Participants rent GPUs only on Vast.ai. Three templates cover every GPU week. They live in the
instructor's Vast account; each one's share link is in `SETUP_GUIDE.html` (the `VAST_TEMPLATE_LINKS`
object near the top of its script).

## Why these filters

- **CUDA 13.0 or newer.** `install_uv.sh` installs PyTorch from PyPI, and `requirements.txt` asks for
  `torch>=2.11`, which PyPI builds against CUDA 13 (torch 2.15 on Linux pulls CUDA runtime 13.2). CUDA 13
  needs an NVIDIA driver from the 580 series or newer. Vast's "CUDA" number is the newest CUDA version
  the host's driver supports, so it must read 13.0 or more. On an older driver everything installs, but
  `torch.cuda.is_available()` is False.
- **Ampere or newer (compute capability 8.0).** CUDA 13 and PyTorch's CUDA 13 wheels dropped Maxwell,
  Pascal and Volta (V100, P100, Titan V, GTX 10-series): such a card can show CUDA 13.0 on Vast and still
  fail with "no kernel image is available". Turing (RTX 20-series, T4) still runs, but has no hardware
  bf16, which RLVR (2.4.2) and the chapter 4 models use.
- **x86_64 hosts only, and no CMP 170HX, A16 or GB10.** The CMP 170HX is a mining card (crippled compute,
  slow bus); the A16 is a virtualisation board of small, slow GPUs; the GB10 is an ARM machine, and the
  course has only been installed and run on x86_64.
- **One GPU, verified host, reliability at least 0.98, 200 Mb/s download** keeps out flaky offers and
  slow model downloads.

Sources: NVIDIA, "Navigating GPU architecture support" (CUDA 13 drops CC below 7.5); PyTorch dev-discuss,
"CUDA 12.6 wheels will no longer be published from PyTorch 2.15" (CUDA 13 builds cover Turing to
Blackwell); `upstream/main:requirements.txt` header; RLVR's `has_native_bf16()` warning ("needs Ampere or
newer").

## The filter format (what went wrong the first time)

A template's **Extra Filters** are stored as JSON in the names and units of Vast's search API, which
differ from the `vastai search offers` command-line syntax:

| What | Correct in Extra Filters (JSON) | CLI syntax, ignored or wrong in JSON |
|---|---|---|
| Driver's CUDA version | `"cuda_max_good": {"gte": 13.0}` | `cuda_vers>=13.0` is silently ignored |
| GPU memory | `"gpu_ram": {"gte": 15000}`, in **MB** | `gpu_ram>=15` means 15 MB and filters nothing |
| Compute capability | `"compute_cap": {"gte": 800}` (capability x 100) | same name |
| Reliability | `"reliability2": {"gte": 0.98}` | `reliability>0.98` |
| Exclude a value | `"gpu_name": {"notin": [...]}` | `nin` is rejected with HTTP 400 |

Each row was checked on 2026-12-12 by sending the filter to Vast's offer search (`/api/v0/bundles/`) and
reading the returned offers: with `cuda_vers` the results still included CUDA 12.4 hosts, with
`gpu_ram >= 15` they still included 3 GB cards; with the JSON below every result met every filter.
Vast's own public templates store their filters the same way, for example
`{"cuda_max_good": {"gte": 12.4}}`.

## The three templates

| | ARENA 16GB | ARENA 24GB | ARENA 40+GB |
|---|---|---|---|
| For | Week 2 (optional), week 12 in reduced mode, most optional chapter 1 and 4 modules | Week 8 (RLHF + RLVR at full size), 1.3.2-1.3.4 | Week 4 Linear Probes, week 12 at full size (4.1 and 4.4) |
| Disk Space | 80 GB | 100 GB | 200 GB |
| Cheapest offers on 2026-12-12 | RTX A4000 $0.09/h, RTX 4060 Ti, RTX 5060 Ti $0.11/h | RTX 3090 $0.18/h, L4 $0.22/h, RTX 3090 Ti | A100 PCIe $0.33/h, L40 $0.47/h, A100 SXM4 / RTX A6000 $0.51/h |

GPU memory figures per module come from learn.arena.education/system-requirements (measured on an RTX
A4000). Every module detects small cards and switches to a reduced mode that fits 16 GB, at the cost of
slightly different results; the 24 and 40+ GB templates run them as written.

### Extra Filters, to paste as they are

ARENA 16GB:

```json
{"cuda_max_good": {"gte": 13.0}, "compute_cap": {"gte": 800}, "gpu_ram": {"gte": 15000}, "num_gpus": {"eq": 1}, "disk_space": {"gte": 80}, "cpu_arch": {"in": ["amd64"]}, "gpu_name": {"notin": ["CMP 170HX", "A16", "GB10"]}, "verified": {"eq": true}, "reliability2": {"gte": 0.98}, "inet_down": {"gte": 200}}
```

ARENA 24GB:

```json
{"cuda_max_good": {"gte": 13.0}, "compute_cap": {"gte": 800}, "gpu_ram": {"gte": 23000}, "num_gpus": {"eq": 1}, "disk_space": {"gte": 100}, "cpu_arch": {"in": ["amd64"]}, "gpu_name": {"notin": ["CMP 170HX", "A16", "GB10"]}, "verified": {"eq": true}, "reliability2": {"gte": 0.98}, "inet_down": {"gte": 200}}
```

ARENA 40+GB:

```json
{"cuda_max_good": {"gte": 13.0}, "compute_cap": {"gte": 800}, "gpu_ram": {"gte": 39000}, "num_gpus": {"eq": 1}, "disk_space": {"gte": 200}, "cpu_arch": {"in": ["amd64"]}, "gpu_name": {"notin": ["CMP 170HX", "A16", "GB10"]}, "verified": {"eq": true}, "reliability2": {"gte": 0.98}, "inet_down": {"gte": 200}}
```

The memory thresholds sit just under the cards' real sizes, because Vast reports them in MiB minus a
little: 16 GB cards show 15,352 to 16,380, 24 GB cards about 24,576, and the A100 40 GB shows 40,960.

### Common to all three

- Image Path:Tag: `vastai/base-image:cuda-13.0.3-auto` (Vast's base image on CUDA 13.0, so it runs on
  any host that passes the CUDA filter). The Vast machine used for the November tests had sudo, uv and
  `HF_HOME=/workspace/.hf_home` preinstalled; confirm this image does too in the test rental below
  (`install_uv.sh --platform vastai` needs sudo).
- Launch mode: **Interactive shell server, SSH**, with direct SSH connections.
- On-start script (runs on every start, as root; harmless to repeat):

  ```
  touch ~/.no_auto_tmux
  apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git curl libgl1 libglib2.0-0 libegl1 libosmesa6 > /dev/null 2>&1 || true
  ```

  `~/.no_auto_tmux` stops Vast from wrapping every terminal in tmux, which confuses VS Code's terminal
  (docs.vast.ai SSH guide, "Tmux"). The libraries are what OpenCV and the MuJoCo video recorder need.
- Visibility: private is fine; a shared link still works for others.

## Editing them in the web console

1. Go to https://cloud.vast.ai/templates/, "My Templates", and click the pencil on the template.
2. Replace the whole **Extra Filters** content with that template's JSON above.
3. Save. Then check: on the search page, with the template selected, every offer's CUDA number should be
   13.0 or more and every GPU should meet the template's memory.
4. On the template card, click the three dots (bottom right) and choose **Copy template link** (fixed
   to this exact version) or **Copy referral link** (always the newest template with this name). A
   template link changes when you save an edit: copy the new one into the guide.

## Share links (in the guide's `VAST_TEMPLATE_LINKS`)

- ARENA 16GB: https://cloud.vast.ai?ref_id=869476&template_id=4a736cdcc866794194a157fd14a25684
- ARENA 24GB: https://cloud.vast.ai?ref_id=869476&template_id=799165b4da60c2c20a237936f2092052
- ARENA 40+GB: https://cloud.vast.ai?ref_id=869476&template_id=1c3711f552046cce77c174e94a1efb02

These are the links from 2026-12-12, before the filter fix. If you used **Copy template link** and then
edit a template, its link moves to the new version: replace it here and in the guide.

## Test once

Rent the cheapest offer from **ARENA 16GB** and follow section 5 of the guide end to end (connect,
clone, `./install_uv.sh --platform vastai`, check line). It should print an Ampere-or-newer GPU name.
Destroy it afterwards.
