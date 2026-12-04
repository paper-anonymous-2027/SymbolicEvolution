import argparse
import json
from pathlib import Path
from socketserver import StreamRequestHandler, UnixStreamServer
import subprocess
import sys


EVALUATOR_DIR = Path(__file__).resolve().parent
ADAPTER = EVALUATOR_DIR / "replica.py"
SCORER = EVALUATOR_DIR / "score_once.py"


def execute_request(request, input_path, records):
    invalid = {"code": 2, "output": "", "error": "Invalid candidate-scoring request.\n"}
    if not isinstance(request, dict):
        return invalid
    common_arguments = ["--input", str(input_path), "--records", str(records)]
    action = request.get("operation")
    payload = None
    if (
        action == "submit"
        and set(request) == {"operation", "formula", "fit"}
        and isinstance(request["formula"], str)
        and type(request["fit"]) is bool
    ):
        payload = json.dumps({"f": request["formula"], "fit": request["fit"], "show_diagnostics": False})
        command = [sys.executable, str(SCORER), *common_arguments]
    elif action in {"status", "finalize"} and set(request) == {"operation"}:
        command = [sys.executable, str(ADAPTER), *common_arguments, action]
    else:
        return invalid
    result = subprocess.run(command, input=payload, text=True, capture_output=True)
    return {"code": result.returncode, "output": result.stdout, "error": result.stderr}


def main():
    parser = argparse.ArgumentParser(description="Unix-socket candidate scoring server for the native-agent baseline.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--socket", type=Path, default=Path("candidate-score.sock"))
    args = parser.parse_args()

    if args.socket.exists():
        args.socket.unlink()

    class CandidateRequest(StreamRequestHandler):
        def handle(self):
            line = self.rfile.readline(1048576)
            if not line.endswith(b"\n"):
                return
            reply = execute_request(json.loads(line), args.input, args.records)
            self.wfile.write(json.dumps(reply).encode() + b"\n")

    with UnixStreamServer(str(args.socket), CandidateRequest) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
