.RECIPEPREFIX := >

COMPOSE = docker compose -p examen-ci -f examen/compose.yaml
AUTH_IMAGE = examen-auth-test:local
PYTHON = .venv-examen/bin/python

.PHONY: examen-test examen-e2e examen-up examen-down examen-deps examen-verify

examen-deps:
> python3 -m venv .venv-examen
> $(PYTHON) -m pip install -r examen/requirements.txt

examen-test:
> mkdir -p resultados
> docker build -t $(AUTH_IMAGE) cna/services/auth-svc
> docker run --rm --network none \
>   -v "$(CURDIR)/cna/services/auth-svc/tests:/srv/auth/tests:ro" \
>   -v "$(CURDIR)/resultados:/resultados" \
>   $(AUTH_IMAGE) python -m pytest tests/ -v \
>   --junitxml=/resultados/unitarias.xml

examen-up:
> bash cna/deploy/scripts/generate_tls.sh
> sed 's|http://host.docker.internal:18000|http://monolith:8000|g' cna/deploy/nginx.examen.conf > examen/nginx.conf
> $(COMPOSE) up -d --build --wait

examen-down:
> $(COMPOSE) down -v --remove-orphans

examen-e2e: examen-deps examen-up
> mkdir -p resultados
> $(PYTHON) -m pytest examen/tests/test_e2e.py -v -s \
>   --junitxml=resultados/e2e.xml

examen-verify:
> bash examen/verificar.sh
