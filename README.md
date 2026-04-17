# Loan-Analysis-Dashboard
an end-to-end loan portfolio analysis project around loan.csv

built an end-to-end loan portfolio analysis project around loan.csv file. First, I created a chunked Python pipeline so the full 1.1 GB dataset could be processed reliably. That pipeline cleaned key fields, defined a bad-loan flag from late/default/charged-off statuses, calculated portfolio KPIs, and produced reusable summary tables by loan status, grade, purpose, state, term, home ownership, and month.

After that, I turned those outputs into two presentation assets: an HTML dashboard and an Excel dashboard workbook. The workbook includes a polished summary page with KPI cards and charts, plus supporting sheets for status, grade, purpose, state, monthly trends, and data profile details, so the project can be used both for presentation and for deeper review.


What I found is that the dataset contains 2,260,668 loans and about $34.00 billion in funded amount. The average loan size is about $15,047, the average interest rate is 13.09%, the average borrower annual income is about $77,992, and the average debt-to-income ratio is 18.82. The observed bad-loan rate came out to 12.74%, based on loans that were late, defaulted, or charged off. Grade C was the largest segment by funded volume at 28.74% of the portfolio, debt_consolidation was the most common top-funded purpose, and California was the leading state. The data spans from June 2007 through December 2018, and missingness in the fields we used was very low, with only small gaps in annual_inc and dti.

At a business level, the portfolio story is pretty clear: mid-tier credit grades drive the most volume, but bad-loan rates rise steadily as grade quality worsens, with higher-risk grades showing sharply higher distress. That makes the dashboard useful for showing both scale and risk in one place
