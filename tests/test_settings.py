from tarvo.settings import Settings


def test_base_url_uses_cloud_id() -> None:
    cfg = Settings(jira_cloud_id="cloud-123")
    assert cfg.jira_base == "https://api.atlassian.com/ex/jira/cloud-123/rest/api/3"
