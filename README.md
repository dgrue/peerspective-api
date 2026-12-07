# Peerspective API

Peerspective API is the API for Peerspective, using [FastAPI](https://fastapi.tiangolo.com/).

See the root directory's README for the project overview.

## Installation

Copy `.env.example` to `.env` and set environment variables. Make sure that the variable PSP_WEB_HOST matches the hostname under which Peerspective Web is served, and that the variables for the Postgres database connection strings (DATABASE_URL and TEST_DATABASE_URL) match what has been set in the Docker directory.

Install / run:

`uv sync`
`uv run --env-file .env uvicorn --host localhost --port 8000 --reload server.main:app`

Make sure that `host` and `port` match is specified for the API's hostname in Peerspective Web.

Peerspective assumes an identity provider is available for login. Currently, Peerspective is configued to use an LMS (Moodle, specifically) as an identity provider via LTI1.3. 

However, once a user has been added to the database, an authentication link can be manually generated for the user with:

`uv run get-login-url USER_EMAIL`

## Licence

This project is licensed under DIALOG.