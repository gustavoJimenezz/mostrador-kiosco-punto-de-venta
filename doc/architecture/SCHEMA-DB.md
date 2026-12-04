erDiagram
    store_settings {
        int id PK
        string business_mode "SIMPLE | VARIANTS | WEIGHTED"
        datetime updated_at
    }

    users {
        int id PK
        string name "VARCHAR(100)"
        enum role "user_role_enum"
        string pin_hash "VARCHAR(60) bcrypt"
        boolean is_active "default 1"
    }

    categories {
        int id PK
        string name UK "VARCHAR(100)"
        boolean is_active "default 1"
    }

    products {
        int id PK
        string name "VARCHAR(250) FULLTEXT"
        int category_id FK "nullable, ON DELETE SET NULL"
        boolean is_active "default 1 (soft delete)"
    }

    product_variants {
        int id PK
        int product_id FK "ON DELETE RESTRICT"
        string label "VARCHAR(150) default 'Estándar'"
        string barcode UK "VARCHAR(50) nullable"
        string unit "VARCHAR(10) default 'UN'"
        decimal current_cost "NUMERIC(12,2)"
        decimal margin_percent "NUMERIC(15,4)"
        decimal stock "NUMERIC(12,3) default 0.000"
        decimal min_stock "NUMERIC(12,3) default 0.000"
        boolean is_active "default 1 (soft delete)"
    }

    price_history {
        int id PK
        int variant_id FK "ON DELETE RESTRICT"
        decimal old_cost "NUMERIC(12,2)"
        decimal new_cost "NUMERIC(12,2)"
        datetime updated_at
    }

    stock_movements {
        int id PK
        int variant_id FK "ON DELETE RESTRICT"
        enum movement_type "SALE | SALE_CANCEL | RESTOCK | ADJUSTMENT"
        decimal quantity_delta "NUMERIC(12,3) (+ o -)"
        string note "VARCHAR(250) nullable"
        datetime created_at
    }

    payment_methods {
        int id PK
        string code UK "VARCHAR(30) CASH | DEBIT | TRANSFER..."
        string name "VARCHAR(80)"
        boolean is_active "default 1"
    }

    cash_closes {
        int id PK
        int user_id FK "usuario que abre/opera la caja"
        datetime opened_at
        datetime closed_at "nullable"
        decimal opening_amount "NUMERIC(12,2)"
        decimal closing_amount "nullable"
        decimal gross_profit_estimate "nullable"
        decimal total_cost_estimate "nullable"
    }

    cash_movements {
        int id PK
        int cash_close_id FK "ON DELETE RESTRICT"
        decimal amount "NUMERIC(12,2)"
        string description "VARCHAR(250)"
        datetime created_at
    }

    sales {
        char id PK "CHAR(36) UUID"
        int cash_close_id FK "ON DELETE RESTRICT"
        datetime timestamp
        decimal total_amount "NUMERIC(12,2) snapshot"
        boolean is_cancelled "default 0"
        datetime cancelled_at "nullable"
    }

    sale_payments {
        int id PK
        char sale_id FK "CHAR(36) ON DELETE RESTRICT"
        int payment_method_id FK "ON DELETE RESTRICT"
        decimal amount "NUMERIC(12,2)"
    }

    sale_items {
        int id PK
        char sale_id FK "CHAR(36) ON DELETE RESTRICT"
        int variant_id FK "ON DELETE RESTRICT"
        decimal quantity "NUMERIC(12,3)"
        decimal price_at_sale "NUMERIC(12,2) inmutable"
        decimal cost_at_sale "NUMERIC(12,2) inmutable"
    }

    categories |o--o{ products : "clasifica"
    products ||--|{ product_variants : "tiene presentaciones"
    product_variants ||--o{ price_history : "registra cambios de costo"
    product_variants ||--o{ stock_movements : "registra movimientos"
    product_variants ||--o{ sale_items : "se vende en"
    users ||--o{ cash_closes : "abre y opera"
    cash_closes ||--o{ sales : "agrupa"
    cash_closes ||--o{ cash_movements : "registra"
    sales ||--|{ sale_items : "contiene"
    sales ||--|{ sale_payments : "se cobra con"
    payment_methods ||--o{ sale_payments : "aplica en"
