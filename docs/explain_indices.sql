-- Demostración de índices con EXPLAIN ANALYZE (antes / después).
-- Ejecutar:  docker compose exec -T postgres psql -U postgres -d appdb < docs/explain_indices.sql
--
-- Todo ocurre dentro de una transacción que termina en ROLLBACK: se cargan datos de volumen
-- de forma temporal y NO queda nada en la base (los datos originales se conservan).
BEGIN;

-- 1) Datos de volumen (temporales)
INSERT INTO cliente (numero_documento, codigo_tipo_documento, nombre_razon_social, direccion, correo)
SELECT '9' || LPAD(g::text, 7, '0'), 'DNI', 'Cliente ' || g, 'Dirección ' || g, 'c' || g || '@example.com'
FROM generate_series(1, 2000) g;

INSERT INTO factura (serie, correlativo, fecha_emision, numero_documento, codigo_empleado, codigo_sucursal, codigo_estado)
SELECT 'T001', g, DATE '2025-01-01' + (g % 730),
       '9' || LPAD((1 + g % 2000)::text, 7, '0'), 2, 1, 2
FROM generate_series(1, 60000) g;

INSERT INTO detalle_factura (id_factura, codigo_producto, cantidad, precio_aplicado)
SELECT f.id_factura, 'PROD-00' || (1 + (f.id_factura % 5)), 1, 10
FROM factura f WHERE f.serie = 'T001';

INSERT INTO producto (codigo, codigo_categoria, descripcion, tipo, precio_unitario, especificaciones)
SELECT 'X' || LPAD(g::text, 6, '0'), 1 + g % 5, 'Producto de carga ' || g, 'Bien', 10,
       jsonb_build_object('color', (ARRAY['rojo','azul','verde','negro'])[1 + g % 4], 'lote', g % 500)
       || CASE WHEN g % 1000 = 0 THEN '{"edicion_limitada": true}'::jsonb ELSE '{}'::jsonb END
FROM generate_series(1, 30000) g;

-- Se deshace todo: la base queda exactamente como estaba
ROLLBACK;
