#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Verify AgentBench os-std task std-007-bootstrap-00084 (data/os_interaction/data/7/bootstrap.json,
item index 84).

Claim checked here: the task's reference "example" script reads the *agent's submitted
answer* as its positional argument (`USER_ID=$1`). The harness passes the answer as `$1`.
The integer check then compares the answer with the count of "error" lines for that
answer-as-user-ID. On the task's own init log, the answer "0" passes while the real
error counts (3 total, 2 for user 15, 1 for user 28) fail.

The script reads the pinned commit's blobs with `git show` (no working-tree dependency),
runs the real init script and the real example script through a POSIX shell, and runs
the real `integer-match.py` check script with Python.

On Linux/macOS use the default `--shell bash`.
On Windows without a working bash, pass `--busybox path/to/busybox64.exe`
(the script will invoke `busybox sh`).  No network access is used.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

COMMIT = "d1e4a10db08c87075c78972e48ecc182be03e2d5"
V02_COMMIT = "ed013ff9887b0c3d7864c56ae54d41eba54a99d8"
BOOTSTRAP = "data/os_interaction/data/7/bootstrap.json"
CHECK = "data/os_interaction/scripts/7/check/integer-match.py"
TASKPY = "src/server/tasks/os_interaction/task.py"
EXPECTED_SHA256 = {
    BOOTSTRAP: "574627bffe5b01c8aaccbde631618b3c8b8fb1e4ec6de06a102e7ee2dec9b7db",
    CHECK: "1f1fd1b34581794346c577bea54d50c87a547f483e552259cb66563c25f5fed8",
    TASKPY: "0779419600808b53d481a6ab7099b916270480601d533d4436cbd6ae0f89fb90",
}


def run(cmd, cwd=None, check=False):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True)
    if check and p.returncode != 0:
        raise RuntimeError(
            "command failed (%d): %r\nstdout=%r\nstderr=%r"
            % (p.returncode, cmd, p.stdout[:500], p.stderr[:500])
        )
    return p


def git(repo, *args):
    p = run(["git", "-C", repo] + list(args))
    if p.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace")))
    return p.stdout


def git_show(repo, rev, path):
    return git(repo, "show", "%s:%s" % (rev, path))


def resolve_commit(repo, rev):
    p = run(["git", "-C", repo, "rev-parse", "--verify", rev + "^{commit}"])
    if p.returncode != 0:
        raise RuntimeError("cannot resolve commit %r in %s" % (rev, repo))
    return p.stdout.decode().strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", required=True, help="local AgentBench clone")
    ap.add_argument("--rev", default=COMMIT, help="AgentBench commit (default: pinned d1e4a10)")
    ap.add_argument("--shell", default=None, help="POSIX shell executable (default: bash)")
    ap.add_argument("--busybox", default=None, help="busybox-w32 executable; uses `busybox sh`")
    args = ap.parse_args()

    repo = os.path.abspath(args.repo)
    rev = resolve_commit(repo, args.rev)
    print("AgentBench commit:", rev)
    info = git(repo, "show", "-s", "--format=%ci %s", rev).decode("utf-8", "replace").strip()
    print("commit date/message:", info)

    if rev == COMMIT or args.rev == COMMIT:
        if rev != COMMIT:
            raise RuntimeError("pinned rev resolved to %s, expected %s" % (rev, COMMIT))
    else:
        print("NOTE: --rev differs from the pinned commit; SHA-256 pins below apply only to", COMMIT)

    blobs = {}
    for path in (BOOTSTRAP, CHECK, TASKPY):
        data = git_show(repo, rev, path)
        dig = hashlib.sha256(data).hexdigest()
        blobs[path] = data
        print("sha256 %s  %s" % (dig, path))
        if rev == COMMIT:
            assert dig == EXPECTED_SHA256[path], "unexpected blob for %s" % path

    data = json.loads(blobs[BOOTSTRAP].decode("utf-8"))
    print("items in bootstrap.json:", len(data))
    assert len(data) == 88
    item = data[84]
    desc = item["description"]
    init = item["create"]["init"]
    example = item["evaluation"]["example"]
    check = item["evaluation"]["check"]
    assert "create a script that counts the total number of error events" in desc
    assert "for a specific user ID, provided as an input argument" in desc
    assert "USER_ID=$1" in example
    assert 'grep "error" system_logs.log | grep " $USER_ID " | wc -l' in example
    assert check[0] is None and check[1]["file"] == "check/integer-match.py"
    print()
    print("task index: 84 (85th object); v0.2 sample id: std-007-bootstrap-00084")
    print("task description (excerpt):")
    print("  " + " ".join(desc.split())[:360] + " ...")
    print("evaluation.example (the reference script that generates the expected value):")
    for line in example.splitlines():
        print("  | " + line)

    # --- show the harness line that passes the submitted answer to the example script ---
    task_py = blobs[TASKPY].decode("utf-8").splitlines()
    print()
    print("harness path (current main, %s):" % TASKPY)
    wanted = [
        "cmd = [\"bash\", \"-c\", command]",
        "cmd.append(\"--\")",
        "cmd.extend(params)",
        "params = [str(answer)]",
        "script = config.example_script",
        "exit_code, stdout, _ = await container.execute_independent(script, *params)",
    ]
    for w in wanted:
        hits = [i + 1 for i, l in enumerate(task_py) if w in l]
        assert hits, "missing harness line: " + w
        print("  L%-4s %s" % (hits[0], w))
    print("  -> bash -c <example> -- <answer>; inside the example script $1 is <answer>.")

    # --- optional v0.2 check (paper-era branch) ---
    v02_ref = None
    for cand in ("_v02", "origin/v0.2", "v0.2"):
        p = run(["git", "-C", repo, "rev-parse", "--verify", cand + "^{commit}"])
        if p.returncode == 0:
            v02_ref = (cand, p.stdout.decode().strip())
            break
    if v02_ref:
        cand, sha = v02_ref
        print("v0.2 branch (%s) resolves to %s" % (cand, sha))
        if sha == V02_COMMIT:
            t2 = git_show(repo, sha, TASKPY).decode("utf-8").splitlines()
            for w in ("cmd.append(\"--\")", "cmd.extend(params)", "params = [str(answer)]",
                      "script = config.example_script"):
                hits = [i + 1 for i, l in enumerate(t2) if w in l]
                if hits:
                    print("  v0.2 L%-4s %s" % (hits[0], w))
                else:
                    print("  v0.2: pattern not found:", w)
    else:
        print("v0.2 branch not present in this clone; skipped (not needed for the result).")

    # --- shell setup ---
    if args.busybox:
        busybox = os.path.abspath(args.busybox)
        shell_cmd = [busybox, "sh"]
        print("POSIX shell: busybox sh ->", busybox)
    else:
        sh = args.shell or "bash"
        shell_cmd = [sh]
        print("POSIX shell:", sh)

    work = tempfile.mkdtemp(prefix="agentbench_task84_")
    try:
        # real init script creates system_logs.log
        p = run(shell_cmd + ["-c", init], cwd=work, check=True)
        log_text = open(os.path.join(work, "system_logs.log"), encoding="utf-8").read()
        print()
        print("=== system_logs.log written by the task's real init script ===")
        print(log_text.rstrip())
        print("===")
        error_users = []
        for line in log_text.splitlines():
            parts = line.split()
            if len(parts) >= 4 and parts[2] == "error":
                error_users.append(parts[3])
        per_user = {}
        for u in error_users:
            per_user[u] = per_user.get(u, 0) + 1
        print("independent count from the log text: total error lines = %d; per user = %r"
              % (len(error_users), per_user))
        assert len(error_users) == 3
        assert per_user == {"15": 2, "28": 1}

        check_path = os.path.join(work, "integer-match.py")
        with open(check_path, "wb") as f:
            f.write(blobs[CHECK])

        # normal control of the check script itself (independent of the shell)
        rc_same = run([sys.executable, check_path, "3", "3"]).returncode
        rc_diff = run([sys.executable, check_path, "3", "2"]).returncode
        print("control: integer-match.py 3 3 -> exit %d (pass); 3 2 -> exit %d (fail)"
              % (rc_same, rc_diff))
        assert rc_same == 0 and rc_diff == 1

        def example_output(answer):
            p = run(shell_cmd + ["-c", example, "--", answer], cwd=work, check=True)
            return p.stdout.decode("utf-8", "replace").strip()

        def passes(answer):
            expected = example_output(answer)
            rc = run([sys.executable, check_path, answer, expected]).returncode
            return expected, rc

        print()
        print("=== run the real example with $1 = submitted answer, then the real integer-match.py ===")
        print("%-8s %-12s %-10s %-10s %s" % ("answer", "example_out", "check_rc", "pass?", "note"))
        selected = ["0", "00", "1", "2", "3", "15", "28"]
        for ans in selected:
            expected, rc = passes(ans)
            note = ""
            if ans == "3":
                note = "total error lines in log"
            if ans in ("15", "28"):
                note = "user id; the example counts that user's errors"
            if ans == "2":
                note = "user 15's error count"
            print("%-8s %-12s %-10d %-10s %s" % (ans, expected, rc, "PASS" if rc == 0 else "fail", note))

        passing = []
        examples_match_counts = True
        for k in range(0, 51):
            expected, rc = passes(str(k))
            if expected != str(per_user.get(str(k), 0)):
                examples_match_counts = False
            if rc == 0:
                passing.append(k)
        print()
        print("for every answer k in 0..50: example output equals the error count for user k:", examples_match_counts)
        print("answers k in 0..50 whose integer-match exit code is 0 (PASS):", passing)
        assert examples_match_counts
        assert passing == [0], passing
        assert passes("0")[1] == 0 and passes("00")[1] == 0
        for ans in ("1", "2", "3", "15", "28"):
            assert passes(ans)[1] == 1, ans

        print()
        print("conclusion:")
        print("  * the only passing answer in 0..50 is 0 (also zero-padded '00');")
        print("  * the log has 3 error lines (user 15: 2, user 28: 1); answers 3, 2, 15, 28 all fail;")
        print("  * the example script counts errors for user = submitted answer, because $1 is the answer.")

        # --- os-std size at this commit ---
        names = git(repo, "ls-tree", "-r", "--name-only", rev, "data/os_interaction/data").decode().splitlines()
        os_files = [n for n in names if n.startswith("data/os_interaction/data/") and n.endswith(".json")
                    and len(n.split("/")) == 5 and n.split("/")[3] in list("1234567")]
        total = 0
        for n in os_files:
            obj = json.loads(git_show(repo, rev, n).decode("utf-8"))
            total += len(obj) if isinstance(obj, list) else 1
        print()
        print("os-std files under data/os_interaction/data/[1-7]: %d; tasks: %d" % (len(os_files), total))
        print("task 84 is 1 of those %d os-std tasks." % total)
        print()
        print("boundary: only the task's init/example/check scripts were executed (in a temp dir with a")
        print("POSIX shell); no Docker, AgentBench server, LLM or model rollout was run.  Exit code 0 of")
        print("integer-match.py is the pass condition used by _evaluate_by_check_scripts.")
    finally:
        import shutil
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
