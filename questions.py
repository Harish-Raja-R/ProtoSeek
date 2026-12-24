"""Reconstruct a citation-retrieval task from accepted answers."""

import html, json, re, time, subprocess
from pathlib import Path
from urllib.parse import urlencode


def get(endpoint, **params):
    url = (
        "https://api.stackexchange.com/2.3/"
        + endpoint
        + "?"
        + urlencode(
            dict(site="networkengineering", pagesize=100, filter="withbody", **params)
        )
    )
    obj = json.loads(
        subprocess.check_output(["curl", "-fsSL", "--compressed", "--retry", "3", url])
    )
    time.sleep(obj.get("backoff", 1))
    return obj["items"]


def collect():
    ids = Path("question_ids.json")
    pinned = json.loads(ids.read_text()) if ids.exists() else None
    valid = {json.loads(x)["id"] for x in open("data/catalog/docs.jsonl")}
    rows = {}
    for page in range(1, 16):
        if pinned:
            batch = list(pinned)[100 * (page - 1) : 100 * page]
            if not batch:
                break
            qs = get("questions/" + ";".join(batch))
        else:
            qs = get(
                "search/advanced", accepted=True, sort="votes", order="desc", page=page
            )
        questions = {
            str(q["question_id"]): q for q in qs if q.get("accepted_answer_id")
        }
        aids = [
            str(pinned[i] if pinned else q["accepted_answer_id"])
            for i, q in questions.items()
        ]
        if not aids:
            break
        for a in get("answers/" + ";".join(aids)):
            i = str(a["question_id"])
            q = questions[i]
            title = html.unescape(q["title"])
            if re.search(r"rfc[ -]*\d+", title, re.I):
                continue
            refs = sorted(
                {
                    "RFC" + str(int(n))
                    for n in re.findall(
                        r"\brfc[ -]*(\d{1,5})\b", html.unescape(a["body"]), re.I
                    )
                }
                & valid
            )
            if not refs:
                continue
            rows[i] = dict(
                qid="se-" + i,
                text=title,
                current=refs,
                answer=a["answer_id"],
                source=q["link"],
                author=q.get("owner", {}).get("display_name"),
                license=q.get("content_license"),
            )
        print(page, len(rows), flush=True)
        if not pinned and len(rows) >= 100:
            break
    if not pinned:
        ids.write_text(
            json.dumps({k: v["answer"] for k, v in list(rows.items())[:100]}, indent=2)
        )
    with open("data/community.jsonl", "w") as out:
        for key in json.loads(ids.read_text()):
            out.write(json.dumps(rows[key]) + "\n")


if __name__ == "__main__":
    collect()
