# Chassis lab: the runtime, dependencies and design kit come pre-built in {{chassis_image}}
# (scripts/chassis.py ensure). Inject the flag per run:
#   docker build -t {{slug}} .
#   docker run -d --name {{slug}} -p 127.0.0.1:3000:3000 -e LAB_FLAG="FLAG{...}" {{slug}}
# Control build for the oracle (never deployed to players):
#   docker build --build-arg LAB_VARIANT=secure -t {{slug}}:secure .

ARG CHASSIS_IMAGE={{chassis_image}}
FROM ${CHASSIS_IMAGE} AS build
ARG LAB_VARIANT=vulnerable
WORKDIR /lab
COPY src ./src
RUN node /chassis/bin/select-variant.js src/slots "$LAB_VARIANT"

FROM ${CHASSIS_IMAGE}
WORKDIR /lab
COPY --from=build --chown=node:node /lab/src ./src
COPY --chown=node:node public ./public
USER node
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s \
  CMD node -e "require('http').get('http://127.0.0.1:'+process.env.APP_PORT+'/healthz',r=>process.exit(r.statusCode===200?0:1)).on('error',()=>process.exit(1))"
CMD ["node", "/chassis/lib/server.js", "/lab/src/app.js"]
