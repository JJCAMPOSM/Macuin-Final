-- Añade imagen de referencia al catálogo (ejecutar en bases ya existentes)
ALTER TABLE productos ADD COLUMN IF NOT EXISTS imagen_url VARCHAR(512);
