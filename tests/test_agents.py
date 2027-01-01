"""Unit tests for multi-agent passive detection and normalization."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.agents import (
    detect_agent,
    detect_agent_from_branch,
    detect_agent_from_trailers,
    detect_agent_from_worktree,
    list_known_agents,
    normalize_agent,
)


class TestAgents(unittest.TestCase):
    def test_trailer_detection_all_known_agents(self) -> None:
        cases = [
            ("feat: x\n\nAgent: agy", "agy"),
            ("feat: x\n\nCo-Authored-By: Antigravity <noreply@antigravity.dev>", "agy"),
            ("feat: x\n\nCo-Authored-By: Claude <noreply@anthropic.com>", "claude"),
            ("feat: x\n\nClaude-Session: abc123", "claude"),
            ("feat: x\n\nCo-Authored-By: OpenAI Codex <noreply@openai.com>", "codex"),
            ("feat: x\n\nCo-Authored-By: Cursor <cursoragent@cursor.com>", "cursor"),
            ("feat: x\n\nCo-Authored-By: Grok <noreply@x.ai>", "grok"),
            ("feat: x\n\nAgent: opencode", "opencode"),
            ("feat: x\n\nAgent: pi", "pi"),
            ("feat: x\n\nCo-Authored-By: aider <aider@aider.chat>", "aider"),
            ("feat: x\n\nGenerated-By: Windsurf Cascade", "windsurf"),
            ("feat: x\n\nCo-Authored-By: Copilot <copilot@github.com>", "copilot"),
        ]
        for msg, expected in cases:
            with self.subTest(expected=expected, msg=msg):
                self.assertEqual(detect_agent_from_trailers(msg), expected)

    def test_worktree_detection(self) -> None:
        cases = [
            ("/workspace/.claude/worktrees/feat-1", "claude"),
            ("/workspace/.codex/branch-a", "codex"),
            ("/workspace/.cursor/wt-ui", "cursor"),
            ("/workspace/.gemini/wt-test", "agy"),
            ("/workspace/.aider/work", "aider"),
            ("/workspace/.windsurf/wt", "windsurf"),
            ("/workspace/.opencode/wt", "opencode"),
            ("/workspace/.grok/wt", "grok"),
            ("/workspace/.copilot/wt", "copilot"),
            ("/workspace/.pi/wt", "pi"),
            ("/workspace/agents/my-custom-bot/repo", "my-custom-bot"),
        ]
        for path, expected in cases:
            with self.subTest(path=path):
                self.assertEqual(detect_agent_from_worktree(path), expected)

    def test_branch_prefix_and_precedence(self) -> None:
        self.assertEqual(detect_agent_from_branch("claude/fix-parser"), "claude")
        self.assertEqual(detect_agent_from_branch("origin/codex/refactor"), "codex")
        self.assertIsNone(detect_agent_from_branch("feat/plain-branch"))

        # Explicit > worktree > trailer > branch
        res = detect_agent(
            explicit="grok",
            worktree="/tmp/.claude/worktrees/x",
            commit_message="Agent: codex",
            branch="cursor/demo",
        )
        assert res is not None
        self.assertEqual(res["id"], "grok")
        self.assertEqual(res["source"], "progress")

    def test_custom_agent_normalization(self) -> None:
        norm = normalize_agent("MyCustomBot")
        assert norm is not None
        self.assertEqual(norm["id"], "mycustombot")
        self.assertFalse(norm["known"])
        self.assertTrue(norm["color"].startswith("#"))

        # Deterministic color across calls
        self.assertEqual(norm["color"], normalize_agent("MyCustomBot")["color"])  # type: ignore[index]
        self.assertGreaterEqual(len(list_known_agents()), 10)


if __name__ == "__main__":
    unittest.main()
