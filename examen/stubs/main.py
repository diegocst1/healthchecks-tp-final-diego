from fastapi import FastAPI, Header, HTTPException

app = FastAPI()

TEST_API_KEY = "test-api-key"


@app.get("/")
@app.get("/accounts/login/")
def monolith():
    return {"service": "healthchecks", "status": "ok"}


@app.get("/healthz")
def health():
    return {"status": "alive"}


@app.get("/api/v3/checks/")
def checks(x_api_key: str = Header(default="")):
    if x_api_key != TEST_API_KEY:
        raise HTTPException(401, "Invalid API key")

    return {
        "checks": [
            {
                "name": "Check de prueba",
                "status": "up"
            }
        ]
    }


@app.post("/api/v3/checks/", status_code=201)
def create_check(body: dict, x_api_key: str = Header(default="")):
    if x_api_key != TEST_API_KEY:
        raise HTTPException(401, "Invalid API key")

    return body


@app.api_route("/ping/{code}", methods=["GET", "POST"])
def ping(code: str):
    return {"status": "ok"}
