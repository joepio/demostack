FROM python:3.13-slim-bookworm
RUN mkdir /bewijs && chown 65534:65534 /bewijs
COPY fixture.py /app/fixture.py
USER 65534:65534
CMD ["python", "-B", "/app/fixture.py", "0.0.0.0"]
