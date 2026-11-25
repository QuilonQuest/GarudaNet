#!/usr/bin/env python3
"""Reduce the output of run_fuzz_campaign.sh to the archived evidence.

    fuzz_summary.py <work dir>/out <paper/data/fuzz> [<dir of the fuzz binaries>]

libFuzzer writes a slow-unit file for any single execution that takes more than
ten seconds of wall time. That is a report, not a crash, and on a machine that
stalls briefly it says nothing about the input. When the directory of the fuzz
binaries is given, every slow unit is re-executed three times and the times are
recorded, so the gate downstream can tell a slow input from a stalled machine.

Writes fuzz-summary.json, versions.txt and, per target, the head and tail of
every libFuzzer job log (the full logs are megabytes of NEW/REDUCE lines).
A crash, timeout, out-of-memory report or non-zero job exit is recorded, not
hidden: the summary carries the counts and the gate is decided downstream.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

TARGETS = ["fuzz_frame_open", "fuzz_join_decode", "fuzz_fragment_reassembly",
           "fuzz_journal_recover", "fuzz_gateway_verify", "fuzz_secagg_decode",
           "fuzz_core_join", "fuzz_core_secagg", "fuzz_link", "fuzz_core_mask_keys"]
STATUS = re.compile(r"^#(\d+)\s+(INITED|NEW|REDUCE|pulse|RELOAD|DONE)\s+cov: (\d+) ft: (\d+) corp: (\d+)/(\S+)")
LIB = ("backend/src/", "crates/garudanet-core/src/")


def parse_job(path):
    job = {"log": path.name, "executions": None, "seconds": None, "exec_per_s": None,
           "new_units": None, "peak_rss_mb": None, "slowest_unit_s": None,
           "cov_inited": None, "cov_final": 0, "ft_final": 0, "corpus_final": 0,
           "last_cov_gain_exec": 0, "crash_markers": 0, "timeout_seconds": None, "completed": False}
    best = 0
    for line in path.read_text(errors="replace").splitlines():
        m = STATUS.match(line)
        if m:
            n, kind, cov, ft, corp = int(m[1]), m[2], int(m[3]), int(m[4]), int(m[5])
            if kind == "INITED":
                job["cov_inited"] = cov
            if cov > best:
                best = cov
                if kind != "INITED":
                    job["last_cov_gain_exec"] = n
            job["cov_final"], job["ft_final"], job["corpus_final"] = max(job["cov_final"], cov), ft, corp
            continue
        m = re.match(r"^Done (\d+) runs in (\d+) second", line)
        if m:
            job["executions"], job["seconds"], job["completed"] = int(m[1]), int(m[2]), True
        m = re.match(r"^stat::number_of_executed_units:\s+(\d+)", line)
        if m and job["executions"] is None:
            job["executions"] = int(m[1])   # a job stopped by a timeout prints no "Done" line
        m = re.search(r"ERROR: libFuzzer: timeout after (\d+) seconds", line)
        if m:
            job["timeout_seconds"] = int(m[1])
        for key, field in (("average_exec_per_sec", "exec_per_s"), ("new_units_added", "new_units"),
                           ("peak_rss_mb", "peak_rss_mb"), ("slowest_unit_time_sec", "slowest_unit_s")):
            m = re.match(rf"^stat::{key}:\s+(\d+)", line)
            if m:
                job[field] = int(m[1])
        if re.search(r"ERROR: (libFuzzer|AddressSanitizer)|panicked at|SUMMARY: (libFuzzer|AddressSanitizer)", line):
            job["crash_markers"] += 1
    if job["seconds"] is None and job["executions"] and job["exec_per_s"]:
        job["seconds"] = round(job["executions"] / job["exec_per_s"])   # run time of a job that stopped early
    return job


def coverage(path):
    data = json.loads(path.read_text())["data"][0]
    files = {}
    for f in data["files"]:
        name = f["filename"]
        rel = next((name[name.index(p):] for p in LIB if p in name), None)
        if rel and f["summary"]["lines"]["covered"]:
            s = f["summary"]
            files[rel] = {"lines_covered": s["lines"]["covered"], "lines": s["lines"]["count"],
                          "functions_covered": s["functions"]["covered"], "functions": s["functions"]["count"]}
    reached = regions = regions_hit = 0
    for fn in data["functions"]:
        if fn["count"] == 0 or not any(p in fn["filenames"][0] for p in LIB):
            continue
        code = [r for r in fn["regions"] if r[7] == 0]  # kind 0 = code region
        reached += 1
        regions += len(code)
        regions_hit += sum(1 for r in code if r[4] > 0)
    return {"files": files, "library_functions_reached": reached,
            "regions_in_reached_functions": regions, "regions_hit_in_reached_functions": regions_hit}


def main():
    out, dest = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2])
    dest.mkdir(parents=True, exist_ok=True)
    work = str(out.parent)

    def scrub(text):  # local paths carry no evidence
        return text.replace(work, "<work>")
    versions = dict(line.split(": ", 1) for line in (out / "versions.txt").read_text().splitlines() if ": " in line)
    (dest / "versions.txt").write_text((out / "versions.txt").read_text())
    summary = {"versions": versions, "targets": {}}
    for t in TARGETS:
        d = out / t
        jobs = [parse_job(p) for p in sorted((d / "logs").glob("fuzz-*.log"))]
        driver = (d / "logs" / "driver.log").read_text(errors="replace")
        exits = [int(x) for x in re.findall(r"Job \d+ exited with exit code (\d+)", driver)]
        artifacts = [a for a in (d / "artifacts.txt").read_text().split() if a]
        entry = {
            "seed_inputs": int((d / "seed-count.txt").read_text()),
            "jobs": jobs,
            "job_exit_codes": exits,
            "driver_exit_code": int((d / "exit-code.txt").read_text()),
            "executions": sum(j["executions"] or 0 for j in jobs),
            "cpu_seconds": sum(j["seconds"] or 0 for j in jobs),
            "exec_per_s": sum(j["exec_per_s"] or 0 for j in jobs),
            "edges": max(j["cov_final"] for j in jobs),
            "features": max(j["ft_final"] for j in jobs),
            "corpus_inputs": int((d / "corpus-count.txt").read_text()),
            "corpus_bytes": int((d / "corpus-bytes.txt").read_text()),
            "corpus_sha256": (d / "corpus-sha256.txt").read_text().strip(),
            "artifacts": artifacts,
            "crash_markers": sum(j["crash_markers"] for j in jobs),
            # share of a job's executions spent after its last edge-coverage gain
            "plateau_fraction": min(1 - j["last_cov_gain_exec"] / j["executions"] for j in jobs if j["executions"]),
            "peak_rss_mb": max(j["peak_rss_mb"] or 0 for j in jobs),
            "slowest_unit_s": max(j["slowest_unit_s"] or 0 for j in jobs),
        }
        entry["slow_units"], entry["timeouts"] = [], []
        entry["jobs_completed"] = sum(1 for j in jobs if j["completed"])
        for a in artifacts:
            name = a.lstrip("./")
            if not name.startswith(("slow-unit-", "timeout-")):
                continue
            rec = {"name": name, "bytes": (d / "artifacts" / name).stat().st_size,
                   "reported_seconds": entry["slowest_unit_s"], "reexecution_ms": []}
            if len(sys.argv) > 3:
                for _ in range(3):
                    r = subprocess.run([str(pathlib.Path(sys.argv[3]) / t), str(d / "artifacts" / name)],
                                       capture_output=True, text=True, env=dict(os.environ, ASAN_OPTIONS="detect_odr_violation=0"))
                    m = re.search(r"Executed .* in (\d+) ms", r.stderr)
                    rec["reexecution_ms"].append(int(m[1]) if m and r.returncode == 0 else None)
            entry["slow_units" if name.startswith("slow-unit-") else "timeouts"].append(rec)
        cov = d / "coverage.json"
        if cov.exists() and cov.stat().st_size:
            entry["coverage"] = coverage(cov)
        summary["targets"][t] = entry
        # compact log extract
        for p in sorted((d / "logs").glob("fuzz-*.log")):
            lines = p.read_text(errors="replace").splitlines()
            keep = lines[:12] + ["[... %d lines omitted ...]" % max(0, len(lines) - 32)] + lines[-20:] if len(lines) > 32 else lines
            (dest / f"{t}.{p.stem}.extract.log").write_text(scrub("\n".join(keep)) + "\n")
        # the driver log repeats every job log; keep the command lines and the exit lines
        head = [l for l in driver.splitlines() if "-max_total_time" in l or "exited with exit code" in l]
        (dest / f"{t}.driver.log").write_text(scrub("\n".join(head)) + "\n")
    (dest / "fuzz-summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for t, e in summary["targets"].items():
        print(f"{t}: execs={e['executions']:,} edges={e['edges']} corpus={e['corpus_inputs']} "
              f"artifacts={len(e['artifacts'])} exits={e['job_exit_codes']} plateau={e['plateau_fraction']:.3f}")


if __name__ == "__main__":
    main()
