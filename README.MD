# ChurnVision: Customer Retention Analytics

An end-to-end data analytics project focused on predicting and mitigating customer churn. The system processes historical telecommunications data, applies Machine Learning models to identify risks, and delivers strategic insights through an interactive web dashboard.

## The Business Problem

Retaining existing customers is statistically cheaper and more profitable than acquiring new ones. Using the "Telco Customer Churn" dataset, this project identifies the main factors that lead to cancellation and predicts the probability of individual customer churn, enabling business teams to take preventive actions.

## Architecture and Tech Stack

The project simulates a real-world corporate environment, dividing the solution into a data lab, persistence layer, intelligence service, and user interface:

- **Data Science & Machine Learning:** Jupyter Notebook, Python, Pandas, Scikit-Learn (Exploratory Data Analysis and `.pkl` model export).
- **Database:** PostgreSQL (Structured record storage and analytical queries).
- **Backend / API:** FastAPI (Provides aggregated metrics from the database and exposes the predictive model via REST endpoints).
- **Frontend / UI:** Angular, HTML, CSS (Executive dashboard consuming the API for interactive visualizations).

## Repository Structure

```text
/churn-vision
├── /jupyter_research       # EDA notebooks
├── /backend_fastapi        # REST API code
├── /frontend_angular       # Web application
└── /database               # DDL/DML scripts
```
