#!/usr/bin/env python3
"""Materialize a filtered MGU Store source tree from pinned public revisions.
Does not execute upstream build scripts. MGU Store builds them with its local SDK.
"""
import argparse, json, os, re, shutil, subprocess, tempfile
from pathlib import Path, PurePosixPath

BASE = {"mgu-deploy","mgu-render","mgu-python","mgu-updater","mgu-uplink"}
LICENSES = {"MIT","GPL-3.0","GPL-3.0-only","GPL-3.0-or-later"}
def valid_path(s):
    p=PurePosixPath(s)
    if p.is_absolute() or ".." in p.parts or not p.parts or "\\" in s:
        raise ValueError(f"Unsafe path {s}")
    return p
def run(*args, cwd=None):
    return subprocess.check_output(args,cwd=cwd,stderr=subprocess.STDOUT).decode("utf-8","replace")
def prefix(p,root):
    return str(PurePosixPath(root)/valid_path(p))
def copy_item(srcroot, outroot, rel):
    rel=valid_path(rel); source=srcroot.joinpath(*rel.parts)
    if "oap-sdk" in rel.parts: return
    if not source.exists(): raise FileNotFoundError(str(rel))
    files = [source] if source.is_file() else sorted(source.rglob("*"))
    for f in files:
        if f.is_symlink(): raise ValueError(f"Symlink refused: {f.relative_to(srcroot)}")
        if not f.is_file(): continue
        r=f.relative_to(srcroot); parts=r.parts
        if any(x in (".git","node_modules","oap-sdk","__pycache__") for x in parts): continue
        # Diagnostic text databases are separate from the software license; never mirror unverified data.
        if r.name in ("dtc_db.pack","diagnostic_i18n.pack") or r.name.startswith("diagnostic-full"): continue
        if f.suffix.lower() in (".tgz",".mgu",".zip",".gz",".exe",".dll",".mp3",".flac",".wav",".mp4",".mkv",".wad",".rom",".iso"): continue
        if f.stat().st_size>45*1024*1024: raise ValueError(f"Large file requires review: {r}")
        dst=outroot/r; dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--plan",default="source-build-plan.json")
    parser.add_argument("--catalog",default="catalog.json")
    parser.add_argument("--output",default="source-output")
    parser.add_argument("--validate-plan",action="store_true")
    args=parser.parse_args()
    plan=json.loads(Path(args.plan).read_text(encoding="utf-8"))["entries"]
    catalog=json.loads(Path(args.catalog).read_text(encoding="utf-8"))
    ready={x["id"] for x in catalog["components"]}|BASE
    valid=[]; report=[]
    for item in plan:
        reason=item.get("reason")
        missing=sorted(set(item.get("requires",{}))-ready)
        if missing: reason=reason or "unresolved dependencies: "+", ".join(missing)
        if reason: report.append({"id":item["id"],"status":"held","reason":reason}); continue
        if item["license"] not in LICENSES or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",item["source"]) or not re.fullmatch(r"[a-f0-9]{40}",item["ref"]): raise ValueError(item["id"])
        for p in (item["path"],item["manifest"],*item["build"]["shared"]): valid_path(p)
        valid.append(item)
    print(f"Source-build candidates: {len(valid)}; held: {len(report)}")
    if args.validate_plan:return
    output=Path(args.output).resolve()
    if output.exists(): raise ValueError("Output must be new")
    output.mkdir()
    components=[]; provenance=[]; clones={}
    with tempfile.TemporaryDirectory() as work:
        for i,item in enumerate(valid):
            ident=item["id"]; repo=item["source"]; ref=item["ref"]
            key=(repo,ref); root=f"upstream/{repo.replace('/','--')}-{ref[:12]}"
            try:
                if key not in clones:
                    checkout=Path(work)/str(len(clones));checkout.mkdir()
                    run("git","init","-q",cwd=checkout)
                    run("git","-c","credential.helper=","fetch","--depth=1",f"https://github.com/{repo}.git",ref,cwd=checkout)
                    run("git","-c","core.hooksPath=/dev/null","checkout","--detach","-q","FETCH_HEAD",cwd=checkout)
                    if run("git","rev-parse","HEAD",cwd=checkout).strip()!=ref:raise ValueError("Revision mismatch")
                    clones[key]=checkout
                checkout=clones[key]
                target=output/root
                manifest_path=checkout/item["path"]/item["manifest"]
                if not manifest_path.is_file():raise ValueError("App manifest missing")
                manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
                if manifest.get("id",ident)!=ident or manifest.get("version")!=item["version"]:raise ValueError("ID or version mismatch")
                build=dict(item["build"])
                paths=[item["path"],*build["shared"]]
                script_key="python" if "python" in build else "node" if "node" in build else None
                if not script_key:raise ValueError("Unsupported builder")
                paths.append(build[script_key])
                for name in ("LICENSE","LICENSE.md","NOTICE","NOTICE.md","THIRD_PARTY_NOTICES.md"):
                    if (checkout/name).is_file():paths.append(name)
                for rel in paths:copy_item(checkout,target,rel)
                if not (target/item["path"]/item["manifest"]).is_file():raise ValueError("No packaged manifest")
                build[script_key]=prefix(build[script_key],root)
                build["shared"]=[prefix(p,root) for p in build["shared"]]
                if "sdk" in build:build["sdk"]=prefix(build["sdk"],root)
                if "output" in build and not build["output"].startswith("{dir}"):build["output"]=prefix(build["output"],root)
                entry={"id":ident,"kind":"app","path":prefix(item["path"],root),"manifest":item["manifest"],"title":item["title"],"build":build,"requires":item.get("requires",{}),"uninstallable":True}
                if item.get("mguHmi"):entry["mguHmi"]=item["mguHmi"]
                if item.get("icon") and (target/item["path"]/item["icon"]).is_file():entry["icon"]=item["icon"]
                components.append(entry)
                provenance.append({"id":ident,"source":f"https://github.com/{repo}/tree/{ref}","license":item["license"],"version":item["version"]})
                report.append({"id":ident,"status":"source_tree_prepared","version":item["version"]})
            except Exception as exc:
                report.append({"id":ident,"status":"held","reason":str(exc)[:400]})
    if not components:raise SystemExit("No source entries materialized")
    # Keep only paths needed by the actual manifest entries; no source is run here.
    (output/"mgu-repo.json").write_text(json.dumps({"schema":1,"components":components},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"source-build-report.json").write_text(json.dumps({"results":report,"provenance":provenance},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (output/"README.md").write_text("# M-Service source build staging\n\nGenerated from pinned upstream sources. Not hardware-tested. Requires the main HTTPS catalog and official base for dependencies. The Store builds using its local stock SDK. No bundled SDK.\n",encoding="utf-8")
    print(f"Prepared {len(components)} source-tree entries, NOT built or tested on vehicle.")
if __name__=="__main__":main()
