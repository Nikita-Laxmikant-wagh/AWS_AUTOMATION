import os
from io import BytesIO
from flask import Flask, jsonify, redirect, render_template, request, send_file, url_for
from modules.ec2_manager import EC2Manager
from modules.s3_manager import S3Manager
from modules.security_group_manager import SecurityGroupManager
from config.aws_config import AWSConfig

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")

ec2_manager = EC2Manager()
s3_manager = S3Manager()
security_group_manager = SecurityGroupManager()


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/ec2")
def ec2_page():
    return render_template("ec2.html")


@app.route("/s3")
def s3_page():
    return render_template("s3.html")


@app.route("/security-groups")
def security_groups_page():
    return render_template("security_group.html")


@app.route("/api/dashboard")
def api_dashboard():
    try:
        ec2_result = ec2_manager.list_instances()
        s3_result = s3_manager.list_buckets()
        sg_result = security_group_manager.list_security_groups()

        if not ec2_result.get("success", False):
            return jsonify({"success": False, "message": ec2_result.get("message", "Unable to fetch EC2 data.")})
        if not s3_result.get("success", False):
            return jsonify({"success": False, "message": s3_result.get("message", "Unable to fetch S3 data.")})
        if not sg_result.get("success", False):
            return jsonify({"success": False, "message": sg_result.get("message", "Unable to fetch security group data.")})

        ec2_instances = ec2_result.get("instances", [])
        running = sum(1 for inst in ec2_instances if inst.get("state") == "running")
        stopped = sum(1 for inst in ec2_instances if inst.get("state") == "stopped")

        data = {
            "total_ec2": len(ec2_instances),
            "running_instances": running,
            "stopped_instances": stopped,
            "total_buckets": len(s3_result.get("buckets", [])),
            "total_security_groups": len(sg_result.get("groups", [])),
        }
        return jsonify({"success": True, "data": data})
    except Exception as exc:
        return jsonify({"success": False, "message": str(exc)})


@app.route("/api/ec2", methods=["GET"])
def api_ec2_list():
    result = ec2_manager.list_instances()
    return jsonify(result)


@app.route("/api/ec2/create", methods=["POST"])
def api_ec2_create():
    payload = request.json or {}
    result = ec2_manager.create_instance(
        payload.get("instance_name"),
        payload.get("key_name"),
        payload.get("security_group_id"),
        payload.get("ami_id"),
        payload.get("instance_type"),
        payload.get("os_type"),
    )
    return jsonify(result)


@app.route("/api/ec2/<instance_id>/start", methods=["POST"])
def api_ec2_start(instance_id):
    return jsonify(ec2_manager.start_instance(instance_id))


@app.route("/api/ec2/<instance_id>/stop", methods=["POST"])
def api_ec2_stop(instance_id):
    return jsonify(ec2_manager.stop_instance(instance_id))


@app.route("/api/ec2/<instance_id>/terminate", methods=["POST"])
def api_ec2_terminate(instance_id):
    return jsonify(ec2_manager.terminate_instance(instance_id))


@app.route("/api/ec2/key-pairs")
def api_ec2_key_pairs():
    return jsonify({"success": True, "key_pairs": ec2_manager.get_key_pairs()})


@app.route("/api/ec2/key-pairs/create", methods=["POST"])
def api_ec2_create_key_pair():
    payload = request.json or {}
    return jsonify(ec2_manager.create_key_pair(payload.get("key_name")))


@app.route("/api/ec2/security-groups")
def api_ec2_security_groups():
    return jsonify({"success": True, "security_groups": ec2_manager.get_security_groups()})


@app.route("/api/s3")
def api_s3_list():
    return jsonify(s3_manager.list_buckets())


@app.route("/api/s3/create", methods=["POST"])
def api_s3_create():
    payload = request.form or {}
    result = s3_manager.create_bucket(payload.get("bucket_name"), payload.get("region"))
    return jsonify(result)


@app.route("/api/s3/<bucket_name>/objects")
def api_s3_objects(bucket_name):
    return jsonify(s3_manager.list_objects(bucket_name))


@app.route("/api/s3/upload", methods=["POST"])
def api_s3_upload():
    bucket_name = request.form.get("bucket_name")
    file_storage = request.files.get("file")
    result = s3_manager.upload_file(bucket_name, file_storage)
    return jsonify(result)


@app.route("/api/s3/<bucket_name>/<object_key>/download")
def api_s3_download(bucket_name, object_key):
    result = s3_manager.download_file(bucket_name, object_key)
    if not result.get("success"):
        return jsonify(result)

    response = send_file(
        BytesIO(result["data"]),
        as_attachment=True,
        download_name=result["filename"],
        mimetype=result.get("content_type", "application/octet-stream"),
    )
    return response


@app.route("/api/s3/<bucket_name>/<object_key>/delete", methods=["POST"])
def api_s3_delete_object(bucket_name, object_key):
    return jsonify(s3_manager.delete_object(bucket_name, object_key))


@app.route("/api/s3/<bucket_name>/delete", methods=["POST"])
def api_s3_delete_bucket(bucket_name):
    return jsonify(s3_manager.delete_bucket(bucket_name))


@app.route("/api/security-groups")
def api_security_groups_list():
    return jsonify(security_group_manager.list_security_groups())


@app.route("/api/security-groups/create", methods=["POST"])
def api_security_groups_create():
    payload = request.json or {}
    result = security_group_manager.create_security_group(payload.get("group_name"), payload.get("description"))
    return jsonify(result)


@app.route("/api/security-groups/<group_id>/delete", methods=["POST"])
def api_security_groups_delete(group_id):
    return jsonify(security_group_manager.delete_security_group(group_id))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
