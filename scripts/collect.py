"""Fetch only the public display fields retained in data/state.json."""
import json
import os
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

UTC = timezone.utc


def request(url, *, body=None, auth=None):
    headers = {"User-Agent": "Kri311-profile", "Content-Type": "application/json"}
    if auth:
        headers["Authorization"] = auth
    req = Request(url, json.dumps(body).encode() if body else None, headers)
    with urlopen(req, timeout=20) as response:
        return json.load(response)


def graphql(url, query, variables, auth=None):
    result = request(url, body={"query": query, "variables": variables}, auth=auth)
    if result.get("errors"):
        raise ValueError("GraphQL query failed")
    return result["data"]


def github(user):
    auth = "Bearer " + os.environ["GITHUB_TOKEN"]
    api = "https://api.github.com"
    q = """query($u:String!){user(login:$u){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    cal = graphql(api + "/graphql", q, {"u": user}, auth)["user"]["contributionsCollection"]["contributionCalendar"]
    result = {"total": cal["totalContributions"], "weeks": [
        [[d["date"], d["contributionCount"]] for d in w["contributionDays"]] for w in cal["weeks"]]}
    params = urlencode(dict(q="author:" + user, sort="committer-date", order="desc", per_page=1))
    commits = request(api + "/search/commits?" + params, auth=auth)["items"]
    if commits:
        c = commits[0]
        repo = c["repository"]["full_name"]
        query = """query($o:String!,$n:String!){repository(owner:$o,name:$n){
        defaultBranchRef{name target{... on Commit{history{totalCount}}}}}}"""
        owner, name = repo.split("/")
        branch = graphql(api + "/graphql", query, {"o": owner, "n": name}, auth)["repository"]["defaultBranchRef"]
        result.update(repo=repo, commit=c["commit"]["committer"]["date"], branch=branch["name"],
                      commits=branch["target"]["history"]["totalCount"])
    return result


def duolingo(user):
    data = request("https://www.duolingo.com/2017-06-30/users?" + urlencode({"username": user, "fields": "users{username,streak,courses}"}))
    profile = next(u for u in data["users"] if u["username"].casefold() == user.casefold())
    return {"streak": profile["streak"], "courses": [
        {"name": c["title"], "score": c.get("score", c.get("courseScore")), "xp": c.get("xp")}
        for c in profile["courses"] if c.get("learningLanguage") in ("en", "zh", "zs")]}


def leetcode(user):
    url = "https://leetcode.com/graphql/"
    query = """query($u:String!){recentAcSubmissionList(username:$u,limit:1){title titleSlug timestamp}
    recentSubmissionList(username:$u,limit:20){titleSlug}
    matchedUser(username:$u){userCalendar{streak}}}"""
    data = graphql(url, query, {"u": user})
    result = {"year_streak": data["matchedUser"]["userCalendar"]["streak"]}
    if data["recentAcSubmissionList"]:
        sub = data["recentAcSubmissionList"][0]
        q = "query($s:String!){question(titleSlug:$s){questionFrontendId difficulty}}"
        question = graphql(url, q, {"s": sub["titleSlug"]})["question"]
        result.update(problem=question["questionFrontendId"] + ". " + sub["title"],
                      difficulty=question["difficulty"], status="Accepted", submitted=sub["timestamp"])
        # LeetCode exposes the 20 most recent submissions, so a full window is only a lower bound.
        recent = [r["titleSlug"] for r in data.get("recentSubmissionList") or []]
        attempts = recent.count(sub["titleSlug"])
        if attempts:
            result["attempts"] = "20+" if attempts == 20 else attempts
    return result


def monkey_result(previous):
    key = "ApeKey " + os.environ["MONKEYTYPE_APE_KEY"]
    item = request("https://api.monkeytype.com/results/last", auth=key)["data"]
    current = {k: item[k] for k in ("wpm", "acc", "timestamp", "mode", "mode2")}
    # Monkeytype drops default values before storing a result, so plain English arrives without a language.
    current["language"] = item.get("language", "english")
    best = previous.get("best", current)
    if (current["wpm"], current["acc"]) > (best["wpm"], best["acc"]):
        best = current
    return {"latest": current, "best": best}


def refresh(cfg, state, now):
    jobs = [
        ("github", 300, os.getenv("GITHUB_TOKEN"), lambda: github(cfg["github"])),
        ("duolingo", 300, cfg["duolingo"], lambda: duolingo(cfg["duolingo"])),
        ("leetcode", 300, cfg["leetcode"], lambda: leetcode(cfg["leetcode"])),
        ("monkey_profile", 21600, cfg["monkeytype"], lambda: {"xp": request(
            "https://api.monkeytype.com/users/" + quote(cfg["monkeytype"], safe="") + "/profile")["data"]["xp"]}),
        ("monkey_result", 300, os.getenv("MONKEYTYPE_APE_KEY"), lambda: monkey_result(state.get("monkey_result", {})))
    ]
    for name, interval, enabled, fetch in jobs:
        if not enabled:
            continue
        previous = state.get(name, {})
        if now.timestamp() - previous.get("checked", 0) < interval:
            continue
        try:
            state[name] = {**fetch(), "checked": int(now.timestamp())}
            print(name, "updated")
        except (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration) as error:
            detail = error.code if isinstance(error, HTTPError) else type(error).__name__
            print(f"::warning::{name} refresh failed ({detail}). Retaining previous reading.")
