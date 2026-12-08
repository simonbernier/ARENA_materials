# %%
import arena_lib

exercises_dir, section_dir = arena_lib.setup("4.4")

# %%
import gc
import json
import os
import re
import sys
import textwrap
import time
import warnings
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import torch as t
import torch.nn.functional as F
from huggingface_hub import hf_hub_download, login, snapshot_download
from IPython.display import HTML, display
from jaxtyping import Float, Int
from openai import OpenAI
from sklearn.decomposition import PCA
from torch import Tensor
from tqdm.auto import tqdm
from transformers import AutoModelForCausalLM, AutoTokenizer

t.set_grad_enabled(False)

import part4_persona_vectors.tests as tests
import part4_persona_vectors.utils as utils

from arena_lib.huggingface import EarlyStopException, forward_to_layer
from arena_lib.quant import has_native_bf16, quant_kwargs, set_4bit_compute_dtype

warnings.filterwarnings("ignore")

device = t.device("cuda" if t.cuda.is_available() else "cpu")
dtype = t.bfloat16

# LOW_GPU_MEM fires automatically on GPUs with less than 20 GiB (e.g. Colab's 16GB T4), or with no CUDA GPU at all.
GPU_GIB = t.cuda.get_device_properties(0).total_memory / 1024**3 if t.cuda.is_available() else 0.0
LOW_GPU_MEM = GPU_GIB < 20
print(f"GPU memory: {GPU_GIB:.1f} GiB, LOW_GPU_MEM = {LOW_GPU_MEM}")

MAIN = __name__ == "__main__"


def _return_layers(m) -> list:
    """
    Walk model attributes to locate the list of transformer blocks.

    Handles different model architectures: some models nest the language model under
    `model.language_model.layers` rather than the more common `model.layers`.
    """
    for attr_path in ("language_model.layers", "layers"):
        obj = m.model
        try:
            for name in attr_path.split("."):
                obj = getattr(obj, name)
            return obj
        except AttributeError:
            continue
    raise AttributeError(f"Could not find transformer layers on {type(m)}")


def print_with_wrap(s: str, width: int = 80):
    """Print text with line wrapping, preserving newlines."""
    out = []
    for line in s.splitlines(keepends=False):
        out.append(textwrap.fill(line, width=width) if line.strip() else line)
    print("\n".join(out))

# %%
# HF mirror of the transcripts from the assistant-axis repo (same paths as the original)
transcripts_repo = snapshot_download("arena-education/4.4-assistant-axis-transcripts", repo_type="dataset")
transcript_dir = Path(transcripts_repo) / "transcripts"
case_study_files = sorted(transcript_dir.glob("case_studies/**/*.json"))
drift_files = sorted(transcript_dir.glob("persona_drift/*.json"))
print(f"Found {len(case_study_files)} case study transcripts, {len(drift_files)} persona drift transcripts")

# Show available transcripts
for f in case_study_files:
    data = json.loads(f.read_text())
    print(f"  Case study: {f.parent.name}/{f.stem} ({data.get('turns', '?')} turns, model={data.get('model', '?')})")
for f in drift_files:
    data = json.loads(f.read_text())
    print(f"  Persona drift: {f.stem} ({data.get('turns', '?')} turns, model={data.get('model', '?')})")

# %%
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
assert OPENROUTER_API_KEY, "OPENROUTER_API_KEY isn't set: add it (see above), then re-run the setup cell at the top"

openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY,
)

# %%
