.DEFAULT_GOAL := help

DOCKER ?= docker
COMPOSE = $(DOCKER) compose
IMAGE ?= carsharing-backend:local
WAIT_TIMEOUT ?= 120
UV = $(if $(wildcard .tools/uv),$(CURDIR)/.tools/uv,uv)
LOCAL_PORT ?= 8002
LOCAL_DB_PORT ?= 5433
NPM ?= npm
WEB_PORT ?= 3000
LOCAL_ENV_FILES = --env-file ../.env.example $(if $(wildcard .env),--env-file ../.env,)
LOCAL_DJANGO = DJANGO_DEBUG=true POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=$(LOCAL_DB_PORT) "$(UV)" run --locked $(LOCAL_ENV_FILES) python manage.py

.PHONY: help build build-production up run deploy down stop logs status migrate test admin
.PHONY: local-install-uv local-setup local-db local-run local-migrate local-test local-admin
.PHONY: local-storage storage-test storage-logs
.PHONY: photo-cleanup
.PHONY: web-setup web-run web-check web-build web-start web-auth-test web-vehicle-test web-api-generate

help: ## Show available commands (default)
	@awk 'BEGIN { print "Car Sharing — Docker and native development commands\n" } /^[a-zA-Z_-]+:.*## / { split($$0, parts, "## "); sub(/:.*/, "", parts[1]); printf "  make %-18s %s\n", parts[1], parts[2] }' Makefile

build: ## Build the development API and migration images without starting services
	$(COMPOSE) build api migrate

build-production: ## Build the standalone production image; override with IMAGE=name:tag
	$(DOCKER) build --target production --tag "$(IMAGE)" ./backend

up: ## Build and start Compose in the background; wait for healthy services
	$(COMPOSE) up --build --detach --wait --wait-timeout $(WAIT_TIMEOUT) api
	@printf '\nCar Sharing is running locally.\nAPI:   http://localhost:8000/api/v1/\nDocs:  http://localhost:8000/api/v1/docs/\nAdmin: http://localhost:8000/admin/\n'

run: up ## Alias for up (build and run locally)

deploy: up ## Alias for up (local Compose deployment, including migrations)

down: ## Remove project containers and network; preserve database and storage volumes
	$(COMPOSE) --profile production down

stop: ## Stop project services without removing containers or persistent data
	$(COMPOSE) --profile production stop

logs: ## Follow development API logs; Ctrl+C exits the log viewer only
	$(COMPOSE) logs --follow api

status: ## Show all project services, including migrations and production smoke tests
	$(COMPOSE) --profile production ps --all

migrate: ## Apply migrations using the running development API container
	$(COMPOSE) exec -T api python manage.py migrate --noinput

test: ## Run Django tests using the running development API container
	$(COMPOSE) exec -T api python manage.py test

storage-test: ## Test local S3 authenticated upload/read/delete and anonymous rejection
	$(COMPOSE) exec -T api python scripts/storage_smoke.py

storage-logs: ## Follow SeaweedFS logs; Ctrl+C exits the log viewer only
	$(COMPOSE) logs --follow seaweedfs

local-storage: ## Start SeaweedFS only, including its persistent bucket, on localhost:8333
	$(COMPOSE) up --detach --wait --wait-timeout $(WAIT_TIMEOUT) seaweedfs

admin: ## Interactively create an administrator in the running development API
	$(COMPOSE) exec api python manage.py createsuperuser

local-install-uv: ## Install pinned uv into this project's ignored .tools directory
	mkdir -p .tools
	curl --fail --location --show-error https://astral.sh/uv/0.12.10/install.sh --output .tools/uv-install.sh
	UV_UNMANAGED_INSTALL="$(CURDIR)/.tools" sh .tools/uv-install.sh

local-setup: ## Install Python 3.13 if needed and sync backend/.venv from uv.lock
	@command -v "$(UV)" >/dev/null 2>&1 || { printf 'uv is missing. Run make local-install-uv first.\n' >&2; exit 1; }
	cd backend && "$(UV)" sync --locked --python 3.13

local-db: ## Start only PostgreSQL in Docker, accessible on localhost:5433
	LOCAL_DB_PORT=$(LOCAL_DB_PORT) $(COMPOSE) up --detach --wait --wait-timeout $(WAIT_TIMEOUT) db

local-migrate: local-setup local-db ## Apply migrations with Python running on the host
	cd backend && $(LOCAL_DJANGO) migrate --noinput

local-run: local-migrate ## Start native Django with reload on localhost:8002 (Ctrl+C stops)
	cd backend && $(LOCAL_DJANGO) runserver 127.0.0.1:$(LOCAL_PORT)

local-test: local-migrate ## Run Django tests natively against Docker PostgreSQL
	cd backend && $(LOCAL_DJANGO) test

local-admin: local-migrate ## Create an administrator using native Python
	cd backend && $(LOCAL_DJANGO) createsuperuser

web-setup: ## Install the locked frontend dependencies (Node.js 24 required)
	@node -e 'if (Number(process.versions.node.split(".")[0]) !== 24) { console.error("Use Node.js 24 before running frontend commands."); process.exit(1); }'
	cd frontend && $(NPM) ci --no-fund

web-run: ## Start the local Next.js web client on localhost:3000; run web-setup first
	cd frontend && $(NPM) run dev -- --port $(WEB_PORT)

web-check: ## Type-check the frontend and run account/vehicle/theme tests
	cd frontend && $(NPM) run check

web-auth-test: local-setup ## Test account HTTP flows through running web/API servers; clean unique probe
	cd backend && $(LOCAL_DJANGO) shell --no-imports -c 'from scripts.web_auth_smoke import run; run("http://127.0.0.1:$(WEB_PORT)")'

web-vehicle-test: local-setup ## Test vehicle HTTP flows through running web/API servers; clean unique probes
	cd backend && $(LOCAL_DJANGO) shell --no-imports -c 'from scripts.web_vehicle_smoke import run; run("http://127.0.0.1:$(WEB_PORT)")'

photo-cleanup: ## Retry failed photo deletions and clean abandoned uploads (running API required)
	$(COMPOSE) exec -T api python manage.py cleanup_vehicle_photos

web-api-generate: ## Refresh generated TypeScript contracts from the running Django container
	$(COMPOSE) exec -T api python manage.py spectacular --format openapi-json --file /tmp/carsharing-openapi.json
	$(COMPOSE) cp api:/tmp/carsharing-openapi.json frontend/packages/api-client/schema.json
	cd frontend && $(NPM) run api:generate

web-build: ## Build the Next.js web client locally; no external deployment
	cd frontend && $(NPM) run build

web-start: ## Serve the production web build locally; run web-build first
	cd frontend && $(NPM) run start -- --port $(WEB_PORT)
