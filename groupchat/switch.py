#!/usr/bin/env python3
"""Turns group chats on or off for the T3 server on this machine: switch.py on | off | status

It changes two entries of T3's settings.json, which T3 picks up by itself, and adds or removes the
t3-teams skill. It never restarts T3. `off` puts back what was there before the first `on`, and
keeps every other setting as it is then.
"""
import filecmp
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("T3CODE_HOME") or os.path.expanduser("~/.t3")
SETTINGS = os.path.join(HOME, "userdata", "settings.json")
SKILL = os.path.join(os.environ.get("SKILLS_DIR") or os.path.expanduser("~/.agents/skills"), "t3-teams")
KEEP = os.environ.get("SWITCH_KEEP") or HERE
BEFORE = os.path.join(KEEP, "before.json")
PROVIDER = {
    "driver": "acpRegistry",
    "displayName": "Group chat",
    "enabled": True,
    "config": {"source": "local", "commandPath": os.path.join(HERE, "groupchat"), "commandArgs": []},
}


def read():
    with open(SETTINGS) as file:
        return json.load(file)


def write(settings):
    # In one step, so T3 never reads half a file.
    handle, path = tempfile.mkstemp(dir=os.path.dirname(SETTINGS), prefix=".settings-")
    with os.fdopen(handle, "w") as file:
        file.write(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")
    os.chmod(path, os.stat(SETTINGS).st_mode & 0o777)
    os.replace(path, SETTINGS)


def ours(settings):
    return settings.get("providerInstances", {}).get("groupchat")


def status():
    settings = read()
    try:
        with open(os.path.join(HOME, "userdata", "server-runtime.json")) as file:
            pid = json.load(file)["pid"]
        os.kill(pid, 0)
    except (OSError, KeyError, ValueError):
        pid = "not running"
    print(
        f"group chat {'on' if ours(settings) else 'off'}, thread groups"
        f" {'on' if settings.get('threadGroupsEnabled') else 'off'},"
        f" skill {'there' if os.path.exists(SKILL) else 'not there'}, T3 process {pid}"
    )


def on():
    settings = read()
    if not os.path.exists(BEFORE):
        shutil.copy2(SETTINGS, os.path.join(KEEP, "settings-before.json"))
        with open(BEFORE, "w") as file:
            key = "threadGroupsEnabled"
            json.dump({key: settings[key]} if key in settings else {}, file)
    settings["threadGroupsEnabled"] = True
    settings.setdefault("providerInstances", {})["groupchat"] = PROVIDER
    os.makedirs(SKILL, exist_ok=True)
    shutil.copyfile(os.path.join(HERE, "SKILL.md"), os.path.join(SKILL, "SKILL.md"))
    write(settings)


def off():
    settings = read()
    if os.path.exists(BEFORE):
        with open(BEFORE) as file:
            before = json.load(file)
        settings.pop("threadGroupsEnabled", None)
        settings.update(before)
        settings.get("providerInstances", {}).pop("groupchat", None)
        write(settings)
        os.remove(BEFORE)
    mine = os.path.join(SKILL, "SKILL.md")
    if os.path.exists(mine) and filecmp.cmp(mine, os.path.join(HERE, "SKILL.md"), shallow=False):
        os.remove(mine)
        os.rmdir(SKILL)


if __name__ == "__main__":
    action = {"on": on, "off": off, "status": lambda: None}.get(" ".join(sys.argv[1:]))
    if action is None:
        sys.exit(__doc__)
    action()
    if action in (on, off):
        # T3 may save its own settings at the same moment, so look again.
        time.sleep(3)
        if bool(ours(read())) != (action is on):
            sys.exit("T3 wrote its settings at the same moment. Nothing broke: run this again.")
    status()
