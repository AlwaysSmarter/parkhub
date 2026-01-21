# Use official Odoo 17 image
FROM odoo:17

USER root
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    libldap2-dev \
    libsasl2-dev \
    libssl-dev
# Install wkhtmltopdf (patched version with Qt for PDF export)
RUN apt-get update && \
    apt-get install -y \
      wkhtmltopdf \
      xfonts-75dpi \
      xfonts-base

# Install additional Python dependencies (optional)
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir -r /tmp/requirements.txt
RUN pip3 install PyJWT
RUN pip3 install shapely

# Copy your configuration file
COPY conf/odoo.conf /etc/odoo/odoo.conf

# Copy custom modules
COPY extraaddonsparkhub /mnt/custom_addons

# Update permissions (very important)
RUN chown -R odoo:odoo /mnt/custom_addons /etc/odoo/odoo.conf

# Set custom addons path (default + custom)
ENV ADDONS_PATH="/mnt/extra-addons,/mnt/custom_addons"

USER odoo