"""Static contract tests for the request-only independent-review workflow."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/request-independent-review.yml").read_text(encoding="utf-8")
ROLLOUT = ROOT / "scripts/rollout-independent-review.sh"


class IndependentReviewWorkflowTests(unittest.TestCase):
    def test_review_request_is_refreshed_on_head_updates(self):
        self.assertIn("synchronize", WORKFLOW)
        self.assertIn("pull_request_review:", WORKFLOW)
        self.assertIn("[submitted, dismissed]", WORKFLOW)

    def test_gate_requires_a_distinct_reviewer_on_the_exact_head(self):
        self.assertIn("verify-independent-approval:", WORKFLOW)
        self.assertIn("vars.INDEPENDENT_REVIEWER", WORKFLOW)
        self.assertIn("HEAD_SHA:", WORKFLOW)
        self.assertIn('.state == "APPROVED"', WORKFLOW)
        self.assertIn(".commit_id == $sha", WORKFLOW)
        self.assertIn("PR_AUTHOR", WORKFLOW)
        self.assertNotIn("policedbc", WORKFLOW)
        self.assertNotIn("actions/checkout", WORKFLOW)

    def test_permissions_are_scoped_and_workflow_is_request_only(self):
        self.assertIn("pull-requests: read", WORKFLOW)
        self.assertIn("pull-requests: write", WORKFLOW)
        self.assertIn("requested_reviewers", WORKFLOW)
        self.assertNotIn("gh pr review", WORKFLOW)
        self.assertNotIn("gh pr merge", WORKFLOW)
        self.assertNotIn("secrets.", WORKFLOW)

    def test_portfolio_rollout_automation_is_absent(self):
        self.assertFalse(ROLLOUT.exists())


if __name__ == "__main__":
    unittest.main()
