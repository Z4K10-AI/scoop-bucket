"""Writes bucket/askclean.json for the newest askclean release.

Run by .github/workflows/update.yml every day and after each release; it
only reads the public release (checksums.txt) and changes nothing else.
"""
import json, os, re, sys, urllib.request

REPO = "Z4K10-AI/askclean"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "askclean-bucket-updater"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode()


release = json.loads(get(f"https://api.github.com/repos/{REPO}/releases/latest"))
tag = release["tag_name"]
if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
    sys.exit(f"unexpected tag {tag!r}")
version = tag[1:]
base = f"https://github.com/{REPO}/releases/download/{tag}"
sums = dict(reversed(line.split()) for line in get(f"{base}/checksums.txt").splitlines())


def arch(goarch):
    name = f"askclean_{version}_windows_{goarch}.zip"
    if not re.fullmatch(r"[0-9a-f]{64}", sums.get(name, "")):
        sys.exit(f"no checksum for {name}")
    return {"url": f"{base}/{name}", "hash": sums[name]}


auto = f"https://github.com/{REPO}/releases/download/v$version/askclean_$version_windows_"
manifest = {
    "version": version,
    "description": "Frees disk space safely: never deletes anything without asking you first.",
    "homepage": f"https://github.com/{REPO}",
    "license": "MIT",
    "architecture": {"64bit": arch("amd64"), "arm64": arch("arm64")},
    "bin": "askclean.exe",
    "checkver": "github",
    "autoupdate": {
        "architecture": {"64bit": {"url": auto + "amd64.zip"}, "arm64": {"url": auto + "arm64.zip"}},
        "hash": {"url": "$baseurl/checksums.txt"},
    },
}
text = json.dumps(manifest, indent=4) + "\n"
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bucket", "askclean.json")
os.makedirs(os.path.dirname(path), exist_ok=True)
old = open(path).read() if os.path.exists(path) else ""
if old != text:
    open(path, "w").write(text)
    print(f"updated to {version}")
else:
    print(f"already {version}")
