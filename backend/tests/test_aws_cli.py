from datetime import date
import unittest
from unittest.mock import Mock, patch

from backend.aws_cli import fetch_records, main
from backend.engine import billing_report


def page(token=None, estimated=True):
    result = {"ResultsByTime": [{"TimePeriod":{"Start":"2026-01-01","End":"2026-01-02"},
                                 "Estimated":estimated,"Groups":[{"Keys":["EC2","us-east-1"],
                                  "Metrics":{"UnblendedCost":{"Amount":"0.123456789123","Unit":"USD"}}}]}]}
    return result | ({"NextPageToken":token} if token else {})


class AwsAdapterTests(unittest.TestCase):
    def test_mocked_provider_page(self):
        client = Mock()
        client.get_paginator.return_value.paginate.return_value = iter([page()])
        rows = fetch_records(client, date(2026,1,1), date(2026,1,2), 1)
        self.assertEqual(billing_report(rows)["totals"], {"USD":"0.123456789123"})
        self.assertIn("estimated", rows[0].source)
        client.get_paginator.assert_called_once_with("get_cost_and_usage")
        query = client.get_paginator.return_value.paginate.call_args.kwargs
        self.assertEqual(query["Metrics"], ["UnblendedCost"])
        self.assertEqual(query["GroupBy"][1]["Key"], "REGION")

    def test_page_budget_before_next_api_call(self):
        client = Mock()
        visited = []
        def pages():
            visited.append(1)
            yield page("next-page")
            visited.append(2)
            yield page()
        client.get_paginator.return_value.paginate.return_value = pages()
        with self.assertRaisesRegex(ValueError, "Page cap"):
            fetch_records(client, date(2026,1,1), date(2026,1,2), 1)
        self.assertEqual(visited,[1])

    def test_confirmation_and_date_window(self):
        with self.assertRaises(SystemExit) as exc:
            main(["--profile","synthetic","--start","2026-01-01","--end","2026-01-02","--output","unused.csv"])
        self.assertEqual(exc.exception.code,2)
        client = Mock()
        with self.assertRaises(ValueError):
            fetch_records(client, date(2026,1,1), date(2026,3,1), 1)
        client.get_paginator.assert_not_called()


if __name__ == "__main__":
    unittest.main()
