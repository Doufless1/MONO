"""Find Blender 5.1 and run a script inside it. Plain Python: no bpy needed.

    python cad/blender/v3_launch.py --probe     # exit 0 if Blender is found
"""
import os
import shutil
import subprocess
import sys

DEFAULT = "C:/Program Files/Blender Foundation/Blender 5.1/blender.exe"


def find_blender():
    """$BLENDER, then the default Windows install, then `blender` on PATH."""
    for cand in (os.environ.get("BLENDER"), DEFAULT, "blender"):
        if not cand:
            continue
        path = cand if os.path.isfile(cand) else shutil.which(cand)
        if path:
            return path
    return None


def relaunch(script, argv):
    """Run `script` inside background Blender with `argv` after --, and exit with Blender's code."""
    blender = find_blender()
    if not blender:
        print("Blender 5.1 not found: set BLENDER")
        sys.exit(2)
    sys.stdout.flush()
    cmd = [blender, "-b", "--quiet", "--factory-startup", "--python-exit-code", "1", "-P", script, "--", *argv]
    sys.exit(subprocess.call(cmd))


if __name__ == "__main__":
    if "--probe" in sys.argv:
        found = find_blender()
        print(found or "Blender 5.1 not found: set BLENDER")
        sys.exit(0 if found else 2)
