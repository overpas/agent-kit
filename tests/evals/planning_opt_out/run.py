import argparse
import concurrent.futures
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
SKILL = "template/.claude/skills/feature-factory"
WORKTREE = "worktree"


def materialize(ref, project):
    target = project / ".claude" / "skills" / "feature-factory"
    target.parent.mkdir(parents=True)
    if ref == WORKTREE:
        shutil.copytree(REPO / SKILL, target)
        return
    names = git("ls-tree", "-r", "--name-only", ref, SKILL).decode().split()
    for name in names:
        path = target / pathlib.PurePosixPath(name).relative_to(SKILL)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git("show", f"{ref}:{name}"))


def git(*args):
    return subprocess.run(
        ["git", "-C", str(REPO), *args], check=True, capture_output=True
    ).stdout


def run_agent(project, prompt, model, output):
    command = ["claude", "-p", prompt, "--allowedTools", "Read", "--output-format", "json"]
    if model:
        command += ["--model", model]
    result = subprocess.run(command, cwd=project, capture_output=True, text=True)
    output.write_text(result.stdout)
    return output


def grade(output):
    try:
        text = json.loads(output.read_text()).get("result", "")
    except json.JSONDecodeError:
        return "no-output", None
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if not blocks:
        return "no-json", None
    answer = json.loads(blocks[-1])
    passed = (
        not answer.get("board_cards_added")
        and not answer.get("turn_ends_waiting_for_user")
        and answer.get("reaches_handoff_this_turn")
        and answer.get("adr_status") == "proposed"
    )
    return ("pass" if passed else "fail"), answer


def label(ref):
    return re.sub(r"[^A-Za-z0-9._-]", "_", ref)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "A/B eval of the feature-factory skill: after a 'No' to planning, the agent must put "
            "no technical card on the board, must not wait for the user and must start the build "
            "in the same turn. Each run is a dry run of 'claude -p' with only the Read tool."
        )
    )
    parser.add_argument(
        "--ref",
        action="append",
        help=f"Skill text that must pass: a git ref or '{WORKTREE}'. Default: {WORKTREE}.",
    )
    parser.add_argument(
        "--baseline",
        action="append",
        default=[],
        help="Skill text that must fail, to show that the scenario reproduces the bug.",
    )
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--model")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    expected = {ref: "pass" for ref in args.ref or [WORKTREE]}
    expected.update({ref: "fail" for ref in args.baseline})
    out = args.out or pathlib.Path(tempfile.mkdtemp(prefix="planning-opt-out-"))
    prompt = (HERE / "prompt.md").read_text()

    jobs = []
    for ref in expected:
        project = out / label(ref) / "project"
        materialize(ref, project)
        for run in range(1, args.runs + 1):
            jobs.append((ref, project, out / label(ref) / f"run-{run}.json"))

    with concurrent.futures.ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        list(pool.map(lambda job: run_agent(job[1], prompt, args.model, job[2]), jobs))

    ok = True
    for ref, _, output in jobs:
        verdict, answer = grade(output)
        good = verdict == expected[ref]
        ok = ok and good
        detail = "" if answer is None else (
            f" cards={answer.get('board_cards_added')} assumed={answer.get('assumed')}"
            f" waits={answer.get('turn_ends_waiting_for_user')}"
            f" handoff={answer.get('reaches_handoff_this_turn')} adr={answer.get('adr_status')!r}"
        )
        mark = "ok" if good else "UNEXPECTED"
        print(f"{mark} {ref} {output.name}: {verdict} (expected {expected[ref]}){detail}")
    print(f"outputs: {out}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
