FROM jenkins/inbound-agent:latest

USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      python3 python3-pip python3-venv git curl ca-certificates gnupg && \
    install -m 0755 -d /etc/apt/keyrings && \
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg && \
    chmod a+r /etc/apt/keyrings/docker.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
      > /etc/apt/sources.list.d/docker.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends docker-ce-cli docker-compose-plugin && \
    git config --system --add safe.directory '*' && \
    rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /usr/local/bin/agent-entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/agent-entrypoint.sh && chmod +x /usr/local/bin/agent-entrypoint.sh

USER root
ENTRYPOINT ["/usr/local/bin/agent-entrypoint.sh"]
