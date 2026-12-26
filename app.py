# Course: Parallel and Distributed Systems (2026 F) | Assignment 04: REST Architecture
# Group Members: Sabeel Haider (BsCs-2Y012515003), M Zohaib (BSSE012413006) - Dept. of Computer Science

import json
import os
import socket
from datetime import datetime, timezone
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data.json")

DEFAULT_DATA = {
    "nodes": [
        {
            "id": 1,
            "name": "worker-node-01",
            "host": "127.0.0.1",
            "port": 5000,
            "status": "online",
            "cpu_load": 32,
            "active_tasks": 1,
        },
        {
            "id": 2,
            "name": "worker-node-02",
            "host": "127.0.0.1",
            "port": 5000,
            "status": "online",
            "cpu_load": 54,
            "active_tasks": 1,
        },
        {
            "id": 3,
            "name": "worker-node-03",
            "host": "127.0.0.1",
            "port": 5000,
            "status": "draining",
            "cpu_load": 10,
            "active_tasks": 0,
        },
    ],
    "tasks": [
        {
            "id": 1,
            "title": "Matrix Multiplication Batch #12",
            "assigned_node": "worker-node-01",
            "priority": "high",
            "status": "running",
            "progress": 65,
            "created_at": "2026-12-13T10:00:00Z",
        },
        {
            "id": 2,
            "title": "Distributed Log Aggregation",
            "assigned_node": "worker-node-02",
            "priority": "medium",
            "status": "queued",
            "progress": 0,
            "created_at": "2026-12-13T10:05:00Z",
        },
        {
            "id": 3,
            "title": "Image Shard Feature Extraction",
            "assigned_node": "worker-node-01",
            "priority": "low",
            "status": "completed",
            "progress": 100,
            "created_at": "2026-12-13T09:30:00Z",
        },
    ],
}


def load_data():
    if not os.path.exists(DATA_FILE):
        save_data(DEFAULT_DATA)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def next_id(items):
    return max([item["id"] for item in items], default=0) + 1


def check_socket_reachability(host, port, timeout=1.0):
    """Demonstrates low-level Python socket TCP probe for node endpoints."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((host, int(port)))
            return result == 0
    except Exception:
        return False


# ---------------- HTML Page Routes (4 Pages) ----------------


@app.route("/")
def dashboard_page():
    return render_template("dashboard.html", active_page="dashboard")


@app.route("/tasks")
def tasks_page():
    return render_template("tasks.html", active_page="tasks")


@app.route("/nodes")
def nodes_page():
    return render_template("nodes.html", active_page="nodes")


@app.route("/architecture")
def architecture_page():
    return render_template("architecture.html", active_page="architecture")


# ---------------- REST API: Tasks ----------------


@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    data = load_data()
    status_filter = request.args.get("status")
    tasks = data["tasks"]
    if status_filter and status_filter != "all":
        tasks = [t for t in tasks if t["status"] == status_filter]
    return jsonify({"count": len(tasks), "tasks": tasks}), 200


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def get_single_task(task_id):
    data = load_data()
    task = next((t for t in data["tasks"] if t["id"] == task_id), None)
    if not task:
        return jsonify({"error": "Task not found"}), 404
    return jsonify(task), 200


@app.route("/api/tasks", methods=["POST"])
def create_task():
    payload = request.get_json(silent=True) or {}
    title = (payload.get("title") or "").strip()
    if not title:
        return jsonify({"error": "Task 'title' is required"}), 400

    data = load_data()
    new_task = {
        "id": next_id(data["tasks"]),
        "title": title,
        "assigned_node": payload.get("assigned_node") or "worker-node-01",
        "priority": payload.get("priority") or "medium",
        "status": payload.get("status") or "queued",
        "progress": int(payload.get("progress", 0)),
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    data["tasks"].append(new_task)
    save_data(data)
    return jsonify({"message": "Task created", "task": new_task}), 201


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    payload = request.get_json(silent=True) or {}
    data = load_data()
    task = next((t for t in data["tasks"] if t["id"] == task_id), None)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    for field in ["title", "assigned_node", "priority", "status"]:
        if field in payload and payload[field] is not None:
            task[field] = payload[field]

    if "progress" in payload and payload["progress"] is not None:
        task["progress"] = max(0, min(100, int(payload["progress"])))

    if task["status"] == "completed":
        task["progress"] = 100

    save_data(data)
    return jsonify({"message": "Task updated", "task": task}), 200


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    data = load_data()
    task = next((t for t in data["tasks"] if t["id"] == task_id), None)
    if not task:
        return jsonify({"error": "Task not found"}), 404

    data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
    save_data(data)
    return jsonify({"message": "Task deleted", "deleted_id": task_id}), 200


# ---------------- REST API: Worker Nodes ----------------


@app.route("/api/nodes", methods=["GET"])
def get_nodes():
    data = load_data()
    return jsonify({"count": len(data["nodes"]), "nodes": data["nodes"]}), 200


@app.route("/api/nodes", methods=["POST"])
def create_node():
    payload = request.get_json(silent=True) or {}
    name = (payload.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Node 'name' is required"}), 400

    data = load_data()
    new_node = {
        "id": next_id(data["nodes"]),
        "name": name,
        "host": payload.get("host") or "127.0.0.1",
        "port": int(payload.get("port", 5000)),
        "status": payload.get("status") or "online",
        "cpu_load": max(0, min(100, int(payload.get("cpu_load", 15)))),
        "active_tasks": int(payload.get("active_tasks", 0)),
    }
    data["nodes"].append(new_node)
    save_data(data)
    return jsonify({"message": "Node registered", "node": new_node}), 201


@app.route("/api/nodes/<int:node_id>", methods=["PUT"])
def update_node(node_id):
    payload = request.get_json(silent=True) or {}
    data = load_data()
    node = next((n for n in data["nodes"] if n["id"] == node_id), None)
    if not node:
        return jsonify({"error": "Node not found"}), 404

    for field in ["name", "host", "status"]:
        if field in payload and payload[field] is not None:
            node[field] = payload[field]

    if "port" in payload and payload["port"] is not None:
        node["port"] = int(payload["port"])

    if "cpu_load" in payload and payload["cpu_load"] is not None:
        node["cpu_load"] = max(0, min(100, int(payload["cpu_load"])))

    if "active_tasks" in payload and payload["active_tasks"] is not None:
        node["active_tasks"] = max(0, int(payload["active_tasks"]))

    save_data(data)
    return jsonify({"message": "Node updated", "node": node}), 200


@app.route("/api/nodes/<int:node_id>", methods=["DELETE"])
def delete_node(node_id):
    data = load_data()
    node = next((n for n in data["nodes"] if n["id"] == node_id), None)
    if not node:
        return jsonify({"error": "Node not found"}), 404

    data["nodes"] = [n for n in data["nodes"] if n["id"] != node_id]
    save_data(data)
    return jsonify({"message": "Node removed", "deleted_id": node_id}), 200


@app.route("/api/socket-check", methods=["POST"])
def socket_check():
    payload = request.get_json(silent=True) or {}
    host = payload.get("host", "127.0.0.1")
    port = int(payload.get("port", 5000))
    reachable = check_socket_reachability(host, port)
    return jsonify({"host": host, "port": port, "reachable": reachable}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)