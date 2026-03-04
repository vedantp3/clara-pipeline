# Stage 1: Install Python dependencies in a full Python image
FROM python:3.11-slim AS python-builder

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --target=/python-deps -r /tmp/requirements.txt

# Stage 2: Build the final n8n image with Python
FROM n8nio/n8n:latest

USER root

# Copy Python runtime and installed packages from the builder stage
COPY --from=python:3.11-slim /usr/local/bin/python3 /usr/local/bin/python3
COPY --from=python:3.11-slim /usr/local/lib/python3.11 /usr/local/lib/python3.11
COPY --from=python:3.11-slim /usr/local/lib/libpython3.11.so* /usr/local/lib/
COPY --from=python:3.11-slim /usr/lib/x86_64-linux-gnu/libffi* /usr/lib/x86_64-linux-gnu/
COPY --from=python:3.11-slim /lib/x86_64-linux-gnu/libz.so* /lib/x86_64-linux-gnu/

# Make the shared libraries discoverable
RUN ldconfig 2>/dev/null || true

# Copy the pip-installed packages
COPY --from=python-builder /python-deps /usr/local/lib/python3.11/site-packages

# Create a symlink for convenience
RUN ln -sf /usr/local/bin/python3 /usr/local/bin/python

USER node
