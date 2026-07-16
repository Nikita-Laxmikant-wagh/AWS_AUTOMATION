import boto3
from botocore.exceptions import ClientError, BotoCoreError
from config.aws_config import AWSConfig


class SecurityGroupManager:
    def __init__(self):
        self.session_kwargs = AWSConfig.get_boto3_session_kwargs()
        self.ec2 = boto3.client("ec2", **self.session_kwargs)

    def list_security_groups(self):
        try:
            response = self.ec2.describe_security_groups()
            groups = []
            for group in response.get("SecurityGroups", []):
                groups.append({
                    "name": group.get("GroupName"),
                    "group_id": group.get("GroupId"),
                    "description": group.get("Description"),
                })
            return {"success": True, "groups": groups}
        except (ClientError, BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def create_security_group(self, group_name, description):
        try:
            if not group_name or not description:
                return {"success": False, "message": "Security group name and description are required."}
            response = self.ec2.create_security_group(GroupName=group_name, Description=description)
            group_id = response.get("GroupId")
            self.ec2.authorize_security_group_ingress(
                GroupId=group_id,
                IpPermissions=[
                    {"IpProtocol": "tcp", "FromPort": 22, "ToPort": 22, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]},
                    {"IpProtocol": "tcp", "FromPort": 80, "ToPort": 80, "IpRanges": [{"CidrIp": "0.0.0.0/0"}]},
                ],
            )
            return {"success": True, "message": "Security group created successfully."}
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code == "InvalidGroup.Duplicate":
                return {"success": False, "message": "Security group already exists."}
            return {"success": False, "message": self._friendly_error(exc)}
        except (BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def delete_security_group(self, group_id):
        try:
            self.ec2.delete_security_group(GroupId=group_id)
            return {"success": True, "message": "Security group deleted successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def _friendly_error(self, exc):
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        message = getattr(exc, "response", {}).get("Error", {}).get("Message", str(exc))
        if error_code == "InvalidGroup.Duplicate":
            return "Security group already exists."
        if error_code == "UnauthorizedOperation":
            return "AWS permissions are insufficient for this action."
        return message or "An unexpected AWS security group error occurred."
