import boto3
from botocore.exceptions import ClientError, BotoCoreError
from config.aws_config import AWSConfig


class EC2Manager:
    def __init__(self):
        self.session_kwargs = AWSConfig.get_boto3_session_kwargs()
        self.ec2 = boto3.client("ec2", **self.session_kwargs)
        self.region = self.session_kwargs.get("region_name", "us-east-1")

    def list_instances(self):
        try:
            response = self.ec2.describe_instances()
            instances = []
            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    instances.append(self._format_instance(instance))
            return {"success": True, "instances": instances}
        except (ClientError, BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def create_instance(self, instance_name, key_name, security_group_id, ami_id, instance_type, os_type=None):
        try:
            if not all([instance_name, key_name, security_group_id, ami_id, instance_type]):
                return {"success": False, "message": "Please provide all required EC2 details."}

            resolved_ami_id = self._resolve_ami_id(ami_id, os_type)
            if not resolved_ami_id:
                return {"success": False, "message": "No valid AMI was found for the selected OS in this region. Please enter a valid AMI ID manually."}

            response = self.ec2.run_instances(
                ImageId=resolved_ami_id,
                InstanceType=instance_type,
                KeyName=key_name,
                MinCount=1,
                MaxCount=1,
                SecurityGroupIds=[security_group_id],
                TagSpecifications=[
                    {
                        "ResourceType": "instance",
                        "Tags": [{"Key": "Name", "Value": instance_name}],
                    }
                ],
            )
            instance = response.get("Instances", [{}])[0]
            return {
                "success": True,
                "message": "EC2 instance created successfully.",
                "instance_id": instance.get("InstanceId"),
            }
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}
        except (BotoCoreError, Exception) as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def start_instance(self, instance_id):
        try:
            self.ec2.start_instances(InstanceIds=[instance_id])
            return {"success": True, "message": "Instance started successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def stop_instance(self, instance_id):
        try:
            self.ec2.stop_instances(InstanceIds=[instance_id])
            return {"success": True, "message": "Instance stopped successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def terminate_instance(self, instance_id):
        try:
            self.ec2.terminate_instances(InstanceIds=[instance_id])
            return {"success": True, "message": "Instance terminated successfully."}
        except ClientError as exc:
            return {"success": False, "message": self._friendly_error(exc)}

    def _resolve_ami_id(self, ami_id, os_type=None):
        os_type = (os_type or "linux").lower()
        mapped_amis = {
            "ubuntu": "ami-01a00762f46d584a1",
            "linux": "ami-0b910d1016287a5e7",
            "windows": "ami-05fdee25803e36cbc",
            "macos": "ami-094006acf6bc32629",
        }
        if os_type in mapped_amis:
            return mapped_amis[os_type]

        if ami_id and isinstance(ami_id, str):
            ami_id = ami_id.strip()
            if ami_id.startswith("ami-"):
                return ami_id
            if ami_id:
                return f"ami-{ami_id}"

        return None

    def create_key_pair(self, key_name):
        try:
            if not key_name:
                return {"success": False, "message": "Key pair name is required."}
            response = self.ec2.create_key_pair(KeyName=key_name)
            return {"success": True, "message": "Key pair created successfully.", "key_name": response.get("KeyName")}
        except ClientError as exc:
            error_code = exc.response.get("Error", {}).get("Code", "")
            if error_code == "InvalidKeyPair.Duplicate":
                return {"success": False, "message": "A key pair with that name already exists."}
            return {"success": False, "message": self._friendly_error(exc)}

    def get_key_pairs(self):
        try:
            response = self.ec2.describe_key_pairs()
            return [kp["KeyName"] for kp in response.get("KeyPairs", [])]
        except ClientError as exc:
            return []

    def get_security_groups(self):
        try:
            response = self.ec2.describe_security_groups()
            return [{"GroupId": sg["GroupId"], "GroupName": sg["GroupName"]} for sg in response.get("SecurityGroups", [])]
        except ClientError as exc:
            return []

    def _format_instance(self, instance):
        state = instance.get("State", {}).get("Name", "unknown")
        public_ip = instance.get("PublicIpAddress", "") or "N/A"
        launch_time = instance.get("LaunchTime")
        formatted_launch_time = launch_time.strftime("%Y-%m-%d %H:%M:%S") if launch_time else "N/A"
        name_tag = ""
        for tag in instance.get("Tags", []):
            if tag.get("Key") == "Name":
                name_tag = tag.get("Value", "Unnamed")
                break
        security_groups = []
        for group in instance.get("SecurityGroups", []):
            security_groups.append(group.get("GroupName", ""))

        return {
            "id": instance.get("InstanceId", ""),
            "name": name_tag or "Unnamed",
            "state": state,
            "public_ip": public_ip,
            "launch_time": formatted_launch_time,
            "key_name": instance.get("KeyName", "N/A"),
            "security_groups": security_groups or ["N/A"],
            "public_key": instance.get("PublicDnsName", "N/A"),
        }

    def _friendly_error(self, exc):
        error_code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
        message = getattr(exc, "response", {}).get("Error", {}).get("Message", str(exc))
        if error_code == "InvalidKeyPair.NotFound":
            return "The selected key pair does not exist."
        if error_code == "InvalidSecurity.GroupId.Malformed":
            return "The selected security group is invalid."
        if error_code == "InvalidAMIID.NotFound":
            return "The selected AMI is not available in this region. Please choose a valid AMI for your AWS region."
        if error_code == "InvalidAMIID.Malformed":
            return "The AMI ID format is invalid. Please enter a valid AMI ID."
        if error_code == "UnauthorizedOperation":
            return "AWS permissions are insufficient for this action."
        if error_code == "RequestLimitExceeded":
            return "AWS request limit exceeded. Please try again shortly."
        return message or "An unexpected AWS error occurred."
