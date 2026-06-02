from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[".env"],
        extra="ignore",
    )

    jira_cloud_id: str = "4d6696de-d90d-44d3-8301-371a769562ea"
    jira_project_key: str = "TMET"
    jira_project_id: str = "11470"

    jira_email: str = ""
    jira_api_token: str = ""
    jira_bearer_token: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def base_url(self) -> str:
        return f"https://api.atlassian.com/ex/jira/{self.jira_cloud_id}/rest/api/3"


settings = Settings()
