FROM node:22-alpine
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Rewrites bake API_INTERNAL_URL at build time; NEXT_PUBLIC_* are inlined for the client.
ARG API_INTERNAL_URL=http://localhost:8000
ARG NEXT_PUBLIC_SITE_URL=http://localhost:3000
ARG NEXT_PUBLIC_APP_URL=http://localhost:3000
# Local/demo guest Map Home only — leave empty for Contabo images.
ARG NEXT_PUBLIC_ALLOW_DEV_PREVIEW=
ENV API_INTERNAL_URL=$API_INTERNAL_URL \
    NEXT_PUBLIC_SITE_URL=$NEXT_PUBLIC_SITE_URL \
    NEXT_PUBLIC_APP_URL=$NEXT_PUBLIC_APP_URL \
    NEXT_PUBLIC_ALLOW_DEV_PREVIEW=$NEXT_PUBLIC_ALLOW_DEV_PREVIEW

RUN npm run build

ENV NODE_ENV=production
ENV PORT=3000
EXPOSE 3000
CMD ["npm", "run", "start"]
