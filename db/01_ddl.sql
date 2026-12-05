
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
