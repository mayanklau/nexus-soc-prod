FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir httpx==0.27.2
COPY attack.py /app/attack.py
CMD ["python","/app/attack.py"]
