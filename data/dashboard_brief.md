# Dashboard Brief — VirtualWorks Task 5: Interactive Dashboard Development

**From:** Head of Sales (fictional company)  
**To:** Data Analyst Intern  

## Weekly Review Questions (Answered in Under a Minute)
1. How much did we sell and earn this period, and is it more or less than last year?
2. Which months are strong and weak?
3. Which categories and sub-categories bring sales, and which lose money?
4. Which states and cities are growing?

## Top-Row KPI Definitions
| KPI | Definition |
|---|---|
| Total sales | `sum(sales_inr)` for the selected period |
| Profit and margin | `sum(profit_inr)`; `margin = profit / sales` |
| Orders | Count of distinct `order_id` |
| Average order value | `Total sales / orders` |
| Sales growth | Sales in the period vs the same period last year, in `%` |

## Filters
- **Required:** Date range, Region
- **Useful:** Category, Segment, State

## Definition of Done
- Every chart responds to the filters.
- Every chart title states the insight, not just the metric.
- A new person understands the main point in 10 seconds.
