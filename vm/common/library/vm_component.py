#!/usr/bin/python
"""Compare one Compose service on this VM with the wanted release. Changes nothing.

Returns action: none, start (missing or broken), replace (works, but differs) or remove.
"""

import json
import os
from pathlib import Path
import socket

from ansible.module_utils.basic import AnsibleModule

GUARD = ".vm-installer"     # mounted into the container, so that it cannot start without its disk


def container(module, project, service):
    def docker(*command):
        return module.run_command(["docker", *command], check_rc=True)[1]
    ids = docker("ps", "-aq", "--filter", f"label=com.docker.compose.project={project}",
                 "--filter", f"label=com.docker.compose.service={service}").split()
    if not ids:
        return None
    info = json.loads(docker("inspect", ids[0]))[0]
    state = info["State"]
    health = (state.get("Health") or {}).get("Status", "healthy")
    if len(ids) > 1:
        health = "duplicate"
    elif state["Restarting"] or not state["Running"]:
        health = "stopped"
    return {"health": health, "image": info["Image"], "tag": info["Config"]["Image"],
            "release": (info["Config"].get("Labels") or {}).get("qubership.release")}


def busy(port):
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("0.0.0.0", port))
        except OSError:
            return True
    return False


def writable(path, uid):
    child = os.fork()
    if child == 0:
        try:
            os.setgroups([])
            os.setgid(uid)
            os.setuid(uid)
            os._exit(0 if os.access(path, os.W_OK | os.X_OK) else 1)
        except OSError:
            os._exit(1)
    return os.waitpid(child, 0)[1] == 0


def check_disk(p, installed):
    """Return why this directory must not be used, or None."""
    path = Path(p["data_dir"])
    if not path.is_dir() or path.is_symlink():
        return f"{path} is missing. Mount the disk and create the directory first"
    if not writable(str(path), p["uid"]):
        return f"{path} is not writable for UID {p['uid']}"
    guard = path / GUARD
    if guard.is_file() and guard.read_text().startswith("retired"):
        return f"{path} holds old data of a removed node. Empty the directory to add this node again"
    if any(f.name not in (GUARD, "lost+found") for f in path.iterdir()):
        return None
    if installed and p["cluster_has_data"] and not p["replace_node"]:
        return (f"{path} is empty, although this node was already installed. Mount the right disk. "
                "If the disk is lost, run apply with --replace-node NAME")
    stats = os.statvfs(str(path))
    free = stats.f_bavail * stats.f_frsize // 2**20
    if free < p["min_free_mb"]:
        return f"{path} has {free} MiB free, {p['min_free_mb']} are required"
    return None


def main():
    module = AnsibleModule(argument_spec={
        "project": {"required": True}, "service": {"required": True}, "base": {"required": True},
        "release": {"default": ""}, "image": {"default": ""}, "uid": {"type": "int", "default": 0},
        "ports": {"type": "list", "elements": "int", "default": []}, "data_dir": {"default": ""},
        "min_free_mb": {"type": "int", "default": 0}, "cluster_has_data": {"type": "bool", "default": False},
        "replace_node": {"type": "bool", "default": False}}, supports_check_mode=True)
    p = module.params
    found = container(module, p["project"], p["service"])
    health = found["health"] if found else "missing"
    result = {"health": health, "action": "none", "reason": ""}
    if not p["release"]:
        if found:
            result.update(action="remove", reason="is not placed on this node")
        module.exit_json(**result)
    if p["data_dir"]:
        problem = check_disk(p, bool(found) or (Path(p["base"]) / "current").exists())
        if problem:
            module.fail_json(msg=f"{p['service']}: {problem}")
    if not found:
        taken = [port for port in p["ports"] if busy(port)]
        if taken:
            module.fail_json(msg=f"{p['service']}: ports {taken} are used by another program")
        module.exit_json(**{**result, "action": "start", "reason": "is not installed"})
    code, pulled, _ = module.run_command(["docker", "image", "inspect", "--format", "{{.Id}}", p["image"]])
    reason = ""
    if found["tag"] != p["image"]:
        reason = f"image {found['tag']} -> {p['image']}"
    elif found["release"] is None:
        reason = "was installed by another tool, will be taken over"
    elif found["release"] != p["release"]:
        reason = "the configuration changes"
    elif code == 0 and pulled.strip() != found["image"]:
        reason = f"new content of {p['image']}"
    if health in ("stopped", "unhealthy", "duplicate"):
        result.update(action="start", reason=f"is {health}" + (f"; {reason}" if reason else ""))
    elif reason:
        result.update(action="replace", reason=reason)
    module.exit_json(**result)


if __name__ == "__main__":
    main()
