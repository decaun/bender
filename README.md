# bender

## Chat backend (`services/messaging`)

Needs Kafka on `localhost:9092` (the server won't open its port without it).

    pip install -r requirements.txt
    python ws_server.py                  # WebSocket server on ws://localhost:8989
    faust -A consumer worker -l info     # optional: prints every message

## Frontend (`web`)

    npm ci
    npm start

On Node 17+ the bundled webpack 4 fails with `ERR_OSSL_EVP_UNSUPPORTED`. Set
`NODE_OPTIONS=--openssl-legacy-provider` before `npm start` or `npm run build`.
