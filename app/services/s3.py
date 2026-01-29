import boto3
from app.core.config import settings

if getattr(settings, "AWS_REGION", None):
    s3 = boto3.client("s3", region_name=settings.AWS_REGION)
else:
    s3 = boto3.client("s3")
