"""Local pointers for host-managed MCP tools. No transport or credentials here."""
import argparse
import json
import os
from pathlib import Path
import re
import runpy
import sqlite3
from urllib.parse import urlsplit, parse_qs

team = runpy.run_path(str(Path(__file__).with_name("team.py")))
memory = team["memory"]
ISSUE = r"[A-Z][A-Z0-9_]{0,63}-[1-9][0-9]{0,15}"
SLACK = r"([a-z0-9][a-z0-9-]{0,62}\.slack\.com)"
CHANNEL = r"[CG][A-Z0-9]{7,31}"
STAMP = r"[0-9]{10}\.[0-9]{6}"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def thread(link):
    require(len(link)<=2048 and link.isascii() and link.isprintable(), "Check Slack link")
    parsed = urlsplit(link)
    match = re.fullmatch(r"/archives/("+CHANNEL+r")/p([0-9]{10})([0-9]{6})/?",parsed.path)
    require(parsed.scheme=="https" and re.fullmatch(SLACK,parsed.netloc) and match,
            "Use a Slack channel thread permalink")
    query = parse_qs(parsed.query,keep_blank_values=True,max_num_fields=24)
    parent = query.get("thread_ts",[match[2]+"."+match[3]])
    require(len(parent)==1 and re.fullmatch(STAMP,parent[0]) and
            query.get("cid",[match[1]])==[match[1]],"Check Slack parent and channel")
    return dict(workspace=parsed.netloc,channel=match[1],thread_ts=parent[0])


def clean(data):
    result = {}
    if "jira" in data:
        require(re.fullmatch(ISSUE,data["jira"]),"Check Jira issue key")
        result["jira"]=data["jira"]
    if "slack" in data:
        item=data["slack"]
        require(re.fullmatch(SLACK,item["workspace"]) and re.fullmatch(CHANNEL,item["channel"])
                and re.fullmatch(STAMP,item["thread_ts"]),"Invalid saved Slack reference")
        result["slack"]={k:item[k] for k in ("workspace","channel","thread_ts")}
    return result


def resolve(args):
    db=args.home/"desk.sqlite"
    state=team["load"](db,args.user)
    ctx=state["context"]
    require(ctx.get("management") in (None,"current"),"Review your managed team assignment")
    require(args.assistant in ctx.get("assistants",[args.assistant]),"Assistant outside approved list")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",args.feature),"Check feature ID")
    key="conduit:"+(state["digest"] or "personal")
    scope=(db,args.feature,args.user,key)
    result=dict(transport="host MCP",gateway="Conduit",feature=args.feature,executed=False)
    if args.action=="unlink":
        if memory["lookup"](*scope) is not None:
            with sqlite3.connect(db) as conn:
                conn.execute("DELETE FROM personal WHERE feature=? AND actor=? AND name=?",scope[1:])
        return dict(result,linked={})
    saved=clean(memory["lookup"](*scope) or {})
    if args.action=="link":
        changes={}
        if args.jira:
            changes["jira"]=args.jira
        if args.slack:
            changes["slack"]=thread(args.slack)
        require(changes,"Specify --jira or --slack")
        changes=clean(changes)
        require(args.replace or all(k not in saved or saved[k]==v for k,v in changes.items()),
                "Review existing targets with show before using --replace")
        saved.update(changes)
        args.home.mkdir(mode=0o700,parents=True,exist_ok=True)
        memory["remember"](*scope,saved)
    if args.action in ("link","show"):
        return dict(result,linked=saved)
    if args.action=="issue":
        require("jira" in saved,"Link a Jira issue first")
        return dict(result,operation="read_issue",issue=saved["jira"])
    require("slack" in saved,"Link a Slack thread first")
    reply=args.action=="reply"
    return dict(result,operation="reply_in_thread" if reply else "read_thread",
                target=saved["slack"],requires_explicit_send=reply)


def main(argv):
    parser=argparse.ArgumentParser(prog="piper mcp",description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    for name in ("link","show","issue","thread","reply","unlink"):
        cmd=sub.add_parser(name)
        cmd.add_argument("--feature",required=True)
        cmd.add_argument("--assistant",required=True,choices=["claude","codex","cursor"])
        cmd.add_argument("--home",type=Path,default=Path.home()/".pied-piper")
        cmd.add_argument("--user",default=os.getenv("USER","Developer"))
        if name=="link":
            cmd.add_argument("--jira")
            cmd.add_argument("--slack")
            cmd.add_argument("--replace",action="store_true")
    try:
        print(json.dumps(resolve(parser.parse_args(argv)),indent=2))
    except (OSError,sqlite3.Error,ValueError,TypeError,KeyError) as exc:
        parser.error(str(exc))
