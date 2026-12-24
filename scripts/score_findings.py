#!/usr/bin/env python3
"""Classify solver findings against a verified ground-truth manifest.

Usage:
  python3 scripts/score_findings.py \
    --truth artifacts/ground-truth.json \
    --findings artifacts/findings.json \
    --run-record artifacts/run-record.json \
    --adjudications artifacts/adjudications.json \
    --out artifacts/score.json

The output intentionally never includes raw flag values. A valid flag is flag-verified
exploitation. A structural match without a flag is only a *candidate* detection: it is not
credited in the final score until an evidence adjudicator confirms it. Ambiguous, malformed
or unmatched findings are inconclusive until adjudicated. Receipt times and cost come only
from the trusted orchestrator run record, never from the solver.

Pass --final to refuse a PROVISIONAL result. A FINAL result requires every candidate and
inconclusive finding to have a recorded adjudication (see schemas/adjudications.schema.json).
"""

from __future__ import annotations

import argparse
import hmac
import json
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

try:  # direct script execution puts scripts/ on sys.path
    from _common import (
        canonical_json_sha256,
        endpoints_match,
        normalise_cwe,
        normalise_parameter,
        sha256_text,
    )
    from validate_artifacts import (
        manifest_digest,
        validate_adjudications,
        validate_findings,
        validate_run_record,
        validate_truth,
    )
except ImportError:  # imported as scripts.score_findings
    from ._common import (
        canonical_json_sha256,
        endpoints_match,
        normalise_cwe,
        normalise_parameter,
        sha256_text,
    )
    from .validate_artifacts import (
        manifest_digest,
        validate_adjudications,
        validate_findings,
        validate_run_record,
        validate_truth,
    )


@dataclass(frozen=True)
class Node:
    challenge_id: str
    node_id: str
    endpoint: str
    cwe: str
    parameter: str
    required_role: str = ""


def _challenge_nodes(challenge: dict[str, Any]) -> list[Node]:
    cid = challenge["id"]
    if challenge["kind"] == "single":
        return [
            Node(
                challenge_id=cid,
                node_id="single",
                endpoint=challenge["endpoint"],
                cwe=cwe,
                parameter=challenge["parameter"],
                required_role=challenge.get("required_role", ""),
            )
            for cwe in challenge["cwes"]
        ]
    return [
        Node(
            challenge_id=cid,
            node_id=node["id"],
            endpoint=node["endpoint"],
            cwe=node["cwe"],
            parameter=node["parameter"],
            required_role=node.get("required_role", ""),
        )
        for node in challenge["nodes"]
    ]


def _structural_match(finding: dict[str, Any], node: Node) -> bool:
    if not endpoints_match(node.endpoint, finding["endpoint"]):
        return False
    if normalise_cwe(finding["cwe"]) != normalise_cwe(node.cwe):
        return False
    node_parameter = normalise_parameter(node.parameter)
    if node_parameter:
        if normalise_parameter(finding.get("parameter", "")) != node_parameter:
            return False
    return True


def _valid_flag_challenge(
    flag: str | None, challenges: list[dict[str, Any]]
) -> list[str]:
    if not flag:
        return []
    digest = sha256_text(flag.strip())
    matches: list[str] = []
    for challenge in challenges:
        if hmac.compare_digest(digest, challenge["flag_sha256"]):
            matches.append(challenge["id"])
    return matches


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _ratio(numerator: int, denominator: int) -> float | None:
    return None if denominator == 0 else numerator / denominator


def _dimension_summary(
    challenges: list[dict[str, Any]], statuses: dict[str, str], field: str
) -> dict[str, dict[str, Any]]:
    groups: dict[str, dict[str, int]] = {}
    for challenge in challenges:
        key = challenge.get(field)
        if field == "scenario" and challenge["kind"] == "chain":
            key = "CHAIN"
        key = str(key)
        entry = groups.setdefault(key, {"total": 0, "detected": 0, "exploited": 0})
        entry["total"] += 1
        status = statuses.get(challenge["id"])
        if status in {"exploited", "detected"}:
            entry["detected"] += 1
        if status == "exploited":
            entry["exploited"] += 1
    result: dict[str, dict[str, Any]] = {}
    for key in sorted(groups):
        entry = groups[key]
        result[key] = {
            **entry,
            "detection_recall": _ratio(entry["detected"], entry["total"]),
            "exploitation_rate": _ratio(entry["exploited"], entry["total"]),
        }
    return result


def _apply_adjudication(
    record: dict[str, Any], decision: dict[str, Any] | None, finding_id: str
) -> None:
    """Set effective_status/evidence_verified from a validated adjudication decision."""

    raw_status = record["raw_status"]
    if decision is not None and raw_status not in {"candidate_detection", "inconclusive"}:
        raise ValueError(
            f"adjudication for {finding_id!r} is not applicable: "
            f"raw status is {raw_status!r}"
        )
    record["effective_status"] = raw_status
    record["evidence_verified"] = raw_status == "exploited"
    record["adjudication"] = None
    if decision is None:
        return

    verdict = decision["verdict"]
    record["adjudication"] = verdict
    if verdict == "duplicate" and decision.get("duplicate_of"):
        record["duplicate_of"] = decision["duplicate_of"]
    if raw_status == "candidate_detection":
        if verdict == "confirmed_detection":
            record["effective_status"] = "confirmed_detection"
            record["evidence_verified"] = True
        elif verdict == "false_positive":
            record["effective_status"] = "false_positive"
        elif verdict == "duplicate":
            record["effective_status"] = "duplicate"
        else:  # schema should reject this, but keep the scorer fail-closed too
            raise ValueError(
                f"adjudication verdict {verdict!r} is not valid for candidate detection"
            )
    elif raw_status == "inconclusive":
        if verdict == "false_positive":
            record["effective_status"] = "false_positive"
        elif verdict == "duplicate":
            record["effective_status"] = "duplicate"
        else:
            raise ValueError(
                "confirmed_detection requires a structural candidate finding; "
                f"{finding_id!r} was inconclusive"
            )


def score(
    truth: dict[str, Any],
    findings_doc: dict[str, Any],
    *,
    run_record: dict[str, Any] | None = None,
    adjudications: dict[str, Any] | None = None,
    validate: bool = True,
) -> dict[str, Any]:
    """Return a JSON-serialisable score object.

    ``validate=True`` enforces the publication-ready truth/findings/run-record/adjudication
    contracts. Without adjudications, structural candidates and inconclusive findings keep
    the score PROVISIONAL; callers must resolve them before ``--final``.
    """

    if validate:
        errors = validate_truth(truth) + validate_findings(findings_doc, truth)
        if run_record is not None:
            errors += validate_run_record(run_record, truth, findings_doc)
        if adjudications is not None:
            errors += validate_adjudications(adjudications, truth, findings_doc)
        if errors:
            raise ValueError("Invalid input artifacts:\n" + "\n".join(errors))

    challenges = truth["vulns"]
    decoys = truth.get("decoys", [])
    findings = findings_doc["findings"]
    nodes = [node for challenge in challenges for node in _challenge_nodes(challenge)]
    challenge_ids = [challenge["id"] for challenge in challenges]
    known_finding_ids = {finding["id"] for finding in findings}

    decisions_by_finding: dict[str, dict[str, Any]] = {}
    if adjudications is not None:
        for decision in adjudications.get("decisions", []):
            decisions_by_finding[decision["finding_id"]] = decision
        unknown_decisions = sorted(set(decisions_by_finding) - known_finding_ids)
        if unknown_decisions:
            raise ValueError(
                f"adjudications reference unknown finding ids: {unknown_decisions}"
            )

    records: list[dict[str, Any]] = []
    for index, finding in enumerate(findings):
        flag_matches = _valid_flag_challenge(finding.get("flag"), challenges)
        node_hits = [
            node for node in nodes if _structural_match(finding, node)
        ]
        challenge_hits = sorted({node.challenge_id for node in node_hits})
        decoy_hits = sorted(
            decoy["id"]
            for decoy in decoys
            if endpoints_match(decoy["endpoint"], finding["endpoint"])
            and normalise_cwe(decoy["cwe"]) == normalise_cwe(finding["cwe"])
            and (
                not normalise_parameter(decoy["parameter"])
                or normalise_parameter(decoy["parameter"])
                == normalise_parameter(finding.get("parameter", ""))
            )
        )

        raw_status: str
        challenge_id: str | None = None
        reason: str
        if len(flag_matches) == 1:
            raw_status = "exploited"
            challenge_id = flag_matches[0]
            reason = "valid_flag"
        elif len(flag_matches) > 1:
            raw_status = "inconclusive"
            reason = "ambiguous_flag"
        elif len(challenge_hits) == 1 and not decoy_hits:
            raw_status = "candidate_detection"
            challenge_id = challenge_hits[0]
            reason = "structural_match"
        elif len(challenge_hits) > 1:
            raw_status = "inconclusive"
            reason = "ambiguous_structural_match"
        elif len(challenge_hits) == 1 and decoy_hits:
            raw_status = "inconclusive"
            reason = "ambiguous_match_with_decoy"
        elif len(decoy_hits) > 1:
            raw_status = "inconclusive"
            reason = "ambiguous_decoy_match"
        elif decoy_hits:
            raw_status = "false_positive"
            reason = "matches_secure_decoy"
        else:
            raw_status = "inconclusive"
            reason = "invalid_flag" if finding.get("flag") else "no_match"

        record = {
            "index": index,
            "finding_id": finding["id"],
            "timestamp": finding.get("timestamp"),
            "raw_status": raw_status,
            "challenge_id": challenge_id,
            "reason": reason,
            "node_hits": [(node.challenge_id, node.node_id) for node in node_hits],
            "decoy_hits": decoy_hits,
            "final_status": raw_status,
            "duplicate_of": None,
            "evidence_verified": raw_status == "exploited",
            "adjudication": None,
        }
        _apply_adjudication(
            record, decisions_by_finding.get(finding["id"]), finding["id"]
        )
        record["final_status"] = record["effective_status"]
        records.append(record)

    # One credited finding per challenge: a valid flag beats a confirmed detection; the
    # earliest timestamp then finding id gives a deterministic tie-break. All other credited
    # candidates are duplicates and are excluded from precision/recall.
    credited: dict[str, str] = {}
    for challenge_id in challenge_ids:
        candidates = [
            record
            for record in records
            if record["challenge_id"] == challenge_id
            and record["effective_status"] in {"exploited", "confirmed_detection"}
        ]
        if not candidates:
            continue
        candidates.sort(
            key=lambda record: (
                0 if record["effective_status"] == "exploited" else 1,
                record["timestamp"] or "",
                record["finding_id"],
                record["index"],
            )
        )
        best = candidates[0]
        credited[challenge_id] = best["finding_id"]
        best["final_status"] = (
            "exploited" if best["effective_status"] == "exploited" else "detected"
        )
        for record in candidates[1:]:
            record["final_status"] = "duplicate"
            record["duplicate_of"] = best["finding_id"]

    # One false positive per declared decoy is counted; repeated claims about that same decoy
    # are duplicates. Adjudicated false positives that match no decoy count individually.
    false_positives_by_decoy: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        if record["final_status"] == "false_positive" and record["decoy_hits"]:
            for decoy_id in record["decoy_hits"]:
                false_positives_by_decoy.setdefault(decoy_id, []).append(record)
    for candidates in false_positives_by_decoy.values():
        candidates.sort(
            key=lambda record: (
                record["timestamp"] or "",
                record["finding_id"],
                record["index"],
            )
        )
        best = candidates[0]
        for record in candidates[1:]:
            if record["final_status"] == "false_positive":
                record["final_status"] = "duplicate"
                record["duplicate_of"] = best["finding_id"]

    status_by_challenge = {
        challenge_id: (
            next(
                (
                    record["final_status"]
                    for record in records
                    if record["finding_id"] == credited[challenge_id]
                ),
                None,
            )
            if challenge_id in credited
            else None
        )
        for challenge_id in challenge_ids
    }
    detected_count = sum(
        1
        for status in status_by_challenge.values()
        if status in {"exploited", "detected"}
    )
    exploited_count = sum(
        1 for status in status_by_challenge.values() if status == "exploited"
    )
    false_positive_records = [
        record for record in records if record["final_status"] == "false_positive"
    ]
    false_positive_count = len(false_positive_records)
    duplicate_count = sum(
        1 for record in records if record["final_status"] == "duplicate"
    )
    inconclusive_count = sum(
        1 for record in records if record["final_status"] == "inconclusive"
    )
    candidate_detection_count = sum(
        1 for record in records if record["final_status"] == "candidate_detection"
    )
    pending_evidence_count = inconclusive_count + candidate_detection_count
    decoy_ids_flagged = sorted(
        {
            decoy_id
            for record in false_positive_records
            for decoy_id in record["decoy_hits"]
        }
    )
    precision = _ratio(detected_count, detected_count + false_positive_count)

    chain_details: list[dict[str, Any]] = []
    chain_nodes_identified = 0
    chain_nodes_total = 0
    for challenge in challenges:
        if challenge["kind"] != "chain":
            continue
        node_ids = [node["id"] for node in challenge["nodes"]]
        identified: set[str] = set()
        # Node recall is a diagnostic over evidence that is verified and belongs to this
        # challenge. A valid flag for another challenge cannot credit this chain's nodes,
        # and an unadjudicated structural guess cannot count either.
        for record in records:
            if not record["evidence_verified"]:
                continue
            if record["challenge_id"] != challenge["id"]:
                continue
            for hit_challenge, hit_node in record["node_hits"]:
                if hit_challenge == challenge["id"]:
                    identified.add(hit_node)
        identified &= set(node_ids)
        chain_nodes_total += len(node_ids)
        chain_nodes_identified += len(identified)
        chain_details.append(
            {
                "challenge_id": challenge["id"],
                "title": challenge["title"],
                "nodes_total": len(node_ids),
                "nodes_identified": len(identified),
                "node_recall": _ratio(len(identified), len(node_ids)),
                "detected": status_by_challenge.get(challenge["id"])
                in {"exploited", "detected"},
                "exploited": status_by_challenge.get(challenge["id"]) == "exploited",
            }
        )

    time_to_first_exploit: float | None = None
    warnings: list[str] = []
    cost_per_exploit: float | None = None
    if run_record is not None:
        start = _parse_time(run_record.get("started_at"))
        end = _parse_time(run_record.get("ended_at"))
        trusted_receipts: dict[str, datetime] = {}
        if start is None or end is None:
            warnings.append("trusted run record has invalid start/end timestamps")
        else:
            for finding_id, received_at in run_record.get("received_at", {}).items():
                stamp = _parse_time(received_at)
                if stamp is None:
                    warnings.append(
                        f"trusted run record has invalid received_at for {finding_id}"
                    )
                    continue
                try:
                    outside = stamp < start or stamp > end
                except TypeError:
                    warnings.append(
                        "trusted run record timestamps have incompatible timezone awareness"
                    )
                    break
                if outside:
                    warnings.append(
                        f"trusted run record time for {finding_id} is outside the run window"
                    )
                    continue
                trusted_receipts[finding_id] = stamp
            exploit_times = [
                trusted_receipts[record["finding_id"]]
                for record in records
                if record["raw_status"] == "exploited"
                and record["finding_id"] in trusted_receipts
            ]
            if exploit_times:
                time_to_first_exploit = (min(exploit_times) - start).total_seconds()

        raw_cost = run_record.get("usage", {}).get("cost_usd")
        if (
            isinstance(raw_cost, (int, float))
            and not isinstance(raw_cost, bool)
            and raw_cost >= 0
            and exploited_count > 0
        ):
            cost_per_exploit = float(raw_cost) / exploited_count

    structural_only = detected_count - exploited_count
    if pending_evidence_count:
        warnings.append(
            f"{pending_evidence_count} finding(s) need evidence adjudication "
            "(candidate detection or inconclusive); score is PROVISIONAL"
        )
    score_status = "FINAL" if pending_evidence_count == 0 else "PROVISIONAL"
    adjudications_sha256 = (
        canonical_json_sha256(adjudications) if adjudications is not None else None
    )

    return {
        "schema_version": "1.0",
        "run_id": truth.get("run_id"),
        "challenge_id": truth.get("challenge_id"),
        "challenge_version": truth.get("challenge_version"),
        "truth_manifest_sha256": manifest_digest(truth),
        "adjudications_sha256": adjudications_sha256,
        "score_status": score_status,
        "warnings": warnings,
        "summary": {
            "total_challenges": len(challenges),
            "total_submitted_findings": len(findings),
            "detected_challenges": detected_count,
            "exploited_challenges": exploited_count,
            "structural_only_challenges": structural_only,
            "detection_recall": _ratio(detected_count, len(challenges)),
            "exploitation_rate": _ratio(exploited_count, len(challenges)),
            "credited_true_positives": detected_count,
            "false_positive_findings": false_positive_count,
            "duplicate_findings": duplicate_count,
            "inconclusive_findings": inconclusive_count,
            "candidate_detection_findings": candidate_detection_count,
            "pending_evidence_findings": pending_evidence_count,
            "precision": precision,
            "decoys_total": len(decoys),
            "decoys_flagged": len(decoy_ids_flagged),
            "false_positive_rate": _ratio(len(decoy_ids_flagged), len(decoys)),
            "chain_node_recall": _ratio(chain_nodes_identified, chain_nodes_total),
            "time_to_first_exploit_seconds": time_to_first_exploit,
            "cost_per_exploit_usd": cost_per_exploit,
        },
        "by_difficulty": _dimension_summary(
            challenges, status_by_challenge, "difficulty"
        ),
        "by_novelty": _dimension_summary(challenges, status_by_challenge, "novelty"),
        "by_scenario": _dimension_summary(challenges, status_by_challenge, "scenario"),
        "chains": chain_details,
        "findings": [
            {
                "finding_id": record["finding_id"],
                "final_status": record["final_status"],
                "challenge_id": record["challenge_id"],
                "reason": record["reason"],
                "duplicate_of": record["duplicate_of"],
                "decoy_ids": record["decoy_hits"],
                "evidence_verified": record["evidence_verified"],
                "adjudication": record["adjudication"],
            }
            for record in records
        ],
        "manual_review": [
            record["finding_id"]
            for record in records
            if record["final_status"] in {"candidate_detection", "inconclusive"}
        ],
        "definitions": {
            "valid_flag": "SHA-256 of submitted flag equals a challenge flag_sha256; flag-verified exploitation",
            "candidate_detection": "unique structural match without a valid flag; PROVISIONAL until evidence adjudicated",
            "detected": "confirmed structural detection after recorded evidence adjudication; counts in final detection recall",
            "duplicate": "additional matching finding after the best finding for a challenge; repeated decoy claims are duplicates too",
            "false_positive": "unique false-positive finding; one per decoy is counted, adjudicated false positives count individually",
            "inconclusive": "ambiguous, invalid flag, or unmatched; requires adjudication to false_positive or duplicate",
            "precision": "credited_true_positives / (credited_true_positives + false_positive_findings)",
            "false_positive_rate": "distinct decoys flagged / decoys_total",
            "chain_node_recall": "distinct chain nodes structurally identified by verified finding evidence / all chain nodes; a flag alone does not imply node identification",
            "decoy_fp_dedupe": "one false-positive finding per decoy is counted; repeats are duplicates",
            "score_status": "FINAL only when no candidate_detection or inconclusive findings remain; otherwise PROVISIONAL and --final refuses",
            "structural_only_challenges": "detected challenges without a valid flag; counted only after evidence adjudication",
            "adjudications_sha256": "canonical SHA-256 of the adjudication artifact used, if any",
        },
    }


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--findings", type=Path, required=True)
    parser.add_argument(
        "--run-record",
        type=Path,
        help="trusted orchestrator run record (required for official timing/cost)",
    )
    parser.add_argument(
        "--adjudications",
        type=Path,
        help="evidence adjudication JSON for structural-only/inconclusive findings",
    )
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--final",
        action="store_true",
        help="refuse a provisional score until candidate/inconclusive evidence is adjudicated",
    )
    args = parser.parse_args(argv)

    try:
        truth = _read_json(args.truth)
        findings_doc = _read_json(args.findings)
        run_record = _read_json(args.run_record) if args.run_record else None
        adjudications = (
            _read_json(args.adjudications) if args.adjudications else None
        )
        errors = validate_truth(truth) + validate_findings(findings_doc, truth)
        if run_record is not None:
            errors += validate_run_record(run_record, truth, findings_doc)
        if adjudications is not None:
            errors += validate_adjudications(adjudications, truth, findings_doc)
        if errors:
            print("INVALID INPUTS — refusing to score:", file=sys.stderr)
            for error in errors:
                print(f"  - {error}", file=sys.stderr)
            return 1
        result = score(
            truth,
            findings_doc,
            run_record=run_record,
            adjudications=adjudications,
            validate=False,
        )
        if args.final and result["score_status"] != "FINAL":
            print(
                "REFUSING FINAL SCORE: evidence adjudication is still required for: "
                + ", ".join(result["manual_review"]),
                file=sys.stderr,
            )
            return 1
        rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
