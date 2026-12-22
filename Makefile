ROOT_DIR ?= $(CURDIR)
LOCALBIN ?= $(ROOT_DIR)/bin

ACT_VERSION ?= v0.2.99
ACT_INSTALL_URL ?= https://raw.githubusercontent.com/nektos/act/$(ACT_VERSION)/install.sh

# Use act from PATH if present, otherwise the copy installed into ./bin.
ACT ?= $(or $(shell command -v act 2>/dev/null),$(LOCALBIN)/act)

.PHONY: verify
verify: act ## Run the workflow configured in .actrc locally with act
	cd "$(ROOT_DIR)" && "$(ACT)"

.PHONY: act
act: ## Install act $(ACT_VERSION) into ./bin if no act is found on the machine
	@if ! "$(ACT)" --version >/dev/null 2>&1; then \
		echo "act not found, installing $(ACT_VERSION) into $(LOCALBIN)"; \
		mkdir -p "$(LOCALBIN)"; \
		curl --proto '=https' --tlsv1.2 -sSfL "$(ACT_INSTALL_URL)" | bash -s -- -b "$(LOCALBIN)" "$(ACT_VERSION)"; \
	fi
