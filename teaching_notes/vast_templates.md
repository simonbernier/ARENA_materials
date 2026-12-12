# Vast.ai templates for the course (instructor notes)

Participants rent GPUs only on Vast.ai. Three templates cover every GPU week. You create them once in
your Vast account, copy each one's share link, and paste the links into `SETUP_GUIDE.html`
(the `VAST_TEMPLATE_LINKS` object near the top of its script). Until you do, the guide shows
participants the same settings to enter by hand.

## Why these filters

- **CUDA 13.0 or newer** (`cuda_vers>=13.0`). `install_uv.sh` installs PyTorch from PyPI, and
  `requirements.txt` asks for `torch>=2.11`, which PyPI builds against CUDA 13 (torch 2.15 on Linux pulls
  CUDA runtime 13.2). CUDA 13 needs an NVIDIA driver from the 580 series or newer. Vast's "CUDA" number
  is the newest CUDA version the host's driver supports, so it must read 13.0 or more. On an older
  driver everything installs, but `torch.cuda.is_available()` is False.
- **Ampere or newer** (`compute_cap>=800`). CUDA 13 and PyTorch's CUDA 13 wheels dropped Maxwell,
  Pascal and Volta (V100, P100, Titan V, GTX 10-series): such a card can show CUDA 13.0 on Vast and still
  fail with "no kernel image is available". Turing (RTX 20-series, T4) still runs, but has no hardware
  bf16, which RLVR (2.4.2) and the chapter 4 models use. So the templates start at Ampere (compute
  capability 8.0): RTX 30-series and newer, RTX A4000-A6000, A10, A40, A100, L4, L40S, H100, RTX 50-series.
- **One GPU, verified host, reliability above 0.98, 200 Mb/s download** keeps out flaky offers and
  slow model downloads.

Sources: NVIDIA, "Navigating GPU architecture support" (CUDA 13 drops CC below 7.5); PyTorch dev-discuss,
"CUDA 12.6 wheels will no longer be published from PyTorch 2.15" (CUDA 13 builds cover Turing to
Blackwell); `upstream/main:requirements.txt` header; RLVR's `has_native_bf16()` warning ("needs Ampere or
newer"). Vast filter names from docs.vast.ai/cli/reference/search-offers (gpu_ram in GB, compute_cap is
capability x 100, cuda_vers is the driver's max CUDA).

## The three templates

| | ARENA 16GB | ARENA 24GB | ARENA 40+GB |
|---|---|---|---|
| For | Week 2 (optional), week 12 in reduced mode, most optional chapter 1 and 4 modules | Week 8 (RLHF + RLVR at full size), 1.3.2-1.3.4 | Week 4 Linear Probes, week 12 at full size (4.1 and 4.4) |
| GPU memory filter | `gpu_ram>=15` | `gpu_ram>=23` | `gpu_ram>=39` |
| Typical cards | RTX A4000, RTX 4060 Ti 16GB, RTX 4080, A4500 | RTX 3090, RTX 4090, RTX A5000, A10 | A100 40/80GB, RTX A6000, L40S, A40 |
| Disk | 80 GB | 100 GB | 200 GB |

GPU memory figures per module come from learn.arena.education/system-requirements (measured on an RTX
A4000). Every module detects small cards and switches to a reduced mode that fits 16 GB, at the cost of
slightly different results; the 24 and 40+ GB templates run them as written.

Common to all three:

- Image: `vastai/base-image`, tag `cuda-13.0.3-auto` (Vast's base image on CUDA 13.0, so it runs on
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
- Extra filters (append the GPU memory filter from the table):
  `cuda_vers>=13.0 compute_cap>=800 num_gpus=1 verified=true reliability>0.98 inet_down>=200 rentable=true`
  plus `disk_space>=` the template's disk size.
- Visibility: private is fine; a shared link still works for others.

## Creating them

### In the web console

1. Go to https://cloud.vast.ai/templates/ and create a new template (or open "NVIDIA CUDA" and choose
   to edit a copy).
2. Fill in: Template Name; Image Path:Tag `vastai/base-image:cuda-13.0.3-auto`; Launch Mode "Interactive
   shell server, SSH" (tick the direct SSH option); On-start Script as above; Disk Space; Extra Filters
   as above.
3. Save with **Create**. On the template card, click the three dots (bottom right) and choose
   **Copy template link** (fixed to this exact version) or **Copy referral link** (always the newest
   template with this name). Both carry your referral id.

### With the CLI (same result)

Not yet run: check the three templates in the console afterwards.

```bash
pip install vastai
vastai set api-key YOUR_VAST_API_KEY        # from https://cloud.vast.ai/manage-keys/
ONSTART='touch ~/.no_auto_tmux; apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends git curl libgl1 libglib2.0-0 libegl1 libosmesa6 > /dev/null 2>&1 || true'
COMMON='cuda_vers>=13.0 compute_cap>=800 num_gpus=1 verified=true reliability>0.98 inet_down>=200 rentable=true'

vastai create template --name "ARENA 16GB" --image vastai/base-image --image_tag cuda-13.0.3-auto \
  --ssh --direct --disk_space 80 --onstart-cmd "$ONSTART" \
  --search_params "$COMMON gpu_ram>=15 disk_space>=80" \
  --desc "ARENA course: 16 GB GPU, CUDA 13+, Ampere or newer"

vastai create template --name "ARENA 24GB" --image vastai/base-image --image_tag cuda-13.0.3-auto \
  --ssh --direct --disk_space 100 --onstart-cmd "$ONSTART" \
  --search_params "$COMMON gpu_ram>=23 disk_space>=100" \
  --desc "ARENA course: 24 GB GPU, CUDA 13+, Ampere or newer"

vastai create template --name "ARENA 40+GB" --image vastai/base-image --image_tag cuda-13.0.3-auto \
  --ssh --direct --disk_space 200 --onstart-cmd "$ONSTART" \
  --search_params "$COMMON gpu_ram>=39 disk_space>=200" \
  --desc "ARENA course: 40-80 GB GPU, CUDA 13+, Ampere or newer"
```

## Share links (created 2026-12-12, in the guide's `VAST_TEMPLATE_LINKS`)

- ARENA 16GB: https://cloud.vast.ai?ref_id=869476&template_id=4a736cdcc866794194a157fd14a25684
- ARENA 24GB: https://cloud.vast.ai?ref_id=869476&template_id=799165b4da60c2c20a237936f2092052
- ARENA 40+GB: https://cloud.vast.ai?ref_id=869476&template_id=1c3711f552046cce77c174e94a1efb02

These are "template links": each is fixed to the version saved at the time. After editing a template in
the console, copy its new link and replace the one here and in the guide.

## After creating them

1. Rent the cheapest offer from **ARENA 16GB** once and follow section 5 of the guide end to end
   (connect, clone, `./install_uv.sh --platform vastai`, check line). It should print an Ampere-or-newer
   GPU name. Destroy it afterwards.
2. Paste the three share links into `VAST_TEMPLATE_LINKS` in `SETUP_GUIDE.html` and republish.
