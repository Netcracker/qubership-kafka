"""The part of deploy.py that is the same for every product: values, inventory and the Ansible run.

common/ is copied from product to product. It is a starting point, not a contract: change what does not fit.
"""

import argparse
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

HOME = Path(__file__).resolve().parent.parent
DRIFT = 2


class Refused(Exception):
    pass


def main(description, build_inventory):
    """`build_inventory(values)` returns the Ansible inventory of the product."""
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["plan", "apply", "verify"])
    parser.add_argument("--values", type=Path, default=Path("values.yaml"))
    parser.add_argument("--replace-node", metavar="NAME", default="",
                        help="rebuild a node whose data disk is lost and replaced with an empty one")
    args, ansible_options = parser.parse_known_args()
    try:
        check_tools()
        return run(args, ansible_options, build_inventory)
    except Refused as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


def check_tools():
    try:
        import jsonschema, yaml     # noqa: F401
    except ImportError:
        raise Refused(f"Python packages are missing. Run: python3 -m pip install -r {HOME}/requirements.txt") from None
    missing = [t for t in ("ansible-playbook", "ssh") if not shutil.which(t)]
    if missing:
        raise Refused(f"{', '.join(missing)} not found. Run: python3 -m pip install -r {HOME}/requirements.txt, "
                      "and install the OpenSSH client")


def run(args, ansible_options, build_inventory):
    values = load(args.values)
    inventory = build_inventory(values)
    if args.replace_node and args.replace_node not in inventory["all"]["hosts"]:
        raise Refused(f"--replace-node: unknown node {args.replace_node}")
    # Holds passwords and a copy of the key, readable only by this user and deleted at the end.
    with tempfile.TemporaryDirectory(prefix="vm-deploy-") as temporary:
        directory = Path(temporary)
        inventory["all"]["vars"].update(connection(values["ssh"], directory, args.values.parent))
        inventory["all"]["vars"].update(home=str(HOME), mode=args.command, replace_node=args.replace_node,
                                       new_id=base64.urlsafe_b64encode(uuid.uuid4().bytes).decode().rstrip("="))
        file = directory / "inventory.json"
        file.touch(0o600)
        file.write_text(json.dumps(inventory), encoding="utf-8")
        environment = {**os.environ, "ANSIBLE_CONFIG": str(HOME / "playbooks/ansible.cfg"), "PYTHONWARNINGS": "ignore",
                       "ANSIBLE_SSH_CONTROL_PATH_DIR": str(directory / "cp")}
        code = subprocess.run(["ansible-playbook", "-i", str(file), *ansible_options, str(HOME / f"playbooks/{args.command}.yml")],
                              env=environment, cwd=HOME).returncode
    if code and args.command == "apply":
        print("\nThe run stopped here. Nodes it did not reach are untouched. Fix the cause and run apply again, "
              "it continues from this point.", file=sys.stderr)
    return DRIFT if code and args.command == "verify" else code


def load(path):
    values = merge(read(HOME / "config/defaults.yaml"), resolve(read(path)))
    validate(values)
    return values


def read(path):
    import yaml
    try:
        return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except FileNotFoundError:
        raise Refused(f"{path} not found. Start from values.example.yaml") from None
    except yaml.YAMLError as error:
        # The message of the parser quotes the line, which may hold a password.
        mark = getattr(error, "problem_mark", None)
        raise Refused(f"Invalid YAML in {path}" + (f", line {mark.line + 1}" if mark else "")) from None


def resolve(value, path=""):
    """Replace ${NAME} with an environment variable, so that values.yaml needs no passwords."""
    if isinstance(value, dict):
        return {k: resolve(v, f"{path}.{k}".strip(".")) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, f"{path}[{n}]") for n, v in enumerate(value)]
    if not isinstance(value, str):
        return value

    def variable(match):
        if match[1] not in os.environ:
            raise Refused(f"{path}: the variable {match[1]} is not set")
        return os.environ[match[1]]
    return re.sub(r"\$\{([A-Za-z_]\w*)\}", variable, value)


def merge(base, override):
    """Like Helm: maps are merged, lists and scalars are replaced."""
    if not (isinstance(base, dict) and isinstance(override, dict)):
        return override
    return {**base, **{k: merge(base[k], v) if k in base else v for k, v in override.items()}}


def validate(values):
    import jsonschema
    schema = json.loads((HOME / "config/values.schema.json").read_text(encoding="utf-8"))
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(values), key=lambda e: list(map(str, e.absolute_path)))
    if errors:
        raise Refused("Invalid values:\n" + "\n".join(
            f"  {'.'.join(map(str, e.absolute_path)) or '(root)'}: {explain(e)}" for e in errors))


def explain(error):
    """Never the message of the library: it contains the rejected value, which may be a password."""
    if error.validator == "required":
        return "missing " + ", ".join(k for k in error.validator_value if k not in error.instance)
    if error.validator == "additionalProperties":
        return "unknown " + ", ".join(k for k in error.instance if k not in error.schema.get("properties", {}))
    return error.schema.get("description") or f"must satisfy {error.validator}: {json.dumps(error.validator_value)[:120]}"


def limits(name, settings):
    """Kubernetes quantities to what Compose understands."""
    wanted, result = settings["resources"]["limits"], {}
    units = {"Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "k": 10**3, "M": 10**6, "G": 10**9, "": 1}
    if "memory" in wanted:
        match = re.fullmatch(r"(\d+)(Ki|Mi|Gi|k|M|G|)", str(wanted["memory"]))
        if not match:
            raise Refused(f"{name}.resources.limits.memory is not a quantity like 2Gi")
        result["mem_limit"] = int(match[1]) * units[match[2]]
    if "cpu" in wanted:
        match = re.fullmatch(r"(\d+(?:\.\d+)?)(m?)", str(wanted["cpu"]))
        if not match:
            raise Refused(f"{name}.resources.limits.cpu is not a quantity like 1.5 or 500m")
        result["cpus"] = float(match[1]) / (1000 if match[2] else 1)
    return result


def placement(name, wanted, addresses):
    """Check the nodes of a component."""
    unknown = sorted(set(wanted) - set(addresses))
    if unknown:
        raise Refused(f"{name}: unknown node {', '.join(unknown)}")
    if len(set(wanted)) != len(wanted):
        raise Refused(f"{name}: a node is listed twice")
    return wanted


def node_addresses(values):
    addresses = {n["name"]: n["host"] for n in values["nodes"]}
    if len(addresses) != len(values["nodes"]) or len(set(addresses.values())) != len(addresses):
        raise Refused("nodes: names and hosts must be unique")
    return addresses


def data_dirs(name, storage, nodes):
    if set(storage["nodes"]) - set(nodes):
        raise Refused(f"{name}.storage.nodes contains nodes that do not run {name}")
    result = {node: storage["nodes"].get(node) or storage["path"] for node in nodes}
    for node, path in result.items():
        if not re.fullmatch(r"(/[\w.-]+){2,}", path) or ".." in path:
            raise Refused(f"{name}.storage: set a dedicated absolute directory for {node}")
    return result


def component(name, fixed, values, used, environment=None):
    """What the shared tasks need to know about one Compose service."""
    image = values["images"].get(name, "")
    if used and not image:
        raise Refused(f"images.{name} is missing")
    settings = values["parameters"][name]
    own = {k.strip(): v.strip() for k, v in (e.split("=", 1) for e in settings["environmentVariables"])}
    return {**fixed, "image": image, "limits": limits(name, settings), "environment": {**(environment or {}), **own}}


def connection(ssh, directory, base):
    result = {"ansible_user": ssh["user"], "ansible_port": ssh["port"], "ansible_python_interpreter": "/usr/bin/python3"}
    options = "-o ServerAliveInterval=30 "
    if ssh.get("keyFile"):
        source = base / os.path.expanduser(ssh["keyFile"])
        if not source.is_file():
            raise Refused(f"ssh.keyFile: {source} not found")
        key = directory / "key"
        key.touch(0o600)
        # Windows line ends and a missing last newline make ssh refuse a key.
        key.write_bytes(source.read_bytes().replace(b"\r", b"").rstrip(b"\n") + b"\n")
        result["ansible_ssh_private_key_file"] = str(key)
    if ssh.get("knownHostsFile"):
        known = (base / os.path.expanduser(ssh["knownHostsFile"])).resolve()
        if not known.is_file():
            raise Refused(f"ssh.knownHostsFile: {known} not found")
        options += f"-o StrictHostKeyChecking=yes -o UserKnownHostsFile={known}"
    else:
        options += "-o StrictHostKeyChecking=accept-new"
    return {**result, "ansible_ssh_common_args": options}
