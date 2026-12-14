FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 VERITY_HOME=/data
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY verity ./verity
RUN useradd -m app && mkdir /data && chown app /data
USER app
RUN python -m verity train
VOLUME /data
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/api/health')"
CMD ["python", "-m", "verity", "serve", "--host", "0.0.0.0", "--port", "8000"]
