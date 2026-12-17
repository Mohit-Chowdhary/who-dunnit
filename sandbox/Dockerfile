# The container that player code runs in. The limits are set when it starts, in containers.py.
FROM python:3.13-slim
COPY runner.py /runner.py
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["python", "-I", "-B", "/runner.py"]
