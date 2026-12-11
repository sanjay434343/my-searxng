FROM searxng/searxng:latest

COPY settings.yml /etc/searxng/settings.yml
COPY cors_proxy.py /cors_proxy.py
COPY start.sh /start.sh
RUN chmod +x /start.sh

ENTRYPOINT ["/start.sh"]
