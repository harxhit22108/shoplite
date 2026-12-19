-- Runs exactly once, when the Postgres data volume is initialized,
-- as part of the official postgres image entrypoint.

CREATE TABLE IF NOT EXISTS products (
    id          BIGSERIAL PRIMARY KEY,
    name        TEXT        NOT NULL,
    description TEXT        NOT NULL DEFAULT '',
    price_cents INTEGER     NOT NULL CHECK (price_cents >= 0),
    stock       INTEGER     NOT NULL DEFAULT 0 CHECK (stock >= 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_products_name ON products (name);

INSERT INTO products (name, description, price_cents, stock) VALUES
    ('Aero Mug 350ml',     'Ceramic daily-driver mug, dishwasher safe.',        1499, 24),
    ('Trail Bottle 750ml', 'Recycled-steel bottle with leak-proof lid.',         1899, 40),
    ('Desk Lamp Pro',      'Dimmable warm-light lamp with USB-C charging.',      3499, 12),
    ('Linen Throw S',      'Stonewashed linen throw, 130x180 cm.',               2999, 18),
    ('Bamboo Cut Board',   'End-grain bamboo board, 30x40 cm.',                  1299, 30),
    ('Candle Trio',        'Soy candles: cedar, fig, and citrus. 3x45 g.',       2199, 25);
