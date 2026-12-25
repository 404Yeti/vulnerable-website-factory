# Single-container lab. Build once; inject the flag per run:
#   docker build -t tideport-sqli .
#   docker run -d --name tideport -p 3000:3000 -e LAB_FLAG="FLAG{...}" tideport-sqli
# Control build for the oracle (never deployed to players):
#   docker build --build-arg LAB_VARIANT=secure -t tideport-sqli:secure .

FROM node:20-bookworm-slim AS build
ARG LAB_VARIANT=vulnerable
WORKDIR /app
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 make g++ \
 && rm -rf /var/lib/apt/lists/*
COPY package.json package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY src ./src
# Keep only the selected slot variant, under a neutral name; the final stage copies the result,
# so the other variant never reaches an image layer.
RUN test -f "src/slots/shipment-lookup.${LAB_VARIANT}.js" \
 && mv "src/slots/shipment-lookup.${LAB_VARIANT}.js" src/slots/shipment-lookup.js \
 && rm -f src/slots/shipment-lookup.*.js \
 && printf '%s\n' "'use strict';" "module.exports = { shipmentLookup: require('./shipment-lookup.js') };" > src/slots/index.js

FROM node:20-bookworm-slim
ENV NODE_ENV=production \
    APP_PORT=3000
WORKDIR /app
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/src ./src
COPY --chown=node:node package.json ./
COPY --chown=node:node public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD node -e "require('http').get('http://127.0.0.1:'+process.env.APP_PORT+'/healthz',r=>process.exit(r.statusCode===200?0:1)).on('error',()=>process.exit(1))"
CMD ["node", "src/server.js"]
