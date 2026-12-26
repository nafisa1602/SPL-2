# Database tables

Made from the code by `python -m app.show_tables`. Do not edit by hand.

## 1.1 Login and user management

### roles

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(50) | unique | no |

### users

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) |  | no |
| email | VARCHAR(254) | unique | no |
| phone | VARCHAR(20) |  | yes |
| password_hash | VARCHAR(255) |  | no |
| role_id | INTEGER | FK → roles | no |
| client_id | INTEGER | FK → clients | yes |
| is_active | BOOLEAN |  | no |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |

### audit_logs

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| user_id | INTEGER | FK → users | yes |
| action | VARCHAR(10) |  | no |
| table_name | VARCHAR(50) |  | no |
| record_id | INTEGER |  | no |
| old_value | JSON |  | yes |
| new_value | JSON |  | yes |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |

## 1.2 Order management, with the basic records it needs

### clients

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| company_name | VARCHAR(120) | unique | no |
| country | VARCHAR(120) |  | no |
| contact_person | VARCHAR(120) |  | yes |
| email | VARCHAR(254) |  | yes |

### suppliers

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) | unique | no |
| country | VARCHAR(120) |  | no |

### units

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(50) | unique | no |

### materials

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) |  | no |
| category | VARCHAR(50) |  | no |
| unit_id | INTEGER | FK → units | no |
| hs_code | VARCHAR(12) |  | yes |

### styles

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| style_no | VARCHAR(50) | unique | no |
| description | VARCHAR(255) |  | no |
| smv | NUMERIC(14, 3) |  | yes |
| hs_code | VARCHAR(12) |  | yes |

### bom_items

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| style_id | INTEGER | FK → styles | no |
| material_id | INTEGER | FK → materials | no |
| consumption | NUMERIC(14, 3) |  | no |
| consumption_basis | VARCHAR(50) |  | no |
| shrinkage_percent | NUMERIC(6, 3) |  | no |

### orders

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_no | VARCHAR(50) | unique | no |
| client_id | INTEGER | FK → clients | no |
| style_id | INTEGER | FK → styles | no |
| sales_contract_id | INTEGER | FK → sales_contracts | yes |
| unit_price | NUMERIC(12, 4) |  | no |
| currency | VARCHAR(3) |  | no |
| delivery_date | DATE |  | no |
| status | VARCHAR(50) |  | no |
| created_by | INTEGER | FK → users | no |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |

### order_items

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_id | INTEGER | FK → orders | no |
| size | VARCHAR(50) |  | no |
| colour | VARCHAR(50) |  | no |
| pieces | INTEGER |  | no |

### order_status_history

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_id | INTEGER | FK → orders | no |
| old_status | VARCHAR(50) |  | yes |
| new_status | VARCHAR(50) |  | no |
| changed_by | INTEGER | FK → users | no |
| changed_at | TIMESTAMP WITH TIME ZONE |  | no |

## 1.3 Costing and quotation

### order_costings

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_id | INTEGER | FK → orders | no |
| version | INTEGER |  | no |
| unit_price | NUMERIC(12, 4) |  | no |
| pieces | INTEGER |  | no |
| wash_per_dozen | NUMERIC(12, 4) |  | no |
| cm_method | VARCHAR(50) |  | no |
| cm_per_dozen | NUMERIC(12, 4) |  | yes |
| smv | NUMERIC(14, 3) |  | yes |
| cost_per_minute | NUMERIC(12, 4) |  | yes |
| efficiency_percent | NUMERIC(6, 3) |  | yes |
| additional_percent | NUMERIC(6, 3) |  | no |
| exchange_rate_used | NUMERIC(12, 6) |  | no |
| planned_cost | NUMERIC(14, 2) |  | no |
| planned_profit | NUMERIC(14, 2) |  | no |
| status | VARCHAR(50) |  | no |
| comment | VARCHAR(500) |  | yes |
| created_by | INTEGER | FK → users | no |
| approved_by | INTEGER | FK → users | yes |
| approved_at | TIMESTAMP WITH TIME ZONE |  | yes |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |

### costing_lines

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| costing_id | INTEGER | FK → order_costings | no |
| material_id | INTEGER | FK → materials | yes |
| description | VARCHAR(120) |  | no |
| quantity | NUMERIC(14, 3) |  | no |
| price | NUMERIC(12, 4) |  | no |
| price_basis | VARCHAR(50) |  | no |
| amount | NUMERIC(14, 2) |  | no |

### quotations

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| quotation_no | VARCHAR(50) | unique | no |
| costing_id | INTEGER | FK → order_costings, unique | no |
| status | VARCHAR(50) |  | no |
| sent_at | TIMESTAMP WITH TIME ZONE |  | no |
| answered_at | TIMESTAMP WITH TIME ZONE |  | yes |

## 1.4 Purchase and inventory

### sales_contracts

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| contract_no | VARCHAR(50) | unique | no |
| client_id | INTEGER | FK → clients | no |
| contract_date | DATE |  | no |
| value | NUMERIC(14, 2) |  | no |
| currency | VARCHAR(3) |  | no |
| credit_days | INTEGER |  | no |

### letters_of_credit

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| lc_no | VARCHAR(50) | unique | no |
| supplier_id | INTEGER | FK → suppliers | no |
| sales_contract_id | INTEGER | FK → sales_contracts | yes |
| issue_date | DATE |  | no |
| value | NUMERIC(14, 2) |  | no |
| currency | VARCHAR(3) |  | no |
| credit_days | INTEGER |  | no |
| interest_percent | NUMERIC(6, 3) |  | no |
| payment_due_date | DATE |  | yes |

### purchase_orders

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| po_no | VARCHAR(50) | unique | no |
| supplier_id | INTEGER | FK → suppliers | no |
| order_id | INTEGER | FK → orders | yes |
| lc_id | INTEGER | FK → letters_of_credit | yes |
| order_date | DATE |  | no |
| currency | VARCHAR(3) |  | no |
| exchange_rate_used | NUMERIC(12, 6) |  | no |
| freight | NUMERIC(14, 2) |  | no |
| is_bonded | BOOLEAN |  | no |

### purchase_order_items

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| purchase_order_id | INTEGER | FK → purchase_orders | no |
| material_id | INTEGER | FK → materials | no |
| colour | VARCHAR(50) |  | yes |
| quantity | NUMERIC(14, 3) |  | no |
| price | NUMERIC(12, 4) |  | no |

### goods_receipts

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| receipt_no | VARCHAR(50) | unique | no |
| purchase_order_id | INTEGER | FK → purchase_orders | no |
| received_date | DATE |  | no |
| received_by | INTEGER | FK → users | no |

### goods_receipt_items

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| goods_receipt_id | INTEGER | FK → goods_receipts | no |
| purchase_order_item_id | INTEGER | FK → purchase_order_items | no |
| quantity | NUMERIC(14, 3) |  | no |

### stock_movements

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| material_id | INTEGER | FK → materials | no |
| order_id | INTEGER | FK → orders | yes |
| movement_type | VARCHAR(50) |  | no |
| quantity | NUMERIC(14, 3) |  | no |
| unit_cost | NUMERIC(12, 4) |  | no |
| created_by | INTEGER | FK → users | no |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |

## 1.5 Production and overhead

### production_lines

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) | unique | no |

### production_entries

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_id | INTEGER | FK → orders | no |
| line_id | INTEGER | FK → production_lines | no |
| stage | VARCHAR(50) |  | no |
| work_date | DATE |  | no |
| output_pieces | INTEGER |  | no |
| rejected_pieces | INTEGER |  | no |
| reworked_pieces | INTEGER |  | no |
| operators | INTEGER |  | no |
| minutes_per_operator | INTEGER |  | no |
| entered_by | INTEGER | FK → users | no |

### labour_rates

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| cost_per_minute | NUMERIC(12, 4) |  | no |
| valid_from | DATE | unique | no |

### overhead_expenses

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| month | DATE |  | no |
| expense_type | VARCHAR(50) |  | no |
| amount | NUMERIC(14, 2) |  | no |

## 1.6 Export and payment

### shipments

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| invoice_no | VARCHAR(50) | unique | no |
| order_id | INTEGER | FK → orders | no |
| invoice_date | DATE |  | no |
| transport_mode | VARCHAR(50) |  | no |
| bill_of_lading_date | DATE |  | yes |
| credit_days | INTEGER |  | no |
| cartons | INTEGER |  | no |
| net_weight_kg | NUMERIC(14, 3) |  | no |
| gross_weight_kg | NUMERIC(14, 3) |  | no |
| volume_cbm | NUMERIC(14, 3) |  | no |
| hs_code | VARCHAR(12) |  | yes |

### shipment_items

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| shipment_id | INTEGER | FK → shipments | no |
| order_item_id | INTEGER | FK → order_items | no |
| pieces | INTEGER |  | no |

### payments

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| shipment_id | INTEGER | FK → shipments | no |
| received_date | DATE |  | no |
| amount | NUMERIC(14, 2) |  | no |
| currency | VARCHAR(3) |  | no |
| exchange_rate_used | NUMERIC(12, 6) |  | no |
| amount_bdt | NUMERIC(14, 2) |  | no |
| interest_bdt | NUMERIC(14, 2) |  | no |
| entered_by | INTEGER | FK → users | no |

### tax_rules

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) |  | no |
| rule_type | VARCHAR(50) |  | no |
| percent | NUMERIC(6, 3) |  | no |
| valid_from | DATE |  | no |
| valid_to | DATE |  | yes |

## 1.7 Market data and forecast

### data_sources

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(120) | unique | no |
| url | VARCHAR(500) |  | no |

### crawl_runs

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| source_id | INTEGER | FK → data_sources | no |
| status | VARCHAR(50) |  | no |
| message | VARCHAR(500) |  | yes |
| started_at | TIMESTAMP WITH TIME ZONE |  | no |

### exchange_rates

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| currency | VARCHAR(3) |  | no |
| rate_date | DATE |  | no |
| rate_bdt | NUMERIC(12, 6) |  | no |
| crawl_run_id | INTEGER | FK → crawl_runs | yes |

### market_prices

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| item | VARCHAR(50) |  | no |
| price_date | DATE |  | no |
| price | NUMERIC(12, 4) |  | no |
| currency | VARCHAR(3) |  | no |
| crawl_run_id | INTEGER | FK → crawl_runs | yes |

## 1.8 Cost tracking and reports

### cost_types

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| name | VARCHAR(50) | unique | no |
| cost_group | VARCHAR(50) |  | no |

### order_cost_entries

| Column | Type | Key | Can be empty |
|---|---|---|---|
| id | INTEGER | PK | no |
| order_id | INTEGER | FK → orders | no |
| cost_type_id | INTEGER | FK → cost_types | no |
| cost_date | DATE |  | no |
| amount_bdt | NUMERIC(14, 2) |  | no |
| source_table | VARCHAR(50) |  | no |
| source_id | INTEGER |  | no |
| note | VARCHAR(255) |  | yes |
| created_at | TIMESTAMP WITH TIME ZONE |  | no |
