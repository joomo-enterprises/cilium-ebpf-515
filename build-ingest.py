#!/usr/bin/env python3
"""Build the mongosh ingest payload for the Cilium / Calico eBPF 5.15 series."""
import json
import re
import os

import markdown

SRC = "/mnt/d/k/internetworking/owlman/Cilium"
PRODUCT = "cilium"
TOPIC_ID = "6b05f6dcdb3012c767d50e72"   # cloud-virtualization
USER_ID = "20662f7bd5163d58b8a8cc15"

FIG1 = ('<figure class="article-fig" style="margin-top:1rem">'
        '<img src="https://owlman.info/assets/img/%s/%s" alt=""></figure>')
FIG2 = ('<figure class="article-fig">'
        '<img src="/assets/img/%s/v1/%s" alt="" loading="lazy"></figure>')

HERO = {
    1: "part1-hero.jpg", 2: "part2-userbase.jpg", 3: "part3-uses.jpg",
    4: "part4-alternatives.jpg", 5: "part5-engine.jpg", 6: "part6-edges.jpg",
    7: "part7-verifier.jpg", 8: "part8-versions.jpg", 9: "part9-chain.jpg",
    10: "part10-fix.jpg",
}

HOMETEXT = {
    1: "Cilium is the eBPF CNI for Kubernetes; Calico is a policy model with several dataplanes. In 2026 Calico's eBPF dataplane failed to load on Linux 5.15 — the kernel Ubuntu 22.04 LTS ships — and the documented escape was kernel 6.8 or newer. Ten parts on the kernel that is part of the CNI.",
    2: "Survey data puts Cilium at roughly 60% of Kubernetes users and Calico at about 25%. The most exposed estates are the ones that never chose a kernel: managed node images on Ubuntu 22.04, and self-managed fleets that standardised on 5.15 years ago. Uniformity is a virtue until it is a blast radius.",
    3: "Addresses, policy, service load balancing, observability, encryption and edge networking all run through one set of eBPF programs. That is the design's advantage, and the reason a single verifier rejection is not a feature outage: the program that fails is the one carrying the path.",
    4: "Cilium wins on L7 policy, Hubble flows and one-traversal service translation. Calico wins on having somewhere to go: iptables, nftables, eBPF, VPP or Windows. The trade nobody puts in the table is that Cilium's advantage and its exposure are the same design decision.",
    5: "eBPF programs are proved safe by the kernel verifier before a packet moves. The processed-instruction budget is 1,000,000; Calico's IPv6 debug path hit it. Two upstream commits in parsing6.h cut the heaviest program from over a million instructions to 810,522, then 426,491 to 139,718.",
    6: "Two of the three corpus items are not what their titles suggest. #17540 was Calico's Felix removing Cilium's XDP program; #87884 was a stale cilium-cni binary and conflist that survived an uninstall. The verifier fixes #13155 and #13204 are the real code changes, and they land in Calico 3.31.7, 3.32.2 and 3.33.0.",
    7: "The CNI is not an add-on to the network — it is the network. An eBPF CNI is kernel code validated by a version-specific verifier, so a compatibility regression has no safe failure mode. Calico issue #10911 documents the 5.15 report; the fix that closed it first shipped in 3.32.0, not the branch it was filed against.",
    8: "Four clocks decide whether a cluster has a network: the CNI release, the kernel, the distribution kernel and the managed node image. Calico's two parsing6.h fixes are absent from the 3.31.0/3.32.0 tags, backported in 3.31.7 and 3.32.2, and present in 3.33.0; applying both to 3.31.0 or 3.32.0 reproduces 3.33.0's file byte-for-byte.",
    9: "Three chains: an upgrade that verifies on the wrong kernel, an XDP program another agent removes, and an uninstall that leaves a binary and conflist behind. None is an algorithm bug; all three live below Kubernetes, which is why they take days to diagnose.",
    10: "Inventory the pair, pin the CNI to a kernel matrix, canary one node, and assert the deny path continuously. The download carries the ten parts, the two verified upstream Calico diffs, the kernel preflight, XDP diagnostics, the uninstall checklist and the rollback procedure.",
}


def build_story(part_no: int) -> dict:
    path = os.path.join(SRC, f"part-{part_no:02d}.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    meta = dict(re.findall(r'^(\w+):\s*"?(.*?)"?\s*$', fm.group(1), re.M))
    body = text[fm.end():]

    body = re.sub(r"^# .*$\n", "", body, count=1, flags=re.M)
    body = re.sub(r"!\[[^\]]*\]\(images/[^)]+\)\n?", "", body, count=1)

    html = markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists", "nl2br"])

    fig1 = FIG1 % (PRODUCT, HERO[part_no])
    fig2 = FIG2 % (PRODUCT, f"part{part_no}.jpg")
    mnext = re.search(r"<p><strong>Next:", html)
    if mnext:
        html = html[:mnext.start()] + fig2 + "\n" + html[mnext.start():]
    else:
        html = html + "\n" + fig2

    bodytext = (fig1 + "\n" + html).strip()
    hometext = " ".join(HOMETEXT[part_no].split())

    print(f"part-{part_no:02d}: slug={meta['slug']} bodychars={len(bodytext)} figs={bodytext.count('article-fig')}")

    return {
        "title": meta["title"],
        "slug": meta["slug"],
        "hometext": hometext,
        "bodytext": bodytext,
        "status": "published",
        "comments_enabled": 1,
        "counter": 0,
        "rating_sum": 0,
        "rating_count": 0,
        "language": "en",
        "category_id": 413,
        "legacy_id": None,
        "author_name": "Site Admin",
    }


stories = [build_story(n) for n in range(1, 11)]

js = """const now = new Date();
const topic = ObjectId("%s");
const user = ObjectId("%s");
const stories = %s;
let inserted = 0, updated = 0;
for (const s of stories) {
  s.topic_id = topic; s.user_id = user; delete s._id;
  s.published_at = new Date(now); s.created_at = new Date(); s.updated_at = new Date();
  const r = db.stories.updateOne({slug: s.slug}, {$set: s}, {upsert: true});
  if (r.upsertedCount) inserted++; else if (r.modifiedCount) updated++;
}
print("inserted=" + inserted + " modified=" + updated);
""" % (TOPIC_ID, USER_ID, json.dumps(stories, indent=1))

out = "/home/sardius/.hermes/cache/scratch/cilium-ingest.js"
with open(out, "w", encoding="utf-8") as fh:
    fh.write(js)
print("Wrote", out, "(", len(js), "bytes )")
