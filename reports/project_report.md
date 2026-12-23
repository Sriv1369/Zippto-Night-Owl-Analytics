# ZIPPTO NIGHT OWL ANALYTICS
## Night Order and Unit Economics Analysis

## 1. Project Overview

Zippto is a 10-minute grocery delivery application operating across four cities. The company introduced midnight-to-4 AM delivery to understand customer demand and business performance during late-night hours.

This project evaluates whether late-night orders generate positive contribution margin or result in financial losses.

Using order, customer, store, rider, refund and experiment data, the analysis compares night-time performance with daytime operations and evaluates the impact of a free-delivery experiment.

## 2. Project Objectives

- Analyse day and night ordering patterns.
- Identify and correct data quality issues.
- Calculate GMV and contribution margin.
- Evaluate delivery performance and customer retention.
- Analyse refunds and repeat customer behaviour.
- Measure the impact of the free-delivery experiment.
- Present actionable business insights through an interactive dashboard.

## 3. Project Scope

The analysis covers four cities:

- Bengaluru
- Mumbai
- Gurugram
- Hyderabad

The dataset contains 340,249 raw order records covering approximately 16 weeks.

Night orders are defined as orders placed between 12:00 AM and 4:00 AM IST.

The night-service launch date used for business analysis is 28 September 2026.

## 4. Dataset Description

The project uses the Zippto Night Owl dataset (Version 1.1), provided for the Data Analyst (Gen AI) challenge.

| File | Description |
|---|---|
| orders.csv | Order transactions, GMV, discounts, delivery times and refunds |
| customers.csv | Customer information |
| stores.csv | Store information and night availability |
| riders.csv | Rider information |
| experiment_assignment.csv | Free-delivery and control group assignments |
| cost_sheet.json | Packaging and night store cost assumptions |
| cost_rider_by_hour.csv | Rider cost by hour |

## 5. Tools and Technologies

- **Python:** Data processing and analysis.
- **Pandas:** Data cleaning and manipulation.
- **NumPy:** Numerical calculations.
- **Matplotlib:** Data visualization.
- **Altair:** Interactive data visualization.
- **Streamlit:** Interactive dashboard development.
- **Visual Studio Code:** Development environment.
- **Git and GitHub:** Version control and project hosting.

## 6. Data Cleaning and Data Quality

Data cleaning was performed using Python and Pandas to improve the accuracy and consistency of the analysis.

### 6.1 Overall Row Count

| Cleaning Stage | Number of Rows |
|---|---:|
| Original raw order records | 340,249 |
| After removing exact duplicate rows | 339,116 |
| After removing duplicate order IDs | 336,547 |
| After removing test orders | 335,647 |
| Total duplicate rows removed | 3,702 |
| Test orders removed | 900 |

A total of 3,702 duplicate rows were removed:

- 1,133 completely identical duplicate rows.
- 2,569 additional records with duplicate order IDs.

The cleaning process retained one record per order ID, prioritising app records over legacy POS records.

An additional 900 test orders were excluded from the cleaned dataset.

### 6.2 Data Quality Issues and Fixes

| Data Quality Issue | Rows Affected | Cleaning Method |
|---|---:|---|
| Exact duplicate records | 1,133 | Removed using Pandas `drop_duplicates()`. |
| Duplicate order IDs | 2,569 | Retained one record per order ID, prioritising app records. |
| Inconsistent city names | Count not separately recorded | Standardised city names using a mapping dictionary. |
| Mixed UTC and IST timestamps | 102,224 raw UTC rows | Converted legacy POS timestamps from UTC to IST. |
| Refund records stored as negative rows | 10,005 | Kept refund records separate and linked them to original orders. |
| Test orders | 900 | Excluded from business analysis. |

### 6.3 City Name Standardisation

Different spellings and abbreviations were standardised into four consistent city names.

| Original City Values | Standardised City |
|---|---|
| Mumbai, Bombay | Mumbai |
| Bengaluru, Bangalore, BLR | Bengaluru |
| Gurugram, Gurgaon | Gurugram |
| Hyderabad, HYD | Hyderabad |

This ensured that city-wise calculations were not split across different spellings.

### 6.4 Timestamp Standardisation

The dataset contained timestamps from two source systems:

- App records: timestamps were already in IST.
- Legacy POS records: timestamps were stored in UTC.

Legacy POS timestamps were converted into IST using Pandas timezone conversion.

Timestamp validation after conversion showed:

- Valid timestamps: 335,647.
- Invalid timestamps: 0.

Correct timezone handling was important because an order recorded in UTC could belong to a different hour or date in IST.

### 6.5 Refund and Test Order Treatment

Refunds were stored as separate records with negative GMV values.

A total of 10,005 refund records were identified. All 10,005 were successfully linked to their original delivered orders.

Refund records were kept separate from normal delivered orders and considered in refund-related calculations.

A total of 900 test orders were removed to prevent them from affecting business performance calculations.

### 6.6 Final Data Validation

After cleaning:

- Final cleaned dataset: 335,647 rows.
- Remaining duplicate order IDs: 0.
- Remaining test orders: 0.
- Invalid converted timestamps: 0.
- Standardised cities: 4.

The cleaned dataset was saved as `data/processed/cleaned_orders.csv`.

## 7. Business Questions, Answers and Query Logic

All 12 business questions were analysed using Python and Pandas. The expressions below document the calculation logic for each question. Where an executable implementation was verified in the project scripts, the corresponding script and line range are listed. Where the available scripts did not expose the original executable calculation, the expression is identified as calculation logic rather than represented as a verified code extract.

| No. | Business Question | Query / Calculation Logic | Result | Implementation Reference |
|---|---|---|---|---|
| 1 | Total delivered orders after cleaning | `delivered = orders[orders["status"].str.strip().str.upper() == "DELIVERED"]`; `total_delivered = len(delivered)` | **316,981 orders** | Calculation expression documented here; no verified implementation reference for this all-time count. |
| 2 | Net GMV by city since launch | `net_gmv_by_city = delivered_since_launch.groupby("city")["gmv"].sum()`; refund rows are retained as negative GMV in the net total. | Bengaluru: ₹3.21 Cr; Mumbai: ₹2.92 Cr; Gurugram: ₹1.70 Cr; Hyderabad: ₹1.68 Cr | `src/02_unit_economics.py`, lines 119–129 |
| 3 | Night order share | `night_share = len(night_delivered) / len(delivered_since_launch) * 100`; night is 00:00–03:59 IST. | **16.89%** | `src/02_unit_economics.py`, lines 143–163 |
| 4 | Average order value | For each period: `AOV = delivered_orders.groupby("hour_band")["gmv"].mean()`; Day and Night are calculated separately. | Day: ₹575.30; Night: ₹475.08 | Calculation definition documented here; the available dashboard displays the Day value as a fixed figure and calculates the Night value from the filtered data. |
| 5 | On-time delivery percentage | `on_time_rate = (deliveries_completed_within_promised_time / total_deliveries) * 100`; calculate separately for Day and Night. | Day: 66.58%; Night: 80.31% | Calculation definition documented here; the available dashboard displays these reported percentages as fixed values. |
| 6 | Contribution margin per order | `CM = 0.22 * (GMV - discount) + delivery_fee - rider_cost - packaging_cost - allocated_night_store_cost`; `CM_per_order = total_CM / delivered_orders`. | Day: ₹97.17; Night: -₹22.78 | `src/02_unit_economics.py`, lines 230–236, 349–352 and 458–471 |
| 7 | City with the most negative night contribution margin | Group night orders by city, subtract each city's allocated fixed store cost, then divide total city CM by its night delivered-order count. | **Hyderabad: -₹53.96 per order** | `src/02_unit_economics.py`, lines 410–451 |
| 8 | Night customer repeat rate | `night_orders_per_customer = night_delivered.groupby("customer_id")["order_id"].count()`; `repeat_rate = (night_orders_per_customer.ge(2).sum() / night_orders_per_customer.ge(1).sum()) * 100`. | **85.72%** | Calculation definition documented here; the available dashboard displays the verified customer counts and rate as fixed values. |
| 9 | Refund rate | `refund_rate = abs(refund_gmv) / delivered_gmv * 100`, calculated separately for Day and Night using the original order period. | Day: 1.81%; Night: 2.72% | Calculation definition documented here; the available dashboard displays the reported percentages as fixed values. |
| 10 | Duplicate order rows removed | `total_duplicates_removed = exact_duplicate_rows_removed + duplicate_order_id_rows_removed`; `1,133 + 2,569 = 3,702`. | **3,702 rows** | `src/02_data_cleaning.py`, lines 22–71 |
| 11 | Raw UTC timestamp rows | Count raw legacy POS records whose source timestamps are stored in UTC: `utc_rows = (raw_orders["source_system"] == "legacy_pos").sum()`. | **102,224 rows** | `src/02_data_cleaning.py`, lines 122–133 |
| 12 | Free-delivery experiment | `control_frequency = control_night_orders / control_assigned_customers`; `free_frequency = free_night_orders / free_assigned_customers`; `lift = (free_frequency / control_frequency - 1) * 100`. | Control: 0.6501; Free delivery: 0.7467; Lift: **14.85%** | `src/04_experiment_analysis.py`, lines 71–126 |

**Query interpretation and reproducibility notes**

- Q1–Q3 and Q6–Q7 refer to the unit-economics analysis script. Q10–Q11 refer to the data-cleaning script. Q12 refers to the experiment analysis script.
- Q4, Q5, Q8 and Q9 are documented as calculation expressions because the available `app.py` and `03_business_summary.py` files show the reported outputs but do not contain the original executable calculations for those metrics. The dashboard displays some of these figures as fixed values.
- The expressions document the intended metric definitions; they should not be mistaken for verbatim source-code extracts.
- The latest validated unit-economics outputs are used in this report. Older figures printed by `03_business_summary.py` are not used where they conflict with the latest analysis.

### 7.1 City-wise Net GMV

Net GMV includes delivered and refunded transaction values, with refunds retained as negative GMV.

| Rank | City | Net GMV |
|---:|---|---:|
| 1 | Bengaluru | ₹3.21 Cr |
| 2 | Mumbai | ₹2.92 Cr |
| 3 | Gurugram | ₹1.70 Cr |
| 4 | Hyderabad | ₹1.68 Cr |
| | **Total** | **₹9.51 Cr** |

Bengaluru records the highest net GMV, followed by Mumbai, Gurugram and Hyderabad.

### 7.2 Day vs Night Performance

| Metric | Day | Night |
|---|---:|---:|
| Average Order Value | ₹575.30 | ₹475.08 |
| On-time Delivery | 66.58% | 80.31% |
| Contribution Margin per Order | ₹97.17 | -₹22.78 |
| Refund Rate | 1.81% | 2.72% |

Night orders account for 16.89% of delivered orders since launch.

Although night deliveries have a higher on-time percentage, night AOV is lower and the fully loaded contribution margin is negative.

### 7.3 Night Contribution Margin by City

| City | Night Contribution Margin per Order |
|---|---:|
| Hyderabad | -₹53.96 |
| Gurugram | -₹52.41 |
| Mumbai | -₹10.43 |
| Bengaluru | -₹2.68 |

Hyderabad has the most negative night contribution margin, followed by Gurugram.

Bengaluru performs relatively better, although its night contribution margin is also negative.

### 7.4 Night Customer Retention

| Metric | Customers |
|---|---:|
| Customers with at least one night order | 8,968 |
| Customers with two or more night orders | 7,687 |
| Customers with one night order | 1,281 |

Night repeat rate:

**7,687 ÷ 8,968 × 100 = 85.72%**

This indicates strong repeat ordering among customers who tried the night service.

### 7.5 Initial Experiment Result

The free-delivery group placed an average of 0.7467 night orders per assigned customer, compared with 0.6501 in the control group.

This represents an observed increase of 14.85%.

Further statistical analysis is presented in Section 9.

## 8. Unit Economics Analysis

The unit economics analysis evaluates the revenue generated by each order after accounting for discounts and operating costs.

### 8.1 Contribution Margin Calculation

**Step 1: Net Revenue**

Net Revenue = (Gross Margin Percentage × (GMV − Discount)) + Delivery Fee

Gross margin percentage: 22%.

**Step 2: Operational Costs**

- Rider cost: Based on rider cost per order by hour.
- Packaging cost: ₹7 per order.
- Night store fixed cost: ₹2,300 per night-enabled store per night.

**Step 3: Contribution Margin**

Contribution Margin = Net Revenue − Rider Cost − Packaging Cost − Allocated Night Store Cost

Contribution Margin per Order = Total Contribution Margin ÷ Delivered Orders

### 8.2 Night Store Fixed Cost Allocation

Night store costs were included even when a night-enabled store received zero orders.

| Cost Component | Value |
|---|---:|
| Calendar night periods analysed | 57 |
| Night-enabled stores | 16 |
| Cost per store per night | ₹2,300 |
| Total fixed night store cost | ₹20,97,600 |

Calculation:

**16 × 57 × ₹2,300 = ₹20,97,600**

Zero-order store-nights were included so that the analysis accounts for the cost of maintaining night operations even when a store receives no orders.

### 8.3 Overall Night Contribution Calculation

| Cost or Revenue Component | Amount |
|---|---:|
| Night GMV | ₹1,39,40,154.26 |
| Night discounts | ₹3,18,078.94 |
| Night delivery fees | ₹3,39,725.00 |
| Night rider costs | ₹17,01,894.00 |
| Night packaging costs | ₹2,05,401.00 |
| Contribution before fixed store cost | ₹14,29,286.57 |
| Night fixed store cost | ₹20,97,600.00 |
| **Night contribution after fixed store cost** | **-₹6,68,313.43** |

The night operation generated positive contribution before fixed store costs, but the fixed store costs exceeded that contribution.

### 8.4 Day vs Night Contribution Margin

| Metric | Day | Night |
|---|---:|---:|
| Contribution Margin per Order | ₹97.17 | -₹22.78 |
| Business Result | Positive | Negative |

Daytime orders generate a positive contribution margin of ₹97.17 per order.

Night orders generate a negative contribution margin of ₹22.78 per order under the stated cost assumptions.

### 8.5 Hour-wise Night Contribution Margin

| Hour (IST) | Delivered Orders | Contribution Before Store Cost | Fully Loaded Contribution per Order |
|---|---:|---:|---:|
| 12 AM | 12,281 | ₹5,99,957.61 | -₹22.63 |
| 1 AM | 8,796 | ₹4,23,932.93 | -₹23.29 |
| 2 AM | 5,303 | ₹2,59,490.41 | -₹22.55 |
| 3 AM | 2,963 | ₹1,45,905.62 | -₹22.24 |

After allocating night-store fixed costs, the contribution becomes negative across all four hours.

The 1 AM period has the most negative fully loaded contribution per order among the four night hours.

### 8.6 Night Contribution Margin by City

| City | Night Orders | Fixed Store Cost | Total Contribution Margin | CM per Order |
|---|---:|---:|---:|---:|
| Hyderabad | 5,061 | ₹5,24,400 | -₹2,73,096.17 | -₹53.96 |
| Gurugram | 5,239 | ₹5,24,400 | -₹2,74,579.95 | -₹52.41 |
| Mumbai | 8,973 | ₹5,24,400 | -₹93,621.58 | -₹10.43 |
| Bengaluru | 10,070 | ₹5,24,400 | -₹27,015.72 | -₹2.68 |

Each city has four night-enabled stores. Fixed store costs are allocated according to the number of night-enabled stores in each city.

Hyderabad and Gurugram have the weakest fully loaded night contribution margins. Bengaluru performs relatively better.

### 8.7 Business Interpretation

Late-night demand does not automatically guarantee profitability.

Although night orders have an 80.31% on-time delivery rate and an 85.72% repeat rate, the fully loaded contribution margin remains negative.

Recommended improvement areas include:

- Optimising rider allocation during late-night hours.
- Increasing average order value.
- Reviewing discounts and delivery fee policies.
- Improving order density in cities with negative margins.
- Reviewing night store operating costs.

## 9. Experiment Analysis: Free Delivery vs Control

### 9.1 Objective

The experiment evaluates whether offering free delivery increases late-night order frequency and improves business performance.

### 9.2 Experiment Setup

- Total assigned customers: 42,000.
- Control group: 20,902 customers.
- Free-delivery group: 21,098 customers.
- Experiment launch: 28 September 2026.
- Night period: 12:00 AM to 4:00 AM IST.

### 9.3 Experiment Results

| Metric | Control | Free Delivery |
|---|---:|---:|
| Assigned customers | 20,902 | 21,098 |
| Night orders | 13,589 | 15,754 |
| Average night orders per assigned customer | 0.6501 | 0.7467 |
| Night conversion rate | 21.18% | 21.53% |
| Average delivery fee | ₹25 | ₹0 |
| Variable contribution per assigned customer | ₹40.30 | ₹27.82 |

### 9.4 Statistical Significance

**Night Order Frequency**

- Relative increase: 14.85%.
- Welch's t-test p-value: 1.66 × 10⁻¹⁰.
- Result: Statistically significant at the 5% level.

**Night Order Conversion**

- Control conversion: 21.18%.
- Free-delivery conversion: 21.53%.
- Z-test p-value: 0.3773.
- Result: Not statistically significant at the 5% level.

**Variable Contribution**

- Control: ₹40.30 per assigned customer.
- Free delivery: ₹27.82 per assigned customer.
- Difference: -₹12.48 per assigned customer.
- Welch's t-test p-value: 5.50 × 10⁻⁴⁸.
- Result: Statistically significant at the 5% level.

### 9.5 AOV Comparison

| Experiment Group | Night Orders | Average Order Value |
|---|---:|---:|
| Control | 13,589 | ₹474.54 |
| Free Delivery | 15,754 | ₹475.54 |

95% confidence intervals:

- Control: ₹470.76–₹478.33.
- Free delivery: ₹472.00–₹479.08.

The average order values are similar.

### 9.6 Week-by-Week Novelty Analysis

| Week Starting | Control Orders/User | Free Delivery Orders/User | Lift |
|---|---:|---:|---:|
| 28 Sep 2026 | 0.0794 | 0.1084 | 36.57% |
| 5 Oct 2026 | 0.0789 | 0.1003 | 27.19% |
| 12 Oct 2026 | 0.0851 | 0.0954 | 12.05% |
| 19 Oct 2026 | 0.0790 | 0.0904 | 14.42% |
| 26 Oct 2026 | 0.0801 | 0.0883 | 10.19% |
| 2 Nov 2026 | 0.0815 | 0.0917 | 12.51% |
| 9 Nov 2026 | 0.0819 | 0.0880 | 7.47% |
| 16 Nov 2026 | 0.0843 | 0.0842 | -0.03% |

The observed lift declined from 36.57% in the first week to approximately zero in the final week.

This suggests that the initial response to free delivery weakened over time. It is consistent with a possible novelty effect, although it does not independently prove one.

### 9.7 Experiment Interpretation

Free delivery increased night order frequency, but did not produce a statistically significant increase in conversion.

Variable contribution per assigned customer was lower in the free-delivery group.

This indicates that increased order frequency did not translate into improved variable contribution.

The variable contribution measure excludes shared night-store fixed costs and should not be interpreted as fully loaded profit.

### 9.8 Recommendation

Zippto should avoid introducing free delivery across all late-night orders based on these findings.

Instead, the business should evaluate:

- Targeted promotions.
- Minimum basket values.
- City-specific delivery incentives.
- Changes to delivery fees.
- Long-term customer behaviour after promotional periods.

The results should be monitored alongside fully loaded contribution margin before scaling the promotion.

<div style="page-break-before: always;"></div>

## 10. CFO Memo – Night Operations Business Review

**To:** Chief Financial Officer, Zippto  
**Subject:** Financial Performance and Sustainability of Night Operations

### Executive Summary

Late-night demand is meaningful, but the current operating model is not financially sustainable at the contribution-margin level.

### Key Findings

- Night orders account for **16.89%** of delivered orders since launch.
- Night AOV is **₹475.08**, compared with ₹575.30 during the day.
- Night on-time delivery is **80.31%**.
- Night customer repeat rate is **85.72%**.
- Night CM is **-₹22.78 per order**, compared with ₹97.17 during the day.
- Total night contribution after fixed store costs is **-₹6,68,313.43**.
- Fixed night store costs are **₹20,97,600** across 16 stores and 57 night periods.
- Hyderabad has the weakest city-level night CM at **-₹53.96 per order**.
- Free delivery increased night order frequency by **14.85%**, but reduced variable contribution by approximately **₹12.48 per assigned customer**.

### Financial Assessment

Night operations attract repeat customers and generate meaningful order volume. However, revenue is insufficient to cover the associated operating costs. The free-delivery experiment also shows that increased order frequency does not necessarily improve financial performance.

### Recommendations

1. Review night operations in Hyderabad and Gurugram first.
2. Improve AOV through suitable product combinations and minimum basket thresholds.
3. Optimise rider allocation during low-demand night hours.
4. Avoid blanket free-delivery promotions; test targeted incentives.
5. Monitor hourly contribution, refunds and store operating costs.

### Final Decision

Continue evaluating night operations rather than expanding indiscriminately. Improve contribution margin per order and validate targeted interventions before scaling.

**Conclusion:** Night demand is promising, but profitability must improve before wider expansion is justified.
## 11. AI Usage and Judgment

### 11.1 Where AI Helped

AI assistance was used to support:

- Understanding the project requirements.
- Developing and explaining Python data-cleaning logic.
- Structuring Pandas analysis for business questions.
- Understanding contribution margin calculations.
- Interpreting experiment results and statistical tests.
- Improving project documentation and business recommendations.

### 11.2 How AI-Generated Results Were Checked

AI-generated suggestions and calculations were not accepted without validation.

They were checked by:

- Running Python scripts against the supplied CSV and JSON datasets.
- Comparing raw and cleaned row counts.
- Checking duplicate order IDs after cleaning.
- Validating timestamp conversion and invalid timestamp counts.
- Matching refund records to original delivered orders.
- Comparing dashboard KPIs with analysis script outputs.
- Running statistical tests using SciPy.

### 11.3 Example of an Incorrect AI-Assisted Result

An initial duplicate calculation used the difference between raw rows and final cleaned rows.

This incorrectly included the 900 removed test orders in the duplicate count, resulting in an overstatement.

The calculation was corrected by separately counting:

- 1,133 exact duplicate rows.
- 2,569 duplicate order-ID rows.
- 900 test orders removed separately.

The verified duplicate total is 3,702, not 4,602.

This demonstrated the importance of independently validating AI-assisted calculations against the actual data-cleaning steps.

### 11.4 Final Judgment

AI was used as an assistance tool rather than as the final decision-maker.

All important business conclusions were based on executed Python analysis, dataset validation and stated cost assumptions.

## 12. Final Conclusion

The Zippto Night Owl analysis shows that late-night delivery has meaningful customer demand and strong repeat behaviour.

However, night orders currently generate a negative fully loaded contribution margin of ₹22.78 per order, compared with a positive daytime contribution margin of ₹97.17.

Across the analysed night periods, night operations generated a total contribution of -₹6,68,313.43 after accounting for ₹20,97,600 in fixed night store costs.

The free-delivery experiment increased order frequency but did not produce a statistically significant conversion improvement and was associated with lower variable contribution per assigned customer.

The business should focus on improving night-time unit economics, reducing operational costs and testing targeted promotions before expanding late-night operations.

**Overall finding: Night demand is promising, but the current night operating model requires financial improvement before it can be considered sustainable.**
