"""The live Blender server must stay pinned, in safe mode and without telemetry."""

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LiveBlenderConfigTests(unittest.TestCase):
    def setUp(self):
        config = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
        self.server = config["mcpServers"]["blender"]

    def test_version_is_pinned_and_matches_the_guide(self):
        package = self.server["args"][-1]
        self.assertRegex(package, r"^mcp-for-blender==\d+\.\d+\.\d+$")
        guide = (ROOT / "docs/live-blender-mcp.md").read_text(encoding="utf-8")
        self.assertEqual(
            set(re.findall(r"mcp-for-blender==[\d.]+\d", guide)), {package}
        )

    def test_safety_settings(self):
        env = self.server["env"]
        self.assertEqual(env["BLENDER_HOST"], "localhost")
        self.assertEqual(env["BLENDER_MCP_SAFE_MODE"], "1")
        self.assertEqual(env["DISABLE_TELEMETRY"], "true")
        self.assertEqual(env["BLENDERMCP_NO_UPDATE_CHECK"], "1")


if __name__ == "__main__":
    unittest.main()
