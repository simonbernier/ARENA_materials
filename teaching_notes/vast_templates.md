# Vast.ai templates for the course (instructor notes)

Participants rent GPUs only on Vast.ai. Three templates cover every GPU week, named AISM ARENA 16GB, AISM ARENA 24GB and AISM ARENA 40+GB. They live in the
instructor's Vast account; each one's share link is in `SETUP_GUIDE.html` (the `VAST_TEMPLATE_LINKS`
object near the top of its script).

## Extra Filters: paste exactly this into each template

The console's Extra Filters field takes space-separated conditions such as `gpu_ram>=15000`. Paste the
whole line for each template, replacing what is there:

AISM ARENA 16GB (cards of 16 to 20 GB)

```
cuda_max_good>=13.0 compute_cap>=800 num_gpus=1 cpu_arch in [amd64] verified=true reliability2>=0.98 inet_down>=200 gpu_ram>=15000 gpu_ram<=22000 disk_space>=80
```

AISM ARENA 24GB (cards of 24 to 32 GB)

```
cuda_max_good>=13.0 compute_cap>=800 num_gpus=1 cpu_arch in [amd64] verified=true reliability2>=0.98 inet_down>=200 gpu_ram>=23000 gpu_ram<=38000 disk_space>=100
```

AISM ARENA 40+GB (cards of 40 to 80 GB)

```
cuda_max_good>=13.0 compute_cap>=800 num_gpus=1 cpu_arch in [amd64] verified=true reliability2>=0.98 inet_down>=200 gpu_ram>=39000 gpu_ram<=82000 disk_space>=200 pci_gen>=3
```

After saving, check on the search page with the template selected: every offer's CUDA number should
read 13.0 or more, and every GPU should have at least the template's memory.

## Why the first version did not filter

The console turns that text into the stored filters with its own small parser (read from the console's
JavaScript on 2026-12-12). Unlike the `vastai` command-line tool, it **does not translate field names or
units**, and it only knows the operators `>=`, `<=`, `=`, `>`, `<` and `in [...]`:

| What | Correct in the console | What went wrong |
|---|---|---|
| Driver's CUDA version | `cuda_max_good>=13.0` | `cuda_vers` is a CLI-only alias: stored as-is, then ignored by the search |
| GPU memory | `gpu_ram>=15000` (megabytes) | `gpu_ram>=15` was read as 15 MB and let 6 GB cards through |
| Reliability | `reliability2>=0.98` | `reliability` is a CLI-only alias |
| x86_64 hosts only | `cpu_arch in [amd64]` (spaces around `in`) | |
| Excluding a card | not possible: there is no `notin` or `!=` | |

How it was checked: the three lines above, and the original one, were run through the console's own
parser code and the result sent to Vast's offer search (`/api/v0/bundles/`). The original reproduced
the problem (CUDA 12.7 hosts, 6 GB cards); with the lines above every offer met every condition.

Vast reports GPU memory in MB, a little under the nominal size, as seen on 2026-12-12: 16 GB cards
15,352 to 16,380, 20 GB cards about 20,470, 24 GB cards 23,028 (A10) to 24,576, 32 GB cards up to 32,760,
the A100 40 GB 40,960, 48 GB cards 46,068 to 49,140, and 80 GB cards 81,559 (H100) to 81,920 (A100). The
limits sit in the gaps between those groups, so each template gets whole classes of cards:

| Template | Lower | Upper | Cards seen on 2026-12-12 |
|---|---|---|---|
| 16GB | 15000 | 22000 | RTX A4000, 4060 Ti, 5060 Ti, 5070 Ti, 4080, 5080, RTX A4500 and RTX 4000 Ada (20 GB) |
| 24GB | 23000 | 38000 | A10, L4, RTX 3090 / 3090 Ti, RTX A5000, RTX 4090, RTX 4500 Ada, RTX 5090 and RTX 5000 Ada (32 GB) |
| 40+GB | 39000 | 82000 | A100 40/80 GB, A40, L40, L40S, RTX A6000, RTX 6000 Ada, H100 80 GB; nothing above 80 GB |

Two conditions on the same field (`gpu_ram>=15000 gpu_ram<=22000`) are combined by the console into one
range; each line above was checked that way against Vast's search.

## Why these conditions

- **CUDA 13.0 or newer.** `install_uv.sh` installs PyTorch from PyPI, and `requirements.txt` asks for
  `torch>=2.11`, which PyPI builds against CUDA 13 (torch 2.15 on Linux pulls CUDA runtime 13.2). CUDA 13
  needs an NVIDIA driver from the 580 series or newer. Vast's CUDA number (`cuda_max_good`) is the newest
  CUDA version the host's driver supports. On an older driver everything installs, but
  `torch.cuda.is_available()` is False.
- **Ampere or newer (`compute_cap>=800`).** CUDA 13 and PyTorch's CUDA 13 wheels dropped Maxwell, Pascal
  and Volta (V100, P100, Titan V, GTX 10-series): such a card can show CUDA 13.0 on Vast and still fail
  with "no kernel image is available". Turing (RTX 20-series, T4) still runs, but has no hardware bf16,
  which RLVR (2.4.2) and the chapter 4 models use.
- **x86_64 only (`cpu_arch in [amd64]`).** The course has only been installed and run on x86_64; this
  also removes the ARM-based GB10.
- **CMP 170HX (40+GB template only): hidden with `pci_gen>=3`.** It is a mining card with crippled
  compute, and it showed up among the cheapest 40+GB offers. Every CMP 170HX offer sat on a PCIe 2 mining
  rig, and no other card in that template did, so `pci_gen>=3` removes them and nothing else (checked
  against the live search on 2026-12-12, added to the template the same day). Do not add it to the 16GB
  template: some RTX A4000 offers there are on PCIe 2 hosts.
- **A16: not excluded.** It is a virtualisation board of small, slow GPUs that reports more compute than
  an RTX A4000, so no threshold separates it. It is rare and not among the cheap offers (1 of 64 offers in
  the 16GB template, 41st by price, on 2026-12-12). The guide no longer warns about either card.
- **One GPU, verified host, reliability at least 0.98, 200 Mb/s download** keeps out flaky offers and
  slow model downloads.

Sources: NVIDIA, "Navigating GPU architecture support" (CUDA 13 drops CC below 7.5); PyTorch dev-discuss,
"CUDA 12.6 wheels will no longer be published from PyTorch 2.15" (CUDA 13 builds cover Turing to
Blackwell); `upstream/main:requirements.txt` header; RLVR's `has_native_bf16()` warning ("needs Ampere or
newer").

## The three templates

| | AISM ARENA 16GB | AISM ARENA 24GB | AISM ARENA 40+GB |
|---|---|---|---|
| For | Week 2 (optional), week 12 in reduced mode, most optional chapter 1 and 4 modules | Week 8 (RLHF + RLVR at full size), 1.3.2-1.3.4 | Week 4 Linear Probes, week 12 at full size (4.1 and 4.4) |
| Disk Space | 80 GB | 100 GB | 200 GB |
| GPU memory | 16 to 20 GB | 24 to 32 GB | 40 to 80 GB |
| Cheapest offers on 2026-12-12 | RTX A4000 $0.09/h, RTX 4070S Ti $0.12/h | RTX 3090 / 3090 Ti $0.22/h | A100 PCIe $0.33/h, A100 SXM4 $0.41/h |

GPU memory figures per module come from learn.arena.education/system-requirements (measured on an RTX
A4000). Every module detects small cards and switches to a reduced mode that fits 16 GB, at the cost of
slightly different results; the 24 and 40+ GB templates run them as written.

### Common to all three

- Image Path:Tag: `vastai/base-image:cuda-13.0.3-auto` (Vast's base image on CUDA 13.0, so it runs on
  any host that passes the CUDA filter). Checked on an RTX A4000 rented from AISM ARENA 16GB on 2026-12-12:
  driver 615.71, 80 GB disk, `install_uv.sh --platform vastai` ran (so sudo works), new terminals open
  with the course's `.venv` active and outside tmux, and `.env` loads from `ARENA_materials/.env`. `HF_HOME`
  is not set on this image, so models download to `~/.cache/huggingface` on the same 80 GB disk.
- Launch mode: **Interactive shell server, SSH**, with direct SSH connections.
- On-start script (runs on every start, as root; harmless to repeat):

  ```
  touch ~/.no_auto_tmux
  apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git curl libgl1 libglib2.0-0 libegl1 libosmesa6 > /dev/null 2>&1 || true
  ```

  `~/.no_auto_tmux` stops Vast from wrapping every terminal in tmux, which confuses VS Code's terminal
  (docs.vast.ai SSH guide, "Tmux"). The libraries are what OpenCV and the MuJoCo video recorder need.
- Visibility: private is fine; a shared link still works for others.

## Share links (in the guide's `VAST_TEMPLATE_LINKS`)

- AISM ARENA 16GB: https://cloud.vast.ai/?ref_id=869476&creator_id=869476&name=AISM%20ARENA%2016GB
- AISM ARENA 24GB: https://cloud.vast.ai/?ref_id=869476&creator_id=869476&name=AISM%20ARENA%2024GB
- AISM ARENA 40+GB: https://cloud.vast.ai/?ref_id=869476&creator_id=869476&name=AISM%20ARENA%2040%2BGB

These are referral links: each opens the newest template with that name, so editing a template needs no
new link, but renaming one breaks its link. Logged out, Vast does not return the template (the request
goes to user "undefined"), so participants must sign in to Vast before opening a link; the guide says so.

## Test rental (done 2026-12-12)

An RTX A4000 from **AISM ARENA 16GB**, set up by following section 5 of the guide:

- GPU: RTX A4000, 16 GB, driver 615.71 (`nvidia-smi` on this driver printed no "CUDA Version" line, so the
  guide's troubleshooting checks the driver version, 580 or higher, instead).
- On-start script ran: `~/.no_auto_tmux` present, terminals outside tmux, `import cv2` works (OpenCV 5.1.0;
  apt installs GLib as `libglib2.0-0t64` on this image's Ubuntu, so a `dpkg -l libglib2.0-0` check misses it).
- `./install_uv.sh --platform vastai` completed; new terminals open with `.venv` active.
- Keys loaded from `ARENA_materials/.env` (copied with `scp`), checked through `arena_lib.setup('4.4')`.
- `chapter2_rl/exercises/part42_rlvr/solutions.py` (RLVR, bf16, the 16 GB reduced mode) ran to the end.

Caveat: the machine cloned the instructor's fork without a Sync fork first, so it ran the fork's `main` at
`c4ec0b19`, behind upstream on that day. Repeat the test after a template or `requirements.txt` change.
