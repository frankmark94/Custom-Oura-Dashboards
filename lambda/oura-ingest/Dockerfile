# AWS Lambda container image for Oura data ingestion
# Based on official AWS Python Lambda base image

FROM public.ecr.aws/lambda/python:3.12

# Install system dependencies for PostgreSQL
RUN yum -y install postgresql15 && yum clean all

# Set working directory
WORKDIR ${LAMBDA_TASK_ROOT}

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ${LAMBDA_TASK_ROOT}/app/
COPY sql/ ${LAMBDA_TASK_ROOT}/sql/

# Lambda handler
CMD ["app.handler.handler"]
