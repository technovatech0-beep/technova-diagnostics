import json
import os
import unittest
from unittest.mock import patch

from technova.licensing import create_technova_payment_order, LicensingServiceError


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class LicensingClientTests(unittest.TestCase):
    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_creates_order_without_claiming_collection_or_activation(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({
            "app_name": "TECHNOVA",
            "order_id": "TNO-test",
            "transaction_reference": "TNV-test",
            "collection_started": False,
            "license_activated": False,
        })
        result = create_technova_payment_order(
            "Customer", "airtel", "0991234567", "WEEK", 1
        )
        self.assertEqual(result["app_name"], "TECHNOVA")
        request = mocked_urlopen.call_args.args[0]
        self.assertTrue(request.full_url.endswith("/technova/payment-orders"))

    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_rejects_response_claiming_activation(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({
            "app_name": "TECHNOVA",
            "collection_started": True,
            "license_activated": True,
        })
        with self.assertRaises(LicensingServiceError):
            create_technova_payment_order(
                "Customer", "airtel", "0991234567", "WEEK", 1
            )


    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_validates_server_response_and_saves_one_time_key(self, mocked_urlopen):
        from pathlib import Path
        from technova.licensing import verify_technova_payment_order, validate_technova_license
        import stat
        key = "TECH-one-time-test-key"
        mocked_urlopen.return_value = FakeResponse({
            "success": True, "app_name": "TECHNOVA", "license_key": key,
            "license_key_returned": True, "license_status": "ACTIVE",
        })
        path = Path(self._testMethodName + ".key")
        try:
            result = verify_technova_payment_order("TNO-test", license_path=path)
            self.assertNotIn("license_key", result)
            self.assertEqual(path.read_text(), key)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            mocked_urlopen.return_value = FakeResponse({
                "app_name": "TECHNOVA", "valid": True, "status": "ACTIVE",
                "plan": "WEEK", "tier": 1, "expires_at": None,
            })
            status = validate_technova_license(key)
            self.assertTrue(status["valid"])
        finally:
            path.unlink(missing_ok=True)

    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_requests_server_price_quote(self, mocked_urlopen):
        from technova.licensing import get_technova_quote
        mocked_urlopen.return_value = FakeResponse({
            "app_name": "TECHNOVA", "plan": "MONTH", "tier": 2,
            "currency": "MWK", "price_display": "MWK 19,800",
            "payment_status": "COLLECTION_SUPPORTED",
        })
        result = get_technova_quote("MONTH", 2)
        self.assertEqual(result["app_name"], "TECHNOVA")
        self.assertTrue(mocked_urlopen.call_args.args[0].full_url.endswith("/technova/quotes"))

    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_starts_collection_without_claiming_payment_or_activation(self, mocked_urlopen):
        from technova.licensing import start_technova_payment_collection
        mocked_urlopen.return_value = FakeResponse({
            "order_id": "TNO-test", "transaction_reference": "TNV-test",
            "status": "COLLECTION_STARTED", "license_activated": False,
        })
        result = start_technova_payment_collection("TNO-test")
        self.assertEqual(result["status"], "COLLECTION_STARTED")
        self.assertFalse(result["license_activated"])
        self.assertTrue(mocked_urlopen.call_args.args[0].full_url.endswith("/technova/payment-orders/TNO-test/collect"))

    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_pending_verification_does_not_store_or_claim_license(self, mocked_urlopen):
        from pathlib import Path
        from technova.licensing import verify_technova_payment_order
        path = Path(self._testMethodName + ".key")
        try:
            mocked_urlopen.return_value = FakeResponse({
                "success": False, "payment_status": "NOT_VERIFIED",
                "license_activated": False, "license_key_returned": False,
            })
            result = verify_technova_payment_order("TNO-test", license_path=path)
            self.assertFalse(result["success"])
            self.assertFalse(path.exists())
        finally:
            path.unlink(missing_ok=True)



    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "http://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_rejects_non_https_licensing_url(self, mocked_urlopen):
        from technova.licensing import get_technova_quote

        with self.assertRaises(LicensingServiceError):
            get_technova_quote("WEEK", 1)

        mocked_urlopen.assert_not_called()

    @patch.dict(os.environ, {"TECHNOVA_LICENSING_URL": "https://licenses.example"})
    @patch("technova.licensing.urlopen")
    def test_rejects_invalid_payment_order_ids(self, mocked_urlopen):
        from technova.licensing import (
            start_technova_payment_collection,
            verify_technova_payment_order,
        )

        for invalid_id in ("../other", "TNO/test", "bad id", ""):
            with self.subTest(order_id=invalid_id):
                with self.assertRaises(LicensingServiceError):
                    start_technova_payment_collection(invalid_id)

                with self.assertRaises(LicensingServiceError):
                    verify_technova_payment_order(invalid_id)

        mocked_urlopen.assert_not_called()

if __name__ == "__main__":
    unittest.main()
