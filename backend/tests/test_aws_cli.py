from datetime import date
import unittest
from unittest.mock import Mock

import boto3
from botocore.config import Config
from botocore.stub import Stubber

from backend.aws_cli import fetch_records, main
from backend.engine import billing_report


def page(token=None, estimated=True):
    result = {"ResultsByTime": [{"TimePeriod":{"Start":"2026-01-01","End":"2026-01-02"},
                                 "Estimated":estimated,"Groups":[{"Keys":["EC2","us-east-1"],
                                  "Metrics":{"UnblendedCost":{"Amount":"0.123456789123","Unit":"USD"}}}]}]}
    return result | ({"NextPageToken":token} if token else {})


QUERY = {"TimePeriod":{"Start":"2026-01-01","End":"2026-01-02"},
         "Granularity":"DAILY","Metrics":["UnblendedCost"],
         "GroupBy":[{"Type":"DIMENSION","Key":"SERVICE"},{"Type":"DIMENSION","Key":"REGION"}]}


def offline_client():
    # Explicit fake credentials; stub intercepts each operation before HTTP.
    return boto3.client("ce", region_name="us-east-1", endpoint_url="https://ce.us-east-1.amazonaws.com",
                        aws_access_key_id="SYNTHETIC_TEST_KEY", aws_secret_access_key="SYNTHETIC_TEST_SECRET",
                        config=Config(retries={"total_max_attempts":1,"mode":"standard"}))


class AwsAdapterTests(unittest.TestCase):
    def test_botocore_service_contract(self):
        client = offline_client()
        with Stubber(client) as stub:
            stub.add_response("get_cost_and_usage", page(), QUERY)
            rows = fetch_records(client, date(2026,1,1), date(2026,1,2), 1)
            stub.assert_no_pending_responses()
        self.assertEqual(billing_report(rows)["totals"], {"USD":"0.123456789123"})
        self.assertIn("estimated", rows[0].source)

    def test_page_budget_before_next_api_call(self):
        client = offline_client()
        with Stubber(client) as stub:
            stub.add_response("get_cost_and_usage", page("next-page"), QUERY)
            with self.assertRaisesRegex(ValueError, "Page cap"):
                fetch_records(client, date(2026,1,1), date(2026,1,2), 1)
            stub.assert_no_pending_responses()

    def test_two_documented_token_requests(self):
        client = offline_client()
        with Stubber(client) as stub:
            stub.add_response("get_cost_and_usage", page("next-page"), QUERY)
            stub.add_response("get_cost_and_usage", page(), QUERY | {"NextPageToken":"next-page"})
            result = fetch_records(client, date(2026,1,1), date(2026,1,2), 2)
            stub.assert_no_pending_responses()
        self.assertEqual(billing_report(result)["totals"], {"USD":"0.246913578246"})

    def test_confirmation_and_date_window(self):
        with self.assertRaises(SystemExit) as exc:
            main(["--profile","synthetic","--start","2026-01-01","--end","2026-01-02","--output","unused.csv"])
        self.assertEqual(exc.exception.code,2)
        client = Mock()
        with self.assertRaises(ValueError):
            fetch_records(client, date(2026,1,1), date(2026,3,1), 1)
        client.get_cost_and_usage.assert_not_called()


if __name__ == "__main__":
    unittest.main()
