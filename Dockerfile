FROM searxng/searxng:latest

RUN apk add --no-cache nginx

COPY settings.yml /etc/searxng/settings.yml
COPY nginx.conf /etc/nginx/nginx.conf
COPY start.sh /start.sh
RUN chmod +x /start.sh

ENTRYPOINT ["/start.sh"]
