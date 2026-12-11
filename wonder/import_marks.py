"""Import marks copied from the mobile page ('I### | love | optional note' per line) into HQ decisions for the ideation benchmark. Free, local."""
import sys
from . import hq

def run(text, eid="ideation-bench"):
    n = 0
    for line in text.splitlines():
        parts = [p.strip() for p in line.split("|", 2)]
        if len(parts) >= 2 and parts[0].startswith("I") and parts[1] in ("love", "like", "potential", "reject"):
            hq.decide(eid, f"idea:{parts[0]}", parts[1], parts[2] if len(parts) > 2 else ""); n += 1
    return n

if __name__ == "__main__":
    print(run(sys.stdin.read()))
