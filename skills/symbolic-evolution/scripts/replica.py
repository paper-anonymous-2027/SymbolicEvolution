import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import sr_harness_engine as engine
from sr_harness.core import AgentContext
from sr_harness.core.search import CandidateRecord, SearchRunState, json_value
from sr_harness.evaluator import DefaultEvaluator
from sr_harness.skills import SkillManager
from sr_harness.tools import BaseTool
from sr_harness_engine.expression import Binary, Function, Number, Parameter, Unary
from sr_harness_engine.render import PRECEDENCE

from dynamics_basis import dynamics_proposals
from kinetics_probe import rate_proposals
from structural_probe import additive_terms, refit_repeated_term, screen


EXPECTED_REVISION = os.environ.get("SR_EXPECTED_REVISION")
SEED = 26091320
ROUNDS = 30
TOOLS = (
    "statistics_analysis",
    "relationship_analysis",
    "read_skill",
    "evaluate_formula",
    "submit_formula",
    "constant_fit",
    "call_pysr",
    "call_sindy",
    "code_executor",
)
OPENING = (
    ("statistics_analysis", {}),
    ("relationship_analysis", {}),
    ("read_skill", {"name": "discover-symbolic-laws"}),
)
UNARY_PRECEDENCE = PRECEDENCE["**"] - 1
SCALED_MSE = "scaled_mse"
PRECISION_MSE = "precision_mse"
PRECISION_LOSS = (2 * float(np.finfo(np.float32).eps)) ** 2
SCALED_OBJECTIVES = (SCALED_MSE, PRECISION_MSE)
OBJECTIVES = ("mse", *SCALED_OBJECTIVES)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    pending = path.with_suffix(".writing")
    require(not path.exists(), f"Record already exists: {path}")
    with pending.open("x", encoding="utf-8") as stream:
        json.dump(json_value(value), stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
    pending.rename(path)


def replay_formula(formula, required=0):
    if isinstance(formula, Binary):
        precedence = PRECEDENCE[formula.operator]
        power = formula.operator == "**"
        left = replay_formula(formula.left, precedence + int(power))
        right = replay_formula(formula.right, precedence - 1 if power else precedence + 1)
        text = f"{left} {formula.operator} {right}"
        return f"({text})" if precedence < required else text
    if isinstance(formula, Unary):
        operand = replay_formula(formula.operand, UNARY_PRECEDENCE)
        text = f"{formula.operator}{operand}"
        return f"({text})" if UNARY_PRECEDENCE < required else text
    if isinstance(formula, Function):
        arguments = ", ".join(map(replay_formula, formula.arguments))
        return f"{formula.name}({arguments})"
    if isinstance(formula, Number):
        number = formula.value
        value = repr(int(number) if isinstance(number, (int, np.integer)) else float(number))
        return f"({value})" if value.startswith("-") and UNARY_PRECEDENCE < required else value
    return formula.to_str()


def training_target_scale(target):
    magnitudes = np.abs(target)
    positive = magnitudes[magnitudes > 0]
    return float(np.median(positive)) if len(positive) else 1.0


def scaled_mse(predictions, target, training_scale):
    predictions = np.broadcast_to(predictions, target.shape)
    if not np.isfinite(predictions).all():
        return None
    error = (predictions - target) / (training_scale + np.abs(target))
    value = float(np.mean(np.square(error)))
    return value if np.isfinite(value) else None


class RecordingEvaluator(DefaultEvaluator):
    def __init__(self, objective="mse"):
        self.evaluations = []
        self.objective = objective
        self.training_scale = None

    def evaluate_candidate(self, formula, context):
        metrics = super().evaluate_candidate(formula, context)
        if self.objective in SCALED_OBJECTIVES:
            metrics[SCALED_MSE] = scaled_mse(
                engine.evaluate(formula, context.data),
                context.data[context.target],
                self.training_scale,
            )
            metrics[self.objective] = metrics[SCALED_MSE]
        self.evaluations.append(
            (formula.to_str(number_format=".8g"), replay_formula(formula), json_value(metrics))
        )
        return metrics

    def full_precision(self, candidate):
        train = candidate["data_split_results"]["train"]["metrics"]
        exact = {
            full
            for displayed, full, metrics in self.evaluations
            if displayed == candidate["formula"] and metrics == train
        }
        require(len(exact) <= 1, "Ambiguous full-precision formula provenance")
        return next(iter(exact), None)


def context_from_input(folder, evaluator=None):
    task = read(folder / "task.json")
    if EXPECTED_REVISION:
        require(task.get("source_revision") == EXPECTED_REVISION, "Scientific tool revision mismatch")
    observed = folder / "observed.npz"
    if "files" in task and "observed.npz" in task["files"]:
        require(digest(observed) == task["files"]["observed.npz"], "Observed data digest mismatch")
    names = [*task["features"], task["target"]]
    with np.load(observed, allow_pickle=False) as data:
        require(data.files == names, "Observed data column order mismatch")
        values = {key: data[key] for key in names}
    require(
        all(column.shape == (task["rows"],) and np.isfinite(column).all() for column in values.values()),
        "Observed data contains invalid samples",
    )
    context = AgentContext(
        args=argparse.Namespace(
            validation_fraction=task["validation_fraction"],
            split_by="random",
            split_random_state=task["split_seed"],
        ),
        data=values,
        target=task["target"],
        variable_descriptions=task["descriptions"],
        evaluator=evaluator if evaluator is not None else DefaultEvaluator(),
    )
    if isinstance(evaluator, RecordingEvaluator) and evaluator.objective in SCALED_OBJECTIVES:
        evaluator.training_scale = training_target_scale(context.train_split.data[context.target])
    return task, context


def candidate_details(result):
    if not result.get("is_candidate"):
        return []
    primary = {key: value for key, value in result.items() if key not in {"is_candidate", "all_formulas"}}
    return [primary, *(dict(candidate) for candidate in result.get("all_formulas", []))]


def add_candidates(state, node_id, candidates):
    for candidate in candidates:
        row = CandidateRecord(
            formula=candidate["formula"],
            node_id=node_id,
            details={key: value for key, value in candidate.items() if key != "formula"},
        )
        if state.ranking_metric not in SCALED_OBJECTIVES or row.metric(state.ranking_metric, "validation") is not None:
            state.push_candidate(row)


def precision_comparable(candidate):
    scores = [candidate.metric(SCALED_MSE, split) for split in ("train", "validation")]
    return all(score is not None and 0 <= score <= PRECISION_LOSS for score in scores)


def negligible_fitted_term(expression):
    factors = (
        (expression.left, expression.right)
        if isinstance(expression, Binary) and expression.operator == "*"
        else (expression,)
    )
    return any(
        isinstance(factor, Parameter)
        and factor.value is not None
        and abs(factor.value) <= 2 * np.finfo(np.float32).eps
        for factor in factors
    )


def precision_parsimony(ranked):
    if not ranked or not precision_comparable(ranked[0]):
        return ranked
    best = ranked[0]
    source = best.details["full_precision_formula"]
    if not source or "param(" not in source or len(source) > 512:
        return ranked
    terms = tuple(additive_terms(engine.parse(source)))
    kept = tuple((sign, term) for sign, term in terms if not negligible_fitted_term(term))
    if not kept or len(kept) == len(terms):
        return ranked
    for candidate in ranked[1:]:
        formula = candidate.details["full_precision_formula"]
        if (
            formula
            and candidate.complexity < best.complexity
            and len(formula) <= 512
            and precision_comparable(candidate)
        ):
            if tuple(additive_terms(engine.parse(formula))) == kept:
                return [candidate, *(other for other in ranked if other is not candidate)]
    return ranked


class LedgerState(SearchRunState):
    def ranked_candidates(self):
        ranked = super().ranked_candidates()
        return precision_parsimony(ranked) if self.ranking_metric == PRECISION_MSE else ranked


def load_ledger(folder, input_sha256, *, ranking_metric=None):
    opening = folder / "opening.json"
    objective = read(opening).get("selection_metric", "mse") if opening.is_file() else "mse"
    require(
        objective in OBJECTIVES and (ranking_metric is None or ranking_metric in OBJECTIVES),
        "Invalid selection metric",
    )
    state = LedgerState(None, ranking_metric or objective, False, run_id=input_sha256)
    indexed = sorted((folder / "rounds").glob("[0-9][0-9].json"))
    generator = None
    for number, path in enumerate(indexed, 1):
        record = read(path)
        require(
            path.name == f"{number:02d}.json"
            and record["round"] == number
            and record["input_sha256"] == input_sha256,
            "Round records are discontinuous or from a different task",
        )
        for call in record["calls"]:
            add_candidates(state, state.node_id(R=1, C=1, L=number, K=1), call["candidates"])
        generator = record["numpy_random_state"]
    return state, indexed, generator


def progress(state, rounds):
    ranking = state.ranked_candidates()
    front = [
        {
            "formula": ranking[index].formula,
            "node_id": ranking[index].node_id,
            "validation_mse": ranking[index].metric("mse", "validation"),
            "validation_selection_score": ranking[index].metric(state.ranking_metric, "validation"),
            "training_mse": ranking[index].metric("mse", "train"),
            "complexity": ranking[index].complexity,
        }
        for index in state.pareto_indices(ranking)
    ]
    reason = (
        "early_stopped"
        if ranking and ranking[0].metric("mse", "train") == 0.0
        else "completed"
        if rounds == ROUNDS
        else None
    )
    return {
        "rounds": rounds,
        "remaining": ROUNDS - rounds,
        "stop_reason": reason,
        "selection_metric": state.ranking_metric,
        "candidates": len(ranking),
        "pareto_front": front,
    }


def call_tool(context, name, params):
    require(name in TOOLS and isinstance(params, dict), "Invalid tool name or parameters")
    params = dict(params)
    if name == "code_executor" and "program_file" in params:
        require("program" not in params, "Provide either program or program_file, not both")
        source = Path(params.pop("program_file")).resolve()
        require(
            source.is_relative_to(Path.cwd()) and source.suffix == ".py",
            "program_file must be a .py file inside the current working directory",
        )
        params["program"] = source.read_text(encoding="utf-8")
    evaluator = context.evaluator
    evaluator.evaluations.clear()
    answer = BaseTool.create(name, context=context)(**params)
    result = json_value(answer.result)
    candidates = candidate_details(result) if answer.ok else []
    for candidate in candidates:
        candidate["full_precision_formula"] = evaluator.full_precision(candidate)
    program = params.get("program") if name == "code_executor" else None
    return {
        "name": name,
        "params": params,
        "ok": answer.ok,
        "result": result,
        "result_str": answer.result_str,
        "meta_data": answer.meta_data,
        "candidates": candidates,
        "program_sha256": hashlib.sha256(program.encode()).hexdigest() if isinstance(program, str) else None,
    }


def first_repeated_term(calls, context):
    for call in calls:
        for candidate in call["candidates"]:
            original = candidate["full_precision_formula"]
            if not original or len(original) > 512:
                continue
            expression = engine.parse(original)
            fitted = refit_repeated_term(expression, context.train_split.data, context.target)
            if fitted is not None:
                return {
                    "formula": replay_formula(engine.parse(replay_formula(fitted))),
                    "source_formula": original,
                    "fit_split": "train",
                }
    return None


def enable_native_skills(context):
    manager = SkillManager()
    manager.register_tool_docs([BaseTool.create(name, create_instance=False) for name in TOOLS])
    context.args.skill_manager = manager


def show(value):
    print(json.dumps(json_value(value), ensure_ascii=False, allow_nan=False), flush=True)


def finish(records, state, paths, task_sha256, reason, external=None):
    opening = records / "opening.json"
    require(opening.is_file() and read(opening)["input_sha256"] == task_sha256, "Opening record missing or mismatched")
    result = state.result(reason, f"R1-C1-L{len(paths)}-K1").to_dict()
    best = result["candidates"][result["best_candidate"]] if result["best_candidate"] is not None else None
    final = records / "result.json"
    probe = records / "opening-probe.json"
    write(
        final,
        result
        | {
            "input_sha256": task_sha256,
            "started_at": read(opening)["started_at"],
            "selection_metric": state.ranking_metric,
            "finished_at": time.time(),
            "opening_sha256": digest(opening),
            "opening_probe_sha256": digest(probe) if probe.is_file() else None,
            "rounds": {path.name: digest(path) for path in paths},
            "selected_candidate": best,
            "external_termination": external,
        },
    )
    return final


def run(args):
    task_sha256 = digest(args.input / "task.json")
    if args.command == "schema":
        _, context = context_from_input(args.input)
        enable_native_skills(context)
        names = args.names or TOOLS
        require(all(name in TOOLS for name in names), "Unknown tool name")
        show([vars(BaseTool.create(name, context=context).metadata) for name in names])
        return
    args.records.mkdir(parents=True, exist_ok=True)
    with (args.records / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        (args.records / "rounds").mkdir(exist_ok=True)
        state, paths, generator = load_ledger(args.records, task_sha256)
        view = progress(state, len(paths))
        opening = args.records / "opening.json"
        final = args.records / "result.json"
        if args.command == "status":
            show(
                view
                | {
                    "opened": opening.exists(),
                    "finalized": final.exists(),
                    "next_round": len(paths) + 1 if view["stop_reason"] is None else None,
                }
            )
            return
        require(not final.exists(), "Search has already been finalized")
        if args.command == "finalize":
            require(opening.exists() and view["stop_reason"], "Native stopping condition has not been reached")
            finish(args.records, state, paths, task_sha256, view["stop_reason"])
            show({"path": str(final), "sha256": digest(final), "selection": view})
            return
        objective = args.objective if args.command == "open" else state.ranking_metric
        task, context = context_from_input(args.input, RecordingEvaluator(objective))
        enable_native_skills(context)
        if generator is not None:
            np.random.set_state((generator[0], np.array(generator[1], dtype=np.uint32), *generator[2:]))
        else:
            np.random.seed(SEED)
        if args.command == "open":
            require(not paths and not opening.exists(), "Opening has already been executed")
            started = time.time()
            results = [call_tool(context, name, params) for name, params in OPENING]
            write(
                opening,
                {
                    "input_sha256": task_sha256,
                    "started_at": started,
                    "calls": results,
                    "selection_metric": objective,
                    "training_scale": context.evaluator.training_scale,
                },
            )
            require(all(item["ok"] for item in results), "Opening diagnostic failed; inspect opening.json")
            show({"next_round": 1, "observations": [item["result_str"] for item in results]})
            return
        require(opening.exists() and view["stop_reason"] is None, "Cannot start next round in current state")
        prepared = read(opening)
        require(
            prepared["input_sha256"] == task_sha256 and all(item["ok"] for item in prepared["calls"]),
            "Opening record mismatch or failed",
        )
        initial = args.command == "probe"
        if initial:
            require(not paths and objective in SCALED_OBJECTIVES, "Probe runs only once at opening in scaled modes")
            training = context.train_split.data
            original = screen(training, context.target)
            dynamic = dynamics_proposals(training, context.target, task["descriptions"])
            dynamic.extend(rate_proposals(training, context.target, task["descriptions"]))
            dynamic.sort(key=lambda candidate: candidate["train_screen_loss"])
            proposals = (dynamic[:3] + original)[:6]
            write(args.records / "opening-probe.json", {"input_sha256": task_sha256, "proposals": proposals})
            if not proposals:
                show(view | {"next_round": 1, "observations": []})
                return
            request = {
                "round": 1,
                "hypothesis": "Training-split scale and compositional structural screening",
                "calls": [
                    {"name": "evaluate_formula", "params": {"f": item["formula"], "fit": False, "show_diagnostics": False}}
                    for item in proposals
                ],
            }
        else:
            request = json.load(sys.stdin) if args.request == Path("-") else read(args.request)
        require(
            set(request) == {"round", "hypothesis", "calls"}
            and type(request["round"]) is int
            and request["round"] == len(paths) + 1
            and isinstance(request["hypothesis"], str)
            and request["hypothesis"].strip()
            and isinstance(request["calls"], list),
            "Invalid round request payload",
        )
        require(
            all(
                isinstance(call, dict)
                and set(call) == {"name", "params"}
                and call["name"] in TOOLS
                and isinstance(call["params"], dict)
                for call in request["calls"]
            ),
            "Round request contains an invalid tool call",
        )
        number = request["round"]
        calls = []
        for call in request["calls"]:
            entry = call_tool(context, call["name"], call["params"])
            entry["finished_at"] = time.time()
            add_candidates(state, state.node_id(R=1, C=1, L=number, K=1), entry["candidates"])
            calls.append(entry)
        if objective in SCALED_OBJECTIVES and not initial:
            refit = first_repeated_term(calls, context)
            if refit:
                option = {"f": refit["formula"], "fit": False, "show_diagnostics": False}
                entry = call_tool(context, "evaluate_formula", option) | {"coefficient_refit": refit}
                entry["finished_at"] = time.time()
                add_candidates(state, state.node_id(R=1, C=1, L=number, K=1), entry["candidates"])
                calls.append(entry)
        write(
            args.records / "rounds" / f"{number:02d}.json",
            {
                "round": number,
                "hypothesis": request["hypothesis"],
                "calls": calls,
                "input_sha256": task_sha256,
                "finished_at": time.time(),
                "numpy_random_state": np.random.get_state(),
            },
        )
        show(
            progress(state, number)
            | {
                "next_round": number + 1,
                "observations": [{key: call[key] for key in ("name", "ok", "result_str")} for call in calls],
            }
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "finalize", "probe"):
        commands.add_parser(name)
    commands.add_parser("open").add_argument("--objective", choices=OBJECTIVES, default="mse")
    commands.add_parser("schema").add_argument("names", nargs="*")
    commands.add_parser("step").add_argument("request", type=Path)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
