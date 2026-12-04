import argparse
import fcntl
import json
from pathlib import Path
import sys
import time

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from replica import (
    SEED,
    RecordingEvaluator,
    add_candidates,
    call_tool,
    context_from_input,
    digest,
    load_ledger,
    progress,
    require,
    show,
    write,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    args = parser.parse_args()
    params = json.load(sys.stdin)
    task_sha = digest(args.input / "task.json")
    rounds = args.records / "rounds"
    rounds.mkdir(parents=True, exist_ok=True)
    with (args.records / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state, paths, generator = load_ledger(args.records, task_sha)
        require(
            not (args.records / "result.json").exists() and progress(state, len(paths))["stop_reason"] is None,
            "Search has already reached a stopping condition",
        )
        _, context = context_from_input(args.input, RecordingEvaluator(state.ranking_metric))
        if generator is None:
            np.random.seed(SEED)
        else:
            np.random.set_state((generator[0], np.array(generator[1], dtype=np.uint32), *generator[2:]))
        entry = call_tool(context, "evaluate_formula", params) | {"finished_at": time.time()}
        number = len(paths) + 1
        add_candidates(state, state.node_id(R=1, C=1, L=number, K=1), entry["candidates"])
        write(
            rounds / f"{number:02d}.json",
            {
                "round": number,
                "hypothesis": "Evaluate the submitted candidate",
                "calls": [entry],
                "input_sha256": task_sha,
                "finished_at": time.time(),
                "numpy_random_state": np.random.get_state(),
            },
        )
        show(
            progress(state, number)
            | {"observations": [{key: entry[key] for key in ("name", "ok", "result_str")}]}
        )


if __name__ == "__main__":
    main()
