"""One-off (30 Dec 2026): publish the weekly-run items that were left waiting in the review queue
when approval became automatic. Manual (editor) submissions stay in the queue for an approver.

Run from the repository root, logged in to Cloudflare (npx wrangler login):
    python3 scripts/publish_stuck_queue.py            # show what would be published
    python3 scripts/publish_stuck_queue.py --apply    # write data/approved/, then mark them approved in the queue
Each item keeps its own approval week: approved_at = the time the weekly run added it to the queue.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from build import AUTO, APPROVED, load_json, save_json  # noqa: E402
from common import norm_url  # noqa: E402

CFG = ["-c", str(ROOT / "editor/api/wrangler.jsonc")]
WR = [str(ROOT / "editor/node_modules/.bin/wrangler"), "d1", "execute", "ccs-review", "--remote", *CFG]


def d1(sql: str) -> list[dict]:
    out = subprocess.run(WR + ["--json", "--command", sql], capture_output=True, text=True, cwd=ROOT / "editor")
    if out.returncode:
        raise SystemExit(out.stderr or out.stdout)
    return json.loads(out.stdout)[0]["results"]


def main() -> int:
    apply = "--apply" in sys.argv
    rows = d1("SELECT id, kind, origin, data, target_id, submitted_by_name, submitted_at FROM queue "
              "WHERE status = 'pending' AND origin = 'agent' ORDER BY submitted_at")
    public = {norm_url(x["url"]) for x in (load_json(p, None) for p in APPROVED.glob("*.json")) if x}
    done, skipped = [], []
    for r in rows:
        d = json.loads(r["data"])
        if r["kind"] == "item":
            if norm_url(d["url"]) in public:
                skipped.append((r["id"], "already on the public page"))
                done.append(r["id"])
                continue
            item = {"id": r["id"], **d, "origin": "agent", "submitted_by": r["submitted_by_name"], "submitted_at": r["submitted_at"],
                    "approved_by": AUTO, "approved_at": r["submitted_at"]}
            item.pop("link_note", None)
            print(f"  publish  {d.get('type', ''):<7} {r['submitted_at'][:10]}  {d['title'][:80]}")
            if apply:
                save_json(APPROVED / f"{r['id']}.json", item)
                public.add(norm_url(d["url"]))
            done.append(r["id"])
        else:  # related links for an item that is already public
            f = APPROVED / f"{r['target_id']}.json"
            pub = load_json(f, None) if f.exists() else None
            if pub is None:
                skipped.append((r["id"], "its item is not public"))
                continue
            print(f"  related  for {pub['title'][:80]}")
            if apply and not pub.get("related"):
                pub.update(related=d["related"], related_approved_by=AUTO, related_approved_at=r["submitted_at"])
                save_json(f, pub)
            done.append(r["id"])
    for i, why in skipped:
        print(f"  skip     {i}: {why}")
    print(f"{len(done)} queue entries {'published' if apply else 'would be published'}, {len(skipped)} skipped.")
    if apply and done:
        ids = ",".join("'" + i.replace("'", "") + "'" for i in done)
        d1(f"UPDATE queue SET status = 'approved', decided_by = 'auto', decided_by_name = '{AUTO}', "
           f"decided_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE status = 'pending' AND id IN ({ids})")
        print("Marked as approved in the review queue. Now commit and push data/approved/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
