import os
import tempfile
import unittest

from app import app
from modules import s3_manager


class S3DownloadRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_download_route_returns_attachment_response(self):
        original = s3_manager.S3Manager.download_file

        def fake_download(self, bucket_name, object_key):
            return {
                "success": True,
                "message": "ok",
                "data": b"hello world",
                "filename": "demo.txt",
                "content_type": "text/plain",
            }

        s3_manager.S3Manager.download_file = fake_download
        try:
            response = self.client.get("/api/s3/demo-bucket/demo.txt/download")
            self.assertEqual(response.status_code, 200)
            self.assertIn("attachment", response.headers["Content-Disposition"])
            self.assertEqual(response.mimetype, "text/plain")
            self.assertEqual(response.data, b"hello world")
        finally:
            s3_manager.S3Manager.download_file = original


if __name__ == "__main__":
    unittest.main()
