"""Local, provider-independent world engine. Trusted callers only; not an HTTP API.

Actor selection belongs to a future authenticated application server, never an LLM tool argument.
The database contains synthetic test data until production privacy/security review.
"""
import hashlib
import json
import secrets
import sqlite3
import time
import threading
from contextlib import contextmanager


class WorldError(Exception):
    pass


class World:
    OWNERS = {"garden": None, "child_house": "child", "lumi_house": "lumi"}
    ACTORS = {"child", "lumi", "wizard"}
    PIECES = {"block", "plant", "stone"}
    COLORS = {"blue", "amber", "green", "purple", "gray"}
    MAX_GARDEN_PIECES = 80

    def __init__(self, path, clock=time.time):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.clock = clock
        self.db.execute("CREATE TABLE IF NOT EXISTS worlds (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
        self.db.execute("PRAGMA busy_timeout=5000")

    def close(self):
        with self.lock:
            self.db.close()

    @contextmanager
    def transaction(self, world_id):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                row = self.db.execute("SELECT state FROM worlds WHERE id=?", (world_id,)).fetchone()
                if not row:
                    raise WorldError("unknown_world")
                state = json.loads(row[0])
                yield state
                self.db.execute("UPDATE worlds SET state=? WHERE id=?", (json.dumps(state), world_id))
                self.db.execute("COMMIT")
            except Exception:
                self.db.execute("ROLLBACK")
                raise

    def create(self, world_id):
        state = dict(revision=0, objects={}, sessions={}, invitations={}, editors={},
                     memories={}, memory_grants={}, requests={}, events=[])
        try:
            self.db.execute("INSERT INTO worlds VALUES (?,?)", (world_id, json.dumps(state)))
        except sqlite3.IntegrityError as error:
            raise WorldError("world_exists") from error

    def start_session(self, world_id, actor):
        if actor not in self.ACTORS:
            raise WorldError("unknown_actor")
        token = secrets.token_urlsafe(24)
        with self.transaction(world_id) as s:
            s["sessions"][token] = dict(actor=actor, expires=self.clock() + 3600)
        return token

    def session(self, s, token):
        session = s["sessions"].get(token)
        if not session or session["expires"] <= self.clock():
            raise WorldError("session_expired")
        return session

    def end_session(self, world_id, token):
        with self.transaction(world_id) as s:
            self.session(s, token)
            del s["sessions"][token]
            # Invitations and edit grants end if either host or guest session ends.
            for bucket in ("invitations", "editors", "memory_grants"):
                s[bucket] = {k: g for k, g in s[bucket].items()
                             if token not in (g["host"], g["guest"])}
            s["requests"] = {k: r for k, r in s["requests"].items() if r["session"] != token}

    def grant_active(self, s, grant):
        return bool(grant and all(t in s["sessions"] and s["sessions"][t]["expires"] > self.clock()
                                 for t in (grant["host"], grant["guest"])))

    def access(self, s, token, room):
        if room not in self.OWNERS:
            raise WorldError("unknown_room")
        actor = self.session(s, token)["actor"]
        if actor == self.OWNERS[room] or (room == "garden" and actor != "wizard"):
            return True
        return self.grant_active(s, s["invitations"].get(room + ":" + token))

    def inspect(self, world_id, token, room):
        with self.transaction(world_id) as s:
            if not self.access(s, token, room):
                raise WorldError("invitation_required")
            actor = self.session(s, token)["actor"]
            objects = [o.copy() for o in s["objects"].values() if o["room"] == room
                       and (not o["private"] or o["owner"] == actor)]
            return dict(revision=s["revision"], room=room, objects=objects)

    def recall(self, world_id, token):
        with self.transaction(world_id) as s:
            actor = self.session(s, token)["actor"]
            return [m.copy() for mid, m in s["memories"].items()
                    if m["owner"] == actor or self.grant_active(s, s["memory_grants"].get(mid + ":" + token))]

    def command(self, world_id, token, request_id, expected_revision, action, **args):
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 100:
            raise WorldError("invalid_request_id")
        fingerprint = hashlib.sha256(json.dumps([action, args], sort_keys=True).encode()).hexdigest()
        with self.transaction(world_id) as s:
            actor = self.session(s, token)["actor"]
            key = token + ":" + request_id
            previous = s["requests"].get(key)
            if previous:
                if previous["fingerprint"] != fingerprint:
                    raise WorldError("request_id_reused")
                return previous["result"].copy()
            if expected_revision != s["revision"]:
                raise WorldError("revision_conflict")
            result = self.apply(s, token, actor, action, args)
            s["revision"] += 1
            event_id = secrets.token_hex(12)
            # No names, memory text or conversation content in event metadata.
            s["events"].append(dict(id=event_id, actor=actor, action=action,
                                    revision=s["revision"], time=self.clock()))
            if action == "remember":
                s["memories"][result["id"]]["source_event"] = event_id
            result.update(revision=s["revision"], event_id=event_id, confirmed=True)
            s["requests"][key] = dict(session=token, fingerprint=fingerprint, result=result)
            return result.copy()

    @staticmethod
    def text(value):
        if not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise WorldError("invalid_text")
        return value

    @staticmethod
    def coordinates(a):
        x, y = a.get("x"), a.get("y")
        # bool is an int subclass, but is not a grid coordinate.
        if type(x) is not int or type(y) is not int or not 0 <= x <= 7 or not 0 <= y <= 4:
            raise WorldError("invalid_position")
        return x, y

    def garden_capacity(self, s):
        if sum(o["room"] == "garden" and "piece" in o for o in s["objects"].values()) >= self.MAX_GARDEN_PIECES:
            raise WorldError("piece_limit")

    def apply(self, s, token, actor, action, a):
        if action in ("invite", "revoke"):
            room, guest = a["room"], a["guest"]
            if room not in self.OWNERS:
                raise WorldError("unknown_room")
            if not (actor == self.OWNERS[room] or room == "garden" and actor == "child"):
                raise WorldError("host_required")
            self.session(s, guest)
            key = room + ":" + guest
            if action == "invite":
                s["invitations"][key] = dict(host=token, guest=guest)
            else:
                s["invitations"].pop(key, None)
                # Ending a house visit also withdraws object/memory sharing to that visitor.
                for bucket in ("editors", "memory_grants"):
                    s[bucket] = {k: g for k, g in s[bucket].items()
                                 if not (g["guest"] == guest and
                                         s["sessions"].get(g["host"], {}).get("actor") == actor)}
            return {}
        if action in ("place", "place_piece"):
            room = a["room"]
            if not self.access(s, token, room):
                raise WorldError("invitation_required")
            if room != "garden" and actor != self.OWNERS[room] or actor == "wizard":
                raise WorldError("owner_required")
            details = {}
            if action == "place_piece":
                if room != "garden":
                    raise WorldError("garden_required")
                piece, color = a.get("piece"), a.get("color")
                if not isinstance(piece, str) or piece not in self.PIECES:
                    raise WorldError("invalid_piece")
                if not isinstance(color, str) or color not in self.COLORS:
                    raise WorldError("invalid_color")
                x, y = self.coordinates(a)
                self.garden_capacity(s)
                details = dict(piece=piece, color=color, x=x, y=y)
                if piece == "plant":
                    details["growth"] = 0
            oid = secrets.token_hex(12)
            s["objects"][oid] = dict(id=oid, name=self.text(a["name"]), room=room,
                                     owner=actor, private=False, protected=False, **details)
            return dict(id=oid)
        if action in ("remember", "forget", "share_memory"):
            if action == "remember":
                mid = secrets.token_hex(12)
                # Explicit trusted-call operation, not automatic inference or transcript extraction.
                s["memories"][mid] = dict(id=mid, owner=actor, text=self.text(a["text"]))
                return dict(id=mid)
            mid = a["id"]
            if mid not in s["memories"] or s["memories"][mid]["owner"] != actor:
                raise WorldError("owner_required")
            if action == "forget":
                del s["memories"][mid]
                s["memory_grants"] = {k:g for k,g in s["memory_grants"].items() if not k.startswith(mid+":")}
            else:
                self.session(s, a["guest"])
                s["memory_grants"][mid+":"+a["guest"]] = dict(host=token, guest=a["guest"])
            return {}
        if action not in ("move", "rename", "remove", "protect", "private", "allow_edit", "position", "water"):
            raise WorldError("unknown_action")
        obj = s["objects"].get(a["id"])
        if not obj or not self.access(s, token, obj["room"]) or obj["private"] and obj["owner"] != actor:
            raise WorldError("object_unavailable")
        owner = obj["owner"] == actor
        if action in ("protect", "private", "allow_edit") and not owner:
            raise WorldError("owner_required")
        if not owner and (obj["protected"] or not self.grant_active(s, s["editors"].get(obj["id"]+":"+token))):
            raise WorldError("edit_denied")
        if action in ("protect", "private"):
            if type(a["value"]) is not bool:
                raise WorldError("invalid_boolean")
            obj[action if action == "private" else "protected"] = a["value"]
        elif action == "allow_edit":
            self.session(s, a["guest"])
            s["editors"][obj["id"]+":"+a["guest"]] = dict(host=token, guest=a["guest"])
        elif action == "rename":
            obj["name"] = self.text(a["name"])
        elif action in ("position", "water"):
            if obj["room"] != "garden":
                raise WorldError("garden_required")
            if "piece" not in obj:
                raise WorldError("piece_required")
            if action == "position":
                obj["x"], obj["y"] = self.coordinates(a)
            else:
                if obj["piece"] != "plant":
                    raise WorldError("plant_required")
                obj["growth"] = min(3, obj["growth"] + 1)
        elif action == "move":
            target = a["room"]
            if target != obj["room"] and not owner:
                raise WorldError("owner_required")
            if not self.access(s, token, target):
                raise WorldError("invitation_required")
            if target != "garden" and actor != self.OWNERS[target]:
                raise WorldError("host_required")
            if target == "garden" and obj["room"] != "garden" and "piece" in obj:
                self.garden_capacity(s)
            obj["room"] = target
        elif action == "remove":
            del s["objects"][obj["id"]]
            s["editors"] = {k:g for k,g in s["editors"].items() if not k.startswith(obj["id"]+":")}
        return dict(id=obj["id"])
