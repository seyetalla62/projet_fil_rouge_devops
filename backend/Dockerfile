FROM node:22-alpine

WORKDIR /app

# Les dépendances d'abord : Docker réutilise cette couche tant que package*.json ne change pas
COPY package*.json ./
RUN npm ci --omit=dev

# Puis le code de l'application
COPY . .

ENV NODE_ENV=production
EXPOSE 5000

# Ne pas exécuter l'application en root
USER node

CMD ["node", "server.js"]
