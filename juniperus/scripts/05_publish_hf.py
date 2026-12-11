#!/usr/bin/env python
"""Publish the Juniperus model card, LoRA adapter, GGUF and eval report.

Usage (after `hf auth login` or with `HF_TOKEN` in the environment):

    uv run --extra publish python scripts/05_publish_hf.py --dry-run
    uv run --extra publish python scripts/05_publish_hf.py

The dataset is already published. Pass `--with-dataset` to refresh it when the
local processed data changes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from _bootstrap import setup

setup()

from huggingface_hub import HfApi  # noqa: E402

MODEL_REPO = "Davoassassin27/juniperus-router"
DATASET_REPO = "Davoassassin27/juniperus-router-dataset"

ADAPTER_FILES = (
    "adapter_config.json",
    "adapter_model.safetensors",
    "tokenizer.json",
    "tokenizer_config.json",
    "chat_template.jinja",
)


def _size(path: Path) -> str:
    size = path.stat().st_size
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def _plan(path: Path, repo_path: str) -> dict[str, Any]:
    return {
        "source": str(path),
        "target": repo_path,
        "bytes": path.stat().st_size,
        "pretty": _size(path),
    }


def _sanitized_training_meta(adapter: Path, gguf: Path, manifest: Path) -> dict[str, Any]:
    meta_path = adapter / "training_meta.json"
    meta: dict[str, Any] = {}
    if meta_path.is_file():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    config = meta.get("config", {})
    if isinstance(config, dict):
        config["dataset_dir"] = "data/processed"
        config["out_dir"] = "models/juniperus-lora"
    meta["dataset_dir"] = "data/processed"
    meta["artifacts"] = {
        "gguf": gguf.name,
        "manifest": manifest.name,
        "adapter": "adapter_model.safetensors",
    }
    return meta


def _upload_file(
    api: HfApi,
    source: Path,
    repo_id: str,
    repo_path: str,
    repo_type: str,
    message: str,
) -> None:
    print(f"  upload {_size(source)}  {source} -> {repo_id}/{repo_path}")
    api.upload_file(
        path_or_fileobj=str(source),
        path_in_repo=repo_path,
        repo_id=repo_id,
        repo_type=repo_type,
        commit_message=message,
    )


def publish_model(
    api: HfApi,
    *,
    adapter: Path,
    gguf: Path,
    manifest: Path,
    model_card: Path,
    eval_dir: Path,
    license_file: Path,
    dry_run: bool,
) -> None:
    plan: list[dict[str, Any]] = []
    for name in ADAPTER_FILES:
        source = adapter / name
        if not source.is_file():
            raise FileNotFoundError(f"adapter file not found: {source}")
        plan.append(_plan(source, name))
    plan.append(_plan(gguf, gguf.name))
    plan.append(_plan(manifest, manifest.name))
    plan.append(_plan(model_card, "README.md"))
    if license_file.is_file():
        plan.append(_plan(license_file, "LICENSE"))
    for name in ("report.md", "report.json"):
        source = eval_dir / name
        if source.is_file():
            plan.append(_plan(source, f"eval/{name}"))

    print(f"\nmodel repo: {MODEL_REPO}")
    for item in plan:
        print(f"  {item['pretty']:>9}  {item['source']} -> {item['target']}")
    if dry_run:
        print("\ndry-run: model upload not performed")
        return

    api.create_repo(MODEL_REPO, repo_type="model", private=False, exist_ok=True)
    for item in plan:
        _upload_file(
            api,
            Path(item["source"]),
            MODEL_REPO,
            item["target"],
            "model",
            "Publish Juniperus Router v1 (LoRA + Q4_K_M GGUF)",
        )

    with tempfile.TemporaryDirectory() as temporary:
        meta_path = Path(temporary) / "training_meta.json"
        meta_path.write_text(
            json.dumps(
                _sanitized_training_meta(adapter, gguf, manifest),
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        _upload_file(
            api,
            meta_path,
            MODEL_REPO,
            "training_meta.json",
            "model",
            "Add sanitized training metadata",
        )

    print(f"model published: https://huggingface.co/{MODEL_REPO}")


def publish_dataset(api: HfApi, dataset_dir: Path, dataset_card: Path, dry_run: bool) -> None:
    files = ["train.jsonl", "val.jsonl", "test.jsonl", "manifest.json", "intent.schema.json"]
    plan = [_plan(dataset_dir / name, name) for name in files if (dataset_dir / name).is_file()]
    plan.append(_plan(dataset_card, "README.md"))
    print(f"\ndataset repo: {DATASET_REPO}")
    for item in plan:
        print(f"  {item['pretty']:>9}  {item['source']} -> {item['target']}")
    if dry_run:
        print("dry-run: dataset upload not performed")
        return

    api.create_repo(DATASET_REPO, repo_type="dataset", private=False, exist_ok=True)
    api.upload_folder(
        folder_path=str(dataset_dir),
        repo_id=DATASET_REPO,
        repo_type="dataset",
        allow_patterns=files,
        commit_message="Refresh Juniperus Router Dataset v1",
    )
    _upload_file(
        api,
        dataset_card,
        DATASET_REPO,
        "README.md",
        "dataset",
        "Update dataset card",
    )
    print(f"dataset published: https://huggingface.co/datasets/{DATASET_REPO}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish Juniperus v1 to Hugging Face")
    parser.add_argument("--adapter", type=Path, default=Path("models/juniperus-lora"))
    parser.add_argument("--gguf", type=Path, default=Path("models/juniperus-v1.Q4_K_M.gguf"))
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("models/juniperus-v1.Q4_K_M.manifest.json"),
    )
    parser.add_argument("--model-card", type=Path, default=Path("docs/MODEL_CARD.md"))
    parser.add_argument("--eval-dir", type=Path, default=Path("reports/llama-v1"))
    parser.add_argument("--license-file", type=Path, default=Path("../LICENSE"))
    parser.add_argument("--dataset-dir", type=Path, default=Path("data/processed"))
    parser.add_argument("--dataset-card", type=Path, default=Path("docs/DATASET_CARD.md"))
    parser.add_argument("--with-dataset", action="store_true")
    parser.add_argument("--skip-model", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--token",
        default=os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN"),
    )
    args = parser.parse_args(argv)

    for label, path in (
        ("adapter", args.adapter),
        ("gguf", args.gguf),
        ("manifest", args.manifest),
        ("model card", args.model_card),
    ):
        if not path.exists() and not (args.skip_model or label == "model card"):
            print(f"missing {label}: {path}", file=sys.stderr)
            return 2
    if args.with_dataset and not args.dataset_card.is_file():
        print(f"missing dataset card: {args.dataset_card}", file=sys.stderr)
        return 2

    if not args.dry_run:
        api = HfApi(token=args.token)
        if not args.token:
            try:
                api.whoami()
            except Exception as error:
                print(
                    "Hugging Face auth is required. Run `hf auth login` or set HF_TOKEN "
                    f"with write access. ({error})",
                    file=sys.stderr,
                )
                return 2
    else:
        api = HfApi(token=args.token)

    if not args.skip_model:
        publish_model(
            api,
            adapter=args.adapter,
            gguf=args.gguf,
            manifest=args.manifest,
            model_card=args.model_card,
            eval_dir=args.eval_dir,
            license_file=args.license_file,
            dry_run=args.dry_run,
        )
    if args.with_dataset:
        publish_dataset(api, args.dataset_dir, args.dataset_card, args.dry_run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
