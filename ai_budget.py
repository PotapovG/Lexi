"""Percentage-only allowances over the shared ledger. Never a billing API call.

A reconciled credit grant is an optional, fixed funding window. External usage
is an operator-verified offset, not a live provider balance or an auto-renewal.
"""
from __future__ import annotations
from dataclasses import dataclass
import datetime as dt
import json


def stamp(value):
    return dt.datetime.fromtimestamp(value, dt.timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class CreditGrant:
    limit: int = 0
    external_used: int = 0
    start: float = 0
    end: float = 0
    checked: float = 0
    valid: bool = False

    @classmethod
    def parse(cls, raw):
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            if set(data) != {"limitMicroUsd", "externalUsedMicroUsd", "startsAt", "endsAt", "checkedAt"}:
                return cls()
            limit, external = data["limitMicroUsd"], data["externalUsedMicroUsd"]
            if type(limit) is not int or type(external) is not int or not 0 < limit <= 10**12 or not 0 <= external <= 10**12:
                return cls()
            times = [dt.datetime.fromisoformat(data[k].replace("Z", "+00:00"))
                     for k in ("startsAt", "endsAt", "checkedAt")]
            if any(t.tzinfo is None for t in times):
                return cls()
            start, end, checked = [t.timestamp() for t in times]
            if not 0 < start <= checked < end or end - start > 366 * 86400:
                return cls()
            return cls(limit, external, start, end, checked, True)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            return cls()  # A configured but invalid grant fails closed.


def ledger(db, start, end, owner=None):
    totals = dict(settled=0, reserved=0, jobs=0)
    for table in ("ai_jobs", "exam_jobs"):
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
            continue
        where, args = "created>=? AND created<?", [start, end]
        if owner is not None:
            where += " AND owner=?"
            args.append(owner)
        row = db.execute(f"""SELECT COALESCE(SUM(actual),0),
            COALESCE(SUM(CASE WHEN actual IS NULL THEN reserved ELSE 0 END),0),COUNT(*)
            FROM {table} WHERE {where}""", args).fetchone()
        for key, value in zip(totals, row):
            totals[key] += value
    return totals


def grant_usage(db, grant, now):
    if not grant.valid or not grant.start <= now < grant.end or now < grant.checked:
        return None
    totals = ledger(db, grant.start, grant.end)
    return grant.external_used + totals["settled"] + totals["reserved"]


def percent(used, limit):
    # Round used upward, remaining downward; never promise 100% after a charge.
    basis_points = min(10000, max(0, (used * 10000 + limit - 1) // limit)) if limit > 0 else 10000
    return {"usedPercent": basis_points / 100, "remainingPercent": (10000 - basis_points) / 100}


def meter(totals, limit, end, external=0):
    return {**percent(totals["settled"] + totals["reserved"] + external, limit),
            "reservedPercent": percent(totals["reserved"], limit)["usedPercent"],
            "hasReservations": totals["reserved"] > 0, "endsAt": stamp(end)}


def snapshot(db, uid, config, now):
    current = dt.datetime.fromtimestamp(now, dt.timezone.utc)
    day = current.replace(hour=0, minute=0, second=0, microsecond=0)
    month = day.replace(day=1)
    next_month = (month.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    daily = ledger(db, day.timestamp(), (day + dt.timedelta(days=1)).timestamp(), uid)
    monthly = ledger(db, month.timestamp(), next_month.timestamp())
    result = {"visible": True, "asOf": stamp(now), "basis": "tariff_estimate",
              "day": meter(daily, config.day_limit, (day + dt.timedelta(days=1)).timestamp()),
              "requests": percent(daily["jobs"], config.daily_jobs),
              "month": meter(monthly, config.month_limit, next_month.timestamp())}
    grant = config.credit_grant
    if grant is not None:
        valid = grant_usage(db, grant, now) is not None
        result["grant"] = {"state": "active" if valid else "expired" if grant.valid and now >= grant.end else "unavailable"}
        if grant.valid:
            result["grant"].update(meter(ledger(db, grant.start, grant.end), grant.limit, grant.end, grant.external_used))
            result["grant"].update(checkedAt=stamp(grant.checked), startsAt=stamp(grant.start),
                                  reconciliationStale=now - grant.checked > 86400)
    return result
