"""Read-only GitHub provenance checks; credentials never reach artifact/CDN requests."""

import hashlib
import io
import json
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from .policy import ARTIFACT, plan, require


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def read_url(url, *, headers=None, limit=1_048_576, redirect=False):
    request = urllib.request.Request(url, headers=headers or {})
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=30) as response:
            body = response.read(limit + 1)
            require(len(body) <= limit)
            return body
    except urllib.error.HTTPError as exc:
        if redirect and exc.code in (301, 302, 303, 307, 308):
            return exc.headers.get("Location")
        raise


class Github:
    def __init__(self, token):
        require(isinstance(token, str) and len(token) > 0)
        self._token = token
        self._root = "/repos/" + plan()["repository"]

    def get(self, suffix, *, redirect=False):
        require((suffix == "" or suffix.startswith("/")) and ".." not in suffix)
        return read_url(
            "https://api.github.com" + self._root + suffix,
            headers={
                "Authorization": "Bearer " + self._token,
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            redirect=redirect,
        )

    def json(self, suffix):
        return json.loads(self.get(suffix))

    def verify_private_repository(self):
        data = self.json("")
        require(data.get("id") == plan()["repository_id"])
        require(data.get("private") is True and data.get("visibility") == "private")

    def verify_maintainer(self, actor):
        require(actor in plan()["maintainers"])
        data = self.json("/collaborators/" + actor + "/permission")
        require(data.get("role_name") in {"admin", "maintain"})
        require(data.get("user", {}).get("id") == plan()["maintainers"][actor])

    def _record(self, current, sha, workflow):
        record = self.json("/actions/runs/" + current)
        p = plan()
        require(record.get("event") == "workflow_dispatch" and record.get("run_attempt") == 1)
        require(record.get("head_branch") == "main" and record.get("head_sha") == sha)
        require(record.get("path") == workflow)
        require(record.get("repository", {}).get("id") == p["repository_id"])
        require(record.get("head_repository", {}).get("id") == p["repository_id"])
        require(
            record.get("triggering_actor", {}).get("login") == record.get("actor", {}).get("login")
        )
        return record

    def verify_current(self, current, sha, workflow, actor):
        record = self._record(current, sha, workflow)
        require(record.get("actor", {}).get("login") == actor)
        require(record.get("status") == "in_progress")
        require(self.json("/git/ref/heads/main").get("object", {}).get("sha") == sha)

    def authorization_run(self, current, sha):
        record = self._record(current, sha, plan()["authorization_workflow"])
        require(record.get("status") == "completed" and record.get("conclusion") == "success")
        return record

    def execution_runs(self):
        name = plan()["execution_workflow"].rsplit("/", 1)[1]
        for page in range(1, 11):
            data = self.json(f"/actions/workflows/{name}/runs?per_page=100&page={page}")
            rows = data["workflow_runs"]
            yield from rows
            if len(rows) < 100:
                return
        # Fail closed if history cannot be inspected completely within the bound.
        require(False)

    def grant(self, current):
        rows = self.json("/actions/runs/" + current + "/artifacts?per_page=100")
        require(rows.get("total_count") == 1)
        candidates = rows["artifacts"]
        require(len(candidates) == 1)
        item = candidates[0]
        require(item["name"] == ARTIFACT and item.get("expired") is False)
        require(type(item["id"]) is int and 0 < item["size_in_bytes"] <= 16_384)
        location = self.get(f"/actions/artifacts/{item['id']}/zip", redirect=True)
        parsed = urllib.parse.urlsplit(location)
        require(
            parsed.scheme == "https"
            and parsed.port in (None, 443)
            and not parsed.username
            and not parsed.password
        )
        require(
            not parsed.fragment
            and parsed.hostname
            and (
                parsed.hostname.endswith(".blob.core.windows.net")
                or parsed.hostname.endswith(".actions.githubusercontent.com")
            )
        )
        # The signed CDN URL is never logged; GitHub Authorization is NOT forwarded.
        body = read_url(location, limit=16_384)
        require(item.get("digest") == "sha256:" + hashlib.sha256(body).hexdigest())
        return unpack_grant(body)


def unpack_grant(body):
    require(isinstance(body, bytes) and len(body) <= 16_384)
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        files = archive.infolist()
        require(len(files) == 1 and files[0].filename == "authorization.json")
        require(0 < files[0].file_size <= 8192 and not files[0].is_dir())
        return json.loads(archive.read(files[0]))
