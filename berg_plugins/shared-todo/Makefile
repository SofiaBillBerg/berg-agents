SHELL := $(SHELL)
.SHELLFLAGS := -c
# Self-Documented Makefile see https://marmelab.com/blog/2016/02/29/auto-documented-makefile.html


# ======= Berg-Agents package targets =======
bun-install: ## Install bun dependencies for Berg-Agents shared-todo UI
	@echo "Installing bun dependencies"
	@bun install

build-ui: bun-install ## Use bun to build the frontend for shared-todo
	@echo "Building Berg-Agents UI"
	@bun build:ui


tsc-lint:  ## Use bun to lint the shared-todo UI with tsc
	@echo "Linting shared-todo UI"
	@bunx tsc # --noEmit --skipLibCheck
#
eslint-fix: ## Use bun to fix eslint issues in the shared-todo UI
	@echo "Fixing eslint issues in the shared-todo UI"
	@bunx eslint --fix


uv-format: ## Use uv to format the Berg-Agents package code
	@echo "Formatting the Berg-Agents package code with uv"
	@uv check --fix



uv-lock: ## Use uv to lock the dependencies and generate a requirements.txt file for the Berg-Agents Shared-Todo package
	@echo "Locking the dependencies with uv and generating requirements.txt for Berg-Agents Shared-Todo package"
	@uv lock
	@uv export --format requirements.txt --output-file requirements.txt -q

uv-build: uv-lock ## Use uv to build the Berg-Agents Shared-Todo package
	@echo "Build the Berg-Agents Shared-Todo package with uv"
	@uv build

hatchling-build-shared-todo-plugin: uv-build ## Use hatchling to build the Berg-Agents Shared-Todo plugin
	@echo "Building the Berg-Agents Shared-Todo plugin with hatchling"
	@hatchling build

.PHONY: help

help:
	@echo "Displaying available targets"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; \
		{printf "\033[36m%-30s\033[0m %s\n", $$1, $$2}'

.DEFAULT_GOAL := help
