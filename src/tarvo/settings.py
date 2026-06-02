from pydantic import computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[".env"],
        extra="ignore",
    )

    jira_cloud_id: str = ""
    jira_project_key: str = ""
    jira_project_id: str = ""

    jira_email: str = ""
    jira_api_token: str = ""
    jira_bearer_token: str = ""

    @computed_field  # type: ignore[prop-decorator]
    @property
    def jira_base(self) -> str:
        return f"https://api.atlassian.com/ex/jira/{self.jira_cloud_id}/rest/api/3"


settings = Settings()
