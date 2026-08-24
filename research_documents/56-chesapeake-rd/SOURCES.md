# Research corpus: 56 Chesapeake Rd

This folder contains public documents collected for a HomeLens RAG demonstration.
The documents do not replace title, permit, inspection, appraisal, flood-zone,
school-assignment, HOA, or legal verification.

## RAG-ready PDFs

### 01 - 2026 property tax record excerpt

- Source: Township of South Brunswick, 2026 Real Property Tax List (Proof Book)
- Original: https://southbrunswicknj.gov/wp-content/uploads/2025/12/2026-PROOF-BOOK.pdf
- Source page: 150
- Property identifiers: Block 30.10, Lot 54
- Why useful: property location, parcel area, assessed land/improvement values,
  net taxable value, prior-year tax, zoning code, and tax-map page
- Important: this is an exact one-page excerpt created from the official 1,235-page
  PDF to avoid indexing unrelated property records. Ownership and assessment data
  can lag later transactions and should be confirmed with the tax assessor.

### 02 - South Brunswick Master Plan

- Source: Township of South Brunswick
- Original: https://southbrunswicknj.gov/wp-content/uploads/2022/06/MP2001_etire_doc_2.pdf
- Why useful: municipal land-use and RM-1.1 zoning context
- Important: this is an older planning document and is not a current parcel-level
  zoning determination.

### 03 - South Brunswick zoning map

- Source: South Brunswick Department of Planning
- Original: https://southbrunswicknj.gov/wp-content/uploads/2022/06/sbzones_12_2021_esize_3-1.pdf
- Why useful: zoning-district legend and township-wide geographic context
- Important: the map says it is current through Ordinance 2021-43 and is not
  suitable for site-specific decision-making.

### 04 - NJDOE South Brunswick District Performance Report

- Source: New Jersey Department of Education
- Original: https://www.nj.gov/education/sprreports/202324/District-Detail/23-4860.pdf
- Reporting year: 2023-2024
- Why useful: official district-level school information
- Important: this does not prove which schools currently serve this address.
  Confirm assignment directly with South Brunswick School District.

### 05 - South Brunswick Urban Flooding Report

- Source: New Jersey Department of Health
- Original: https://www.nj.gov/health/hcpnj/documents/county-reports/HCPNJ_fullreports/MIDDLESEX_SOUTH%20BRUNSWICK%20TWP.pdf
- Why useful: township-level flooding, environment, and public-health context
- Important: this is not a parcel-specific FEMA flood-zone determination or an
  insurance quote.

## Reference-only document

`reference_only/06_South_Brunswick_Tax_Maps_126-150_IMAGE_ONLY.pdf` contains the
official township tax-map range that includes map page 131. It has no extractable
text, so the current HomeLens PDF loader will reject it until OCR is added. Keep it
out of the upload selection for this demo.

- Source: Township of South Brunswick Tax Assessor
- Original: https://southbrunswicknj.gov/wp-content/uploads/2023/05/Extracted-pages-from-2023_0411-South-Brunswick_126-150.pdf

## Useful web records not copied into the PDF corpus

- Realtor.com property record: https://www.realtor.com/realestateandhomes-detail/56-Chesapeake-Rd_Monmouth-Junction_NJ_08852_M51027-17202
- Redfin listing/public-record page: https://www.redfin.com/NJ/Monmouth-Junction/56-Chesapeake-Rd-08852/home/36755725
- South Brunswick tax maps: https://southbrunswicknj.gov/tax-assessor/tax-maps/
- South Brunswick tax assessor: https://southbrunswicknj.gov/tax-assessor/

Listing websites and automated valuations are secondary sources. Listing claims,
school assignments, renovation claims, measurements, taxes, and current status
should be independently verified.

## Documents that were not publicly available

No reliable, openly indexed property-specific home inspection report, seller
disclosure, HOA bylaws, permit history, title report, survey, or insurance-loss
report was found. Obtain these from the seller/listing agent, HOA, municipal
building department, title company, and qualified professionals as appropriate.
