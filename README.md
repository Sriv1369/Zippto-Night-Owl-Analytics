# 🌙 Zippto Night Owl Analytics

### Night Order and Unit Economics Dashboard

An interactive data analytics project that analyzes night orders, delivery performance, contribution margins, customer behaviour, and business performance using Python and Streamlit.

## 📌 Project Overview

Zippto Night Owl Analytics focuses on understanding the business performance of food delivery orders placed during night hours (12:00 AM – 4:00 AM IST).

The project explores order patterns, customer retention, delivery performance, refund rates, and unit economics to identify business opportunities and operational challenges.

## 🎯 Project Objectives

- Analyze day vs night ordering patterns.
- Evaluate average order value and delivery performance.
- Calculate contribution margins and identify loss-making cities.
- Understand customer retention and refund behaviour.
- Evaluate the impact of a free-delivery experiment.
- Present business insights through an interactive dashboard.

## 🛠️ Tools & Technologies

- Python
- Pandas
- NumPy
- Matplotlib
- Altair
- Streamlit
- VS Code

## 📂 Project Structure

```text
Zippto_Night_Owl/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
│   ├── 01_explore_data.py
│   ├── 02_data_cleaning.py
│   ├── 02_unit_economics.py
│   └── 03_business_summary.py
│
├── dashboard/
│   ├── app.py
│   └── README.md
│
├── reports/
│
└── README.md
```

## 📊 Key Business Insights

| Metric | Result |
|---|---:|
| Total Delivered Orders | 316,981 |
| Night Order Share | 16.89% |
| Night Average Order Value | ₹475.08 |
| Night Contribution Margin | -₹24.36 |
| Night On-Time Delivery | 80.31% |
| Night Customer Repeat Rate | 85.72% |
| Night Refund Rate | 2.72% |
| Free-Delivery Experiment Lift | +14.85% |

## 📈 Dashboard Features

- Business Overview KPIs
- Day vs Night Order Comparison
- Average Order Value Analysis
- On-Time Delivery Performance
- Contribution Margin Analysis
- City-wise Night Contribution Margin
- Night Customer Retention
- Day vs Night Refund Rate
- Free-Delivery Experiment Impact
- City-wise Net GMV Comparison
- Data Cleaning and Quality Summary

## ⚙️ How to Run the Project

### 1. Clone the Repository

```bash
git clone <your-github-repository-url>
```

### 2. Navigate to the Project Folder

```bash
cd Zippto_Night_Owl
```

### 3. Install Required Libraries

```bash
pip install pandas numpy matplotlib altair streamlit
```

### 4. Run the Dashboard

```bash
python -m streamlit run dashboard/app.py
```

The dashboard will open in your browser at:

`http://localhost:8501`

## 💡 Key Finding

Night orders account for 16.89% of delivered orders. Although night orders achieve better on-time delivery performance and strong repeat customer retention, their contribution margin is negative at ₹24.36 per order.

The analysis highlights opportunities to improve night-time unit economics and optimize delivery operations.

## 👩‍💻 Project Category

**Data Analytics | Business Intelligence | Python | Interactive Dashboard**