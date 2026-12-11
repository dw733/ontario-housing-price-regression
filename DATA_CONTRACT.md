# Housing input contract

| Field | Meaning / requirement |
|---|---|
| price | Positive source-defined price in CAD. Establish asking versus sold price from source documentation. |
| beds, baths, sqft | Pre-estimate property attributes. Invalid or missing values are imputed from fitting data only. |
| latitude, longitude | Geographic attributes within broad Ontario bounds; used for location features and fallback geographic splitting. |
| city | Optional categorical city label; absent values become Unknown. |
| property_type | Optional pre-estimate property category; absent values become Unknown. |
| sold_date | Optional ISO date used only for chronological splitting, never as a feature. |

Column names are normalised. Original property-beds, property-baths, property-sqft, bedrooms, bathrooms and municipality aliases are accepted. At least 100 usable records are required. Chronological mode needs 20 distinct dates; geographic mode needs 12 distinct grid cells. Every evaluation block needs ten observations.

The feature boundary is an allowlist. Neither zolo_estimate, price_per_sqft, future_sale_price nor an arbitrary numeric column can enter by accident. The code does not claim that every unknown column is fraudulent; it excludes it until its availability is established.

The demo CSV is synthetic and carries no market-validation claim. Addresses and source-person identifiers are neither model inputs nor exported case details.
