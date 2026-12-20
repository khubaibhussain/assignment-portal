FROM jenkins/inbound-agent:latest

USER root
RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 python3-pip python3-venv git curl && \
    rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /usr/local/bin/agent-entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/agent-entrypoint.sh && chmod +x /usr/local/bin/agent-entrypoint.sh

USER jenkins
ENTRYPOINT ["/usr/local/bin/agent-entrypoint.sh"]
