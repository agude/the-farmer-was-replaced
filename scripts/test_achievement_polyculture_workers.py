#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Exercise persistent polyculture worker ownership and spawn fallback."""

from __future__ import annotations

import sys
from pathlib import Path


SAVE_DIRECTORY = Path(__file__).resolve().parents[1] / "Save0"
sys.path.insert(0, str(SAVE_DIRECTORY))

import goals as workers  # noqa: E402


def test_scheduler_runs_one_thousand_owned_transactions() -> None:
    calls = []
    active_regions = set()

    def transaction(primary_x, primary_y, mode):
        region = (primary_x, primary_y, mode)
        if region in active_regions:
            raise AssertionError("worker overlap detected")

        active_regions.add(region)
        calls.append(region)
        active_regions.remove(region)
        return make_result(workers.TRANSACTION_COMPLETE, region, "complete")

    workers.perform_polculture_transaction_result = transaction

    for mode in (workers.HAY_MODE, workers.CARROT_MODE):
        if not workers.run_polculture_worker_for_cycles((0, 0, mode), 1000):
            raise AssertionError(f"persistent {mode} worker did not finish 1,000 transactions")
    if len(calls) != 2000:
        raise AssertionError(f"worker transaction count changed: {len(calls)}")
    if active_regions:
        raise AssertionError("worker left an active ownership record")


def make_result(outcome, job, phase):
    primary_x, primary_y, mode = job
    return (outcome, primary_x, primary_y, mode, phase)


def test_worker_retries_without_advancing_cycles() -> None:
    job = (3, 3, workers.CARROT_MODE)
    outcomes = [
        make_result(workers.TRANSACTION_RETRY, job, "companion-setup"),
        make_result(workers.TRANSACTION_RETRY, job, "primary-replant"),
        make_result(workers.TRANSACTION_COMPLETE, job, "complete"),
        make_result(workers.TRANSACTION_RETRY, job, "companion-setup"),
        make_result(workers.TRANSACTION_COMPLETE, job, "complete"),
    ]
    calls = []

    def transaction_result(primary_x, primary_y, mode):
        calls.append((primary_x, primary_y, mode))
        return outcomes.pop(0)

    workers.perform_polculture_transaction_result = transaction_result
    workers.quick_print = lambda _message: None
    workers.move_to = lambda _x, _y: None

    if not workers.run_polculture_worker_for_cycles(job, 2):
        raise AssertionError("worker did not recover from retryable failures")
    if outcomes:
        raise AssertionError(f"completed-cycle accounting stopped early: {outcomes}")
    if len(calls) != 5:
        raise AssertionError(f"worker counted retry attempts as completed cycles: {len(calls)}")


def test_fatal_worker_result_stops_once() -> None:
    job = (3, 3, workers.HAY_MODE)
    messages = []
    calls = []

    def transaction_result(primary_x, primary_y, mode):
        calls.append((primary_x, primary_y, mode))
        return make_result(workers.TRANSACTION_FATAL, job, "input-replenishment")

    workers.perform_polculture_transaction_result = transaction_result
    workers.quick_print = messages.append
    workers.move_to = lambda _x, _y: None

    if workers.run_polculture_worker_for_cycles(job, 1):
        raise AssertionError("fatal worker result reported success")
    if len(calls) != 1:
        raise AssertionError("fatal worker result did not terminate the worker")
    if len(messages) != 1:
        raise AssertionError(f"fatal worker result was reported repeatedly: {messages}")
    for expected in ("mode=Hay", "primary=(3,3)", "phase=input-replenishment"):
        if expected not in messages[0]:
            raise AssertionError(f"fatal worker diagnostic omitted {expected}: {messages[0]}")


def test_retry_diagnostics_are_rate_limited_and_detailed() -> None:
    job = (3, 3, workers.HAY_MODE)
    messages = []
    outcomes = [
        make_result(workers.TRANSACTION_RETRY, job, "companion-setup")
        for _retry in range(workers.RETRY_DIAGNOSTIC_INTERVAL * 2 + 1)
    ]
    outcomes.append(make_result(workers.TRANSACTION_FATAL, job, "primary-position"))

    def transaction_result(_primary_x, _primary_y, _mode):
        return outcomes.pop(0)

    workers.perform_polculture_transaction_result = transaction_result
    workers.quick_print = messages.append

    if workers.run_polculture_worker(job):
        raise AssertionError("retry storm reported success")
    if len(messages) >= workers.RETRY_DIAGNOSTIC_INTERVAL:
        raise AssertionError("retry diagnostics were not rate-limited")
    for message in messages[:-1]:
        for expected in ("mode=Hay", "primary=(3,3)", "phase=companion-setup", "retry="):
            if expected not in message:
                raise AssertionError(f"retry diagnostic omitted {expected}: {message}")


def test_worker_capacity_and_parent_fallback() -> None:
    workers.get_primary_positions = lambda _world_size, _mode: [
        (0, 0),
        (8, 0),
        (0, 8),
    ]
    workers.max_drones = lambda: 2
    spawned = []

    def spawn_worker(function, job):
        spawned.append((function, job))
        return "worker"

    workers.spawn_drone = spawn_worker
    jobs = workers.get_polculture_worker_jobs(32, workers.HAY_MODE)
    if jobs != [(0, 0, workers.HAY_MODE), (8, 0, workers.HAY_MODE)]:
        raise AssertionError(f"worker capacity was not bounded: {jobs}")

    parent_jobs, handles = workers.start_polculture_workers(jobs)
    expected_handles = [("worker", (0, 0, workers.HAY_MODE))]
    if parent_jobs != [(8, 0, workers.HAY_MODE)] or handles != expected_handles:
        raise AssertionError("persistent worker ownership changed")

    workers.spawn_drone = lambda _function, _job: None
    parent_jobs, handles = workers.start_polculture_workers(jobs)
    if parent_jobs != jobs or handles:
        raise AssertionError("spawn failure did not return work to the parent")


def test_manager_reaps_finished_children_and_reports_fatal_job() -> None:
    jobs = [(0, 0, workers.HAY_MODE), (8, 0, workers.HAY_MODE)]
    parent_calls = []
    finished_calls = []
    waited_handles = []
    messages = []

    workers.get_polculture_worker_jobs = lambda _world_size, _mode: jobs
    workers.start_polculture_workers = lambda _jobs: (
        [jobs[1]],
        [("child", jobs[0])],
    )

    def run_parent(job):
        parent_calls.append(job)
        return True

    def has_finished(handle):
        finished_calls.append(handle)
        return True

    def wait_for(handle):
        waited_handles.append(handle)
        return False

    workers.run_polculture_worker_until_complete = run_parent
    workers.has_finished = has_finished
    workers.wait_for = wait_for
    workers.quick_print = messages.append

    if workers.run_polculture_workers(16, workers.HAY_MODE):
        raise AssertionError("manager reported success after a fatal child exit")
    if parent_calls != [jobs[1]]:
        raise AssertionError(f"manager did not run its parent-owned job once: {parent_calls}")
    if finished_calls != ["child"] or waited_handles != ["child"]:
        raise AssertionError("manager did not inspect and reap the finished child")
    if len(messages) != 1:
        raise AssertionError(f"manager emitted duplicate child diagnostics: {messages}")
    for expected in ("primary=(0,0)", "mode=Hay"):
        if expected not in messages[0]:
            raise AssertionError(f"child diagnostic omitted {expected}: {messages[0]}")


def test_manager_does_not_wait_for_running_children() -> None:
    job = (0, 0, workers.HAY_MODE)
    workers.has_finished = lambda _handle: False

    def wait_for(_handle):
        raise AssertionError("manager waited for a running child")

    workers.wait_for = wait_for
    if not workers.supervise_polculture_workers([("child", job)]):
        raise AssertionError("running child was treated as a fatal exit")


def test_worker_manager_has_no_global_correctness_state() -> None:
    source = (SAVE_DIRECTORY / "goals.py").read_text()
    source = source.split("# Hay Master and Carrot Master polyculture goals", 1)[1]
    source = source.split("# Reusable maze goals", 1)[0]
    if "global " in source:
        raise AssertionError("polyculture worker correctness uses module globals")
    if "dispatch_indexed_jobs" in source:
        raise AssertionError("persistent workers still use farm-wide dispatch joins")


def main() -> None:
    test_scheduler_runs_one_thousand_owned_transactions()
    test_worker_retries_without_advancing_cycles()
    test_fatal_worker_result_stops_once()
    test_retry_diagnostics_are_rate_limited_and_detailed()
    test_worker_capacity_and_parent_fallback()
    test_manager_reaps_finished_children_and_reports_fatal_job()
    test_manager_does_not_wait_for_running_children()
    test_worker_manager_has_no_global_correctness_state()
    print("Passed persistent polyculture ownership, capacity, fallback, and scheduler tests")


if __name__ == "__main__":
    main()
