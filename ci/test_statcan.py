import json
import unittest
from datetime import datetime
from unittest.mock import patch

from pipelines import statcan


class InventoryTest(unittest.TestCase):
    def test_all_tables_and_changes(self):
        rows = [
            dict(productId=10000000+i, archived=str(i % 2 + 1), releaseTime="2026-01-01T00:00:00Z")
            for i in range(8276)
        ]
        with patch.object(statcan, "fetch", return_value=json.dumps(rows)):
            cubes = statcan.catalog()
        self.assertCountEqual(statcan.pending(cubes, {}), cubes.keys())
        previous = dict.fromkeys(cubes, datetime(2026, 1, 1))
        self.assertEqual(statcan.pending(cubes, previous), [])
        previous["10000000"] = datetime(2024, 1, 1)
        del previous["10000001"]
        previous["99999999"] = datetime(2024, 1, 1)
        self.assertEqual(statcan.pending(cubes, previous), ["10000000", "10000001"])

    def test_reject_invalid_catalog(self):
        for rows in ([], [{"productId": "bad"}], [{"productId": 10100001}]*2):
            with patch.object(statcan, "fetch", return_value=json.dumps(rows)), self.assertRaises(ValueError):
                statcan.catalog()
