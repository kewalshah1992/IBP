# S&OP demo data: Ostrand Home

Dummy data for the demand-response S&OP pilot demo: one table for each of the 80 data sets the client would supply (see the data-set list in the Vera IBP Project), plus the plant's current schedule as a starting point. The company is fictional and sized like the client. Every ID matches across tables, and eight problems are planted for the demo to find.

## Make it

```
make sop-data
```

On Windows, from the repository folder:

```
.venv\Scripts\python -m vera_ekg.sop
```

It takes about 40 seconds and writes, under `data/sop/` (not committed):

| File | What it is |
|---|---|
| `data/sop/sop.duckdb` | Every table in one database file, plus `_catalog` describing each one |
| `data/sop/csv/<domain>/<table>.csv` | Every table as CSV, one folder per domain (product, network, customer, inventory, supplier, factory, finance, planning, governance) |
| `data/sop/README.md` | Each table with its description, row count and columns |
| `data/sop/stories.json` | The planted stories and their expected answers |

The same code always produces the same data, so a demo built on it behaves the same every time. Open the files the same ways as the knowledge-graph export ([data.md](data.md)): Excel for the CSVs, DBeaver or Python for the database file.

## The company

| | Ostrand Home (dummy) | Client |
|---|---|---|
| Regions | 6: North America (home), Latin America, Europe, UK and Ireland, Asia Pacific, Middle East and Africa | 6 |
| ERPs | 4 regional instances: SAP ECC (NA), Oracle EBS (LA), SAP ECC (EU and UK), Dynamics 365 (AP and ME) | 4, one global from April 2028 |
| SKUs | About 2,250 live: 12 families of small appliances in regional voltage and plug variants and colors, plus 60 retailer-exclusive bundles | About 2,300 |
| Volume | About 8.4 million units shipped in the last 52 weeks | About 8.6 million a year |
| Contract manufacturers | 12 (China, Vietnam, Thailand, India, Mexico), about 1,070 SKU-location combinations they supply | 11 to 12, 850 to 1,000+ |
| Factory | One plant in Querétaro, Mexico, 20 assembly lines; component VMI hub in San Luis Potosí, about two hours away | About 20 lines, VMI hub two hours away |
| Home-region DCs | 3 (Columbus OH, Ontario CA, Dallas TX) | 3 |
| Customers | 74 sold-to accounts with 124 ship-tos; the 10 largest NA retailers share point-of-sale data; one DTC web store | |

The data is as of **Monday 4 January 2027** (2027-W01), the pilot start. History covers the past 52 weeks; the firm production window is 4 to 17 January; plans run 18 months ahead.

Every row coming from an ERP carries `source_erp` and its local key (`source_key`) in that ERP's own format, and `sku_crosswalk` and `mdm_crosswalk` map them to one global ID and to the future global ERP. Pilot regions are North America and Europe; Latin America, UK, Asia Pacific and Middle East send monthly production requests (`regional_production_request`).

## The planted stories

Each story is in `stories.json` with its IDs and expected numbers, and the tests check every one.

| Story | What the demo should find | Requirements | Where |
|---|---|---|---|
| **Priority SKU vs. export** | Crestmark Club raised order SO3999001 to 16,000 units of air fryer AF010-NA-BK for 13 January, inside the firm window. NA DCs hold about 2,600. The only lines that build it (L01, L04) are 98.5% loaded, L01 with 5,360 units of committed EU export production. | R4, R5, R2, R3 | `open_order`, `order_change_log`, `production_schedule`, `priority_commitment`, `inventory_on_hand` |
| **Lost sales vs. timing shifts** | At Northern Hearth in December, 5 SKUs were cancelled for no stock while the retailer's shelf stock hit zero (lost), and 5 others were pushed into January at the customer's request while shelf stock stayed high (timing). | R6, R7 | `unfilled_demand`, `order_change_log`, `retailer_inventory`, `pos_sales` |
| **Late container** | A container into the West DC was rolled over at Yantian: 9 days late. | R20, R14 | `in_transit`, `disruption_event` |
| **Supplier capacity limit** | Ningbo Ever-Rise can make 6,378 kettles in February (Lunar New Year) against 9,967 needed. Its sister supplier shares the same parent, so moving volume there doesn't spread the risk. | R15, R12 | `supplier_capacity`, `supplier_calendar`, `supplier` |
| **Quality hold** | A control-board lot covering all of next week's coffee-maker need is on hold until 12 January. | R18, R20 | `quality_hold`, `bom`, `production_schedule` |
| **VMI shortage** | The blender motor at the VMI hub covers 3,874 of the 9,224 the firm schedule needs. | R18 | `vmi_stock`, `bom`, `production_schedule` |
| **Line breakdown** | Coffee-maker line L07 broke down this morning; about 16 hours and 1,200 units lost. | R20, R17 | `factory_event`, `assembly_line` |
| **Launch, phase-out and slow movers** | Air fryer AF018 launches 1 March 2027 replacing AF037 (last build 26 February); kettle KT027 is at end of life; 9.4% of stock value is slow-moving or discontinued. | R16, R21, R22 | `product_transition`, `sku`, `locked_forecast`, `inventory_aging`, `eo_reserve` |

## What is made up

- All names, IDs, people (addresses use the reserved `ostrand.example` domain) and figures are fictional.
- Duty rates in `tariff_rate` are illustrative, not current law.
- `scenario`, `decision_log`, `agent_action` and `data_snapshot` are seed examples: in the real solution the platform writes them.
- `production_schedule` is the plant's current schedule as a starting point; the platform produces the schedule from then on.

## Where the code is

| Part | File |
|---|---|
| Company, regions, calendar | [`src/vera_ekg/sop/common.py`](../src/vera_ekg/sop/common.py) |
| Master data: products, locations, customers, suppliers, BOMs, routes, rates | [`src/vera_ekg/sop/master.py`](../src/vera_ekg/sop/master.py) |
| Demand: prices, orders, POS, forecast, DTC, promotions | [`src/vera_ekg/sop/demand.py`](../src/vera_ekg/sop/demand.py) |
| Supply: costs, inventory, POs, containers, suppliers, factory | [`src/vera_ekg/sop/supply.py`](../src/vera_ekg/sop/supply.py) |
| Finance, planning and governance | [`src/vera_ekg/sop/rest.py`](../src/vera_ekg/sop/rest.py) |
| The planted stories | [`src/vera_ekg/sop/stories.py`](../src/vera_ekg/sop/stories.py) |
| Table list and descriptions | [`src/vera_ekg/sop/catalog.py`](../src/vera_ekg/sop/catalog.py) |
| Tests | [`tests/test_sop.py`](../tests/test_sop.py) |
