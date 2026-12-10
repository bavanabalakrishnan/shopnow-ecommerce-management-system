# ShopNow E-Commerce System

Flask + MySQL e-commerce app with triggers, functions and stored procedures.

## Project structure
```
shopnow/
├── app.py
├── config.py
├── run_sql.py
├── requirements.txt
├── db/
│   ├── connection.py
│   └── mysql/            # 01_schema → 05_sample_data .sql
├── routes/               # admin, auth, cart, orders, payments, products, returns
├── utils/decorators.py
├── static/{css,js}/
└── templates/{admin,auth,errors,orders,products,returns}/
```

## Setup
```bash
pip install -r requirements.txt
export DB_PASSWORD="your_mysql_password"   # Windows: set DB_PASSWORD=...
python run_sql.py      # creates DB objects and sample data
python app.py          # http://localhost:5000
```
