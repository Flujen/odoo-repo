# Odoo with what the tests need and the official image does not bring: mypy, pylint and a
# browser. Only for .github/test.py.
FROM odoo:19.0
USER root
RUN pip3 install --no-cache-dir --break-system-packages websocket-client==1.9.2 \
  && pip3 install --no-cache-dir --break-system-packages --target /opt/lint mypy==2.5.0 pylint==4.2.1 \
  && pip3 install --no-cache-dir --break-system-packages --target /opt/playwright playwright==1.66.1
# Playwright only downloads Chromium, which Ubuntu does not package for containers
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/browsers
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
  && PYTHONPATH=/opt/playwright python3 -m playwright install --with-deps --no-shell chromium \
  && ln -s "$(find /opt/browsers -type f -name chrome)" /usr/local/bin/chromium \
  && chromium --version && rm -rf /var/lib/apt/lists/*
USER odoo
