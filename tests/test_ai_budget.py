"""Offline allowance tests: funding periods, reservations, isolation and gates."""
import datetime as dt
import json
import math
import sqlite3
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ai_budget
import ai_provider
from ai_service import Config, AIError, check_shared_budget


def epoch(text):
    return dt.datetime.fromisoformat(text).replace(tzinfo=dt.timezone.utc).timestamp()


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        for table in ("ai_jobs", "exam_jobs"):
            self.db.execute(f"CREATE TABLE {table}(owner TEXT, created REAL, reserved INTEGER, actual INTEGER, status TEXT)")
        self.now = epoch("2026-11-29T12:00:00")
        self.raw = dict(limitMicroUsd=100_000_000, externalUsedMicroUsd=900_000,
                        startsAt="2026-11-27T00:00:00Z", endsAt="2026-12-27T20:01:31Z",
                        checkedAt="2026-11-29T11:00:00Z")
        self.config = Config(month_limit=100_000_000, day_limit=1_000_000,
                             credit_grant=ai_budget.CreditGrant.parse(json.dumps(self.raw)))

    def tearDown(self):
        self.db.close()

    def add(self, table="ai_jobs", owner="me", actual=10_000, reserve=80_000, when=None, status="succeeded"):
        self.db.execute(f"INSERT INTO {table} VALUES(?,?,?,?,?)",
                        (owner, self.now if when is None else when, reserve, actual, status))

    def test_shared_funding_personal_day_and_known_vs_reserved(self):
        self.add(actual=20_000)
        self.add("exam_jobs", actual=None, reserve=30_000, status="unknown")
        self.add("exam_jobs", owner="other", actual=50_000)
        self.add(actual=500_000, when=epoch("2026-11-26T12:00:00"))
        value = ai_budget.snapshot(self.db, "me", self.config, self.now)
        self.assertEqual(value["grant"]["remainingPercent"], 99)
        self.assertEqual(value["day"]["remainingPercent"], 95)
        self.assertEqual(value["day"]["reservedPercent"], 3)
        self.assertEqual(value["requests"]["remainingPercent"], 95)
        self.assertTrue(value["grant"]["hasReservations"])
        self.assertNotIn("Usd", json.dumps(value))
        self.assertNotIn("other", json.dumps(value))
        self.db.execute("UPDATE exam_jobs SET actual=1000 WHERE actual IS NULL")
        self.assertEqual(ai_budget.snapshot(self.db, "me", self.config, self.now)["day"]["remainingPercent"], 97.9)

    def test_month_rollover_never_renews_credit_and_expiry_stops_only_admission(self):
        self.add(actual=10_000_000)
        december = epoch("2026-12-01T12:00:00")
        value = ai_budget.snapshot(self.db, "me", self.config, december)
        self.assertEqual(value["month"]["remainingPercent"], 100)
        self.assertEqual(value["grant"]["remainingPercent"], 89.1)
        self.assertTrue(value["grant"]["reconciliationStale"])
        self.assertEqual(value["day"]["remainingPercent"], 100)
        check_shared_budget(self.db, "me", 100, self.config, december)
        expiry = self.config.credit_grant.end
        with self.assertRaisesRegex(AIError, "ai_budget_limit"):
            check_shared_budget(self.db, "me", 100, self.config, expiry)
        self.assertEqual(ai_budget.snapshot(self.db, "me", self.config, expiry)["grant"]["state"], "expired")

    def test_failed_superseded_deleted_costs_still_count_and_zero_not_reservation(self):
        for state in ("failed", "superseded", "deleted"):
            self.add(actual=1000, status=state)
        self.add(actual=0, status="failed")
        self.assertEqual(ai_budget.ledger(self.db, self.now-1, self.now+1)["settled"], 3000)
        self.assertEqual(ai_budget.ledger(self.db, self.now-1, self.now+1)["reserved"], 0)

    def test_empty_invalid_future_zero_overdrawn_and_missing_exam_table(self):
        for raw in ("", "{}", "null", "[]", '{"limitMicroUsd":NaN}', json.dumps({**self.raw, "limitMicroUsd": True}),
                    json.dumps({**self.raw, "checkedAt":"2026-11-29T11:00:00"})):
            self.config.credit_grant=ai_budget.CreditGrant.parse(raw)
            with self.assertRaisesRegex(AIError, "ai_budget_limit"):
                check_shared_budget(self.db, "me", 100, self.config, self.now)
        self.config.credit_grant=ai_budget.CreditGrant.parse(json.dumps(self.raw))
        with self.assertRaisesRegex(AIError, "ai_budget_limit"):
            check_shared_budget(self.db, "me", 100, self.config, epoch("2026-11-28T00:00:00"))
        self.db.execute("DROP TABLE exam_jobs")
        self.add(actual=100_000_000)
        value=ai_budget.snapshot(self.db,"me",self.config,self.now)
        self.assertEqual(value["grant"]["remainingPercent"],0)
        self.assertEqual(ai_budget.percent(1,0)["remainingPercent"],0)
        self.assertEqual(ai_budget.percent(1,100_000_000)["remainingPercent"],99.99)
        with self.assertRaisesRegex(AIError,"ai_budget_limit"):
            check_shared_budget(self.db,"me",100,self.config,self.now)

    def test_grant_and_existing_daily_monthly_job_admission_all_apply(self):
        self.raw["externalUsedMicroUsd"]=99_950_000
        self.config.credit_grant=ai_budget.CreditGrant.parse(json.dumps(self.raw))
        self.add("exam_jobs",actual=None,reserve=40_000,status="unknown")
        check_shared_budget(self.db,"me",10_000,self.config,self.now)
        with self.assertRaisesRegex(AIError,"ai_budget_limit"):
            check_shared_budget(self.db,"me",10_001,self.config,self.now)
        self.config.credit_grant=None
        self.config.day_limit=40_000
        with self.assertRaisesRegex(AIError,"ai_budget_limit"):
            check_shared_budget(self.db,"me",1,self.config,self.now)

    def test_audio_admission_covers_observed_whole_second_billing(self):
        for duration in (0.001, 9.08, 9.999, 10, 89.999):
            reserve=ai_provider.reserve_audio_cost(duration)
            usage={"type":"duration","seconds":math.ceil(duration)}
            self.assertEqual(reserve,ai_provider.audio_usage_cost(usage))
            self.assertGreaterEqual(reserve,ai_provider.audio_cost(duration))
        for duration in (True,-1,float('nan'),float('inf'),None):
            self.assertIsNone(ai_provider.reserve_audio_cost(duration))


if __name__ == "__main__":
    unittest.main()
