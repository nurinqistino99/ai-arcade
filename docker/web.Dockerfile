# The Nuxt 4 page. Step 1 builds it; step 2 keeps only the built server (.output), without the build tools.
FROM node:26-slim AS build
WORKDIR /web
COPY web/package.json web/package-lock.json ./
# --ignore-scripts: "nuxt prepare" runs later, in the build, once the source files are copied in.
RUN npm ci --ignore-scripts
COPY web/ ./
RUN npm run build

FROM node:26-slim
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3100
WORKDIR /web
COPY --from=build /web/.output ./.output
# The image's own ordinary user, not root.
USER node
EXPOSE 3100
CMD ["node", ".output/server/index.mjs"]
