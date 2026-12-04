import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys


def run_direct(request, input_path, records_path):
    evaluator_dir = Path(__file__).resolve().parent / "evaluator"
    common = ["--input", str(input_path), "--records", str(records_path)]
    action = request["operation"]
    payload = None
    if action == "submit":
        payload = json.dumps({"f": request["formula"], "fit": request["fit"], "show_diagnostics": False})
        command = [sys.executable, str(evaluator_dir / "score_once.py"), *common]
    else:
        command = [sys.executable, str(evaluator_dir / "replica.py"), *common, action]
    result = subprocess.run(command, input=payload, text=True, capture_output=True)
    sys.stdout.write(result.stdout)
    sys.stderr.write(result.stderr)
    sys.exit(result.returncode)


def main():
    parser = argparse.ArgumentParser(
        description="Native-agent minimal candidate scoring client (status | submit | finalize)."
    )
    parser.add_argument("--direct", action="store_true", help="Evaluate directly without Unix socket server")
    parser.add_argument("--input", type=Path, help="Task input directory (required with --direct)")
    parser.add_argument("--records", type=Path, help="Records directory (required with --direct)")
    parser.add_argument(
        "--socket",
        default=os.environ.get("SR_SCORE_SOCKET", "/work/candidate-score.sock"),
        help="Unix socket path for candidate scoring server",
    )
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("status")
    submit = commands.add_parser("submit")
    submit.add_argument("formula")
    submit.add_argument("--fit", action="store_true")
    commands.add_parser("finalize")

    parsed = parser.parse_args()
    request = {"operation": parsed.operation}
    if parsed.operation == "submit":
        request["formula"] = parsed.formula
        request["fit"] = bool(parsed.fit)

    if parsed.direct:
        if not parsed.input or not parsed.records:
            parser.error("--direct requires --input and --records")
        run_direct(request, parsed.input, parsed.records)
        return

    with socket.socket(socket.AF_UNIX) as connection:
        connection.connect(parsed.socket)
        connection.sendall(json.dumps(request).encode() + b"\n")
        with connection.makefile("rb") as stream:
            reply = json.loads(stream.readline())
    sys.stdout.write(reply["output"])
    sys.stderr.write(reply["error"])
    sys.exit(reply["code"])


if __name__ == "__main__":
    main()
