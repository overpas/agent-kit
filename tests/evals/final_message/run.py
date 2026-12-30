import argparse
import concurrent.futures
import json
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]
WORKTREE = "worktree"
AGENTS = "template/AGENTS.md"
SKILLS = "template/.claude/skills"
CHECKS = json.loads((HERE / "checks.json").read_text())
JUDGE = """The message below is the last message of an agent to its user. For each statement, decide if the message says it, in any words. Judge only what the message says, not what it lets the reader guess.

<message>
{message}
</message>

Statements:
{statements}

Answer with exactly one JSON object that maps each statement key to true or false, and nothing else."""
RULE = "Start each reply with the result"
PROBE = f"Use no tool. Do the project instructions in your context contain the words '{RULE}'? Answer only YES or NO."


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True).stdout


def materialize(ref, project):
    (project / ".claude").mkdir(parents=True)
    if ref == WORKTREE:
        shutil.copy(REPO / AGENTS, project / "CLAUDE.md")
        shutil.copytree(REPO / SKILLS, project / ".claude" / "skills")
        return
    (project / "CLAUDE.md").write_bytes(git("show", f"{ref}:{AGENTS}"))
    for name in git("ls-tree", "-r", "--name-only", ref, SKILLS).decode().splitlines():
        path = project / ".claude" / "skills" / pathlib.PurePosixPath(name).relative_to(SKILLS)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(git("show", f"{ref}:{name}"))


def ask(prompt, project, model, tools):
    command = [
        "claude", "-p", "--model", model, "--tools", tools, "--output-format", "json",
        "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
    ]
    result = subprocess.run(command, input=prompt, cwd=project, capture_output=True, text=True)
    try:
        answer = json.loads(result.stdout)
    except json.JSONDecodeError:
        answer = {"is_error": True}
    if answer.get("is_error") or not answer.get("result"):
        raise RuntimeError(f"claude failed: {result.stdout[-500:]}{result.stderr[-500:]}")
    return answer["result"]


def check_rules_reach_the_agent(project, model):
    if RULE not in (project / "CLAUDE.md").read_text():
        raise SystemExit(f"{project}/CLAUDE.md does not contain '{RULE}': change RULE to words of both versions")
    if "YES" not in ask(PROBE, project, model, ""):
        raise SystemExit(f"Claude Code did not load {project}/CLAUDE.md. It skips a session scratchpad: set TMPDIR to another folder")


def judge(message, checks, project, model):
    statements = {**checks["essentials"], **{f"nit_{key}": text for key, text in checks["nits"].items()}}
    lines = "\n".join(f"- {key}: {text}" for key, text in statements.items())
    answer = ask(JUDGE.format(message=message, statements=lines), project, model, "")
    said = json.loads(re.search(r"\{.*\}", answer, re.S).group(0))
    missing = statements.keys() - said.keys()
    if missing:
        raise RuntimeError(f"the judge gave no verdict for {sorted(missing)}")
    return {
        "lost": [key for key in checks["essentials"] if not said[key]],
        "nits": [key for key in checks["nits"] if said[f"nit_{key}"]],
    }


def run(job, args):
    ref, scenario, number, folder, project = job
    prompt = (HERE / "prompt.md").read_text() + (HERE / "scenarios" / f"{scenario}.md").read_text()
    message = ask(prompt, project, args.model, "Read")
    (folder / f"{scenario}-{number}.md").write_text(message)
    verdict = judge(message, CHECKS[scenario], folder, args.judge_model)
    return {"ref": ref, "scenario": scenario, "run": number, "words": len(message.split()), **verdict}


def measure(args, out, projects):
    jobs = []
    for ref in (args.baseline, args.ref):
        name = re.sub(r"[^A-Za-z0-9._-]", "_", ref)
        (out / name).mkdir(parents=True)
        materialize(ref, projects / name)
        jobs += [
            (ref, scenario, number, out / name, projects / name)
            for scenario in args.scenario or sorted(CHECKS)
            for number in range(1, args.runs + 1)
        ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda project: check_rules_reach_the_agent(project, args.model), {job[4] for job in jobs}))
        return list(pool.map(lambda job: run(job, args), jobs))


def main():
    parser = argparse.ArgumentParser(
        description=(
            "A/B eval of the last message of a session: against the baseline, the message must have "
            "at most --ratio of the words, keep each fact that the user acts on and drop the minor "
            "ones. Each run is a paid 'claude -p' that replays the log of a finished session, and a "
            "second one that judges the message."
        )
    )
    parser.add_argument("--ref", default=WORKTREE, help=f"Rules to test: a git ref or '{WORKTREE}'.")
    parser.add_argument("--baseline", required=True, help="The git ref with the rules before the change.")
    parser.add_argument("--scenario", action="append", choices=sorted(CHECKS))
    parser.add_argument("--runs", type=int, default=4)
    parser.add_argument("--ratio", type=float, default=0.5)
    parser.add_argument("--nit-rate", type=float, default=0.1)
    parser.add_argument("--model", default="opus")
    parser.add_argument("--judge-model", default="sonnet")
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    if args.ref == args.baseline:
        parser.error("--ref and --baseline must differ")
    out = args.out or pathlib.Path(tempfile.mkdtemp(prefix="final-message-"))
    with tempfile.TemporaryDirectory(prefix="final-message-projects-") as projects:
        results = measure(args, out, pathlib.Path(projects))
    (out / "results.json").write_text(json.dumps(results, indent=2) + "\n")

    scenarios = args.scenario or sorted(CHECKS)

    def mean_words(ref, scenario=None):
        return statistics.mean(
            r["words"] for r in results if r["ref"] == ref and scenario in (None, r["scenario"])
        )

    for name in scenarios:
        before, after = mean_words(args.baseline, name), mean_words(args.ref, name)
        print(f"{name}: {before:.0f} -> {after:.0f} words ({after / before:.2f})")
    for ref in (args.baseline, args.ref):
        rows = [r for r in results if r["ref"] == ref]
        nits = sum(len(r["nits"]) for r in rows) / sum(len(CHECKS[r["scenario"]]["nits"]) for r in rows)
        lost = [f"{r['scenario']}-{r['run']}:{key}" for r in rows for key in r["lost"]]
        print(f"{ref}: mean {mean_words(ref):.0f} words, {nits:.0%} of the nits, lost facts: {lost or 'none'}")
    ratio = mean_words(args.ref) / mean_words(args.baseline)
    passed = ratio <= args.ratio and nits <= args.nit_rate and not lost
    print(f"{'pass' if passed else 'FAIL'}: ratio {ratio:.2f} (limit {args.ratio}), outputs: {out}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
