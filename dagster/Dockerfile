FROM python:3.11-slim

RUN pip install \
    dagster \
    dagster-postgres \
    dagster-docker


WORKDIR /opt/dagster/app
COPY pipeline/ /opt/dagster/app

EXPOSE 4000

HEALTHCHECK --timeout=1s --start-period=3s --interval=3s --retries=20 CMD ["dagster", "api", "grpc-health-check", "-p", "4000"]

CMD ["dagster", "code-server", "start", "-h", "0.0.0.0", "-p", "4000", "-f", "definitions.py"]