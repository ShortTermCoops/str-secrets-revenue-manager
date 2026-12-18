"""RM_SERVER_<PROVIDER> picks which ~/.claude.json server entry a provider's key comes from.

Live 2026-12-17: "hospitable" and "hospitable-stc" were both registered and the writer always read
"hospitable", so every property on the second account came back HTTP 404."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from _mvp_config import CannotAnalyze, Connections


class RmServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.cfg = root / "claude.json"
        self.cfg.write_text(json.dumps({"mcpServers": {
            "hospitable": {"command": "node", "env": {"HOSPITABLE_API_KEY": "key-a"}},
            "hospitable-stc": {"command": "node", "env": {"HOSPITABLE_API_KEY": "key-b"}},
        }}), encoding="utf-8")
        self.root_env = root / ".env"
        self.root_env.write_text("HOSPITABLE_API_KEY=key-from-bundle\n", encoding="utf-8")
        self.cwd = os.getcwd()
        os.chdir(root)

    def tearDown(self):
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def _env(self, **extra):
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith("RM_SERVER_") and not k.startswith("HOSPITABLE_")}
        return mock.patch.dict(os.environ, {**clean, **extra}, clear=True)

    def test_default_reads_the_provider_named_server(self):
        with self._env():
            # the cwd .env is read after the server env, as before this change
            self.assertEqual(Connections(config_path=self.cfg).key("hospitable"), "key-from-bundle")

    def test_named_server_wins_over_every_env_file(self):
        with self._env(RM_SERVER_HOSPITABLE="hospitable-stc"):
            self.assertEqual(Connections(config_path=self.cfg).key("hospitable"), "key-b")

    def test_unknown_server_name_is_refused(self):
        with self._env(RM_SERVER_HOSPITABLE="hospitable-nope"):
            with self.assertRaises(CannotAnalyze):
                Connections(config_path=self.cfg)


if __name__ == "__main__":
    unittest.main()
