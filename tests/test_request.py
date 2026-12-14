import unittest
from unittest.mock import Mock

import requests_mock

from evervault.errors.evervault_errors import EvervaultError
from evervault.http.request import Request

URL = "https://api.evervault.com/test"


class TestRequest(unittest.TestCase):
    def setUp(self):
        self.request = Request("app_uuid", "api_key")

    @requests_mock.Mocker()
    def test_non_json_error_body_raises_status_code_error(self, mock):
        mock.post(
            URL,
            status_code=502,
            text="<html>Bad Gateway</html>",
            headers={"Content-Type": "text/html"},
        )
        with self.assertRaisesRegex(EvervaultError, "Bad Gateway Error"):
            self.request.make_request("POST", URL, {"a": 1})

    @requests_mock.Mocker()
    def test_non_json_body_uses_caller_error_handler(self, mock):
        mock.post(URL, status_code=502, text="not json")
        handler = Mock(side_effect=EvervaultError("custom"))
        with self.assertRaisesRegex(EvervaultError, "custom"):
            self.request.make_request("POST", URL, {"a": 1}, error_handler=handler)
        handler.assert_called_once()
        self.assertEqual(handler.call_args.args[1], b"not json")
