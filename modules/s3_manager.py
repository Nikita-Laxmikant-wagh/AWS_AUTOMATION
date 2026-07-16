import os
import re
import uuid
import boto3
from io import BytesIO
from botocore.exceptions import ClientError, BotoCoreError
from config.aws_config import AWSConfig


class S3Manager:
    def __init__(self):
        self.session_kwargs = AWSConfig.get_boto3_session_kwargs()
        self.s3 = boto3.client("s3", **self.session_kwargs)

    def list_buckets(self):
        try:
            response = self.s3.list_buckets()
            buckets = []
            for bucket in response.get("Buckets", []):
                buckets.append({
                    "name": bucket.get("Name"),
                    "creation_date": bucket.get("CreationDate").strftime("%Y-%m-%d %H:%M:%S") if bucket.get("CreationDate") else "N/A",
                })
            return {"success": True, "buckets": buckets}
        except (ClientError, BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def create_bucket(self, bucket_name, region):
        try:
            if not bucket_name:
                return {"success": False, "message": "Bucket name is required."}

            bucket_name = bucket_name.strip().lower()
            if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", bucket_name):
                return {"success": False, "message": "Invalid bucket name. Use only lowercase letters, numbers, hyphens, and periods."}

            for attempt in range(3):
                candidate_name = bucket_name if attempt == 0 else f"{bucket_name}-{uuid.uuid4().hex[:8]}"
                try:
                    if region and region != "us-east-1":
                        self.s3.create_bucket(Bucket=candidate_name, CreateBucketConfiguration={"LocationConstraint": region})
                    else:
                        self.s3.create_bucket(Bucket=candidate_name)
                    if candidate_name != bucket_name:
                        return {"success": True, "message": f"Bucket created successfully with generated name: {candidate_name}", "bucket_name": candidate_name}
                    return {"success": True, "message": "Bucket created successfully.", "bucket_name": candidate_name}
                except ClientError as exc:
                    error_code = exc.response.get("Error", {}).get("Code", "")
                    if error_code in {"BucketAlreadyExists", "BucketAlreadyOwnedByYou"}:
                        continue
                    if error_code == "InvalidBucketName":
                        return {"success": False, "message": "Invalid bucket name."}
                    return {"success": False, "message": self._friendly_error(exc)}

            return {"success": False, "message": "Bucket name already exists. Please choose another unique name."}
        except (BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def list_objects(self, bucket_name):
        try:
            response = self.s3.list_objects_v2(Bucket=bucket_name)
            objects = response.get("Contents", [])
            return {"success": True, "objects": [{"key": obj.get("Key"), "size": obj.get("Size"), "last_modified": obj.get("LastModified").strftime("%Y-%m-%d %H:%M:%S") if obj.get("LastModified") else "N/A"} for obj in objects]}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def upload_file(self, bucket_name, file_storage):
        try:
            if not bucket_name or file_storage is None:
                return {"success": False, "message": "Bucket and file are required."}
            file_storage.save(file_storage.filename)
            self.s3.upload_file(file_storage.filename, bucket_name, file_storage.filename)
            return {"success": True, "message": "File uploaded successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}
        except (BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def download_file(self, bucket_name, object_key):
        try:
            filename = os.path.basename(object_key)
            response = self.s3.get_object(Bucket=bucket_name, Key=object_key)
            body = response.get("Body")
            data = body.read() if body is not None else b""
            return {
                "success": True,
                "message": "File downloaded successfully.",
                "data": data,
                "filename": filename,
                "content_type": response.get("ContentType") or "application/octet-stream",
            }
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def delete_object(self, bucket_name, object_key):
        try:
            self.s3.delete_object(Bucket=bucket_name, Key=object_key)
            return {"success": True, "message": "Object deleted successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def delete_bucket(self, bucket_name):
        try:
            response = self.s3.list_objects_v2(Bucket=bucket_name)
            if response.get("Contents"):
                return {"success": False, "message": "Cannot delete bucket while it still contains objects."}
            self.s3.delete_bucket(Bucket=bucket_name)
            return {"success": True, "message": "Bucket deleted successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def _friendly_error(self, exc):
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        message = getattr(exc, "response", {}).get("Error", {}).get("Message", str(exc))
        if error_code == "NoSuchBucket":
            return "The selected bucket does not exist."
        if error_code == "AccessDenied":
            return "AWS permissions are insufficient for this action."
        if error_code == "BucketAlreadyExists":
            return "Bucket already exists. Choose another name."
        if error_code == "InvalidBucketName":
            return "Invalid bucket name."
        return message or "An unexpected AWS S3 error occurred."
