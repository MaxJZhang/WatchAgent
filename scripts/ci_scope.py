"""Select Android builds from the entire push or PR, including deleted paths."""
import os
import subprocess


def android_tasks(paths):
    modules = set()
    for path in paths:
        top = path.split("/", 1)[0]
        if top in {"mobile", "wear"}:
            modules.add(top)
        elif top not in {"docs", "tests", "scripts", ".githooks", ".claude"} and not (
            "/" not in path and path.endswith(".md")
        ):
            return ["wear", "mobile"]
    return sorted(modules)


if __name__ == "__main__":
    base = os.environ.get("BASE")
    modules = ["wear", "mobile"]
    if base and base.strip("0"):
        # PR checkout is the synthetic merge, compared with its base.
        diff = subprocess.run(
            ["git", "diff", "--name-only", "--no-renames", "-z", base, "HEAD", "--"],
            stdout=subprocess.PIPE,
        )
        if diff.returncode == 0:
            modules = android_tasks(os.fsdecode(diff.stdout).split("\0")[:-1])
    print("tasks=" + " ".join(f":{module}:assembleDebug" for module in modules))
