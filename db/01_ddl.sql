
-- Sistema de Gestión y Emisión de Facturas
-- Diseño físico (DDL) en PostgreSQL: 15 tablas


-- Limpieza para poder volver a ejecutar el script

DROP TABLE IF EXISTS nota_credito    CASCADE;
DROP TABLE IF EXISTS pago            CASCADE;
DROP TABLE IF EXISTS detalle_factura CASCADE;
DROP TABLE IF EXISTS factura         CASCADE;
DROP TABLE IF EXISTS inventario      CASCADE;
DROP TABLE IF EXISTS producto        CASCADE;
DROP TABLE IF EXISTS empleado        CASCADE;
DROP TABLE IF EXISTS cliente         CASCADE;
DROP TABLE IF EXISTS metodo_pago     CASCADE;
DROP TABLE IF EXISTS estado_factura  CASCADE;
DROP TABLE IF EXISTS proveedor       CASCADE;
DROP TABLE IF EXISTS categoria       CASCADE;
DROP TABLE IF EXISTS sucursal        CASCADE;
DROP TABLE IF EXISTS rol             CASCADE;
DROP TABLE IF EXISTS tipo_documento  CASCADE;


-- Tablas independientes (catálogos)

CREATE TABLE tipo_documento (
    codigo      VARCHAR(10) NOT NULL,
    descripcion VARCHAR(50) NOT NULL,
    longitud    SMALLINT    NOT NULL,
    CONSTRAINT pk_tipo_documento PRIMARY KEY (codigo),
    CONSTRAINT ck_tipo_documento_longitud CHECK (longitud > 0)
);

CREATE TABLE rol (
    codigo_rol  SMALLSERIAL,
    nombre      VARCHAR(30) NOT NULL,
    descripcion VARCHAR(100),
    CONSTRAINT pk_rol PRIMARY KEY (codigo_rol),
    CONSTRAINT uk_rol_nombre UNIQUE (nombre)
);

CREATE TABLE sucursal (
    codigo_sucursal SERIAL,
    nombre          VARCHAR(60)  NOT NULL,
    direccion       VARCHAR(150) NOT NULL,
    telefono        VARCHAR(20),
    CONSTRAINT pk_sucursal PRIMARY KEY (codigo_sucursal)
);

CREATE TABLE categoria (
    codigo_categoria SMALLSERIAL,
    nombre           VARCHAR(60) NOT NULL,
    descripcion      VARCHAR(150),
    CONSTRAINT pk_categoria PRIMARY KEY (codigo_categoria),
    CONSTRAINT uk_categoria_nombre UNIQUE (nombre)
);

CREATE TABLE proveedor (
    ruc          CHAR(11)     NOT NULL,
    razon_social VARCHAR(120) NOT NULL,
    direccion    VARCHAR(150) NOT NULL,
    correo       VARCHAR(100) NOT NULL,
    telefono     VARCHAR(20),
    CONSTRAINT pk_proveedor PRIMARY KEY (ruc)
);
-- Tabla estado_factura
CREATE TABLE estado_factura (
    codigo_estado SMALLSERIAL,
    nombre VARCHAR(50) NOT NULL,
    CONSTRAINT pk_estado_factura PRIMARY KEY (codigo_estado)
);

--  Tabla metodo_pago
CREATE TABLE metodo_pago (
    codigo_metodo SMALLSERIAL,
    nombre VARCHAR(50) NOT NULL,
    CONSTRAINT pk_metodo_pago PRIMARY KEY (codigo_metodo)
);

-- Tabla cliente
CREATE TABLE cliente (
    numero_documento VARCHAR(20) NOT NULL,
    codigo_tipo_documento VARCHAR(10) NOT NULL,
    nombre_razon_social VARCHAR(150) NOT NULL,
    direccion VARCHAR(150) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    telefono VARCHAR(20),
    estado VARCHAR(20) NOT NULL DEFAULT 'Activo',
    CONSTRAINT pk_cliente PRIMARY KEY (numero_documento),
    CONSTRAINT ck_cliente_estado CHECK (estado IN ('Activo', 'Inactivo')),
    CONSTRAINT fk_cliente_tipo_doc FOREIGN KEY (codigo_tipo_documento) REFERENCES tipo_documento(codigo)
);

-- Tabla empleado
CREATE TABLE empleado (
    codigo_empleado SERIAL,
    codigo_rol SMALLINT NOT NULL,
    codigo_sucursal INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    CONSTRAINT pk_empleado PRIMARY KEY (codigo_empleado),
    CONSTRAINT fk_empleado_rol FOREIGN KEY (codigo_rol) REFERENCES rol(codigo_rol),
    CONSTRAINT fk_empleado_sucursal FOREIGN KEY (codigo_sucursal) REFERENCES sucursal(codigo_sucursal)
);

-- Tabla producto
CREATE TABLE producto (
    codigo VARCHAR(20) NOT NULL,
    codigo_categoria SMALLINT NOT NULL,
    ruc_proveedor CHAR(11),
    descripcion VARCHAR(150) NOT NULL,
    tipo VARCHAR(20) NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'Activo',
    -- Módulo híbrido: atributos propios de cada tipo de producto (RAM, material, peso...)
    especificaciones JSONB NOT NULL DEFAULT '{}'::jsonb,
    CONSTRAINT pk_producto PRIMARY KEY (codigo),
    CONSTRAINT ck_producto_precio CHECK (precio_unitario >= 0),
    CONSTRAINT ck_producto_tipo   CHECK (tipo IN ('Bien', 'Servicio')),
    CONSTRAINT ck_producto_estado CHECK (estado IN ('Activo', 'Inactivo')),
    CONSTRAINT fk_producto_categoria FOREIGN KEY (codigo_categoria) REFERENCES categoria(codigo_categoria),
    -- Si se elimina un proveedor, el producto se conserva sin proveedor (SET NULL)
    CONSTRAINT fk_producto_proveedor FOREIGN KEY (ruc_proveedor) REFERENCES proveedor(ruc) ON DELETE SET NULL
);
-- Índice GIN: acelera las búsquedas con @> y ? sobre especificaciones
CREATE INDEX idx_producto_especificaciones ON producto USING GIN (especificaciones);
-----------------------------------------------
--tabla inventario
CREATE TABLE inventario (
    codigo_producto     VARCHAR(20) NOT NULL,
    codigo_sucursal     INTEGER NOT NULL,
    cantidad_disponible INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_disponible >= 0),
    stock_minimo        INTEGER NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
    CONSTRAINT pk_inventario PRIMARY KEY (codigo_producto, codigo_sucursal),
    CONSTRAINT fk_inventario_producto
        FOREIGN KEY (codigo_producto)
        REFERENCES producto (codigo),
    CONSTRAINT fk_inventario_sucursal 
        FOREIGN KEY (codigo_sucursal) 
        REFERENCES sucursal (codigo_sucursal) 
        ON DELETE CASCADE
);
--tabla factura
CREATE TABLE factura (
    id_factura    SERIAL,
    serie         VARCHAR(10) NOT NULL,
    correlativo   INTEGER NOT NULL,
    fecha_emision DATE NOT NULL DEFAULT CURRENT_DATE,
    observacion   TEXT,
    numero_documento VARCHAR(20) NOT NULL,
    codigo_empleado  INTEGER NOT NULL,
    codigo_sucursal  INTEGER NOT NULL,
    codigo_estado    SMALLINT NOT NULL,
    CONSTRAINT pk_factura PRIMARY KEY (id_factura),
    CONSTRAINT uk_factura_numero UNIQUE (serie, correlativo),
    CONSTRAINT ck_factura_correlativo CHECK (correlativo > 0),
    CONSTRAINT fk_factura_cliente FOREIGN KEY (numero_documento) REFERENCES cliente (numero_documento),
    CONSTRAINT fk_factura_empleado FOREIGN KEY (codigo_empleado) REFERENCES empleado (codigo_empleado),
    CONSTRAINT fk_factura_sucursal FOREIGN KEY (codigo_sucursal) REFERENCES sucursal (codigo_sucursal),
    CONSTRAINT fk_factura_estado FOREIGN KEY (codigo_estado) REFERENCES estado_factura (codigo_estado)
);


--tabla detalle_factura
CREATE TABLE detalle_factura (
    id_factura      INTEGER NOT NULL,
    codigo_producto VARCHAR(20) NOT NULL,
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    precio_aplicado NUMERIC(10, 2) NOT NULL CHECK (precio_aplicado >= 0),
    CONSTRAINT pk_detalle_factura PRIMARY KEY (id_factura, codigo_producto),
    CONSTRAINT fk_detalle_factura 
        FOREIGN KEY (id_factura) 
        REFERENCES factura (id_factura) 
        ON DELETE CASCADE,
    CONSTRAINT fk_detalle_producto
        FOREIGN KEY (codigo_producto)
        REFERENCES producto (codigo)
);
--tabla nota_credito
CREATE TABLE nota_credito (
    id_nota_credito SERIAL,
    numero          VARCHAR(20) NOT NULL,
    fecha_emision   DATE NOT NULL DEFAULT CURRENT_DATE,
    motivo          TEXT NOT NULL,
    monto           NUMERIC(10, 2) NOT NULL CHECK (monto > 0),
    id_factura      INTEGER NOT NULL,
    CONSTRAINT pk_nota_credito PRIMARY KEY (id_nota_credito),
    CONSTRAINT uk_nota_credito_numero UNIQUE (numero),
    CONSTRAINT fk_nota_credito_factura FOREIGN KEY (id_factura) REFERENCES factura (id_factura)
);
--tabla pago
CREATE TABLE pago (
    id_pago     SERIAL,
    numero_pago VARCHAR(20) NOT NULL,
    fecha_pago  DATE NOT NULL DEFAULT CURRENT_DATE,
    monto       NUMERIC(10, 2) NOT NULL CHECK (monto > 0),
    referencia  VARCHAR(100),
    id_factura    INTEGER NOT NULL,
    codigo_metodo SMALLINT NOT NULL,
    CONSTRAINT pk_pago PRIMARY KEY (id_pago),
    CONSTRAINT uk_pago_numero UNIQUE (numero_pago),
    CONSTRAINT fk_pago_factura FOREIGN KEY (id_factura) REFERENCES factura (id_factura),
    CONSTRAINT fk_pago_metodo FOREIGN KEY (codigo_metodo) REFERENCES metodo_pago (codigo_metodo)
);


-- Índices B-tree: PostgreSQL no indexa automáticamente las columnas de clave foránea
CREATE INDEX idx_factura_cliente ON factura (numero_documento);  -- facturas de un cliente
CREATE INDEX idx_factura_fecha   ON factura (fecha_emision);     -- reportes por rango de fechas

-- Documentación (COMMENT ON)

COMMENT ON TABLE tipo_documento  IS 'Tipos de documento de identidad de los clientes (DNI, RUC).';
COMMENT ON TABLE rol             IS 'Roles que pueden tener los empleados.';
COMMENT ON TABLE sucursal        IS 'Sucursales de la empresa.';
COMMENT ON TABLE categoria       IS 'Categorías del catálogo de productos y servicios.';
COMMENT ON TABLE proveedor       IS 'Proveedores que suministran productos.';

-- Datos iniciales de los catálogos

INSERT INTO tipo_documento (codigo, descripcion, longitud) VALUES
    ('DNI', 'Documento Nacional de Identidad', 8),
    ('RUC', 'Registro Único de Contribuyentes', 11),
    ('CE',  'Carné de Extranjería', 9);
