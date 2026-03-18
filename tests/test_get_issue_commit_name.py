from __future__ import annotations

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

import redmine_wiki_mcp.server as server


def _runtime(base_url: str = "https://tasks.example.test") -> SimpleNamespace:
    return SimpleNamespace(base_url=base_url)


class GetIssueCommitNameTests(TestCase):
    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_commit_name_basic_format(self, _mock_runtime):
        payload = {"issue": {"id": 123, "subject": "Fix login", "tracker": {"id": 1, "name": "Bug"}}}
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["commit_name"], "Issue 123 - Fix login")
        self.assertEqual(result["branch_name"], "bug/123/fix-login")

    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_subject_is_trimmed_for_subject_and_commit_name(self, _mock_runtime):
        payload = {
            "issue": {"id": 123, "subject": "  Fix login  ", "tracker": {"id": 1, "name": "Feature"}}
        }
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["subject"], "Fix login")
        self.assertEqual(result["commit_name"], "Issue 123 - Fix login")
        self.assertEqual(result["branch_name"], "feature/123/fix-login")

    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_commit_name_uses_resolved_id_from_payload(self, _mock_runtime):
        payload = {"issue": {"id": 999, "subject": "Fix login", "tracker": {"id": 1, "name": "Bug"}}}
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["id"], 999)
        self.assertEqual(result["commit_name"], "Issue 999 - Fix login")
        self.assertEqual(result["branch_name"], "bug/999/fix-login")

    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_empty_subject_keeps_trailing_separator(self, _mock_runtime):
        payload = {"issue": {"id": 123, "subject": "", "tracker": {"id": 1, "name": "Bug"}}}
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["subject"], "")
        self.assertEqual(result["commit_name"], "Issue 123 - ")
        self.assertEqual(result["branch_name"], "bug/123/")

    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_branch_name_technical_tracker_and_slug_rules(self, _mock_runtime):
        payload = {
            "issue": {
                "id": 123,
                "subject": "-- HOT Fix: OAuth/Login @ Mobile",
                "tracker": {"id": 1, "name": "Technical Debt"},
            }
        }
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["branch_name"], "techdebt/123/hot-fix-oauthlogin-mobile")

    @patch.object(server, "_require_runtime_config", return_value=_runtime())
    def test_branch_name_without_tracker_matches_script_shape(self, _mock_runtime):
        payload = {"issue": {"id": 123, "subject": "Fix login"}}
        with patch.object(server, "_get_json", return_value=payload):
            result = server.get_issue(123, include_journals=False, include_attachments=False)

        self.assertEqual(result["branch_name"], "/123/fix-login")
