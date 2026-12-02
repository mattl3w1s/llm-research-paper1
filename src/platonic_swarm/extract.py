"""Extract final-prompt-token hidden states from a JSONL list of {id, prompt}."""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--model', required=True)
    p.add_argument('--revision', required=True, help='Pin the Hugging Face commit SHA')
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--layer', type=int, default=-1)
    p.add_argument('--device', default='auto')
    a = p.parse_args()
    device = a.device if a.device != 'auto' else (
        'cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    )
    tokenizer = AutoTokenizer.from_pretrained(a.model, revision=a.revision)
    model = AutoModelForCausalLM.from_pretrained(
        a.model, revision=a.revision, torch_dtype=torch.float32 if device == 'cpu' else torch.float16
    ).to(device).eval()
    ids, vectors = [], []
    with torch.inference_mode():
        for line in a.input.read_text().splitlines():
            row = json.loads(line)
            inputs = tokenizer(row['prompt'], return_tensors='pt').to(device)
            out = model(**inputs, output_hidden_states=True, use_cache=False)
            vectors.append(out.hidden_states[a.layer][0, -1].float().cpu().numpy())
            ids.append(str(row['id']))
    if not ids or len(set(ids)) != len(ids):
        raise ValueError('Input IDs must be nonempty and unique')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.output, ids=np.array(ids), vectors=np.stack(vectors),
                        model=a.model, revision=a.revision, layer=a.layer)


if __name__ == '__main__':
    main()
