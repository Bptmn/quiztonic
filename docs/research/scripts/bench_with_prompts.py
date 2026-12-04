"""Run the `quiztonic` CLI with research prompt files in place of the packaged ones.

A prompt candidate is measured on the benchmark without editing `src/`: the packaged prompt
reader is replaced, for the names given, by a reader of the research files. The prompt versions,
hence the configuration hash of the runs, follow the files actually used, so a run made this way
never shares a hash with the product configuration.

    uv run --env-file <main checkout>/.env python docs/research/scripts/bench_with_prompts.py \
        --prompt generation=docs/research/prompts/generation_guess.md -- \
        quality run --tier dev --budget-usd 1.2 --repeat 2

    # free (the key is only read, never used): print the configuration hash the runs would carry
    uv run --env-file <main checkout>/.env python docs/research/scripts/bench_with_prompts.py \
        --prompt generation=docs/research/prompts/generation_guess.md --print-hash
"""

import argparse
import sys
from pathlib import Path

import quiztonic.llm.prompts as prompts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompt", action="append", default=[], help="NAME=PATH (repeatable).")
    parser.add_argument("--print-hash", action="store_true")
    parser.add_argument("cli", nargs=argparse.REMAINDER, help="Arguments of the quiztonic CLI.")
    args = parser.parse_args()
    overrides = {}
    for item in args.prompt:
        name, _, path = item.partition("=")
        overrides[name] = Path(path).read_text(encoding="utf-8")
    packaged = prompts._read

    def _read(name: str) -> str:
        return overrides[name] if name in overrides else packaged(name)

    prompts._read = _read  # type: ignore[assignment]
    sys.path.insert(0, str(Path.cwd()))
    if args.print_hash:
        from evals.runner import config_hash, prompt_versions
        from quiztonic.cli.measure.common import eval_settings

        print(config_hash(eval_settings()), prompt_versions())
        return
    from quiztonic.cli import app

    cli = args.cli[1:] if args.cli[:1] == ["--"] else args.cli
    app(cli)


if __name__ == "__main__":
    main()
