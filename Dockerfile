ARG HERMES_BASE_IMAGE=nousresearch/hermes-agent:latest

FROM eclipse-temurin:8-jdk-jammy AS jdk8
FROM eclipse-temurin:17-jdk-jammy AS jdk17
FROM eclipse-temurin:21-jdk-jammy AS jdk21
FROM node:22-bookworm-slim AS devkit-node

# Extend the official runtime for DevKit approval and skill suggestions.
FROM ${HERMES_BASE_IMAGE} AS hermes-devkit-runtime

USER root

COPY scripts/devkit_approval_ui.py scripts/patch_hermes_approval_ui.py /tmp/
RUN /opt/hermes/.venv/bin/python /tmp/patch_hermes_approval_ui.py --hermes-root /opt/hermes \
    && rm /tmp/devkit_approval_ui.py /tmp/patch_hermes_approval_ui.py

# Visual rendering is an enhancement, not the approval decision mechanism.
COPY scripts/apply_optional_hermes_patch.py scripts/devkit_approval_render.py scripts/patch_hermes_approval_render.py /tmp/
RUN python3 /tmp/apply_optional_hermes_patch.py --root /opt/hermes --name approval-render -- \
    /opt/hermes/.venv/bin/python /tmp/patch_hermes_approval_render.py --hermes-root /opt/hermes \
    && rm /tmp/apply_optional_hermes_patch.py /tmp/devkit_approval_render.py /tmp/patch_hermes_approval_render.py

# Filter DevKit suggestions in the terminal UI. Keep the original UI on an incompatible image.
COPY scripts/apply_optional_hermes_patch.py scripts/patch_hermes_skill_suggestions.py scripts/devkit_skill_suggestions.py /tmp/
RUN python3 /tmp/apply_optional_hermes_patch.py --root /opt/hermes --name skill-suggestions -- \
    /opt/hermes/.venv/bin/python /tmp/patch_hermes_skill_suggestions.py --hermes-root /opt/hermes \
    && rm /tmp/apply_optional_hermes_patch.py /tmp/patch_hermes_skill_suggestions.py /tmp/devkit_skill_suggestions.py

# Register only DevKit skills before upstream starts services. No automatic legacy migration.
ENV S6_BEHAVIOUR_IF_STAGE2_FAILS=2
ENV HERMES_KANBAN_DISPATCH_IN_GATEWAY=false
COPY scripts/devkit_mount_paths.py /opt/devkit/bin/devkit_mount_paths.py
RUN /opt/hermes/.venv/bin/python -c "import pathlib, sysconfig; (pathlib.Path(sysconfig.get_path('purelib')) / 'devkit_mount_paths.py').symlink_to('/opt/devkit/bin/devkit_mount_paths.py')"
COPY plugins/devkit-paths/ /opt/hermes/plugins/devkit-paths/
COPY plugins/devkit-session-pins/ /opt/hermes/plugins/devkit-session-pins/
COPY --chmod=0755 scripts/devkit_default_profile.py scripts/devkit_s6_runtime.py /opt/devkit/bin/
COPY --chmod=0755 docker/cont-init.d/018-devkit-init /etc/cont-init.d/018-devkit-init
# The optional board has its own static slot. Never start a listener solely
# because a previous container left plugins on the shared data volume.
COPY scripts/design_plugins.py /opt/devkit/scripts/
COPY shared/design-plugins/ /opt/devkit/shared/design-plugins/
COPY --chmod=0755 docker/devkit-review.sh /opt/devkit/bin/devkit-review
RUN set -eu; svc=/etc/s6-overlay/s6-rc.d/devkit-mock-review; \
    mkdir -p "$svc/dependencies.d" /var/lib/devkit; \
    printf 'longrun\n' > "$svc/type"; \
    touch "$svc/dependencies.d/base" /etc/s6-overlay/s6-rc.d/user/contents.d/devkit-mock-review; \
    printf '%s\n' '#!/command/with-contenv sh' 'exec /opt/devkit/bin/devkit-review run' > "$svc/run"; \
    printf '%s\n' '#!/bin/sh' 'exec /opt/devkit/bin/devkit-review finish "$1"' > "$svc/finish"; \
    chmod 0755 "$svc/run" "$svc/finish"
COPY --chmod=0755 docker/cont-init.d/02-devkit-reconcile-guard /opt/devkit/bin/reconcile-guard
RUN mkdir -p /opt/devkit/upstream \
    && mv /etc/cont-init.d/02-reconcile-profiles /opt/devkit/upstream/02-reconcile-profiles \
    && cp /opt/devkit/bin/reconcile-guard /etc/cont-init.d/02-reconcile-profiles \
    && sed -i 's/\r$//' /etc/cont-init.d/018-devkit-init /etc/cont-init.d/02-reconcile-profiles
COPY scripts/verification /opt/devkit/scripts/verification
COPY custom-skills/_lib/process_execution.py /opt/devkit/custom-skills/_lib/process_execution.py
# Existing browser helpers are available on demand; native Hermes handles browser policy.
COPY --chmod=0755 scripts/browser_dialog_trace.py /opt/devkit/bin/browser_dialog_trace.py
COPY --chmod=0755 scripts/browser_verification_evidence.py /opt/devkit/bin/browser_verification_evidence.py
COPY --chmod=0755 scripts/browser_runtime_adapter.py /opt/devkit/bin/browser_runtime_adapter.py
COPY scripts/ui_runtime /opt/devkit/bin/ui_runtime
COPY custom-skills/_lib/process_execution.py /opt/devkit/bin/devkit_process_execution.py
COPY --chmod=0755 scripts/probe_managed_dialog.py /opt/devkit/bin/probe_managed_dialog.py
COPY --chmod=0755 scripts/browser_dialog_fixture.py /opt/devkit/bin/browser_dialog_fixture.py
COPY --chmod=0755 scripts/managed_dialog_evidence.py /opt/devkit/bin/managed_dialog_evidence.py
COPY --chmod=0755 scripts/verify_browser_dialog_runtime.py /opt/devkit/bin/verify_browser_dialog_runtime.py
COPY --chmod=0755 scripts/verify_ui_browser_runtime.py /opt/devkit/bin/verify_ui_browser_runtime.py
ARG GIT_VERSION=2.55.0
ARG PNPM_VERSION=12.5.1

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        libssl-dev \
        libcurl4-gnutls-dev \
        libexpat1-dev \
        gettext \
        zlib1g-dev \
        libpcre2-dev \
        curl \
        ca-certificates \
        xz-utils \
        unzip \
        zip \
        less \
        util-linux \
        gh \
    && curl -fsSL \
        "https://www.kernel.org/pub/software/scm/git/git-${GIT_VERSION}.tar.xz" \
        -o /tmp/git.tar.xz \
    && mkdir -p /tmp/git-src \
    && tar -xJf /tmp/git.tar.xz -C /tmp/git-src --strip-components=1 \
    && cd /tmp/git-src \
    && make NO_RUST=1 prefix=/usr/local all \
    && make NO_RUST=1 prefix=/usr/local install \
    && git config --system worktree.useRelativePaths true \
    && rm -rf /tmp/git-src /tmp/git.tar.xz \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

COPY --from=jdk8 /opt/java/openjdk /opt/jdks/temurin-8
COPY --from=jdk17 /opt/java/openjdk /opt/jdks/temurin-17
COPY --from=jdk21 /opt/java/openjdk /opt/jdks/temurin-21

ENV JAVA_HOME_8=/opt/jdks/temurin-8
ENV JAVA_HOME_17=/opt/jdks/temurin-17
ENV JAVA_HOME_21=/opt/jdks/temurin-21
ENV JAVA_HOME=/opt/jdks/temurin-17
ENV PATH="/opt/jdks/temurin-17/bin:${PATH}"

ENV HERMES_GRADLE_ROOT=/opt/data/gradle
ENV HERMES_GRADLE_USER_HOME=/opt/data/gradle/user-home
ENV HERMES_GRADLE_DIST_ROOT=/opt/data/gradle/distributions
ENV HERMES_GRADLE_DOWNLOAD_ROOT=/opt/data/gradle/downloads
ENV HERMES_GRADLE_LOCK_ROOT=/opt/data/gradle/locks
ENV HERMES_GRADLE_PROJECT_CACHE_ROOT=/opt/data/gradle/project-cache
ENV GRADLE_USER_HOME=/opt/data/gradle/user-home

ENV HERMES_MAVEN_ROOT=/opt/data/maven
ENV HERMES_MAVEN_BUILD_ROOT=/opt/data/maven/builds
ENV HERMES_MAVEN_EXTENSION_ROOT=/opt/data/maven/extensions
ENV HERMES_MAVEN_REPO_ROOT=/opt/data/maven/repository
ENV HERMES_MAVEN_DIST_ROOT=/opt/data/maven/distributions
ENV HERMES_MAVEN_DOWNLOAD_ROOT=/opt/data/maven/downloads
ENV HERMES_MAVEN_LOCK_ROOT=/opt/data/maven/locks

# Provide a baseline Node/npm toolchain without replacing Hermes upstream Node.
# Existing project runtime/version declarations take precedence.
COPY --from=devkit-node /usr/local/bin/node /opt/devkit/node/bin/node
COPY --from=devkit-node /usr/local/lib/node_modules/npm /opt/devkit/node/lib/node_modules/npm
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /opt/devkit/node/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /opt/devkit/node/bin/npx
# Standalone pnpm is a convenience for projects that use it. Never replace
# upstream pnpm unless the DevKit installation actually completed.
ENV PNPM_HOME=/opt/pnpm
ENV HERMES_NODE_ROOT=/opt/data/node
ENV PATH="/usr/local/bin:/opt/pnpm/bin:/opt/pnpm:${PATH}:/opt/devkit/node/bin"

RUN set -eu; \
    mkdir -p "$HERMES_NODE_ROOT" /opt/devkit/pnpm; \
    stage="$(mktemp -d)"; \
    touch "$stage/shrc"; \
    if curl -fsSL https://get.pnpm.io/install.sh -o "$stage/install.sh" \
       && env PNPM_VERSION="$PNPM_VERSION" PNPM_HOME=/opt/devkit/pnpm ENV="$stage/shrc" SHELL="$(command -v sh)" sh "$stage/install.sh" \
       && pnpm_target="$(find /opt/devkit/pnpm -type f -name pnpm -perm -111 | head -n 1)" \
       && test -n "$pnpm_target" && test -x "$pnpm_target"; then \
        ln -sf "$pnpm_target" /usr/local/bin/pnpm; \
    else \
        echo '[WARN] Optional standalone pnpm installation unavailable; existing upstream tooling retained' >&2; \
    fi; \
    rm -rf "$stage"

RUN ln -sf /opt/jdks/temurin-17/bin/java /usr/local/bin/java \
    && ln -sf /opt/jdks/temurin-17/bin/javac /usr/local/bin/javac

COPY --chmod=0755 scripts/hermes-java /usr/local/bin/hermes-java
COPY --chmod=0755 scripts/hermes-maven /usr/local/bin/hermes-maven
COPY scripts/maven-output-extension/HermesOutputLifecycleParticipant.java scripts/maven-output-extension/components.xml /usr/local/share/hermes-maven-output/
RUN tr -d '\r' < /usr/local/bin/hermes-maven > /tmp/hermes-maven \
    && cat /tmp/hermes-maven > /usr/local/bin/hermes-maven \
    && rm /tmp/hermes-maven
COPY scripts/hermes-diff-check.py /usr/local/lib/hermes-diff-check.py
RUN printf '%s\n' '#!/bin/sh' 'exec python3 /usr/local/lib/hermes-diff-check.py "$@"' > /usr/local/bin/hermes-diff-check \
    && chmod 0755 /usr/local/bin/hermes-diff-check

RUN set -eu; \
    hermes_target=""; \
    for candidate in \
      /opt/hermes/.venv/bin/hermes \
      /opt/hermes/bin/hermes \
      /opt/hermes-agent/.venv/bin/hermes \
      /opt/data/hermes-agent/.venv/bin/hermes \
      /root/.local/bin/hermes \
      /home/hermes/.local/bin/hermes; do \
      if [ -x "$candidate" ]; then \
        hermes_target="$candidate"; \
        break; \
      fi; \
    done; \
    if [ -z "$hermes_target" ]; then \
      echo "Hermes CLI executable was not found in the base image" >&2; \
      exit 1; \
    fi; \
    ln -sf "$hermes_target" /usr/local/bin/hermes

# Normalize ONLY the
# image-owned seed before Docker copies it to a brand-new volume. This RUN has
# no user volume mounted; production boot must never recursively chown user data.
RUN test -d /opt/data && test ! -L /opt/data \
    && chown -R hermes:hermes /opt/data
USER hermes
RUN /usr/local/bin/hermes --help >/dev/null

WORKDIR /workspace

USER root
