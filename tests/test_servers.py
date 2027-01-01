import contextlib
import io
import json
import tempfile
from argparse import Namespace
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import run


class LocalServers(TestCase):
    def test_rotate_private_servers_and_close_on_exit(self):
        active = set()
        starts = []

        class FakeEngine:
            def __init__(self, threads, agent, resident):
                self.agent = agent
                active.add(agent)
                starts.append((agent, len(active)))

            def ensure(self, tags, pull):
                pass

            def decide(self, req):
                if self.agent != req["agent"]:
                    raise AssertionError("Server belongs to a different villager")
                reply = {"action": "farm"}
                if req["partner"]:
                    reply["family"] = "no"
                return dict(agent=self.agent, model=run.SMOL, raw=json.dumps(reply), ms=1)

            def close(self):
                active.remove(self.agent)

        options = Namespace(mode="local", seed=42, until=2, threads=4, resident=True, servers=2)
        world = run.new_world(3)
        with tempfile.TemporaryDirectory() as tmp, patch.object(run, "ROOT", Path(tmp)), \
                patch.object(run, "new_world", return_value=world), patch.object(run, "Engine", FakeEngine), \
                contextlib.redirect_stdout(io.StringIO()):
            run.run(options)
        self.assertEqual(starts, [(1, 1), (2, 2), (3, 2), (2, 2), (3, 2)])
        self.assertFalse(active)
