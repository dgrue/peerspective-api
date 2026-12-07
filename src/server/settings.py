import re
from enum import Enum
from pydantic import BaseModel, Field, field_validator, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

class Environment(str, Enum):
	PRODUCTION = "production"
	DEVELOPMENT = "development"

class GoogleServiceAccountConfig(BaseModel):
	type: 						 str
	project_id: 				 str
	private_key: 				 str
	private_key_id: 			 str
	client_email: 				 str
	client_id: 					 str
	auth_uri: 					 HttpUrl
	token_uri: 					 HttpUrl
	auth_provider_x509_cert_url: HttpUrl
	client_x509_cert_url: 		 HttpUrl
	universe_domain: 			 str

class Settings(BaseSettings):
	ENVIRONMENT: Environment = Field(
		examples=["production", "development"]
		)

	DATABASE_URL: str = Field(
		description="Postgres database connection string (normalized to postgresql:// for Heroku)"
		)
	TOOL_LAUNCH_URL: str = Field(
		description="URL for final redirect following successful LTI1.3 launch; point towards frontend",
		examples=["https://test-lti-d0028495bc20.herokuapp.com/lti/launch", "http://localhost:5000/lti/launch"],
		)
	PSP_WEB_HOST: str = Field(
		examples=["https://peerspective-frontend-10d8a587e56f.herokuapp.com", "http://localhost:4200"],
		)
	LOGIN_COOKIE_SIGNING_SECRET: str
	APP_SESSION_SIGNING_SECRET: str
	APP_JWT_SECRET: str
	JWT_ALGORITHM: str = "HS256"
	LTI_LOGIN_COOKIE_KEY: str = "lti_login_cookie"
	APP_SESSION_COOKIE_KEY: str = "app_session"
	OPENAI_API_KEY: str
	DEMO_USER_SUB: str

	model_config = SettingsConfigDict(
		env_file=".env",
		extra="ignore",
		)

	@property
	def is_production(self) -> bool:
		return self.ENVIRONMENT == Environment.PRODUCTION

	@property
	def is_development(self) -> bool:
		return self.ENVIRONMENT == Environment.DEVELOPMENT

	@field_validator("DATABASE_URL", mode="before")
	@classmethod
	def normalize_postgres_url(cls, v: str) -> str:
		if not isinstance(v, str):
			return v

		if v.startswith("postgresql+"):
			return v

		driver = "psycopg"
		v = re.sub(r"^postgres(ql)?://", f"postgresql+{driver}://", v, count=1)

		return v

settings = Settings()