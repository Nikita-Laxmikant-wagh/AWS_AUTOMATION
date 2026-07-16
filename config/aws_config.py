import os
from dotenv import load_dotenv

load_dotenv()


class AWSConfig:
    """Configuration for AWS credentials and defaults."""

    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN", "")

    @classmethod
    def get_boto3_session_kwargs(cls):
        kwargs = {"region_name": cls.AWS_REGION}
        if cls.AWS_ACCESS_KEY_ID:
            kwargs["aws_access_key_id"] = cls.AWS_ACCESS_KEY_ID
        if cls.AWS_SECRET_ACCESS_KEY:
            kwargs["aws_secret_access_key"] = cls.AWS_SECRET_ACCESS_KEY
        if cls.AWS_SESSION_TOKEN:
            kwargs["aws_session_token"] = cls.AWS_SESSION_TOKEN
        return kwargs

    @classmethod
    def validate(cls):
        missing = []
        if not cls.AWS_ACCESS_KEY_ID:
            missing.append("AWS_ACCESS_KEY_ID")
        if not cls.AWS_SECRET_ACCESS_KEY:
            missing.append("AWS_SECRET_ACCESS_KEY")
        if missing:
            raise RuntimeError(
                "Missing AWS credentials: " + ", ".join(missing) + ". Set them as environment variables."
            )
