# Q3 Customer Churn — Internal Notes

## APAC region
APAC has the highest churn rate of any region this year. Exit interviews point to three
recurring causes: (1) local competitors offering a cheaper Starter-tier equivalent,
(2) slow page-load times for customers connecting from Southeast Asia, caused by our
single US-based data center, and (3) a lack of local-language support during onboarding.
The support team estimates that roughly half of APAC churn is price-driven and half is
support/latency-driven.

## Latin America region
Latin America is our second-highest-churn region. The primary driver flagged by the sales
team is currency volatility: customers on annual contracts priced in USD see their local-
currency cost swing significantly, and several accounts cancelled after a renewal quote
came in higher than expected. A secondary driver is payment failures — local card issuers
decline a higher share of recurring charges than in North America or Europe.

## North America and Europe
Both regions have comparatively low, stable churn. Feedback here skews toward feature
requests (SSO, more granular permissions) rather than cancellation. Enterprise-tier
customers in these regions have the lowest churn of any segment company-wide.

## Recommended actions
- Add a regional edge/CDN presence for APAC to cut latency.
- Offer local-currency billing in key Latin America markets to reduce renewal shock.
- Investigate a lower-priced regional tier for APAC to compete on price without discounting
  globally.
