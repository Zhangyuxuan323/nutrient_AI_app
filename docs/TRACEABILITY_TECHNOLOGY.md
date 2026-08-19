# Supermarket Product Traceability

## What a barcode establishes

A normal UPC/EAN encodes a GTIN identifying a trade-item class. It does not identify the individual package, lot, farm, processor, distributor, or shipment. A GS1 Digital Link or GS1 DataMatrix can additionally carry application identifiers such as lot, serial, and expiry, but those identifiers are only keys into data held by participating organizations.

## Available systems

- **Open Food Facts:** public/community product, ingredient, label, and nutrition data. It is not an authoritative event ledger.
- **Verified by GS1:** validates GS1 keys and can identify the licensee or brand owner. Enterprise API access requires an agreement with a GS1 member organization.
- **GDSN:** subscription data pools exchange synchronized product master data among trading partners. It is not a public consumer event API.
- **GS1 Digital Link:** connects GTIN, lot, serial, and other GS1 identifiers to brand-controlled web resources and APIs.
- **EPCIS 2.0 / CBV:** the standard REST/JSON-LD event model for commissioning, transformation, aggregation, shipping, receiving, and related supply-chain observations.

## FoodTaste integration path

1. Normalize UPC/EAN/GS1 Digital Link into GTIN and optional lot/serial identifiers.
2. Resolve public product and nutrition data through the canonical provider chain.
3. Optionally verify the GTIN licensee through a contracted Verified by GS1 adapter.
4. Follow GS1-conformant resolver links where the brand exposes traceability resources.
5. Query permissioned EPCIS repositories for the specific lot/serial and validate EPCIS 2.0 JSON-LD.
6. Normalize authenticated events into `ProductBatch` and append-only `TraceEvent` records.
7. Present each stage with source, event time, location, and verification status; show absent stages as unavailable.

End-to-end provenance therefore requires commercial data access and producer/retailer participation. No technology can reconstruct all producers from an ordinary supermarket barcode alone, and FoodTaste must not manufacture that history.