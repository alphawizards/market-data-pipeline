FROM public.ecr.aws/lambda/python:3.11

WORKDIR /var/task

COPY requirements-lambda.txt .
RUN pip install --no-cache-dir -r requirements-lambda.txt

COPY src/ ./src/
COPY lambda/handler.py .

ENV PYTHONPATH=/var/task

CMD ["handler.handler"]
