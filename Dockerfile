# One Python image, used by the pipeline (Dagster) and by the chat API.
FROM python:3.12-slim
WORKDIR /app

# libraries first, so a code change does not reinstall everything
COPY script/requirements.txt script/pyproject.toml script/
# the local package (-e ./script) is skipped here, its code is not copied yet
RUN grep -v '^-e' script/requirements.txt > /tmp/libs.txt && pip install --no-cache-dir -r /tmp/libs.txt

COPY script/ script/
RUN pip install --no-cache-dir --no-deps -e ./script -e ./script/orchestration

# container versions of the two files that are not in git
COPY docker/config.py script/framework/config.py
COPY script/dbt/profiles.example.yml script/dbt/profiles.yml

COPY docker/init.sh /app/init.sh
RUN sed -i 's/\r$//' /app/init.sh && mkdir -p /dagster_home
ENV DAGSTER_HOME=/dagster_home PYTHONUNBUFFERED=1
