from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
SCRIPTS = ROOT / "scripts"


def has_portfolio_mutation_pattern(source):
    enumerates_repositories = re.search(
        r"gh\\s+api\\s+(?:--paginate\\s+)?(?:user/repos|users/[^\\s]+/repos|orgs/[^\\s]+/repos)",
        source,
    )
    clones_repositories = re.search(r"(?:gh\\s+repo\\s+clone|git\\s+clone)", source)
    pushes_branches = re.search(r"git\\s+push", source)
    creates_pull_requests = re.search(r"gh\\s+pr\\s+create", source)
    return all((enumerates_repositories, clones_repositories, pushes_branches, creates_pull_requests))


class PrivilegedAutomationRemovalTests(unittest.TestCase):
    def test_legacy_privileged_artifacts_are_absent(self):
        forbidden_paths = (
            ".github/workflows/automated-audit-review-approve.yml",
            ".github/workflows/auto-fix-open-prs.yml",
            ".github/scripts/post-review-comment.sh",
            ".github/scripts/gpg-loopback.sh",
            "scripts/deploy-workflow-all-repos.sh",
            "scripts/auto-fix-loop.sh",
            "scripts/rollout-independent-review.sh",
            "docs/ai/playbooks/auto-audit-review-approve-policedbc.md",
        )
        for relative_path in forbidden_paths:
            with self.subTest(path=relative_path):
                self.assertFalse((ROOT / relative_path).exists())

    def test_actions_workflows_do_not_reference_reviewer_or_gpg_secrets(self):
        for path in WORKFLOWS.rglob("*"):
            if not path.is_file() or path.suffix not in {".yml", ".yaml"}:
                continue
            source = path.read_text(encoding="utf-8")
            with self.subTest(workflow=path.relative_to(ROOT).as_posix()):
                self.assertNotIn("secrets.POLIEDBC_PAT", source)
                self.assertNotIn("secrets.GPG_SIGNING_KEY", source)
                self.assertNotIn("secrets.GPG_PASSPHRASE", source)
                self.assertNotRegex(source, re.compile(r"gh\\s+pr\\s+review\\s+--approve"))
                self.assertNotRegex(source, re.compile(r"gh\\s+secret\\s+set"))
                self.assertNotIn("/actions/secrets", source)
                self.assertFalse(has_portfolio_mutation_pattern(source))

    def test_shell_scripts_do_not_retrieve_reviewer_or_gpg_secrets(self):
        for path in SCRIPTS.rglob("*.sh"):
            source = path.read_text(encoding="utf-8")
            with self.subTest(script=path.relative_to(ROOT).as_posix()):
                self.assertNotIn("POLIEDBC_PAT", source)
                self.assertNotIn("GPG_PASSPHRASE", source)
                self.assertNotRegex(source, re.compile(r"gh\\s+secret\\s+set"))
                self.assertNotIn("/actions/secrets", source)
                self.assertFalse(has_portfolio_mutation_pattern(source))

    def test_independent_review_workflow_is_request_only(self):
        path = WORKFLOWS / "request-independent-review.yml"
        self.assertTrue(path.is_file())
        source = path.read_text(encoding="utf-8")
        self.assertIn("pull_request_target", source)
        self.assertIn("requested_reviewers", source)
        self.assertIn("verify-independent-approval", source)
        self.assertNotIn("actions/checkout", source)
        self.assertNotIn("secrets.", source)
        self.assertNotIn("gh pr review", source)
        self.assertNotIn("gh pr merge", source)


if __name__ == "__main__":
    unittest.main()
